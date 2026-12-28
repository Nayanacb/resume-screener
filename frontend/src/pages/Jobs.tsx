import { useCallback, useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ArrowLeft, Bookmark, BookmarkCheck, Briefcase, Clock, ExternalLink, FileText, Info, MapPin, SlidersHorizontal, Target } from "lucide-react";
import { Alert, Badge, Button, Card, CardHeader, EmptyState, Input, LinkButton, PageHeader, ScorePill, Select, Skeleton } from "../components/ui";
import { JobCard } from "../components/JobCard";
import { SkillChips } from "../components/SkillChips";
import { useToast } from "../context/ToastContext";
import { useAsync } from "../hooks/useAsync";
import { errorMessage } from "../services/api";
import { jobApi, resumeApi, type JobFilters } from "../services/endpoints";
import type { Job } from "../types";
import { experienceLabel } from "../utils/format";

/** Optimistic bookmark toggling shared by job pages. */
export function useBookmarkToggle<T extends Job>(update: (fn: (j: T) => T, id: number) => void, onRemoved?: (id: number) => void) {
  const { notify } = useToast();
  const [busy, setBusy] = useState<number | null>(null);
  const toggle = useCallback(async (job: Job) => {
    setBusy(job.id);
    const was = job.is_bookmarked;
    update((j) => ({ ...j, is_bookmarked: !was }), job.id);
    try {
      if (was) { await jobApi.unbookmark(job.id); notify("Removed from saved jobs", "info"); onRemoved?.(job.id); }
      else { await jobApi.bookmark(job.id); notify("Job saved"); }
    } catch (e) {
      update((j) => ({ ...j, is_bookmarked: was }), job.id);
      notify(errorMessage(e), "error");
    } finally { setBusy(null); }
  }, [update, notify, onRemoved]);
  return { toggle, busy };
}

const initial: JobFilters = { q: "", location: "", employment_type: "", experience_level: "", skill: "", min_score: 0, sort: "relevance" };

