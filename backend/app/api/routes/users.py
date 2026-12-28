from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.security import hash_password, verify_password
from app.database.session import get_db
from app.models import User, UserProfile
from app.schemas import ChangePasswordIn, DeleteAccountIn, Message, ProfileUpdate, UserOut
from app.services.resume_service import delete_resume

router = APIRouter(prefix="/api/users", tags=["Users"])


@router.get("/me", response_model=UserOut)
def get_me(user: User = Depends(get_current_user)):
    return user


@router.put("/me", response_model=UserOut)
def update_me(body: ProfileUpdate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    data = body.model_dump(exclude_unset=True)
    if data.get("full_name"):
        user.full_name = " ".join(data.pop("full_name").split())
    else:
        data.pop("full_name", None)
    if user.profile is None:
        user.profile = UserProfile()
    for k, v in data.items():
        setattr(user.profile, k, str(v) if v is not None and k.endswith("_url") else v)
    db.commit()
    db.refresh(user)
    return user


@router.post("/me/change-password", response_model=Message)
def change_password(body: ChangePasswordIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if not verify_password(body.current_password, user.hashed_password):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Current password is incorrect.")
    user.hashed_password = hash_password(body.new_password)
    user.token_version += 1  # invalidates all existing tokens; client must sign in again
    db.commit()
    return Message(message="Password changed. Please sign in again.")


@router.delete("/me", response_model=Message)
def delete_account(body: DeleteAccountIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if not verify_password(body.password, user.hashed_password):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Password is incorrect.")
    for r in list(user.resumes):
        delete_resume(db, r)  # removes stored files too
    db.delete(user)
    db.commit()
    return Message(message="Your account and all associated data have been deleted.")
