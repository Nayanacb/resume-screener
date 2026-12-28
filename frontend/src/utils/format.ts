export const formatDate = (iso: string) =>
  new Date(iso).toLocaleDateString(undefined, { day: "numeric", month: "short", year: "numeric" });
export const formatDateTime = (iso: string) =>
  new Date(iso).toLocaleString(undefined, { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
export const formatBytes = (n: number) => (n < 1024 * 1024 ? `${Math.max(1, Math.round(n / 1024))} KB` : `${(n / 1024 / 1024).toFixed(1)} MB`);
export const formatMonths = (m: number) => {
  if (!m) return "—";
  const y = Math.floor(m / 12), r = m % 12;
  return [y ? `${y} yr${y > 1 ? "s" : ""}` : "", r ? `${r} mo` : ""].filter(Boolean).join(" ");
};
export const experienceLabel = (min: number, max: number | null) =>
  min === 0 && (max ?? 0) <= 1 ? "Fresher / 0–1 yr" : max ? `${min}–${max} yrs` : `${min}+ yrs`;
export function scoreTone(score: number | null | undefined) {
  if (score == null) return { text: "text-ink-500", bg: "bg-ink-100", ring: "#b1b8c7", label: "N/A" };
  if (score >= 75) return { text: "text-brand-700", bg: "bg-brand-50", ring: "#13856b", label: "Strong match" };
  if (score >= 55) return { text: "text-sky-700", bg: "bg-sky-50", ring: "#0284c7", label: "Good match" };
  if (score >= 35) return { text: "text-amber-700", bg: "bg-amber-50", ring: "#d97706", label: "Partial match" };
  return { text: "text-rose-700", bg: "bg-rose-50", ring: "#e11d48", label: "Low match" };
}
export const cx = (...c: (string | false | null | undefined)[]) => c.filter(Boolean).join(" ");
