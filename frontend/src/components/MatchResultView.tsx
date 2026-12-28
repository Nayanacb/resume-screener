import { useState } from "react";
import { AlertTriangle, CheckCircle2, ChevronDown, CircleDashed, Info, Lightbulb, ThumbsUp, XCircle } from "lucide-react";
import type { MatchDetail } from "../types";
import { Badge, Card, CardHeader, ScoreBar, ScoreRing } from "./ui";
import { formatDateTime } from "../utils/format";

function List({ items, icon, tone }: { items: string[]; icon: React.ReactNode; tone: string }) {
  if (!items.length) return <p className="text-sm text-ink-400">Nothing to show.</p>;
  return <ul className="space-y-2.5">{items.map((t, i) => <li key={i} className="flex gap-2.5 text-sm text-ink-700"><span className={`mt-0.5 shrink-0 ${tone}`}>{icon}</span><span>{t}</span></li>)}</ul>;
}

export function MatchResultView({ m }: { m: MatchDetail }) {
  const [showWhy, setShowWhy] = useState(false);
  const ew = m.effective_weights || {};
  const exp = (m.details?.experience || {}) as Record<string, number | null>;
  const edu = (m.details?.education || {}) as Record<string, string | string[]>;
  const required = m.skill_breakdown.filter((s) => s.importance === "required");
  const preferred = m.skill_breakdown.filter((s) => s.importance === "preferred");
  const icon = { matched: <CheckCircle2 className="h-4 w-4 text-brand-600" />, partial: <CircleDashed className="h-4 w-4 text-amber-600" />, missing: <XCircle className="h-4 w-4 text-rose-500" /> };

  return (
    <div className="space-y-6" data-testid="match-result">
      <Card className="overflow-hidden">
        <div className="grid gap-6 p-6 md:grid-cols-[auto_1fr] md:items-center">
          <div className="flex flex-col items-center"><ScoreRing score={m.overall_score} /></div>
          <div>
            <p className="text-xs font-medium uppercase tracking-wider text-ink-400">Overall match</p>
            <h2 className="mt-1 font-display text-xl font-bold">{m.job_title || "Job description"}{m.company && <span className="font-normal text-ink-500"> · {m.company}</span>}</h2>
            <p className="mt-1 text-sm text-ink-500">Resume: {m.resume_title} v{m.resume_version} · {formatDateTime(m.created_at)}</p>
            <div className="mt-5 grid gap-4 sm:grid-cols-2">
              <ScoreBar label="Text similarity" value={m.semantic_score} weight={ew.semantic} />
              <ScoreBar label="Skill match" value={m.skill_score} weight={ew.skills} />
              <ScoreBar label="Experience" value={m.experience_score} weight={ew.experience}
                hint={exp.required_min_years != null ? `Needs ${exp.required_min_years}+ yrs · you ~${exp.candidate_years} yrs` : "No requirement stated"} />
              <ScoreBar label="Education" value={m.education_score} weight={ew.education}
                hint={edu.required_level && edu.required_level !== "Not specified" ? `Needs ${edu.required_level} · you: ${edu.candidate_level}` : "No requirement stated"} />
            </div>
          </div>
        </div>
        <button onClick={() => setShowWhy(!showWhy)} aria-expanded={showWhy}
          className="flex w-full items-center justify-between border-t border-ink-100 bg-ink-50/60 px-6 py-3 text-sm font-medium text-ink-700 hover:bg-ink-50">
          <span className="inline-flex items-center gap-2"><Info className="h-4 w-4" />Why this score?</span>
          <ChevronDown className={`h-4 w-4 transition-transform ${showWhy ? "rotate-180" : ""}`} />
        </button>
        {showWhy && (
          <div className="space-y-2 border-t border-ink-100 px-6 py-4 text-sm text-ink-600">
            <ul className="list-disc space-y-1.5 pl-5">{m.explanation.map((e, i) => <li key={i}>{e}</li>)}</ul>
            <p className="pt-2 text-xs text-ink-500">Method: {m.method}. Components without a stated requirement are excluded and their weight is redistributed.
              This score is a heuristic measure of similarity, not a probability of being hired.</p>
          </div>
        )}
      </Card>

      <div className="grid gap-6 lg:grid-cols-3">
        <Card><CardHeader title={`Matching skills (${m.matched_skills.length})`} icon={<CheckCircle2 className="h-5 w-5 text-brand-600" />} />
          <div className="flex flex-wrap gap-1.5 p-5">{m.matched_skills.length ? m.skill_breakdown.filter((s) => s.status === "matched").map((s) =>
            <Badge key={s.skill} tone="brand" title={s.matched_with ? `Implied by ${s.matched_with}` : undefined}>{s.skill}{s.matched_with && <span className="text-brand-500">↤ {s.matched_with}</span>}</Badge>) : <p className="text-sm text-ink-400">None found</p>}</div></Card>
        <Card><CardHeader title={`Partially matching (${m.partial_skills.length})`} icon={<CircleDashed className="h-5 w-5 text-amber-600" />} subtitle="Related skill on your resume" />
          <div className="space-y-1.5 p-5">{m.partial_skills.length ? m.partial_skills.map((p) =>
            <div key={p.skill} className="flex items-center gap-2 text-sm"><Badge tone="amber">{p.skill}</Badge><span className="text-ink-400">via</span><span className="text-ink-700">{p.related}</span></div>) : <p className="text-sm text-ink-400">None</p>}</div></Card>
        <Card><CardHeader title={`Missing skills (${m.missing_skills.length})`} icon={<XCircle className="h-5 w-5 text-rose-500" />} />
          <div className="flex flex-wrap gap-1.5 p-5">{m.missing_skills.length ? m.skill_breakdown.filter((s) => s.status === "missing").map((s) =>
            <Badge key={s.skill} tone="rose">{s.skill}{s.importance === "preferred" && <span className="opacity-70">(nice to have)</span>}</Badge>) : <p className="text-sm text-ink-400">No gaps — great!</p>}</div></Card>
      </div>

      <div className="grid gap-6 lg:grid-cols-3">
        <Card><CardHeader title="Strengths" icon={<ThumbsUp className="h-5 w-5" />} /><div className="p-5"><List items={m.strengths} icon={<CheckCircle2 className="h-4 w-4" />} tone="text-brand-600" /></div></Card>
        <Card><CardHeader title="Areas to improve" icon={<AlertTriangle className="h-5 w-5" />} /><div className="p-5"><List items={m.improvements} icon={<AlertTriangle className="h-4 w-4" />} tone="text-amber-600" /></div></Card>
        <Card><CardHeader title="Suggestions" icon={<Lightbulb className="h-5 w-5" />} /><div className="p-5"><List items={m.suggestions} icon={<Lightbulb className="h-4 w-4" />} tone="text-sky-600" /></div></Card>
      </div>

      {m.skill_breakdown.length > 0 && (
        <Card>
          <CardHeader title="Skill-by-skill breakdown" subtitle={`${required.length} required · ${preferred.length} nice-to-have`} />
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead><tr className="border-b border-ink-100 text-left text-xs uppercase tracking-wide text-ink-500">
                <th className="px-5 py-2.5 font-medium">Skill</th><th className="px-5 py-2.5 font-medium">Importance</th><th className="px-5 py-2.5 font-medium">Status</th><th className="px-5 py-2.5 font-medium">Evidence</th></tr></thead>
              <tbody className="divide-y divide-ink-100">
                {[...required, ...preferred].map((s) => (
                  <tr key={s.skill}><td className="px-5 py-2.5 font-medium">{s.skill}</td><td className="px-5 py-2.5 capitalize text-ink-600">{s.importance}</td>
                    <td className="px-5 py-2.5"><span className="inline-flex items-center gap-1.5 capitalize">{icon[s.status]}{s.status}</span></td>
                    <td className="px-5 py-2.5 text-ink-500">{s.matched_with ? (s.status === "partial" ? `related: ${s.matched_with}` : `implied by ${s.matched_with}`) : s.status === "matched" ? "listed on resume" : "—"}</td></tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      )}
    </div>
  );
}
