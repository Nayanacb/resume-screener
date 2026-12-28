import type { ReactNode } from "react";
import { Link } from "react-router-dom";
import { CheckCircle2 } from "lucide-react";
import { Logo } from "../components/ui";

export default function AuthLayout({ title, subtitle, children, footer }: { title: string; subtitle?: string; children: ReactNode; footer?: ReactNode }) {
  return (
    <div className="grid min-h-screen lg:grid-cols-[1fr_1.1fr]">
      <div className="flex flex-col px-6 py-8 sm:px-12">
        <Link to="/" aria-label="Home"><Logo /></Link>
        <div className="mx-auto flex w-full max-w-sm flex-1 flex-col justify-center py-10">
          <h1 className="font-display text-2xl font-bold tracking-tight">{title}</h1>
          {subtitle && <p className="mt-1.5 text-sm text-ink-500">{subtitle}</p>}
          <div className="mt-8">{children}</div>
          {footer && <div className="mt-6 text-center text-sm text-ink-500">{footer}</div>}
        </div>
      </div>
      <div className="relative hidden overflow-hidden bg-ink-950 lg:block">
        <div className="absolute inset-0 opacity-[0.07]" style={{ backgroundImage: "radial-gradient(#fff 1px, transparent 1px)", backgroundSize: "22px 22px" }} />
        <div className="relative flex h-full flex-col justify-center px-14">
          <p className="font-display text-3xl font-bold leading-tight text-white">See your resume the way<br />a screener sees it.</p>
          <ul className="mt-8 space-y-3 text-ink-300">
            {["Structured parsing of PDF & DOCX resumes", "Explainable match scores — not a black box", "Concrete, skill-level improvement suggestions", "Ranked job recommendations from your profile"].map((t) => (
              <li key={t} className="flex items-center gap-3"><CheckCircle2 className="h-5 w-5 text-brand-400" />{t}</li>
            ))}
          </ul>
          <div className="mt-12 max-w-md rounded-2xl border border-white/10 bg-white/5 p-5">
            <div className="flex items-center justify-between text-sm"><span className="text-ink-300">Backend Engineer · sample analysis</span><span className="font-semibold text-brand-300">78%</span></div>
            <div className="mt-3 h-2 rounded-full bg-white/10"><div className="h-2 w-[78%] rounded-full bg-brand-400" /></div>
            <div className="mt-4 flex flex-wrap gap-1.5 text-xs">
              {["Python", "FastAPI", "PostgreSQL"].map((s) => <span key={s} className="rounded-md bg-brand-400/15 px-2 py-0.5 text-brand-200">{s}</span>)}
              <span className="rounded-md bg-rose-400/15 px-2 py-0.5 text-rose-200">Kubernetes</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
