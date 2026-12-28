import { Link } from "react-router-dom";
import { Bookmark, BookmarkCheck, Briefcase, Clock, ExternalLink, MapPin } from "lucide-react";
import type { Job, RecommendedJob } from "../types";
import { experienceLabel } from "../utils/format";
import { Badge, Card, LinkButton, ScorePill } from "./ui";
import { SkillChips } from "./SkillChips";

export function JobCard({ job, onToggleBookmark, busy }: { job: Job | RecommendedJob; onToggleBookmark: (j: Job) => void; busy?: boolean }) {
  const rec = "matched_skills" in job ? job : null;
  return (
    <Card className="flex flex-col p-5 transition-shadow hover:shadow-lift">
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <Link to={`/jobs/${job.id}`} className="font-semibold text-ink-900 hover:text-brand-700">{job.title}</Link>
          <p className="mt-0.5 truncate text-sm text-ink-500">{job.company}</p>
        </div>
        <div className="flex shrink-0 items-center gap-1">
          {job.match_score != null && <ScorePill score={job.match_score} />}
          <button onClick={() => onToggleBookmark(job)} disabled={busy} aria-pressed={job.is_bookmarked}
            aria-label={job.is_bookmarked ? `Remove ${job.title} from saved jobs` : `Save ${job.title}`}
            className="rounded-lg p-2 text-ink-400 hover:bg-ink-100 hover:text-brand-700 disabled:opacity-50">
            {job.is_bookmarked ? <BookmarkCheck className="h-5 w-5 text-brand-600" /> : <Bookmark className="h-5 w-5" />}
          </button>
        </div>
      </div>
      <div className="mt-3 flex flex-wrap gap-x-4 gap-y-1 text-xs text-ink-500">
        <span className="inline-flex items-center gap-1"><MapPin className="h-3.5 w-3.5" />{job.location}</span>
        <span className="inline-flex items-center gap-1"><Briefcase className="h-3.5 w-3.5" />{job.employment_type}</span>
        <span className="inline-flex items-center gap-1"><Clock className="h-3.5 w-3.5" />{experienceLabel(job.experience_min, job.experience_max)}</span>
      </div>
      <p className="mt-3 line-clamp-2 text-sm text-ink-600">{job.summary}</p>
      <div className="mt-3">
        {rec ? (
          <div className="space-y-2">
            <SkillChips skills={rec.matched_skills} tone="brand" max={5} empty="No matching skills yet" />
            {rec.missing_skills.length > 0 && <SkillChips skills={rec.missing_skills} tone="rose" max={4} />}
          </div>
        ) : <SkillChips skills={job.required_skills} max={6} />}
      </div>
      <div className="mt-auto flex items-center justify-between gap-2 pt-4">
        {job.is_sample ? <Badge tone="amber" title="Demonstration data — not a live vacancy">Sample listing</Badge> : <span />}
        <div className="flex gap-2">
          {job.apply_url && (
            <a href={job.apply_url} target="_blank" rel="noopener noreferrer"
              className="inline-flex h-8 items-center gap-1.5 rounded-lg border border-ink-200 px-3 text-sm font-medium hover:bg-ink-50">
              Apply <ExternalLink className="h-3.5 w-3.5" /></a>
          )}
          <LinkButton to={`/jobs/${job.id}`} size="sm" variant="outline">Details</LinkButton>
        </div>
      </div>
    </Card>
  );
}