export default function Jobs() {
  const resumes = useAsync(resumeApi.list, []);
  const options = useAsync(jobApi.filters, []);
  const [resumeId, setResumeId] = useState<string>("");
  const [draft, setDraft] = useState<JobFilters>(initial);
  const [filters, setFilters] = useState<JobFilters>(initial);
  const [showFilters, setShowFilters] = useState(false);
  const recs = useAsync(() => jobApi.recommended({ ...filters, resume_id: resumeId ? Number(resumeId) : undefined, limit: 50 }), [filters, resumeId]);
  const { setData } = recs;
  const update = useCallback((fn: (j: Job) => Job, id: number) =>
    setData((d) => d && { ...d, items: d.items.map((j) => (j.id === id ? { ...j, is_bookmarked: fn(j).is_bookmarked } : j)) }), [setData]);
  const { toggle, busy } = useBookmarkToggle(update);

  useEffect(() => { // debounce text filters
    const t = setTimeout(() => setFilters(draft), 350);
    return () => clearTimeout(t);
  }, [draft]);
  const set = (k: keyof JobFilters) => (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) =>
    setDraft({ ...draft, [k]: k === "min_score" ? Number(e.target.value) : e.target.value });

  const noResume = !resumes.loading && !resumes.data?.length;
  return (
    <div>
      <PageHeader title="Job recommendations" description="Every job is scored against your resume with the same engine used in the match analyzer."
        actions={<Button variant="outline" className="lg:hidden" icon={<SlidersHorizontal className="h-4 w-4" />} onClick={() => setShowFilters(!showFilters)}>Filters</Button>} />
      <Alert tone="sky"><span className="inline-flex items-start gap-2"><Info className="mt-0.5 h-4 w-4 shrink-0" />Listings marked “Sample listing” are demonstration data with fictional companies — they are not live vacancies.</span></Alert>

      <div className="mt-6 grid gap-6 lg:grid-cols-[260px_minmax(0,1fr)]">
        <aside className={`min-w-0 ${showFilters ? "block" : "hidden"} lg:block`}>
          <Card className="space-y-4 p-4 lg:sticky lg:top-6" aria-label="Filters">
            <Select label="Rank for resume" value={resumeId} onChange={(e) => setResumeId(e.target.value)}>
              <option value="">Latest resume</option>
              {resumes.data?.map((r) => <option key={r.id} value={r.id}>{r.title} (v{r.version})</option>)}
            </Select>
            <Input label="Job role" placeholder="e.g. Engineer" value={draft.q} onChange={set("q")} />
            <Select label="Location" value={draft.location} onChange={set("location")}>
              <option value="">Any location</option>{options.data?.locations.map((l) => <option key={l}>{l}</option>)}
            </Select>
            <Select label="Experience level" value={draft.experience_level} onChange={set("experience_level")}>
              <option value="">Any level</option>{options.data?.experience_levels.map((l) => <option key={l}>{l}</option>)}
            </Select>
            <Select label="Employment type" value={draft.employment_type} onChange={set("employment_type")}>
              <option value="">Any type</option>{options.data?.employment_types.map((l) => <option key={l}>{l}</option>)}
            </Select>
            <Input label="Skill" placeholder="e.g. Python" value={draft.skill} onChange={set("skill")} />
            <div>
              <label htmlFor="min-score" className="flex justify-between text-sm font-medium text-ink-700"><span>Minimum match</span><span className="tabular-nums text-ink-500">{draft.min_score}%</span></label>
              <input id="min-score" type="range" min={0} max={90} step={5} value={draft.min_score} onChange={set("min_score")} className="mt-2 w-full accent-brand-600" />
            </div>
            <Button variant="ghost" size="sm" className="w-full" onClick={() => setDraft(initial)}>Reset filters</Button>
          </Card>
        </aside>

        <section className="min-w-0">
          <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
            <p className="text-sm text-ink-500" aria-live="polite">
              {recs.data ? <>{recs.data.total} job{recs.data.total === 1 ? "" : "s"}{recs.data.resume_title && <> ranked for <span className="font-medium text-ink-800">{recs.data.resume_title}</span></>}</> : " "}
            </p>
            <Select aria-label="Sort by" value={draft.sort} onChange={set("sort")} className="w-48">
              <option value="relevance">Sort: Relevance</option><option value="match">Sort: Match %</option><option value="recent">Sort: Most recent</option>
            </Select>
          </div>
          {recs.error && <Alert>{recs.error}</Alert>}
          {noResume ? (
            <Card><EmptyState icon={<FileText className="h-5 w-5" />} title="Upload a resume to get recommendations" description="We rank every job against your parsed resume." action={<LinkButton to="/resumes">Upload resume</LinkButton>} /></Card>
          ) : recs.loading ? (
            <div className="grid gap-4 md:grid-cols-2">{Array.from({ length: 6 }).map((_, i) => <Skeleton key={i} className="h-64 rounded-2xl" />)}</div>
          ) : recs.data?.items.length ? (
            <div className="grid gap-4 md:grid-cols-2" data-testid="job-list">
              {recs.data.items.map((j) => <JobCard key={j.id} job={j} onToggleBookmark={toggle} busy={busy === j.id} />)}
            </div>
          ) : <Card><EmptyState icon={<Briefcase className="h-5 w-5" />} title="No jobs match these filters" description="Try lowering the minimum match or clearing some filters." /></Card>}
          {recs.data?.method && <p className="mt-4 text-xs text-ink-400">Scoring method: {recs.data.method}</p>}
        </section>
      </div>
    </div>
  );
}

