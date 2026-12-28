import { useEffect, useState, type KeyboardEvent } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { ArrowLeft, Award, Briefcase, Edit3, Eye, FileText, GraduationCap, Plus, Sparkles, Target, Trash2, Trophy, X } from "lucide-react";
import { Alert, Badge, Button, Card, CardHeader, Input, LinkButton, Modal, Skeleton, Textarea } from "../components/ui";
import { UploadPanel } from "./Resumes";
import { useToast } from "../context/ToastContext";
import { useAsync } from "../hooks/useAsync";
import { errorMessage } from "../services/api";
import { resumeApi } from "../services/endpoints";
import type { EducationItem, ExperienceItem, ProjectItem, ResumeDetail as RD } from "../types";
import { formatBytes, formatDate, formatMonths } from "../utils/format";

function Preview({ resume }: { resume: RD }) {
  const [url, setUrl] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);
  useEffect(() => {
    if (resume.file_type !== "pdf") return;
    let u: string | null = null;
    resumeApi.fileBlob(resume.id).then((b) => { u = URL.createObjectURL(b); setUrl(u); }).catch((e) => setErr(errorMessage(e)));
    return () => { if (u) URL.revokeObjectURL(u); };
  }, [resume.id, resume.file_type]);
  if (resume.file_type === "pdf") {
    if (err) return <Alert>{err}</Alert>;
    return url ? <iframe title="Resume preview" src={url} className="h-[640px] w-full rounded-xl border border-ink-200" /> : <Skeleton className="h-[640px]" />;
  }
  return (
    <div>
      <p className="mb-2 text-xs text-ink-500">DOCX files can't be rendered in the browser; showing the extracted text.</p>
      <pre className="max-h-[640px] overflow-auto whitespace-pre-wrap rounded-xl border border-ink-200 bg-ink-50 p-4 font-sans text-sm text-ink-700">{resume.text_preview}</pre>
    </div>
  );
}

function SkillEditor({ skills, onChange }: { skills: string[]; onChange: (s: string[]) => void }) {
  const [v, setV] = useState("");
  const add = () => {
    const parts = v.split(",").map((s) => s.trim()).filter(Boolean);
    const next = [...skills];
    parts.forEach((p) => { if (!next.some((s) => s.toLowerCase() === p.toLowerCase())) next.push(p); });
    onChange(next); setV("");
  };
  const onKey = (e: KeyboardEvent) => { if (e.key === "Enter") { e.preventDefault(); add(); } };
  return (
    <div>
      <div className="mb-2 flex flex-wrap gap-1.5">
        {skills.map((s) => (
          <span key={s} className="inline-flex items-center gap-1 rounded-md bg-brand-50 px-2 py-1 text-xs font-medium text-brand-800 ring-1 ring-inset ring-brand-200">
            {s}<button type="button" onClick={() => onChange(skills.filter((x) => x !== s))} aria-label={`Remove ${s}`}><X className="h-3 w-3" /></button>
          </span>
        ))}
      </div>
      <div className="flex gap-2">
        <Input aria-label="Add skill" placeholder="Add skills (comma separated)" value={v} onChange={(e) => setV(e.target.value)} onKeyDown={onKey} />
        <Button type="button" variant="outline" onClick={add}>Add</Button>
      </div>
      <p className="mt-1 text-xs text-ink-500">Synonyms are normalised automatically (e.g. “postgres” → PostgreSQL).</p>
    </div>
  );
}

function ListEditor<T>({ items, onChange, blank, render, label }: { items: T[]; onChange: (i: T[]) => void; blank: T; label: string; render: (item: T, set: (p: Partial<T>) => void) => React.ReactNode }) {
  return (
    <div className="space-y-3">
      {items.map((it, i) => (
        <div key={i} className="relative rounded-xl border border-ink-200 p-3 pr-10">
          <button type="button" onClick={() => onChange(items.filter((_, j) => j !== i))} aria-label={`Remove ${label} ${i + 1}`}
            className="absolute right-2 top-2 rounded-md p-1 text-ink-400 hover:bg-rose-50 hover:text-rose-600"><X className="h-4 w-4" /></button>
          {render(it, (p) => onChange(items.map((x, j) => (j === i ? { ...x, ...p } : x))))}
        </div>
      ))}
      <Button type="button" size="sm" variant="ghost" icon={<Plus className="h-4 w-4" />} onClick={() => onChange([...items, { ...blank }])}>Add {label}</Button>
    </div>
  );
}

