import { forwardRef, useEffect, useId, type ButtonHTMLAttributes, type InputHTMLAttributes, type ReactNode,
  type SelectHTMLAttributes, type TextareaHTMLAttributes } from "react";
import { Link, type LinkProps } from "react-router-dom";
import { Loader2, X } from "lucide-react";
import { cx, scoreTone } from "../../utils/format";

/* ------------------------------------------------------------------ Button */
type Variant = "primary" | "secondary" | "ghost" | "danger" | "outline";
const variants: Record<Variant, string> = {
  primary: "bg-brand-600 text-white hover:bg-brand-700 shadow-sm",
  secondary: "bg-ink-900 text-white hover:bg-ink-800 shadow-sm",
  outline: "border border-ink-200 bg-white text-ink-800 hover:bg-ink-50 hover:border-ink-300",
  ghost: "text-ink-600 hover:bg-ink-100 hover:text-ink-900",
  danger: "bg-rose-600 text-white hover:bg-rose-700 shadow-sm",
};
const sizes = { sm: "h-8 px-3 text-sm gap-1.5", md: "h-10 px-4 text-sm gap-2", lg: "h-12 px-6 text-base gap-2" };
export const buttonClass = (variant: Variant = "primary", size: "sm" | "md" | "lg" = "md", extra?: string) =>
  cx("inline-flex items-center justify-center rounded-lg font-medium transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-500 focus-visible:ring-offset-2 disabled:cursor-not-allowed disabled:opacity-60",
    variants[variant], sizes[size], extra);

/** A router link styled as a button (avoids nesting <button> inside <a>). */
export function LinkButton({ variant = "primary", size = "md", className, icon, children, ...rest }: LinkProps & { variant?: Variant; size?: "sm" | "md" | "lg"; icon?: ReactNode }) {
  return <Link className={buttonClass(variant, size, className)} {...rest}>{icon}{children}</Link>;
}

export interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: Variant; size?: "sm" | "md" | "lg"; loading?: boolean; icon?: ReactNode;
}
export const Button = forwardRef<HTMLButtonElement, ButtonProps>(function Button(
  { variant = "primary", size = "md", loading, icon, className, children, disabled, ...rest }, ref) {
  return (
    <button ref={ref} disabled={disabled || loading} className={buttonClass(variant, size, className)} {...rest}>
      {loading ? <Loader2 className="h-4 w-4 animate-spin" aria-hidden /> : icon}
      {children}
    </button>
  );
});

/* ------------------------------------------------------------------ Card */
export function Card({ className, children, ...rest }: { className?: string; children: ReactNode } & React.HTMLAttributes<HTMLDivElement>) {
  return <div className={cx("min-w-0 rounded-2xl border border-ink-200/80 bg-white shadow-card", className)} {...rest}>{children}</div>;
}
export function CardHeader({ title, subtitle, action, icon }: { title: ReactNode; subtitle?: ReactNode; action?: ReactNode; icon?: ReactNode }) {
  return (
    <div className="flex items-start justify-between gap-3 border-b border-ink-100 px-5 py-4">
      <div className="flex items-start gap-3">
        {icon && <div className="mt-0.5 text-ink-400">{icon}</div>}
        <div>
          <h3 className="font-semibold text-ink-900">{title}</h3>
          {subtitle && <p className="mt-0.5 text-sm text-ink-500">{subtitle}</p>}
        </div>
      </div>
      {action}
    </div>
  );
}

