import { useState, type FormEvent } from "react";
import { Trash2 } from "lucide-react";
import { Alert, Badge, Button, Card, CardHeader, Input, PageHeader, Select, Skeleton, Textarea } from "../components/ui";
import { useToast } from "../context/ToastContext";
import { useAsync } from "../hooks/useAsync";
import { errorMessage } from "../services/api";
import { adminApi } from "../services/endpoints";

const blank = { title: "", company: "", location: "", employment_type: "Full-time", experience_min: "0", experience_max: "", experience_level: "Mid",
  description: "", apply_url: "", required_skills: "", preferred_skills: "" };

export default function Admin() {
  const { notify } = useToast();
  const stats = useAsync(adminApi.stats, []);
  const jobs = useAsync(adminApi.jobs, []);
  const [f, setF] = useState(blank);
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const set = (k: keyof typeof blank) => (e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement | HTMLSelectElement>) => setF({ ...f, [k]: e.target.value });
  const list = (s: string) => (s.trim() ? s.split(",").map((x) => x.trim()).filter(Boolean) : null);

  const create = async (e: FormEvent) => {
    e.preventDefault(); setBusy(true); setErr(null);
    try {
      await adminApi.createJob({
        ...f, experience_min: Number(f.experience_min) || 0, experience_max: f.experience_max ? Number(f.experience_max) : null,
        apply_url: f.apply_url || null, required_skills: list(f.required_skills), preferred_skills: list(f.preferred_skills),
      });
      notify("Job posting created"); setF(blank); jobs.reload(); stats.reload();
    } catch (e2) { setErr(errorMessage(e2)); } finally { setBusy(false); }
  };
  return (
    <div className="space-y-6">
      <PageHeader title="Admin" description="Manage the job catalogue used for recommendations."
        actions={<Button variant="outline" onClick={async () => { try { notify((await adminApi.importSample()).message); jobs.reload(); stats.reload(); } catch (e) { notify(errorMessage(e), "error"); } }}>Import sample dataset</Button>} />
      <div className="grid grid-cols-2 gap-4 md:grid-cols-5">
        {stats.data ? Object.entries(stats.data).map(([k, v]) => <Card key={k} className="p-4"><p className="text-xs capitalize text-ink-500">{k.replace("_", " ")}</p><p className="mt-1 text-2xl font-bold tabular-nums">{v}</p></Card>)
          : Array.from({ length: 5 }).map((_, i) => <Skeleton key={i} className="h-20" />)}
      </div>
      <Card>
        <CardHeader title="Add a job posting" subtitle="Leave skill lists empty to extract them automatically from the description." />
        <form onSubmit={create} className="grid gap-4 p-5 sm:grid-cols-2">
          {err && <div className="sm:col-span-2"><Alert>{err}</Alert></div>}
          <Input label="Title" required value={f.title} onChange={set("title")} />
          <Input label="Company" required value={f.company} onChange={set("company")} />
          <Input label="Location" required value={f.location} onChange={set("location")} />
          <Select label="Employment type" value={f.employment_type} onChange={set("employment_type")}>
            {["Full-time", "Part-time", "Internship", "Contract", "Temporary"].map((t) => <option key={t}>{t}</option>)}</Select>
          <div className="grid grid-cols-3 gap-2">
            <Input label="Min yrs" type="number" min={0} value={f.experience_min} onChange={set("experience_min")} />
            <Input label="Max yrs" type="number" min={0} value={f.experience_max} onChange={set("experience_max")} />
            <Select label="Level" value={f.experience_level} onChange={set("experience_level")}>{["Internship", "Entry", "Junior", "Mid", "Senior"].map((t) => <option key={t}>{t}</option>)}</Select>
          </div>
          <Input label="Apply URL (optional)" type="url" value={f.apply_url} onChange={set("apply_url")} />
          <Input label="Required skills (comma separated)" value={f.required_skills} onChange={set("required_skills")} />
          <Input label="Nice-to-have skills (comma separated)" value={f.preferred_skills} onChange={set("preferred_skills")} />
          <div className="sm:col-span-2"><Textarea label="Description" rows={6} required value={f.description} onChange={set("description")} /></div>
          <div className="flex justify-end sm:col-span-2"><Button type="submit" loading={busy}>Create posting</Button></div>
        </form>
      </Card>
      <Card>
        <CardHeader title="Job postings" subtitle={jobs.data ? `${jobs.data.length} total` : undefined} />
        {jobs.loading ? <div className="p-5"><Skeleton className="h-40" /></div> : (
          <ul className="divide-y divide-ink-100">
            {jobs.data?.map((j) => (
              <li key={j.id} className="flex items-center gap-3 px-5 py-3">
                <div className="min-w-0 flex-1"><p className="truncate text-sm font-medium">{j.title} <span className="text-ink-500">· {j.company}</span></p>
                  <p className="truncate text-xs text-ink-500">{j.location} · {j.employment_type} · {j.required_skills.length} required skills</p></div>
                {j.is_sample && <Badge tone="amber">sample</Badge>}
                <button aria-label={`Delete ${j.title}`} className="rounded-md p-1.5 text-ink-400 hover:bg-rose-50 hover:text-rose-600"
                  onClick={async () => { if (!confirm(`Delete “${j.title}”?`)) return; try { await adminApi.deleteJob(j.id); jobs.reload(); stats.reload(); } catch (e) { notify(errorMessage(e), "error"); } }}><Trash2 className="h-4 w-4" /></button>
              </li>
            ))}
          </ul>
        )}
      </Card>
    </div>
  );
}