const blankEdu: EducationItem = { degree: "", field: "", institution: "", year: null, score: "", level: 2 };
const blankExp: ExperienceItem = { title: "", company: "", start: "", end: "", duration_months: 0, description: "" };
const blankProj: ProjectItem = { name: "", description: "", technologies: [] };

function ExpFields({ it, set }: { it: ExperienceItem; set: (p: Partial<ExperienceItem>) => void }) {
  return (
    <div className="grid gap-2 sm:grid-cols-2">
      <Input aria-label="Title" placeholder="Title" value={it.title || ""} onChange={(e) => set({ title: e.target.value })} />
      <Input aria-label="Company" placeholder="Company" value={it.company || ""} onChange={(e) => set({ company: e.target.value })} />
      <Input aria-label="Start" placeholder="Start (YYYY-MM)" value={it.start || ""} onChange={(e) => set({ start: e.target.value })} />
      <Input aria-label="End" placeholder="End (YYYY-MM or Present)" value={it.end || ""} onChange={(e) => set({ end: e.target.value })} />
      <Input aria-label="Duration in months" type="number" min={0} max={720} placeholder="Months" value={it.duration_months} onChange={(e) => set({ duration_months: Math.max(0, Number(e.target.value) || 0) })} />
      <Textarea aria-label="Description" className="sm:col-span-2" rows={2} placeholder="Description" value={it.description || ""} onChange={(e) => set({ description: e.target.value })} />
    </div>
  );
}

function EditForm({ resume, onSaved, onCancel }: { resume: RD; onSaved: (r: RD) => void; onCancel: () => void }) {
  const p = resume.parsed!;
  const { notify } = useToast();
  const [f, setF] = useState({
    title: resume.title, full_name: p.full_name || "", email: p.email || "", phone: p.phone || "", summary: p.summary || "",
    skills: resume.skills.map((s) => s.name), education: p.education, experience: p.experience, internships: p.internships,
    projects: p.projects, certifications: p.certifications.join("\n"), achievements: p.achievements.join("\n"),
  });
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const save = async () => {
    setBusy(true); setError(null);
    try {
      const lines = (s: string) => s.split("\n").map((x) => x.trim()).filter(Boolean);
      const r = await resumeApi.update(resume.id, {
        ...f, certifications: lines(f.certifications), achievements: lines(f.achievements),
        education: f.education.map((e) => ({ ...e, year: e.year ? Number(e.year) : null })),
      });
      notify("Changes saved"); onSaved(r);
    } catch (e) { setError(errorMessage(e)); } finally { setBusy(false); }
  };
  return (
    <div className="space-y-6 p-5">
      {error && <Alert>{error}</Alert>}
      <div className="grid gap-3 sm:grid-cols-2">
        <Input label="Resume title" value={f.title} onChange={(e) => setF({ ...f, title: e.target.value })} />
        <Input label="Full name" value={f.full_name} onChange={(e) => setF({ ...f, full_name: e.target.value })} />
        <Input label="E-mail" value={f.email} onChange={(e) => setF({ ...f, email: e.target.value })} />
        <Input label="Phone" value={f.phone} onChange={(e) => setF({ ...f, phone: e.target.value })} />
      </div>
      <Textarea label="Summary" rows={3} value={f.summary} onChange={(e) => setF({ ...f, summary: e.target.value })} />
      <div><h4 className="mb-2 text-sm font-semibold">Skills</h4><SkillEditor skills={f.skills} onChange={(skills) => setF({ ...f, skills })} /></div>
      <div><h4 className="mb-2 text-sm font-semibold">Education</h4>
        <ListEditor label="education" items={f.education} blank={blankEdu} onChange={(education) => setF({ ...f, education })} render={(it, set) => (
          <div className="grid gap-2 sm:grid-cols-2">
            <Input aria-label="Degree" placeholder="Degree (e.g. B.Tech)" value={it.degree || ""} onChange={(e) => set({ degree: e.target.value })} />
            <Input aria-label="Field" placeholder="Field of study" value={it.field || ""} onChange={(e) => set({ field: e.target.value })} />
            <Input aria-label="Institution" placeholder="Institution" value={it.institution || ""} onChange={(e) => set({ institution: e.target.value })} />
            <div className="grid grid-cols-2 gap-2">
              <Input aria-label="Graduation year" type="number" placeholder="Year" value={it.year ?? ""} onChange={(e) => set({ year: e.target.value ? Number(e.target.value) : null })} />
              <Input aria-label="Score" placeholder="CGPA / %" value={it.score || ""} onChange={(e) => set({ score: e.target.value })} />
            </div>
            <select aria-label="Degree level" className="h-10 rounded-lg border border-ink-200 px-2 text-sm" value={it.level} onChange={(e) => set({ level: Number(e.target.value) })}>
              <option value={1}>Diploma / Secondary</option><option value={2}>Bachelor's</option><option value={3}>Master's</option><option value={4}>Doctorate</option>
            </select>
          </div>)} />
      </div>
      <div><h4 className="mb-2 text-sm font-semibold">Work experience</h4>
        <ListEditor label="role" items={f.experience} blank={blankExp} onChange={(experience) => setF({ ...f, experience })} render={(it, set) => <ExpFields it={it} set={set} />} /></div>
      <div><h4 className="mb-2 text-sm font-semibold">Internships</h4>
        <ListEditor label="internship" items={f.internships} blank={blankExp} onChange={(internships) => setF({ ...f, internships })} render={(it, set) => <ExpFields it={it} set={set} />} /></div>
      <div><h4 className="mb-2 text-sm font-semibold">Projects</h4>
        <ListEditor label="project" items={f.projects} blank={blankProj} onChange={(projects) => setF({ ...f, projects })} render={(it, set) => (
          <div className="grid gap-2">
            <Input aria-label="Project name" placeholder="Project name" value={it.name} onChange={(e) => set({ name: e.target.value })} />
            <Input aria-label="Technologies" placeholder="Technologies (comma separated)" value={it.technologies.join(", ")} onChange={(e) => set({ technologies: e.target.value.split(",").map((s) => s.trim()).filter(Boolean) })} />
            <Textarea aria-label="Project description" rows={2} placeholder="Description" value={it.description || ""} onChange={(e) => set({ description: e.target.value })} />
          </div>)} /></div>
      <div className="grid gap-4 sm:grid-cols-2">
        <Textarea label="Certifications (one per line)" rows={4} value={f.certifications} onChange={(e) => setF({ ...f, certifications: e.target.value })} />
        <Textarea label="Achievements (one per line)" rows={4} value={f.achievements} onChange={(e) => setF({ ...f, achievements: e.target.value })} />
      </div>
      <div className="sticky bottom-0 -mx-5 flex justify-end gap-2 border-t border-ink-100 bg-white px-5 py-3">
        <Button variant="ghost" onClick={onCancel}>Cancel</Button><Button onClick={save} loading={busy}>Save changes</Button>
      </div>
    </div>
  );
}

