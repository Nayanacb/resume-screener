import { useState, type FormEvent } from "react";
import { useNavigate } from "react-router-dom";
import { Alert, Button, Card, CardHeader, Input, Modal, PageHeader, Textarea } from "../components/ui";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { errorMessage } from "../services/api";
import { userApi } from "../services/endpoints";
import { validatePassword } from "./Auth";
import { formatDate } from "../utils/format";

export default function Settings() {
  const { user, setUser, clearSession } = useAuth();
  const { notify } = useToast();
  const navigate = useNavigate();
  const p = user?.profile;
  const [form, setForm] = useState({
    full_name: user?.full_name || "", headline: p?.headline || "", phone: p?.phone || "", location: p?.location || "",
    desired_role: p?.desired_role || "", linkedin_url: p?.linkedin_url || "", github_url: p?.github_url || "", bio: p?.bio || "",
  });
  const [saving, setSaving] = useState(false);
  const [profileErr, setProfileErr] = useState<string | null>(null);
  const [pw, setPw] = useState({ current_password: "", new_password: "", confirm_password: "" });
  const [pwErr, setPwErr] = useState<string | null>(null);
  const [pwBusy, setPwBusy] = useState(false);
  const [delOpen, setDelOpen] = useState(false);
  const [delPw, setDelPw] = useState("");
  const [delErr, setDelErr] = useState<string | null>(null);
  const [delBusy, setDelBusy] = useState(false);
  const set = (k: keyof typeof form) => (e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement>) => setForm({ ...form, [k]: e.target.value });

  const saveProfile = async (e: FormEvent) => {
    e.preventDefault();
    if (form.full_name.trim().length < 2) { setProfileErr("Name must be at least 2 characters."); return; }
    setSaving(true); setProfileErr(null);
    try {
      const body = Object.fromEntries(Object.entries(form).map(([k, v]) => [k, v.trim() || null]));
      setUser(await userApi.update(body)); notify("Profile updated");
    } catch (e2) { setProfileErr(errorMessage(e2)); } finally { setSaving(false); }
  };
  const changePw = async (e: FormEvent) => {
    e.preventDefault();
    const v = validatePassword(pw.new_password);
    if (v) { setPwErr(`New password: ${v}`); return; }
    if (pw.new_password !== pw.confirm_password) { setPwErr("Passwords do not match."); return; }
    setPwBusy(true); setPwErr(null);
    try {
      await userApi.changePassword(pw);
      notify("Password changed — please sign in again");
      clearSession(); navigate("/login");
    } catch (e2) { setPwErr(errorMessage(e2)); } finally { setPwBusy(false); }
  };
  const deleteAccount = async () => {
    setDelBusy(true); setDelErr(null);
    try { await userApi.deleteAccount(delPw); clearSession(); navigate("/"); }
    catch (e) { setDelErr(errorMessage(e)); } finally { setDelBusy(false); }
  };

  return (
    <div className="space-y-6">
      <PageHeader title="Profile & settings" description="Manage your profile, password and account." />
      <Card>
        <CardHeader title="Profile" subtitle={`Signed in as ${user?.email} · member since ${user ? formatDate(user.created_at) : ""}`} />
        <form onSubmit={saveProfile} className="space-y-4 p-5" noValidate>
          {profileErr && <Alert>{profileErr}</Alert>}
          <div className="grid gap-4 sm:grid-cols-2">
            <Input label="Full name" value={form.full_name} onChange={set("full_name")} maxLength={120} />
            <Input label="Headline" value={form.headline} onChange={set("headline")} maxLength={160} placeholder="e.g. Final-year CSE student" />
            <Input label="Desired role" value={form.desired_role} onChange={set("desired_role")} maxLength={120} />
            <Input label="Location" value={form.location} onChange={set("location")} maxLength={120} />
            <Input label="Phone" value={form.phone} onChange={set("phone")} maxLength={32} />
            <Input label="LinkedIn URL" type="url" value={form.linkedin_url} onChange={set("linkedin_url")} placeholder="https://linkedin.com/in/…" />
            <Input label="GitHub URL" type="url" value={form.github_url} onChange={set("github_url")} placeholder="https://github.com/…" />
          </div>
          <Textarea label="Bio" rows={3} value={form.bio} onChange={set("bio")} maxLength={2000} />
          <div className="flex justify-end"><Button type="submit" loading={saving}>Save profile</Button></div>
        </form>
      </Card>
      <Card>
        <CardHeader title="Change password" subtitle="You'll be signed out of all sessions after changing it." />
        <form onSubmit={changePw} className="grid gap-4 p-5 sm:grid-cols-3" noValidate>
          {pwErr && <div className="sm:col-span-3"><Alert>{pwErr}</Alert></div>}
          <Input label="Current password" type="password" autoComplete="current-password" value={pw.current_password} onChange={(e) => setPw({ ...pw, current_password: e.target.value })} />
          <Input label="New password" type="password" autoComplete="new-password" value={pw.new_password} onChange={(e) => setPw({ ...pw, new_password: e.target.value })} />
          <Input label="Confirm new password" type="password" autoComplete="new-password" value={pw.confirm_password} onChange={(e) => setPw({ ...pw, confirm_password: e.target.value })} />
          <div className="flex justify-end sm:col-span-3"><Button type="submit" variant="secondary" loading={pwBusy}>Update password</Button></div>
        </form>
      </Card>
      <Card className="border-rose-200">
        <CardHeader title="Delete account" subtitle="Permanently delete your account, resumes, files, analyses and saved jobs." />
        <div className="p-5"><Button variant="danger" onClick={() => setDelOpen(true)}>Delete my account</Button></div>
      </Card>
      <Modal open={delOpen} onClose={() => setDelOpen(false)} title="Delete your account?"
        footer={<><Button variant="ghost" onClick={() => setDelOpen(false)}>Cancel</Button><Button variant="danger" loading={delBusy} disabled={!delPw} onClick={deleteAccount}>Delete permanently</Button></>}>
        <div className="space-y-3">
          <p className="text-sm text-ink-600">This cannot be undone. Enter your password to confirm.</p>
          {delErr && <Alert>{delErr}</Alert>}
          <Input label="Password" type="password" value={delPw} onChange={(e) => setDelPw(e.target.value)} />
        </div>
      </Modal>
    </div>
  );
}
