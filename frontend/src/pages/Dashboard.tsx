import { Link } from "react-router-dom";
import { ArrowRight, Bookmark, Briefcase, FileText, Gauge, Target, TrendingUp, UploadCloud } from "lucide-react";
import { CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Card, CardHeader, EmptyState, LinkButton, PageHeader, ScorePill, Skeleton, Alert } from "../components/ui";
import { useAsync } from "../hooks/useAsync";
import { dashboardApi, jobApi } from "../services/endpoints";
import { formatDate, formatDateTime } from "../utils/format";

function Stat({ icon: Icon, label, value, hint }: { icon: typeof FileText; label: string; value: string | number; hint?: string }) {
  return (
    <Card className="p-5">
      <div className="flex items-center justify-between">
        <p className="text-sm font-medium text-ink-500">{label}</p>
        <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-ink-50 text-ink-500"><Icon className="h-4 w-4" /></div>
      </div>
      <p className="mt-3 font-display text-3xl font-bold tabular-nums text-ink-900">{value}</p>
      {hint && <p className="mt-1 text-xs text-ink-500">{hint}</p>}
    </Card>
  );
}

export default function Dashboard() {
  const summary = useAsync(dashboardApi.summary, []);
  const activity = useAsync(dashboardApi.activity, []);
  const recs = useAsync(() => jobApi.recommended({ limit: 4 }), []);
  const s = summary.data;
  const firstName = s?.full_name.split(" ")[0];

  return (
    <div>
      <PageHeader title={s ? `Welcome back, ${firstName}` : "Welcome back"} description="Here's how your resumes are performing."
        actions={<>
          <LinkButton to="/resumes" variant="outline" icon={<UploadCloud className="h-4 w-4" />}>Upload resume</LinkButton>
          <LinkButton to="/match" icon={<Target className="h-4 w-4" />}>Analyze a job</LinkButton>
        </>} />
      {summary.error && <div className="mb-4"><Alert>{summary.error}</Alert></div>}

      <div className="grid grid-cols-2 gap-4 lg:grid-cols-4" data-testid="stats">
        {summary.loading || !s ? Array.from({ length: 4 }).map((_, i) => <Skeleton key={i} className="h-[124px] rounded-2xl" />) : (
          <>
            <Stat icon={FileText} label="Resumes uploaded" value={s.total_resumes} hint={s.latest_resume ? `Latest: ${s.latest_resume.title} v${s.latest_resume.version}` : "No uploads yet"} />
            <Stat icon={Target} label="Jobs matched" value={s.total_matches} hint="Analyses run" />
            <Stat icon={Gauge} label="Average match" value={s.average_score != null ? `${Math.round(s.average_score)}%` : "—"} hint={s.best_score != null ? `Best: ${Math.round(s.best_score)}%` : "Run an analysis"} />
            <Stat icon={Bookmark} label="Saved jobs" value={s.saved_jobs} hint="Bookmarked postings" />
          </>
        )}
      </div>

      <div className="mt-6 grid gap-6 lg:grid-cols-3">
        <Card className="lg:col-span-2">
          <CardHeader title="Match score trend by resume version" subtitle="Average and best score of analyses for each uploaded version" icon={<TrendingUp className="h-5 w-5" />} />
          <div className="h-72 px-2 py-4">
            {activity.loading ? <Skeleton className="mx-3 h-full" /> : activity.data && activity.data.score_trend.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={activity.data.score_trend} margin={{ top: 8, right: 16, bottom: 0, left: -12 }}>
                  <CartesianGrid stroke="#eceef2" vertical={false} />
                  <XAxis dataKey="label" tick={{ fontSize: 12, fill: "#68738c" }} tickLine={false} axisLine={false} interval="preserveStartEnd" />
                  <YAxis domain={[0, 100]} tick={{ fontSize: 12, fill: "#68738c" }} tickLine={false} axisLine={false} />
                  <Tooltip contentStyle={{ borderRadius: 12, border: "1px solid #d5d9e2", fontSize: 13 }} formatter={(v: number) => `${v}%`} />
                  <Legend wrapperStyle={{ fontSize: 12 }} />
                  <Line type="monotone" dataKey="average_score" name="Average" stroke="#13856b" strokeWidth={2.5} dot={{ r: 4 }} />
                  <Line type="monotone" dataKey="best_score" name="Best" stroke="#8791a7" strokeDasharray="4 4" strokeWidth={2} dot={{ r: 3 }} />
                </LineChart>
              </ResponsiveContainer>
            ) : (
              <EmptyState icon={<TrendingUp className="h-5 w-5" />} title="No trend yet" description="Analyze your resume against job descriptions to see how scores change across versions." />
            )}
          </div>
        </Card>

        <Card>
          <CardHeader title="Quick actions" />
          <div className="space-y-2 p-4">
            {[{ to: "/resumes", icon: UploadCloud, t: "Upload a new resume version", d: "PDF or DOCX" },
              { to: "/match", icon: Target, t: "Match against a job description", d: "Get an explainable score" },
              { to: "/jobs", icon: Briefcase, t: "Browse recommended jobs", d: "Ranked for your profile" },
              { to: "/history", icon: TrendingUp, t: "Compare resume versions", d: "See what improved" }].map(({ to, icon: Icon, t, d }) => (
              <Link key={to} to={to} className="group flex items-center gap-3 rounded-xl border border-ink-100 p-3 hover:border-ink-200 hover:bg-ink-50">
                <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-brand-50 text-brand-700"><Icon className="h-4 w-4" /></div>
                <div className="flex-1"><p className="text-sm font-medium">{t}</p><p className="text-xs text-ink-500">{d}</p></div>
                <ArrowRight className="h-4 w-4 text-ink-300 group-hover:text-ink-600" />
              </Link>
            ))}
          </div>
        </Card>
      </div>

      <div className="mt-6 grid gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader title="Recent matching history" action={<Link to="/history" className="text-sm text-brand-700 hover:underline">View all</Link>} />
          {activity.loading ? <div className="space-y-3 p-5">{[0, 1, 2].map((i) => <Skeleton key={i} className="h-10" />)}</div> :
            activity.data?.recent_matches.length ? (
              <ul className="divide-y divide-ink-100">
                {activity.data.recent_matches.map((m) => (
                  <li key={m.id}><Link to={`/match/${m.id}`} className="flex items-center justify-between gap-3 px-5 py-3 hover:bg-ink-50">
                    <div className="min-w-0"><p className="truncate text-sm font-medium">{m.job_title || "Untitled job"}{m.company && <span className="text-ink-500"> · {m.company}</span>}</p>
                      <p className="text-xs text-ink-500">{m.resume_title} v{m.resume_version} · {formatDateTime(m.created_at)}</p></div>
                    <ScorePill score={m.overall_score} />
                  </Link></li>
                ))}
              </ul>
            ) : <EmptyState icon={<Target className="h-5 w-5" />} title="No analyses yet" action={<LinkButton to="/match" size="sm">Run your first analysis</LinkButton>} />}
        </Card>

        <Card>
          <CardHeader title="Recent resume activity" action={<Link to="/resumes" className="text-sm text-brand-700 hover:underline">Manage</Link>} />
          {activity.loading ? <div className="space-y-3 p-5">{[0, 1, 2].map((i) => <Skeleton key={i} className="h-10" />)}</div> :
            activity.data?.recent_resumes.length ? (
              <ul className="divide-y divide-ink-100">
                {activity.data.recent_resumes.map((r) => (
                  <li key={r.id}><Link to={`/resumes/${r.id}`} className="flex items-center gap-3 px-5 py-3 hover:bg-ink-50">
                    <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-ink-100 text-[10px] font-bold uppercase text-ink-600">{r.file_type}</div>
                    <div className="min-w-0 flex-1"><p className="truncate text-sm font-medium">{r.title} <span className="text-ink-400">v{r.version}</span></p>
                      <p className="text-xs text-ink-500">{r.skill_count} skills · uploaded {formatDate(r.created_at)}</p></div>
                  </Link></li>
                ))}
              </ul>
            ) : <EmptyState icon={<FileText className="h-5 w-5" />} title="No resumes yet" action={<LinkButton to="/resumes" size="sm">Upload a resume</LinkButton>} />}
        </Card>
      </div>

      <Card className="mt-6">
        <CardHeader title="Recommended for you" subtitle={recs.data?.resume_title ? `Based on “${recs.data.resume_title}”` : undefined}
          action={<Link to="/jobs" className="text-sm text-brand-700 hover:underline">See all</Link>} />
        {recs.loading ? <div className="grid gap-3 p-5 sm:grid-cols-2">{[0, 1, 2, 3].map((i) => <Skeleton key={i} className="h-16" />)}</div> :
          recs.data?.items.length ? (
            <ul className="grid gap-px bg-ink-100 sm:grid-cols-2">
              {recs.data.items.map((j) => (
                <li key={j.id} className="bg-white"><Link to={`/jobs/${j.id}`} className="flex items-center justify-between gap-3 px-5 py-4 hover:bg-ink-50">
                  <div className="min-w-0"><p className="truncate text-sm font-medium">{j.title}</p><p className="truncate text-xs text-ink-500">{j.company} · {j.location}</p></div>
                  <ScorePill score={j.match_score} />
                </Link></li>
              ))}
            </ul>
          ) : <EmptyState icon={<Briefcase className="h-5 w-5" />} title="No recommendations yet" description="Upload a resume to get jobs ranked against your profile." />}
      </Card>
    </div>
  );
}