function Section({ icon, title, children, empty }: { icon: React.ReactNode; title: string; children: React.ReactNode; empty: boolean }) {
  return (
    <div className="border-t border-ink-100 px-5 py-4 first:border-t-0">
      <h4 className="mb-2 flex items-center gap-2 text-sm font-semibold text-ink-800">{icon}{title}</h4>
      {empty ? <p className="text-sm text-ink-400">Nothing detected. Use “Edit” to add.</p> : children}
    </div>
  );
}

function ExpList({ items }: { items: ExperienceItem[] }) {
  return (
    <ul className="space-y-3">
      {items.map((e, i) => (
        <li key={i}>
          <p className="text-sm font-medium">{e.title || "Role"}{e.company && <span className="text-ink-500"> · {e.company}</span>}</p>
          <p className="text-xs text-ink-500">{[e.start, e.end].filter(Boolean).join(" – ")}{e.duration_months ? ` · ${formatMonths(e.duration_months)}` : ""}</p>
          {e.description && <p className="mt-1 text-sm text-ink-600">{e.description}</p>}
        </li>
      ))}
    </ul>
  );
}

export default function ResumeDetail() {
  const { id } = useParams();
  const navigate = useNavigate();
  const { notify } = useToast();
  const rid = Number(id);
  const { data: r, setData, loading, error } = useAsync(() => resumeApi.get(rid), [rid]);
  const all = useAsync(resumeApi.list, [rid]);
  const [tab, setTab] = useState<"parsed" | "preview">("parsed");
  const [editing, setEditing] = useState(false);
  const [newVersion, setNewVersion] = useState(false);
  const [confirmDel, setConfirmDel] = useState(false);

  if (loading) return <div className="space-y-4"><Skeleton className="h-10 w-72" /><Skeleton className="h-96" /></div>;
  if (error || !r) return <Alert>{error || "Resume not found"}</Alert>;
  const p = r.parsed;
  const versions = (all.data || []).filter((x) => x.lineage_id === r.lineage_id).sort((a, b) => a.version - b.version);
  const byCat = r.skills.reduce<Record<string, string[]>>((acc, s) => { (acc[s.category] ||= []).push(s.name); return acc; }, {});

  return (
    <div>
      <Link to="/resumes" className="mb-4 inline-flex items-center gap-1 text-sm text-ink-500 hover:text-ink-800"><ArrowLeft className="h-4 w-4" />All resumes</Link>
      <div className="mb-6 flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
        <div>
          <h1 className="font-display text-2xl font-bold tracking-tight">{r.title} <span className="text-ink-400">v{r.version}</span></h1>
          <p className="mt-1 text-sm text-ink-500">{r.original_filename} · {formatBytes(r.file_size)} · uploaded {formatDate(r.created_at)}{r.parse_ms != null && ` · parsed in ${r.parse_ms} ms`}</p>
          {p?.is_edited && <Badge tone="violet" className="mt-2">Manually edited</Badge>}
        </div>
        <div className="flex flex-wrap gap-2">
          <LinkButton to={`/match?resume=${r.id}`} icon={<Target className="h-4 w-4" />}>Analyze match</LinkButton>
          <Button variant="outline" onClick={() => setNewVersion(true)}>Upload new version</Button>
          <Button variant="ghost" onClick={() => setConfirmDel(true)} aria-label="Delete resume"><Trash2 className="h-4 w-4" /></Button>
        </div>
      </div>
      {r.warnings.length > 0 && <div className="mb-4"><Alert tone="amber" title="Some details may need your attention">{r.warnings.join(" ")}</Alert></div>}

      <div className="grid gap-6 lg:grid-cols-[minmax(0,1.6fr)_minmax(0,1fr)]">
        <Card>
          <div className="flex items-center justify-between border-b border-ink-100 px-3 py-2">
            <div className="flex gap-1" role="tablist">
              {([["parsed", "Extracted information", Sparkles], ["preview", "Preview", Eye]] as const).map(([k, l, Icon]) => (
                <button key={k} role="tab" aria-selected={tab === k} onClick={() => { setTab(k); setEditing(false); }}
                  className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-sm font-medium ${tab === k ? "bg-ink-100 text-ink-900" : "text-ink-500 hover:text-ink-800"}`}><Icon className="h-4 w-4" />{l}</button>
              ))}
            </div>
            {tab === "parsed" && !editing && p && <Button size="sm" variant="outline" icon={<Edit3 className="h-4 w-4" />} onClick={() => setEditing(true)}>Edit</Button>}
          </div>
          {tab === "preview" ? <div className="p-4"><Preview resume={r} /></div> : !p ? <div className="p-5"><Alert>No parsed data available.</Alert></div> :
            editing ? <EditForm resume={r} onCancel={() => setEditing(false)} onSaved={(x) => { setData(x); setEditing(false); }} /> : (
              <div>
                <div className="grid gap-4 px-5 py-4 sm:grid-cols-3">
                  <div><p className="text-xs text-ink-500">Name</p><p className="text-sm font-medium">{p.full_name || "—"}</p></div>
                  <div><p className="text-xs text-ink-500">E-mail</p><p className="truncate text-sm font-medium">{p.email || "—"}</p></div>
                  <div><p className="text-xs text-ink-500">Phone</p><p className="text-sm font-medium">{p.phone || "—"}</p></div>
                  <div><p className="text-xs text-ink-500">Highest degree</p><p className="text-sm font-medium">{p.highest_degree || "—"}</p></div>
                  <div><p className="text-xs text-ink-500">Work experience</p><p className="text-sm font-medium">{formatMonths(p.total_experience_months)}</p></div>
                  <div><p className="text-xs text-ink-500">Internships</p><p className="text-sm font-medium">{formatMonths(p.internship_months)}</p></div>
                </div>
                {p.summary && <Section icon={<FileText className="h-4 w-4" />} title="Summary" empty={false}><p className="text-sm text-ink-600">{p.summary}</p></Section>}
                <Section icon={<GraduationCap className="h-4 w-4" />} title="Education" empty={!p.education.length}>
                  <ul className="space-y-2">{p.education.map((e, i) => (
                    <li key={i}><p className="text-sm font-medium">{[e.degree, e.field].filter(Boolean).join(" in ") || "Qualification"}</p>
                      <p className="text-xs text-ink-500">{[e.institution, e.year, e.score].filter(Boolean).join(" · ")}</p></li>))}</ul>
                </Section>
                <Section icon={<Briefcase className="h-4 w-4" />} title="Work experience" empty={!p.experience.length}><ExpList items={p.experience} /></Section>
                <Section icon={<Briefcase className="h-4 w-4" />} title="Internships" empty={!p.internships.length}><ExpList items={p.internships} /></Section>
                <Section icon={<Sparkles className="h-4 w-4" />} title="Projects" empty={!p.projects.length}>
                  <ul className="space-y-3">{p.projects.map((pr, i) => (
                    <li key={i}><p className="text-sm font-medium">{pr.name}</p>{pr.description && <p className="text-sm text-ink-600">{pr.description}</p>}
                      {pr.technologies.length > 0 && <div className="mt-1 flex flex-wrap gap-1">{pr.technologies.map((t) => <Badge key={t}>{t}</Badge>)}</div>}</li>))}</ul>
                </Section>
                <Section icon={<Award className="h-4 w-4" />} title="Certifications" empty={!p.certifications.length}>
                  <ul className="list-disc space-y-1 pl-5 text-sm text-ink-700">{p.certifications.map((c, i) => <li key={i}>{c}</li>)}</ul></Section>
                <Section icon={<Trophy className="h-4 w-4" />} title="Achievements" empty={!p.achievements.length}>
                  <ul className="list-disc space-y-1 pl-5 text-sm text-ink-700">{p.achievements.map((c, i) => <li key={i}>{c}</li>)}</ul></Section>
              </div>
            )}
        </Card>

        <div className="space-y-6">
          <Card>
            <CardHeader title="Skills" subtitle={`${r.skills.length} extracted`} />
            <div className="space-y-4 p-5">
              {Object.keys(byCat).length === 0 && <p className="text-sm text-ink-400">No skills detected.</p>}
              {Object.entries(byCat).map(([cat, names]) => (
                <div key={cat}><p className="mb-1.5 text-xs font-medium uppercase tracking-wide text-ink-500">{cat}</p>
                  <div className="flex flex-wrap gap-1.5">{names.map((n) => <Badge key={n} tone="brand">{n}</Badge>)}</div></div>
              ))}
            </div>
          </Card>
          <Card>
            <CardHeader title="Version history" />
            <ul className="divide-y divide-ink-100">
              {versions.map((v) => (
                <li key={v.id}><Link to={`/resumes/${v.id}`} className={`flex items-center justify-between px-5 py-3 text-sm hover:bg-ink-50 ${v.id === r.id ? "bg-brand-50/50" : ""}`}>
                  <span><span className="font-medium">v{v.version}</span> <span className="text-ink-500">· {formatDate(v.created_at)}</span></span>
                  <span className="text-xs text-ink-500">{v.skill_count} skills{v.best_score != null && ` · best ${Math.round(v.best_score)}%`}</span>
                </Link></li>
              ))}
            </ul>
            {versions.length > 1 && <div className="border-t border-ink-100 p-3"><LinkButton to={`/history?a=${versions[0].id}&b=${versions[versions.length - 1].id}`} variant="ghost" size="sm">Compare versions →</LinkButton></div>}
          </Card>
        </div>
      </div>

      <Modal open={newVersion} onClose={() => setNewVersion(false)} title={`Upload a new version of “${r.title}”`}>
        <UploadPanel resumes={all.data || []} defaultReplaces={versions[versions.length - 1]?.id ?? r.id} onUploaded={(nid) => { setNewVersion(false); navigate(`/resumes/${nid}`); }} />
      </Modal>
      <Modal open={confirmDel} onClose={() => setConfirmDel(false)} title="Delete this version?"
        footer={<><Button variant="ghost" onClick={() => setConfirmDel(false)}>Cancel</Button>
          <Button variant="danger" onClick={async () => { try { await resumeApi.remove(r.id); notify("Resume deleted"); navigate("/resumes"); } catch (e) { notify(errorMessage(e), "error"); } }}>Delete</Button></>}>
        <p className="text-sm text-ink-600">The file, its extracted data and its match analyses will be permanently deleted. Other versions are kept.</p>
      </Modal>
    </div>
  );
}
