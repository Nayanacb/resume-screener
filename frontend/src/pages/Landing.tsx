import { Link } from "react-router-dom";
import { ArrowRight, BarChart3, Bookmark, Brain, FileSearch, GitCompare, Lightbulb, ListChecks, ShieldCheck, Target, UploadCloud } from "lucide-react";
import { buttonClass, Logo } from "../components/ui";
import { useAuth } from "../context/AuthContext";

const features = [
  { icon: FileSearch, title: "Structured resume parsing", text: "PDF and DOCX resumes are parsed into education, experience, internships, projects, certifications and skills — and you can correct anything." },
  { icon: Brain, title: "Hybrid matching engine", text: "Semantic text similarity, TF-IDF, skill coverage, experience and education are combined with transparent, configurable weights." },
  { icon: ListChecks, title: "Skill gap analysis", text: "See exactly which required skills you have, which are missing and which are partially covered by related experience." },
  { icon: Lightbulb, title: "Actionable suggestions", text: "Suggestions are generated from the actual analysis — missing skills, experience gaps and wording differences." },
  { icon: Target, title: "Ranked recommendations", text: "Every job in the catalogue is scored against your profile and ranked, with filters for location, role, type and score." },
  { icon: GitCompare, title: "Version history", text: "Upload improved versions of your resume and compare skills and match scores between them over time." },
];

const steps = [
  { icon: UploadCloud, title: "Upload your resume", text: "Drop a PDF or DOCX. We extract your details in seconds." },
  { icon: Target, title: "Paste a job description", text: "Or pick one from the job catalogue." },
  { icon: BarChart3, title: "Get an explainable score", text: "Understand why you scored what you did — component by component." },
  { icon: Bookmark, title: "Improve & track", text: "Apply suggestions, upload a new version and watch your scores move." },
];

