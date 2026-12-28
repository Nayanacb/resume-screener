import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { FileText, Loader2, Trash2 } from "lucide-react";
import { Alert, Button, Card, CardHeader, EmptyState, Input, Modal, PageHeader, ScorePill, Select, Skeleton } from "../components/ui";
import { FileDropzone, validateResumeFile } from "../components/FileDropzone";
import { useToast } from "../context/ToastContext";
import { useAsync } from "../hooks/useAsync";
import { errorMessage } from "../services/api";
import { resumeApi } from "../services/endpoints";
import type { ResumeSummary } from "../types";
import { formatBytes, formatDate } from "../utils/format";

type Phase = "idle" | "uploading" | "parsing";

export function UploadPanel({ resumes, onUploaded, defaultReplaces }: { resumes: ResumeSummary[]; onUploaded: (id: number) => void; defaultReplaces?: number }) {
  const { notify } = useToast();
  const [file, setFile] = useState<File | null>(null);
  const [title, setTitle] = useState("");
  const [replaces, setReplaces] = useState<string>(defaultReplaces ? String(defaultReplaces) : "");
  const [phase, setPhase] = useState<Phase>("idle");
  const [pct, setPct] = useState(0);
  const [error, setError] = useState<string | null>(null);
  // latest version of each lineage can be "replaced" by a new version
  const latest = Object.values(resumes.reduce<Record<string, ResumeSummary>>((acc, r) => {
    if (!acc[r.lineage_id] || acc[r.lineage_id].version < r.version) acc[r.lineage_id] = r;
    return acc;
  }, {}));

  const pick = (f: File) => {
    const err = validateResumeFile(f);
    setError(err);
    setFile(err ? null : f);
  };
  const upload = async () => {
    if (!file) return;
    setPhase("uploading"); setError(null); setPct(0);
    try {
      const res = await resumeApi.upload(file, { title: title.trim() || undefined, replacesId: replaces ? Number(replaces) : undefined },
        (p) => { setPct(p); if (p >= 100) setPhase("parsing"); });
      notify(`Parsed “${res.title}” (v${res.version}) — ${res.skills.length} skills found`);
      setFile(null); setTitle("");
      onUploaded(res.id);
    } catch (e) {
      setError(errorMessage(e, "Upload failed."));
    } finally { setPhase("idle"); }
  };

  return (
    <div className="space-y-4">
      <FileDropzone onFile={pick} disabled={phase !== "idle"} />
      {error && <Alert>{error}</Alert>}
      {file && (
        <div className="space-y-4 rounded-xl border border-ink-200 p-4">
          <div className="flex items-center gap-3">
            <FileText className="h-5 w-5 text-ink-400" />
            <div className="min-w-0 flex-1"><p className="truncate text-sm font-medium">{file.name}</p><p className="text-xs text-ink-500">{formatBytes(file.size)}</p></div>
            {phase === "idle" && <button className="text-sm text-ink-500 hover:text-ink-800" onClick={() => setFile(null)}>Remove</button>}
          </div>
          <div className="grid gap-3 sm:grid-cols-2">
            <Input label="Title (optional)" placeholder="e.g. Backend resume" value={title} onChange={(e) => setTitle(e.target.value)} maxLength={160} />
            <Select label="Save as" value={replaces} onChange={(e) => setReplaces(e.target.value)}>
              <option value="">A new resume</option>
              {latest.map((r) => <option key={r.id} value={r.id}>New version of “{r.title}” (v{r.version + 1})</option>)}
            </Select>
          </div>
          {phase !== "idle" && (
            <div aria-live="polite">
              <div className="mb-1 flex items-center gap-2 text-sm text-ink-600"><Loader2 className="h-4 w-4 animate-spin" />
                {phase === "uploading" ? `Uploading… ${pct}%` : "Extracting text and parsing sections…"}</div>
              <div className="h-1.5 overflow-hidden rounded-full bg-ink-100"><div className="h-full bg-brand-500 transition-all" style={{ width: phase === "parsing" ? "100%" : `${pct}%` }} /></div>
            </div>
          )}
          <Button onClick={upload} loading={phase !== "idle"} className="w-full sm:w-auto">Upload & parse</Button>
        </div>
      )}
    </div>
  );
}

export default function Resumes() {
  const navigate = useNavigate();
  const { notify } = useToast();
  const { data, loading, error, reload } = useAsync(resumeApi.list, []);
  const [toDelete, setToDelete] = useState<ResumeSummary | null>(null);
  const [deleting, setDeleting] = useState(false);

  const doDelete = async () => {
    if (!toDelete) return;
    setDeleting(true);
    try { await resumeApi.remove(toDelete.id); notify("Resume deleted"); setToDelete(null); reload(); }
    catch (e) { notify(errorMessage(e), "error"); } finally { setDeleting(false); }
  };

  return (
    <div>
      <PageHeader title="Resumes" description="Upload resumes, review what was extracted and keep every version." />
      <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_minmax(0,1.4fr)]">
        <Card>
          <CardHeader title="Upload a resume" subtitle="Uploading a new version keeps the previous ones" />
          <div className="p-5"><UploadPanel resumes={data || []} onUploaded={(id) => navigate(`/resumes/${id}`)} /></div>
        </Card>
        <Card>
          <CardHeader title="Your resumes" subtitle={data ? `${data.length} file${data.length === 1 ? "" : "s"}` : undefined} />
          {error && <div className="p-5"><Alert>{error}</Alert></div>}
          {loading ? <div className="space-y-3 p-5">{[0, 1, 2].map((i) => <Skeleton key={i} className="h-14" />)}</div> :
            data && data.length ? (
              <ul className="divide-y divide-ink-100">
                {data.map((r) => (
                  <li key={r.id} className="flex items-center gap-3 px-5 py-3.5">
                    <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-ink-100 text-[10px] font-bold uppercase text-ink-600">{r.file_type}</div>
                    <Link to={`/resumes/${r.id}`} className="min-w-0 flex-1">
                      <p className="truncate text-sm font-medium hover:text-brand-700">{r.title} <span className="font-normal text-ink-400">v{r.version}</span></p>
                      <p className="truncate text-xs text-ink-500">{r.original_filename} · {r.skill_count} skills · {r.match_count} analyses · {formatDate(r.created_at)}</p>
                    </Link>
                    {r.best_score != null && <ScorePill score={r.best_score} />}
                    <button onClick={() => setToDelete(r)} aria-label={`Delete ${r.title} v${r.version}`} className="rounded-md p-2 text-ink-400 hover:bg-rose-50 hover:text-rose-600"><Trash2 className="h-4 w-4" /></button>
                  </li>
                ))}
              </ul>
            ) : <EmptyState icon={<FileText className="h-5 w-5" />} title="No resumes yet" description="Upload a PDF or DOCX resume to get started." />}
        </Card>
      </div>
      <Modal open={!!toDelete} onClose={() => setToDelete(null)} title="Delete resume?"
        footer={<><Button variant="ghost" onClick={() => setToDelete(null)}>Cancel</Button><Button variant="danger" loading={deleting} onClick={doDelete}>Delete</Button></>}>
        <p className="text-sm text-ink-600">“{toDelete?.title}” v{toDelete?.version} and its {toDelete?.match_count} match analyses will be permanently deleted. Other versions are kept.</p>
      </Modal>
    </div>
  );
}
