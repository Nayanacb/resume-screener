import { useEffect, useState, type FormEvent } from "react";
import { Link, useNavigate, useParams, useSearchParams } from "react-router-dom";
import { ArrowLeft, FileText, Target } from "lucide-react";
import { Alert, Button, Card, CardHeader, EmptyState, Input, LinkButton, PageHeader, Select, Skeleton, Textarea } from "../components/ui";
import { MatchResultView } from "../components/MatchResultView";
import { useToast } from "../context/ToastContext";
import { useAsync } from "../hooks/useAsync";
import { errorMessage } from "../services/api";
import { jobApi, matchApi, resumeApi } from "../services/endpoints";

const MIN_WORDS = 15;

export default function Match() {
  const [params] = useSearchParams();
  const navigate = useNavigate();
  const { notify } = useToast();
  const resumes = useAsync(resumeApi.list, []);
  const jobId = params.get("job") ? Number(params.get("job")) : null;
  const job = useAsync(() => (jobId ? jobApi.get(jobId) : Promise.resolve(null)), [jobId]);
  const [resumeId, setResumeId] = useState<string>(params.get("resume") || "");
  const [jd, setJd] = useState("");
  const [title, setTitle] = useState("");
  const [company, setCompany] = useState("");
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (!resumeId && resumes.data?.length) setResumeId(String(resumes.data[0].id));
  }, [resumes.data, resumeId]);
  useEffect(() => {
    if (job.data) { setJd(job.data.description); setTitle(job.data.title); setCompany(job.data.company); }
  }, [job.data]);

  const words = jd.trim() ? jd.trim().split(/\s+/).length : 0;
  const submit = async (e: FormEvent) => {
    e.preventDefault();
    if (!resumeId) { setErr("Select a resume first."); return; }
    if (!job.data && words < MIN_WORDS) { setErr(`Paste a job description of at least ${MIN_WORDS} words.`); return; }
    setErr(null); setBusy(true);
    try {
      const res = await matchApi.analyze(job.data && jd === job.data.description
        ? { resume_id: Number(resumeId), job_id: job.data.id }
        : { resume_id: Number(resumeId), job_description: jd, job_title: title || undefined, company: company || undefined });
      notify(`Analysis complete — ${Math.round(res.overall_score)}% match`);
      navigate(`/match/${res.id}`);
    } catch (e2) { setErr(errorMessage(e2)); } finally { setBusy(false); }
  };

  if (resumes.loading) return <Skeleton className="h-96" />;
  if (!resumes.data?.length) {
    return (
      <div><PageHeader title="Match analyzer" />
        <Card><EmptyState icon={<FileText className="h-5 w-5" />} title="Upload a resume first" description="You need at least one parsed resume to run a match analysis."
          action={<LinkButton to="/resumes">Upload resume</LinkButton>} /></Card></div>
    );
  }
  return (
    <div>
      <PageHeader title="Match analyzer" description="Compare a resume with a job description and get an explainable score." />
      <Card>
        <CardHeader title="New analysis" icon={<Target className="h-5 w-5" />} subtitle={job.data ? `Using job posting: ${job.data.title}` : undefined} />
        <form onSubmit={submit} className="space-y-4 p-5" noValidate>
          {err && <Alert>{err}</Alert>}
          <div className="grid gap-4 md:grid-cols-3">
            <Select label="Resume" value={resumeId} onChange={(e) => setResumeId(e.target.value)}>
              {resumes.data.map((r) => <option key={r.id} value={r.id}>{r.title} (v{r.version})</option>)}
            </Select>
            <Input label="Job title (optional)" value={title} onChange={(e) => setTitle(e.target.value)} maxLength={160} placeholder="e.g. Backend Engineer" />
            <Input label="Company (optional)" value={company} onChange={(e) => setCompany(e.target.value)} maxLength={160} placeholder="e.g. Acme Corp" />
          </div>
          <Textarea label="Job description" rows={12} value={jd} onChange={(e) => setJd(e.target.value)} maxLength={20000}
            placeholder="Paste the full job description, including requirements and nice-to-have skills…"
            hint={`${words} words${words < MIN_WORDS ? ` · at least ${MIN_WORDS} required` : ""}`} />
          <div className="flex items-center justify-end gap-3">
            {busy && <span className="text-sm text-ink-500" aria-live="polite">Analysing semantic similarity, skills, experience and education…</span>}
            <Button type="submit" size="lg" loading={busy} icon={<Target className="h-4 w-4" />}>Analyze match</Button>
          </div>
        </form>
      </Card>
    </div>
  );
}

export function MatchResultPage() {
  const { id } = useParams();
  const { data, loading, error } = useAsync(() => matchApi.get(Number(id)), [id]);
  return (
    <div>
      <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
        <Link to="/history" className="inline-flex items-center gap-1 text-sm text-ink-500 hover:text-ink-800"><ArrowLeft className="h-4 w-4" />Match history</Link>
        <LinkButton to={data ? `/match?resume=${data.resume_id}` : "/match"} variant="outline" size="sm">New analysis</LinkButton>
      </div>
      {loading ? <div className="space-y-4"><Skeleton className="h-60" /><Skeleton className="h-40" /></div>
        : error || !data ? <Alert>{error || "Not found"}</Alert> : (
          <>
            <MatchResultView m={data} />
            <Card className="mt-6"><CardHeader title="Job description analysed" />
              <pre className="max-h-80 overflow-auto whitespace-pre-wrap p-5 font-sans text-sm text-ink-600">{data.job_description}</pre></Card>
          </>
        )}
    </div>
  );
}