export function SavedJobs() {
  const saved = useAsync(jobApi.bookmarks, []);
  const { setData } = saved;
  const update = useCallback((fn: (j: Job) => Job, id: number) => setData((d) => d && d.map((j) => (j.id === id ? fn(j) : j))), [setData]);
  const remove = useCallback((id: number) => setData((d) => d && d.filter((j) => j.id !== id)), [setData]);
  const { toggle, busy } = useBookmarkToggle(update, remove);
  return (
    <div>
      <PageHeader title="Saved jobs" description="Jobs you bookmarked are stored with your account." />
      {saved.error && <Alert>{saved.error}</Alert>}
      {saved.loading ? <div className="grid gap-4 md:grid-cols-2">{[0, 1].map((i) => <Skeleton key={i} className="h-56 rounded-2xl" />)}</div>
        : saved.data?.length ? <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">{saved.data.map((j) => <JobCard key={j.id} job={j} onToggleBookmark={toggle} busy={busy === j.id} />)}</div>
          : <Card><EmptyState icon={<Bookmark className="h-5 w-5" />} title="No saved jobs yet" description="Bookmark jobs from your recommendations to find them here." action={<LinkButton to="/jobs">Browse jobs</LinkButton>} /></Card>}
    </div>
  );
}

export function JobDetailPage() {
  const { id } = useParams();
  const { data: job, setData, loading, error } = useAsync(() => jobApi.get(Number(id)), [id]);
  const update = useCallback((fn: (j: Job) => Job) => setData((d) => d && { ...d, ...fn(d) }), [setData]);
  const { toggle, busy } = useBookmarkToggle(update);
  if (loading) return <Skeleton className="h-96" />;
  if (error || !job) return <Alert>{error || "Job not found"}</Alert>;
  return (
    <div>
      <Link to="/jobs" className="mb-4 inline-flex items-center gap-1 text-sm text-ink-500 hover:text-ink-800"><ArrowLeft className="h-4 w-4" />Job recommendations</Link>
      <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_320px]">
        <Card>
          <div className="border-b border-ink-100 p-6">
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div>
                <h1 className="font-display text-2xl font-bold tracking-tight">{job.title}</h1>
                <p className="mt-1 text-ink-600">{job.company}</p>
              </div>
              {job.is_sample && <Badge tone="amber">Sample listing — not a live vacancy</Badge>}
            </div>
            <div className="mt-4 flex flex-wrap gap-x-5 gap-y-2 text-sm text-ink-600">
              <span className="inline-flex items-center gap-1.5"><MapPin className="h-4 w-4" />{job.location}</span>
              <span className="inline-flex items-center gap-1.5"><Briefcase className="h-4 w-4" />{job.employment_type}</span>
              <span className="inline-flex items-center gap-1.5"><Clock className="h-4 w-4" />{experienceLabel(job.experience_min, job.experience_max)} · {job.experience_level}</span>
            </div>
          </div>
          <div className="p-6"><h2 className="mb-3 font-semibold">Job description</h2>
            <div className="whitespace-pre-wrap text-sm leading-relaxed text-ink-700">{job.description}</div></div>
        </Card>
        <div className="space-y-4">
          <Card className="p-5">
            <p className="text-sm font-medium text-ink-500">Your last match for this job</p>
            <div className="mt-2">{job.match_score != null ? <ScorePill score={job.match_score} /> : <p className="text-sm text-ink-400">Not analysed yet</p>}</div>
            <div className="mt-4 space-y-2">
              <LinkButton to={`/match?job=${job.id}`} className="w-full" icon={<Target className="h-4 w-4" />}>Compare with my resume</LinkButton>
              <Button variant="outline" className="w-full" disabled={busy === job.id} onClick={() => toggle(job)}
                icon={job.is_bookmarked ? <BookmarkCheck className="h-4 w-4 text-brand-600" /> : <Bookmark className="h-4 w-4" />}>
                {job.is_bookmarked ? "Saved" : "Save job"}</Button>
              {job.apply_url ? <a href={job.apply_url} target="_blank" rel="noopener noreferrer" className="flex h-10 w-full items-center justify-center gap-2 rounded-lg border border-ink-200 text-sm font-medium hover:bg-ink-50">Apply <ExternalLink className="h-4 w-4" /></a>
                : <p className="text-center text-xs text-ink-500">No external application link (demo listing).</p>}
            </div>
          </Card>
          <Card><CardHeader title="Required skills" /><div className="p-5"><SkillChips skills={job.required_skills} /></div></Card>
          <Card><CardHeader title="Nice to have" /><div className="p-5"><SkillChips skills={job.preferred_skills} tone="sky" /></div></Card>
        </div>
      </div>
    </div>
  );
}
