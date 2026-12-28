import { useEffect, useRef, useState, type FormEvent } from "react";
import { Link, useLocation, useNavigate, useSearchParams } from "react-router-dom";
import { CheckCircle2, MailWarning } from "lucide-react";
import AuthLayout from "../layouts/AuthLayout";
import { Alert, Button, Input, Spinner } from "../components/ui";
import { useAuth } from "../context/AuthContext";
import { errorMessage } from "../services/api";
import { authApi } from "../services/endpoints";
import type { AuthFlowResponse } from "../types";

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;

export function validatePassword(pw: string): string | null {
  if (pw.length < 8) return "At least 8 characters";
  if (!/[A-Za-z]/.test(pw) || !/\d/.test(pw)) return "Include at least one letter and one number";
  return null;
}

/** Shows what happened to the "e-mail" honestly: sent, or dev-mode link. */
function DevNotice({ res, path }: { res: AuthFlowResponse; path: string }) {
  if (res.email_sent) return <Alert tone="brand">{res.message}</Alert>;
  if (res.dev_mode && res.dev_token) {
    return (
      <Alert tone="amber" title="Development mode — no e-mail was sent">
        <p>No e-mail provider is configured on this server. Continue with this one-time link:</p>
        <Link to={`${path}?token=${encodeURIComponent(res.dev_token)}`} className="mt-2 inline-block font-semibold underline">Open link →</Link>
      </Alert>
    );
  }
  return <Alert tone="sky">{res.message}</Alert>;
}

export function Login() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const loc = useLocation();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [errors, setErrors] = useState<{ email?: string; password?: string }>({});
  const [error, setError] = useState<string | null>(null);
  const [unverified, setUnverified] = useState(false);
  const [resend, setResend] = useState<AuthFlowResponse | null>(null);
  const [busy, setBusy] = useState(false);

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    const errs: typeof errors = {};
    if (!EMAIL_RE.test(email)) errs.email = "Enter a valid e-mail address";
    if (!password) errs.password = "Enter your password";
    setErrors(errs);
    if (Object.keys(errs).length) return;
    setBusy(true); setError(null); setUnverified(false);
    try {
      await login(email.trim(), password);
      navigate((loc.state as { from?: string })?.from || "/dashboard", { replace: true });
    } catch (err) {
      const msg = errorMessage(err);
      setError(msg);
      setUnverified(/verify/i.test(msg));
    } finally { setBusy(false); }
  };

  return (
    <AuthLayout title="Welcome back" subtitle="Sign in to continue to your dashboard."
      footer={<>New here? <Link to="/register" className="font-medium text-brand-700 hover:underline">Create an account</Link></>}>
      <form onSubmit={submit} className="space-y-4" noValidate>
        {error && <Alert>{error}</Alert>}
        {unverified && (resend ? <DevNotice res={resend} path="/verify-email" /> : (
          <button type="button" className="text-sm font-medium text-brand-700 underline"
            onClick={async () => setResend(await authApi.resendVerification(email.trim()))}>Resend verification link</button>
        ))}
        <Input label="E-mail" type="email" autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} error={errors.email} />
        <Input label="Password" type="password" autoComplete="current-password" value={password} onChange={(e) => setPassword(e.target.value)} error={errors.password} />
        <div className="flex justify-end"><Link to="/forgot-password" className="text-sm text-brand-700 hover:underline">Forgot password?</Link></div>
        <Button type="submit" className="w-full" loading={busy}>Sign in</Button>
      </form>
    </AuthLayout>
  );
}

export function Register() {
  const [form, setForm] = useState({ full_name: "", email: "", password: "", confirm_password: "" });
  const [errors, setErrors] = useState<Partial<Record<keyof typeof form, string>>>({});
  const [error, setError] = useState<string | null>(null);
  const [done, setDone] = useState<AuthFlowResponse | null>(null);
  const [busy, setBusy] = useState(false);
  const set = (k: keyof typeof form) => (e: React.ChangeEvent<HTMLInputElement>) => setForm({ ...form, [k]: e.target.value });

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    const errs: typeof errors = {};
    if (form.full_name.trim().length < 2) errs.full_name = "Enter your full name";
    if (!EMAIL_RE.test(form.email)) errs.email = "Enter a valid e-mail address";
    const pw = validatePassword(form.password);
    if (pw) errs.password = pw;
    if (form.password !== form.confirm_password) errs.confirm_password = "Passwords do not match";
    setErrors(errs);
    if (Object.keys(errs).length) return;
    setBusy(true); setError(null);
    try { setDone(await authApi.register({ ...form, email: form.email.trim() })); }
    catch (err) { setError(errorMessage(err)); }
    finally { setBusy(false); }
  };

  if (done) {
    return (
      <AuthLayout title="Check your inbox" subtitle="One more step: verify your e-mail address.">
        <div className="space-y-4">
          <DevNotice res={done} path="/verify-email" />
          <Link to="/login" className="block text-center text-sm font-medium text-brand-700 hover:underline">Back to sign in</Link>
        </div>
      </AuthLayout>
    );
  }
  return (
    <AuthLayout title="Create your account" subtitle="Start matching your resume to jobs in minutes."
      footer={<>Already have an account? <Link to="/login" className="font-medium text-brand-700 hover:underline">Sign in</Link></>}>
      <form onSubmit={submit} className="space-y-4" noValidate>
        {error && <Alert>{error}</Alert>}
        <Input label="Full name" autoComplete="name" value={form.full_name} onChange={set("full_name")} error={errors.full_name} />
        <Input label="E-mail" type="email" autoComplete="email" value={form.email} onChange={set("email")} error={errors.email} />
        <Input label="Password" type="password" autoComplete="new-password" value={form.password} onChange={set("password")} error={errors.password} hint="8+ characters with a letter and a number" />
        <Input label="Confirm password" type="password" autoComplete="new-password" value={form.confirm_password} onChange={set("confirm_password")} error={errors.confirm_password} />
        <Button type="submit" className="w-full" loading={busy}>Create account</Button>
      </form>
    </AuthLayout>
  );
}

