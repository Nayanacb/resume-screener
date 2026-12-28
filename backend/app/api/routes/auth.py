from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_token_payload
from app.core.config import get_settings
from app.core.rate_limit import rate_limit
from app.core.security import (create_access_token, hash_password, hash_token, new_one_time_token,
                               verify_password)
from app.database.session import get_db
from app.models import EmailVerificationToken, PasswordResetToken, RevokedToken, User, UserProfile
from app.schemas import (AuthFlowOut, EmailIn, LoginIn, Message, RegisterIn, ResetPasswordIn, TokenIn, TokenOut,
                         UserOut)
from app.services.email_service import send_email

router = APIRouter(prefix="/api/auth", tags=["Authentication"])

VERIFY_TTL = timedelta(hours=24)
RESET_TTL = timedelta(hours=1)


def _now():
    return datetime.now(timezone.utc)


def _issue(db: Session, model, user: User, ttl: timedelta) -> str:
    # invalidate previous unused tokens of this type
    db.execute(update(model).where(model.user_id == user.id, model.used_at.is_(None)).values(used_at=_now()))
    raw, digest = new_one_time_token()
    db.add(model(user_id=user.id, token_hash=digest, expires_at=_now() + ttl))
    db.commit()
    return raw


def _flow_response(sent: bool, raw: str | None, path: str, ok_msg: str) -> AuthFlowOut:
    s = get_settings()
    if sent:
        return AuthFlowOut(message=ok_msg, email_sent=True)
    if raw and s.dev_tokens_exposed:
        return AuthFlowOut(
            message="Development mode: no e-mail provider is configured, so no e-mail was sent. "
                    "Use the link below to continue.",
            email_sent=False, dev_mode=True, dev_token=raw, dev_link=f"{s.FRONTEND_URL}{path}?token={raw}")
    return AuthFlowOut(message="If the account exists, instructions have been issued. "
                               "(No e-mail provider is configured on this server.)" if not sent else ok_msg,
                       email_sent=False)


def _send_verification(db: Session, user: User) -> AuthFlowOut:
    raw = _issue(db, EmailVerificationToken, user, VERIFY_TTL)
    link = f"{get_settings().FRONTEND_URL}/verify-email?token={raw}"
    sent = send_email(user.email, "Verify your e-mail",
                      f"Hi {user.full_name},\n\nConfirm your e-mail address: {link}\n\nThis link expires in 24 hours.")
    return _flow_response(sent, raw, "/verify-email", "We sent a verification link to your e-mail address.")


def _consume(db: Session, model, raw: str):
    tok = db.scalar(select(model).where(model.token_hash == hash_token(raw)))
    if not tok or tok.used_at is not None or tok.expires_at < _now():
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "This link is invalid or has expired.")
    tok.used_at = _now()
    return tok


@router.post("/register", response_model=AuthFlowOut, status_code=201,
             dependencies=[Depends(rate_limit("register"))])
def register(body: RegisterIn, db: Session = Depends(get_db)):
    email = body.email.lower()
    if db.scalar(select(User.id).where(User.email == email)):
        raise HTTPException(status.HTTP_409_CONFLICT, "An account with this e-mail already exists.")
    s = get_settings()
    user = User(email=email, full_name=body.full_name, hashed_password=hash_password(body.password),
                is_verified=not s.REQUIRE_EMAIL_VERIFICATION)
    user.profile = UserProfile()
    db.add(user)
    db.commit()
    if not s.REQUIRE_EMAIL_VERIFICATION:
        return AuthFlowOut(message="Account created. You can now sign in.", email_sent=False)
    out = _send_verification(db, user)
    out.message = "Account created. " + out.message
    return out


@router.post("/login", response_model=TokenOut, dependencies=[Depends(rate_limit("login"))])
def login(body: LoginIn, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == body.email.lower()))
    if not user or not verify_password(body.password, user.hashed_password) or not user.is_active:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Incorrect e-mail or password.")
    if not user.is_verified and get_settings().REQUIRE_EMAIL_VERIFICATION:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Please verify your e-mail address before signing in.")
    token, exp = create_access_token(user.id, user.token_version)
    return TokenOut(access_token=token, expires_at=exp, user=UserOut.model_validate(user))


@router.post("/logout", response_model=Message)
def logout(payload: dict = Depends(get_token_payload), _: User = Depends(get_current_user), db: Session = Depends(get_db)):
    db.merge(RevokedToken(jti=payload["jti"], expires_at=datetime.fromtimestamp(payload["exp"], tz=timezone.utc)))
    db.commit()
    return Message(message="Signed out.")


@router.post("/verify-email", response_model=Message, dependencies=[Depends(rate_limit("verify"))])
def verify_email(body: TokenIn, db: Session = Depends(get_db)):
    tok = _consume(db, EmailVerificationToken, body.token)
    user = db.get(User, tok.user_id)
    user.is_verified = True
    db.commit()
    return Message(message="E-mail verified. You can now sign in.")


@router.post("/resend-verification", response_model=AuthFlowOut, dependencies=[Depends(rate_limit("resend"))])
def resend_verification(body: EmailIn, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == body.email.lower()))
    if not user or user.is_verified:
        # Same response whether or not the account exists (prevents account enumeration).
        return AuthFlowOut(message="If an unverified account exists for this e-mail, a new link has been issued.",
                           email_sent=False)
    return _send_verification(db, user)


@router.post("/forgot-password", response_model=AuthFlowOut, dependencies=[Depends(rate_limit("forgot"))])
def forgot_password(body: EmailIn, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == body.email.lower()))
    generic = AuthFlowOut(message="If an account exists for this e-mail, password reset instructions have been issued.",
                          email_sent=False)
    if not user:
        return generic
    raw = _issue(db, PasswordResetToken, user, RESET_TTL)
    link = f"{get_settings().FRONTEND_URL}/reset-password?token={raw}"
    sent = send_email(user.email, "Reset your password",
                      f"Hi {user.full_name},\n\nReset your password: {link}\n\nThis link expires in 1 hour. "
                      "If you didn't request this, ignore this e-mail.")
    return _flow_response(sent, raw, "/reset-password", generic.message)


@router.post("/reset-password", response_model=Message, dependencies=[Depends(rate_limit("reset"))])
def reset_password(body: ResetPasswordIn, db: Session = Depends(get_db)):
    tok = _consume(db, PasswordResetToken, body.token)
    user = db.get(User, tok.user_id)
    user.hashed_password = hash_password(body.password)
    user.token_version += 1  # sign out all existing sessions
    user.is_verified = True  # possession of the mailbox link proves ownership
    db.commit()
    return Message(message="Password updated. Please sign in with your new password.")


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user