/* ------------------------------------------------------------------ Form fields */
interface FieldProps { label?: string; error?: string | null; hint?: string }
const fieldBase = "w-full rounded-lg border bg-white px-3 text-sm text-ink-900 placeholder:text-ink-400 transition focus:outline-none focus:ring-2 focus:ring-brand-500/30 disabled:bg-ink-50";
function FieldWrap({ id, label, error, hint, children }: FieldProps & { id: string; children: ReactNode }) {
  return (
    <div className="space-y-1.5">
      {label && <label htmlFor={id} className="block text-sm font-medium text-ink-700">{label}</label>}
      {children}
      {error ? <p id={`${id}-err`} className="text-xs text-rose-600">{error}</p> : hint ? <p className="text-xs text-ink-500">{hint}</p> : null}
    </div>
  );
}
export const Input = forwardRef<HTMLInputElement, InputHTMLAttributes<HTMLInputElement> & FieldProps>(function Input(
  { label, error, hint, className, id, ...rest }, ref) {
  const auto = useId(); const fid = id || auto;
  return (
    <FieldWrap id={fid} label={label} error={error} hint={hint}>
      <input ref={ref} id={fid} aria-invalid={!!error} aria-describedby={error ? `${fid}-err` : undefined}
        className={cx(fieldBase, "h-10", error ? "border-rose-400 focus:border-rose-500" : "border-ink-200 focus:border-brand-500", className)} {...rest} />
    </FieldWrap>
  );
});
export function Textarea({ label, error, hint, className, id, ...rest }: TextareaHTMLAttributes<HTMLTextAreaElement> & FieldProps) {
  const auto = useId(); const fid = id || auto;
  return (
    <FieldWrap id={fid} label={label} error={error} hint={hint}>
      <textarea id={fid} aria-invalid={!!error}
        className={cx(fieldBase, "py-2.5 leading-relaxed", error ? "border-rose-400" : "border-ink-200 focus:border-brand-500", className)} {...rest} />
    </FieldWrap>
  );
}
export function Select({ label, error, hint, className, id, children, ...rest }: SelectHTMLAttributes<HTMLSelectElement> & FieldProps) {
  const auto = useId(); const fid = id || auto;
  return (
    <FieldWrap id={fid} label={label} error={error} hint={hint}>
      <select id={fid} className={cx(fieldBase, "h-10 pr-8", "border-ink-200 focus:border-brand-500", className)} {...rest}>{children}</select>
    </FieldWrap>
  );
}

/* ------------------------------------------------------------------ Badge */
type Tone = "neutral" | "brand" | "amber" | "rose" | "sky" | "violet";
const tones: Record<Tone, string> = {
  neutral: "bg-ink-100 text-ink-700 ring-ink-200", brand: "bg-brand-50 text-brand-700 ring-brand-200",
  amber: "bg-amber-50 text-amber-800 ring-amber-200", rose: "bg-rose-50 text-rose-700 ring-rose-200",
  sky: "bg-sky-50 text-sky-700 ring-sky-200", violet: "bg-violet-50 text-violet-700 ring-violet-200",
};
export function Badge({ tone = "neutral", children, className, title }: { tone?: Tone; children: ReactNode; className?: string; title?: string }) {
  return <span title={title} className={cx("inline-flex items-center gap-1 rounded-md px-2 py-0.5 text-xs font-medium ring-1 ring-inset", tones[tone], className)}>{children}</span>;
}

/* ------------------------------------------------------------------ Feedback */
export function Skeleton({ className }: { className?: string }) {
  return <div className={cx("animate-pulse rounded-lg bg-ink-100", className)} aria-hidden />;
}
export function Spinner({ label = "Loading" }: { label?: string }) {
  return <div role="status" className="flex items-center justify-center gap-2 py-10 text-sm text-ink-500"><Loader2 className="h-5 w-5 animate-spin" />{label}…</div>;
}
export function EmptyState({ icon, title, description, action }: { icon: ReactNode; title: string; description?: string; action?: ReactNode }) {
  return (
    <div className="flex flex-col items-center px-6 py-12 text-center">
      <div className="mb-4 flex h-12 w-12 items-center justify-center rounded-2xl bg-ink-100 text-ink-500">{icon}</div>
      <h3 className="font-semibold text-ink-900">{title}</h3>
      {description && <p className="mt-1 max-w-sm text-sm text-ink-500">{description}</p>}
      {action && <div className="mt-5">{action}</div>}
    </div>
  );
}
export function Alert({ tone = "rose", title, children }: { tone?: "rose" | "amber" | "sky" | "brand"; title?: string; children: ReactNode }) {
  const t = { rose: "border-rose-200 bg-rose-50 text-rose-800", amber: "border-amber-200 bg-amber-50 text-amber-900",
    sky: "border-sky-200 bg-sky-50 text-sky-900", brand: "border-brand-200 bg-brand-50 text-brand-900" }[tone];
  return (
    <div role={tone === "rose" ? "alert" : "note"} className={cx("rounded-xl border px-4 py-3 text-sm", t)}>
      {title && <p className="font-semibold">{title}</p>}
      <div className={title ? "mt-0.5" : ""}>{children}</div>
    </div>
  );
}