export default function Landing() {
  const { user } = useAuth();
  return (
    <div className="bg-white">
      <header className="sticky top-0 z-30 border-b border-ink-100 bg-white/85 backdrop-blur">
        <div className="mx-auto flex h-16 max-w-6xl items-center justify-between px-4 sm:px-6">
          <Logo />
          <nav className="hidden items-center gap-8 text-sm text-ink-600 md:flex" aria-label="Primary">
            <a href="#features" className="hover:text-ink-900">Features</a>
            <a href="#how-it-works" className="hover:text-ink-900">How it works</a>
            <a href="#why" className="hover:text-ink-900">Why it helps</a>
          </nav>
          <div className="flex items-center gap-2">
            {user ? <Link to="/dashboard" className={buttonClass("primary", "sm")}>Open dashboard</Link> : (
              <>
                <Link to="/login" className={buttonClass("ghost", "sm")}>Sign in</Link>
                <Link to="/register" className={buttonClass("primary", "sm")}>Get started</Link>
              </>
            )}
          </div>
        </div>
      </header>

      <section className="relative overflow-hidden">
        <div className="absolute inset-0 -z-10 opacity-60" style={{ backgroundImage: "radial-gradient(#d5d9e2 1px, transparent 1px)", backgroundSize: "24px 24px", maskImage: "linear-gradient(to bottom, black, transparent 85%)" }} />
        <div className="mx-auto grid max-w-6xl items-center gap-12 px-4 pb-20 pt-16 sm:px-6 lg:grid-cols-2 lg:pt-24">
          <div>
            <span className="inline-flex items-center gap-2 rounded-full border border-brand-200 bg-brand-50 px-3 py-1 text-xs font-medium text-brand-800">
              <ShieldCheck className="h-3.5 w-3.5" /> Open-source ML · no paid APIs
            </span>
            <h1 className="mt-5 font-display text-4xl font-extrabold leading-[1.1] tracking-tight text-ink-950 sm:text-5xl">
              Know how well your resume fits the job — <span className="text-brand-700">and exactly what to fix.</span>
            </h1>
            <p className="mt-5 max-w-xl text-lg leading-relaxed text-ink-600">
              MatchPoint parses your resume, compares it with any job description using an explainable matching engine,
              highlights skill gaps and recommends roles that suit your profile.
            </p>
            <div className="mt-8 flex flex-wrap gap-3">
              <Link to={user ? "/dashboard" : "/register"} className={buttonClass("primary", "lg")}>Get started <ArrowRight className="h-4 w-4" /></Link>
              <a href="#how-it-works" className={buttonClass("outline", "lg")}>How it works</a>
            </div>
            <p className="mt-4 text-xs text-ink-500">Scores are a heuristic measure of fit, not a prediction of hiring outcomes.</p>
          </div>

          <div className="relative">
            <div className="rounded-3xl border border-ink-200 bg-white p-6 shadow-lift">
              <div className="flex items-center justify-between">
                <div><p className="text-xs uppercase tracking-wider text-ink-400">Match analysis</p><p className="mt-1 font-semibold">Backend Engineer (Python)</p></div>
                <span className="rounded-full bg-brand-50 px-3 py-1 text-sm font-semibold text-brand-700">78%</span>
              </div>
              <div className="mt-6 space-y-4">
                {[["Text similarity", 66], ["Skill coverage", 83], ["Experience", 100], ["Education", 100]].map(([l, v]) => (
                  <div key={l as string}>
                    <div className="mb-1 flex justify-between text-sm"><span className="text-ink-600">{l}</span><span className="font-medium tabular-nums">{v}</span></div>
                    <div className="h-2 rounded-full bg-ink-100"><div className="h-2 rounded-full bg-brand-500" style={{ width: `${v}%` }} /></div>
                  </div>
                ))}
              </div>
              <div className="mt-6 grid gap-3 sm:grid-cols-2">
                <div className="rounded-xl bg-ink-50 p-3"><p className="text-xs font-medium text-ink-500">Matched</p><p className="mt-1 text-sm">Python · FastAPI · PostgreSQL · Docker</p></div>
                <div className="rounded-xl bg-rose-50 p-3"><p className="text-xs font-medium text-rose-600">Missing</p><p className="mt-1 text-sm text-rose-900">Kubernetes · Redis</p></div>
              </div>
              <p className="mt-4 text-[11px] text-ink-400">Illustrative example</p>
            </div>
          </div>
        </div>
      </section>

      <section id="features" className="border-t border-ink-100 bg-ink-50/60 py-20">
        <div className="mx-auto max-w-6xl px-4 sm:px-6">
          <h2 className="font-display text-3xl font-bold tracking-tight">Everything you need to tailor your resume</h2>
          <p className="mt-2 max-w-2xl text-ink-600">Built around transparency: every score comes with the reasons behind it.</p>
          <div className="mt-10 grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
            {features.map(({ icon: Icon, title, text }) => (
              <div key={title} className="rounded-2xl border border-ink-200 bg-white p-6 shadow-card">
                <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-brand-50 text-brand-700"><Icon className="h-5 w-5" /></div>
                <h3 className="mt-4 font-semibold">{title}</h3>
                <p className="mt-1.5 text-sm leading-relaxed text-ink-600">{text}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      <section id="how-it-works" className="py-20">
        <div className="mx-auto max-w-6xl px-4 sm:px-6">
          <h2 className="font-display text-3xl font-bold tracking-tight">How it works</h2>
          <ol className="mt-10 grid gap-6 md:grid-cols-4">
            {steps.map(({ icon: Icon, title, text }, i) => (
              <li key={title} className="relative">
                <div className="flex items-center gap-3">
                  <span className="flex h-9 w-9 items-center justify-center rounded-full bg-ink-900 text-sm font-semibold text-white">{i + 1}</span>
                  <Icon className="h-5 w-5 text-brand-600" />
                </div>
                <h3 className="mt-4 font-semibold">{title}</h3>
                <p className="mt-1 text-sm text-ink-600">{text}</p>
              </li>
            ))}
          </ol>
        </div>
      </section>

      <section id="why" className="bg-ink-950 py-20 text-white">
        <div className="mx-auto grid max-w-6xl gap-10 px-4 sm:px-6 lg:grid-cols-2">
          <div>
            <h2 className="font-display text-3xl font-bold tracking-tight">Why AI-assisted matching helps</h2>
            <p className="mt-3 text-ink-300">Keyword checklists miss context; pure "AI scores" hide their reasoning. MatchPoint combines both — meaning and exact skills — and shows its working.</p>
          </div>
          <ul className="grid gap-4 sm:grid-cols-2">
            {[["Context-aware", "Semantic similarity recognises related wording, not only exact keywords."],
              ["Precise skills", "A curated skill dictionary with synonyms (JS ↔ JavaScript, Postgres ↔ PostgreSQL)."],
              ["Explainable", "Each component score and weight is shown, so you know what moved the number."],
              ["Private", "Your resumes are stored privately and are only visible to you."]].map(([t, d]) => (
              <li key={t} className="rounded-2xl border border-white/10 bg-white/5 p-5">
                <p className="font-semibold text-brand-300">{t}</p><p className="mt-1 text-sm text-ink-300">{d}</p>
              </li>
            ))}
          </ul>
        </div>
      </section>

      <footer className="border-t border-ink-100 py-10">
        <div className="mx-auto flex max-w-6xl flex-col items-center justify-between gap-4 px-4 text-sm text-ink-500 sm:flex-row sm:px-6">
          <Logo className="text-base" />
          <p>Resume Screener & Job-Match Recommender · Student project, NIT Patna</p>
          <p>Job listings in this demo are sample data.</p>
        </div>
      </footer>
    </div>
  );
}