export function VerifyEmail() {
  const [params] = useSearchParams();
  const token = params.get("token");
  const [state, setState] = useState<{ status: "loading" | "ok" | "error"; message: string }>({ status: "loading", message: "" });
  const ran = useRef(false);
  useEffect(() => {
    if (ran.current) return; // avoid double-consuming the single-use token in StrictMode
    ran.current = true;
    if (!token) { setState({ status: "error", message: "This verification link is missing its token." }); return; }
    authApi.verifyEmail(token).then((r) => setState({ status: "ok", message: r.message }))
      .catch((e) => setState({ status: "error", message: errorMessage(e) }));
  }, [token]);
  return (
    <AuthLayout title="E-mail verification">
      {state.status === "loading" ? <Spinner label="Verifying" /> : (
        <div className="space-y-5 text-center">
          <div className={`mx-auto flex h-12 w-12 items-center justify-center rounded-full ${state.status === "ok" ? "bg-brand-50 text-brand-600" : "bg-rose-50 text-rose-600"}`}>
            {state.status === "ok" ? <CheckCircle2 className="h-6 w-6" /> : <MailWarning className="h-6 w-6" />}
          </div>
          <p className="text-ink-700">{state.message}</p>
          <Link to="/login" className="inline-block font-medium text-brand-700 hover:underline">Continue to sign in</Link>
        </div>
      )}
    </AuthLayout>
  );
}

export function ForgotPassword() {
  const [email, setEmail] = useState("");
  const [err, setErr] = useState<string | null>(null);
  const [res, setRes] = useState<AuthFlowResponse | null>(null);
  const [busy, setBusy] = useState(false);
  const submit = async (e: FormEvent) => {
    e.preventDefault();
    if (!EMAIL_RE.test(email)) { setErr("Enter a valid e-mail address"); return; }
    setBusy(true); setErr(null);
    try { setRes(await authApi.forgotPassword(email.trim())); } catch (e2) { setErr(errorMessage(e2)); } finally { setBusy(false); }
  };
  return (
    <AuthLayout title="Reset your password" subtitle="Enter the e-mail address you registered with."
      footer={<Link to="/login" className="font-medium text-brand-700 hover:underline">Back to sign in</Link>}>
      {res ? <DevNotice res={res} path="/reset-password" /> : (
        <form onSubmit={submit} className="space-y-4" noValidate>
          <Input label="E-mail" type="email" value={email} onChange={(e) => setEmail(e.target.value)} error={err} />
          <Button type="submit" className="w-full" loading={busy}>Send reset link</Button>
        </form>
      )}
    </AuthLayout>
  );
}

export function ResetPassword() {
  const [params] = useSearchParams();
  const navigate = useNavigate();
  const token = params.get("token") || "";
  const [pw, setPw] = useState(""); const [pw2, setPw2] = useState("");
  const [errors, setErrors] = useState<{ pw?: string; pw2?: string }>({});
  const [error, setError] = useState<string | null>(null);
  const [ok, setOk] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const submit = async (e: FormEvent) => {
    e.preventDefault();
    const v = validatePassword(pw);
    const errs = { pw: v || undefined, pw2: pw !== pw2 ? "Passwords do not match" : undefined };
    setErrors(errs);
    if (errs.pw || errs.pw2) return;
    setBusy(true); setError(null);
    try { const r = await authApi.resetPassword(token, pw, pw2); setOk(r.message); setTimeout(() => navigate("/login"), 2000); }
    catch (e2) { setError(errorMessage(e2)); } finally { setBusy(false); }
  };
  if (!token) return <AuthLayout title="Invalid link"><Alert>This password reset link is missing its token. Request a new one from <Link className="underline" to="/forgot-password">Forgot password</Link>.</Alert></AuthLayout>;
  return (
    <AuthLayout title="Choose a new password">
      {ok ? <Alert tone="brand">{ok} Redirecting to sign in…</Alert> : (
        <form onSubmit={submit} className="space-y-4" noValidate>
          {error && <Alert>{error}</Alert>}
          <Input label="New password" type="password" autoComplete="new-password" value={pw} onChange={(e) => setPw(e.target.value)} error={errors.pw} hint="8+ characters with a letter and a number" />
          <Input label="Confirm new password" type="password" autoComplete="new-password" value={pw2} onChange={(e) => setPw2(e.target.value)} error={errors.pw2} />
          <Button type="submit" className="w-full" loading={busy}>Update password</Button>
        </form>
      )}
    </AuthLayout>
  );
}