/* ------------------------------------------------------------------ Score visuals */
export function ScoreRing({ score, size = 148, stroke = 12, label }: { score: number; size?: number; stroke?: number; label?: string }) {
  const r = (size - stroke) / 2, c = 2 * Math.PI * r;
  const pct = Math.max(0, Math.min(100, score));
  const tone = scoreTone(pct);
  return (
    <div className="relative inline-flex items-center justify-center" style={{ width: size, height: size }}
      role="img" aria-label={`Match score ${Math.round(pct)} out of 100`}>
      <svg width={size} height={size} className="-rotate-90">
        <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke="#eceef2" strokeWidth={stroke} />
        <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke={tone.ring} strokeWidth={stroke} strokeLinecap="round"
          strokeDasharray={c} strokeDashoffset={c * (1 - pct / 100)} style={{ transition: "stroke-dashoffset .8s ease-out" }} />
      </svg>
      <div className="absolute text-center">
        <div className="font-display text-4xl font-bold tabular-nums text-ink-900" style={{ fontSize: size / 4 }}>{Math.round(pct)}<span className="text-lg text-ink-400">%</span></div>
        <div className={cx("text-xs font-medium", tone.text)}>{label ?? tone.label}</div>
      </div>
    </div>
  );
}
export function ScoreBar({ label, value, weight, hint }: { label: string; value: number | null; weight?: number; hint?: string }) {
  const tone = scoreTone(value);
  return (
    <div>
      <div className="mb-1.5 flex items-baseline justify-between gap-2 text-sm">
        <span className="font-medium text-ink-700">{label}{weight != null && <span className="ml-1.5 text-xs font-normal text-ink-400">weight {Math.round(weight)}%</span>}</span>
        <span className={cx("tabular-nums font-semibold", tone.text)}>{value == null ? "n/a" : Math.round(value)}</span>
      </div>
      <div className="h-2 overflow-hidden rounded-full bg-ink-100">
        <div className="h-full rounded-full transition-all duration-700" style={{ width: `${value ?? 0}%`, background: tone.ring }} />
      </div>
      {hint && <p className="mt-1 text-xs text-ink-500">{hint}</p>}
    </div>
  );
}
export function ScorePill({ score }: { score: number | null }) {
  const t = scoreTone(score);
  return <span className={cx("inline-flex items-center rounded-full px-2.5 py-1 text-xs font-semibold tabular-nums", t.bg, t.text)}>{score == null ? "—" : `${Math.round(score)}%`}</span>;
}

/* ------------------------------------------------------------------ Modal */
export function Modal({ open, onClose, title, children, footer }: { open: boolean; onClose: () => void; title: string; children: ReactNode; footer?: ReactNode }) {
  useEffect(() => {
    if (!open) return;
    const h = (e: KeyboardEvent) => e.key === "Escape" && onClose();
    window.addEventListener("keydown", h);
    return () => window.removeEventListener("keydown", h);
  }, [open, onClose]);
  if (!open) return null;
  return (
    <div className="fixed inset-0 z-50 flex items-end justify-center bg-ink-950/40 p-4 sm:items-center" onMouseDown={onClose}>
      <div role="dialog" aria-modal="true" aria-label={title} onMouseDown={(e) => e.stopPropagation()}
        className="max-h-[90vh] w-full max-w-lg overflow-auto rounded-2xl bg-white shadow-xl animate-fade-in">
        <div className="flex items-center justify-between border-b border-ink-100 px-5 py-4">
          <h2 className="font-semibold">{title}</h2>
          <button onClick={onClose} aria-label="Close" className="rounded-md p-1 text-ink-400 hover:bg-ink-100 hover:text-ink-700"><X className="h-5 w-5" /></button>
        </div>
        <div className="px-5 py-4">{children}</div>
        {footer && <div className="flex justify-end gap-2 border-t border-ink-100 px-5 py-3">{footer}</div>}
      </div>
    </div>
  );
}

export function PageHeader({ title, description, actions }: { title: string; description?: string; actions?: ReactNode }) {
  return (
    <div className="mb-6 flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
      <div>
        <h1 className="font-display text-2xl font-bold tracking-tight text-ink-900">{title}</h1>
        {description && <p className="mt-1 text-sm text-ink-500">{description}</p>}
      </div>
      {actions && <div className="flex flex-wrap gap-2">{actions}</div>}
    </div>
  );
}

export function Logo({ className, light }: { className?: string; light?: boolean }) {
  return (
    <span className={cx("inline-flex items-center gap-2 font-display text-lg font-bold tracking-tight", light ? "text-white" : "text-ink-900", className)}>
      <svg viewBox="0 0 32 32" className="h-8 w-8" aria-hidden>
        <rect width="32" height="32" rx="8" fill="#13856b" />
        <circle cx="16" cy="16" r="8.5" fill="none" stroke="#fff" strokeWidth="2.5" strokeDasharray="40 14" strokeLinecap="round" transform="rotate(-90 16 16)" />
        <circle cx="16" cy="16" r="2.6" fill="#fff" />
      </svg>
      MatchPoint
    </span>
  );
}
