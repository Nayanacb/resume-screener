import { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { ArrowRight, GitCompare, History as HistoryIcon, Minus, Plus, Trash2 } from "lucide-react";
import { Alert, Badge, Card, CardHeader, EmptyState, PageHeader, ScorePill, Select, Skeleton } from "../components/ui";
import { useToast } from "../context/ToastContext";
import { useAsync } from "../hooks/useAsync";
import { errorMessage } from "../services/api";
import { historyApi, matchApi } from "../services/endpoints";
import type { Comparison } from "../types";
import { formatDate, formatDateTime, formatMonths } from "../utils/format";

function Compare({ options }: { options: { id: number; label: string }[] }) {
  const [params, setParams] = useSearchParams();
  const [a, setA] = useState(params.get("a") || "");
  const [b, setB] = useState(params.get("b") || "");
  const [data, setData] = useState<Comparison | null>(null);
  const [err, setErr] = useState<string | null>(null);
  useEffect(() => {
    setErr(null);
    if (!a || !b || a === b) { setData(null); return; }
    setParams({ a, b }, { replace: true });
    historyApi.compare(Number(a), Number(b)).then(setData).catch((e) => setErr(errorMessage(e)));
  }, [a, b, setParams]);
  const row = (label: string, x: string | number | null, y: string | number | null) => (
    <tr><td className="py-2 pr-4 text-ink-500">{label}</td><td className="py-2 pr-4 font-medium tabular-nums">{x ?? "—"}</td><td className="py-2 font-medium tabular-nums">{y ?? "—"}</td></tr>
  );
  return (
    <Card>
      <CardHeader title="Compare resume versions" icon={<GitCompare className="h-5 w-5" />} subtitle="Skills and scores on job descriptions analysed with both" />
      <div className="grid gap-3 p-5 sm:grid-cols-[1fr_auto_1fr] sm:items-end">
        <Select label="Base" value={a} onChange={(e) => setA(e.target.value)}><option value="">Select…</option>{options.map((o) => <option key={o.id} value={o.id}>{o.label}</option>)}</Select>
        <ArrowRight className="mx-auto mb-2.5 hidden h-5 w-5 text-ink-400 sm:block" />
        <Select label="Compare with" value={b} onChange={(e) => setB(e.target.value)}><option value="">Select…</option>{options.map((o) => <option key={o.id} value={o.id}>{o.label}</option>)}</Select>
      </div>
      {err && <div className="px-5 pb-5"><Alert>{err}</Alert></div>}
      {data && (
        <div className="grid gap-6 border-t border-ink-100 p-5 lg:grid-cols-2">
          <table className="w-full text-sm">
            <thead><tr className="text-left text-xs uppercase text-ink-500"><th className="pb-2" /><th className="pb-2">v{data.a.version}</th><th className="pb-2">v{data.b.version}</th></tr></thead>
            <tbody className="divide-y divide-ink-100">
              {row("Skills", data.a.skill_count, data.b.skill_count)}
              {row("Average score", data.a.average_score != null ? `${data.a.average_score}%` : null, data.b.average_score != null ? `${data.b.average_score}%` : null)}
              {row("Analyses", data.a.match_count, data.b.match_count)}
              {row("Experience", formatMonths(data.a.experience_months), formatMonths(data.b.experience_months))}
              {row("Projects", data.a.projects, data.b.projects)}
              {row("Certifications", data.a.certifications, data.b.certifications)}
            </tbody>
          </table>
          <div className="space-y-4">
            <div><p className="mb-1.5 flex items-center gap-1 text-sm font-medium text-brand-700"><Plus className="h-4 w-4" />Skills added ({data.skills_added.length})</p>
              <div className="flex flex-wrap gap-1.5">{data.skills_added.length ? data.skills_added.map((s) => <Badge key={s} tone="brand">{s}</Badge>) : <span className="text-sm text-ink-400">None</span>}</div></div>
            <div><p className="mb-1.5 flex items-center gap-1 text-sm font-medium text-rose-700"><Minus className="h-4 w-4" />Skills removed ({data.skills_removed.length})</p>
              <div className="flex flex-wrap gap-1.5">{data.skills_removed.length ? data.skills_removed.map((s) => <Badge key={s} tone="rose">{s}</Badge>) : <span className="text-sm text-ink-400">None</span>}</div></div>
            <div><p className="mb-1.5 text-sm font-medium">Same job, different version</p>
              {data.common_jobs.length ? <ul className="space-y-1.5">{data.common_jobs.map((c, i) => (
                <li key={i} className="flex items-center justify-between text-sm"><span className="truncate">{c.job_title}</span>
                  <span className="tabular-nums">{Math.round(c.score_a)}% → {Math.round(c.score_b)}% <span className={c.delta >= 0 ? "text-brand-700" : "text-rose-600"}>({c.delta >= 0 ? "+" : ""}{c.delta})</span></span></li>))}</ul>
                : <p className="text-sm text-ink-400">Analyse the same job description with both versions to compare scores.</p>}</div>
          </div>
        </div>
      )}
    </Card>
  );
}

export default function History() {
  const { notify } = useToast();
  const lineages = useAsync(historyApi.lineages, []);
  const matches = useAsync(() => matchApi.history({ limit: 200 }), []);
  const options = (lineages.data || []).flatMap((l) => l.versions.map((v) => ({ id: v.id, label: `${v.title} v${v.version} (${formatDate(v.created_at)})` })));
  const del = async (id: number) => {
    try { await matchApi.remove(id); notify("Analysis deleted", "info"); matches.reload(); } catch (e) { notify(errorMessage(e), "error"); }
  };
  return (
    <div className="space-y-6">
      <PageHeader title="History" description="Every resume version and analysis you've run, stored with your account." />
      <Card>
        <CardHeader title="Match analyses" subtitle={matches.data ? `${matches.data.total} total` : undefined} icon={<HistoryIcon className="h-5 w-5" />} />
        {matches.error && <div className="p-5"><Alert>{matches.error}</Alert></div>}
        {matches.loading ? <div className="space-y-2 p-5">{[0, 1, 2].map((i) => <Skeleton key={i} className="h-10" />)}</div> : matches.data?.items.length ? (
          <div className="overflow-x-auto">
            <table className="w-full min-w-[640px] text-sm">
              <thead><tr className="border-b border-ink-100 text-left text-xs uppercase tracking-wide text-ink-500">
                <th className="px-5 py-2.5 font-medium">Job</th><th className="px-5 py-2.5 font-medium">Resume</th><th className="px-5 py-2.5 font-medium">Skills</th><th className="px-5 py-2.5 font-medium">Score</th><th className="px-5 py-2.5 font-medium">Date</th><th /></tr></thead>
              <tbody className="divide-y divide-ink-100">
                {matches.data.items.map((m) => (
                  <tr key={m.id} className="hover:bg-ink-50">
                    <td className="px-5 py-3"><Link to={`/match/${m.id}`} className="font-medium hover:text-brand-700">{m.job_title || "Untitled job"}</Link>{m.company && <span className="text-ink-500"> · {m.company}</span>}</td>
                    <td className="px-5 py-3 text-ink-600">{m.resume_title} v{m.resume_version}</td>
                    <td className="px-5 py-3 tabular-nums text-ink-600">{m.skill_score != null ? `${Math.round(m.skill_score)}%` : "—"}</td>
                    <td className="px-5 py-3"><ScorePill score={m.overall_score} /></td>
                    <td className="px-5 py-3 text-ink-500">{formatDateTime(m.created_at)}</td>
                    <td className="px-3 py-3 text-right"><button onClick={() => del(m.id)} aria-label="Delete analysis" className="rounded-md p-1.5 text-ink-400 hover:bg-rose-50 hover:text-rose-600"><Trash2 className="h-4 w-4" /></button></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : <EmptyState icon={<HistoryIcon className="h-5 w-5" />} title="No analyses yet" description="Run a match analysis to build your history." />}
      </Card>

      {options.length > 1 && <Compare options={options} />}

      <Card>
        <CardHeader title="Resume versions" />
        {lineages.loading ? <div className="p-5"><Skeleton className="h-20" /></div> : lineages.data?.length ? (
          <div className="divide-y divide-ink-100">
            {lineages.data.map((l) => (
              <div key={l.lineage_id} className="px-5 py-4">
                <p className="font-medium">{l.title}</p>
                <ol className="mt-3 flex flex-wrap items-center gap-2">
                  {l.versions.map((v, i) => (
                    <li key={v.id} className="flex items-center gap-2">
                      <Link to={`/resumes/${v.id}`} className="rounded-xl border border-ink-200 px-3 py-2 text-sm hover:border-brand-300 hover:bg-brand-50/40">
                        <span className="font-semibold">v{v.version}</span> <span className="text-ink-500">· {formatDate(v.created_at)} · {v.skill_count} skills</span>
                        {v.best_score != null && <span className="ml-1 text-brand-700">· best {Math.round(v.best_score)}%</span>}
                      </Link>
                      {i < l.versions.length - 1 && <ArrowRight className="h-4 w-4 text-ink-300" />}
                    </li>
                  ))}
                </ol>
              </div>
            ))}
          </div>
        ) : <EmptyState icon={<HistoryIcon className="h-5 w-5" />} title="No resumes uploaded" />}
      </Card>
    </div>
  );
}
