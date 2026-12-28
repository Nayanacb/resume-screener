import { Badge } from "./ui";

export function SkillChips({ skills, tone = "neutral", max, empty = "None" }: { skills: string[]; tone?: "neutral" | "brand" | "amber" | "rose" | "sky"; max?: number; empty?: string }) {
  if (!skills.length) return <p className="text-sm text-ink-400">{empty}</p>;
  const shown = max ? skills.slice(0, max) : skills;
  return (
    <div className="flex flex-wrap gap-1.5">
      {shown.map((s) => <Badge key={s} tone={tone}>{s}</Badge>)}
      {max && skills.length > max && <Badge tone="neutral">+{skills.length - max}</Badge>}
    </div>
  );
}
