import { useEffect, useState } from "react";
import { NavLink, Outlet, useLocation, useNavigate } from "react-router-dom";
import { Bookmark, Briefcase, FileText, History, LayoutDashboard, LogOut, Menu, Settings, Shield, Target, X } from "lucide-react";
import { Logo } from "../components/ui";
import { useAuth } from "../context/AuthContext";
import { cx } from "../utils/format";

const nav = [
  { to: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { to: "/resumes", label: "Resumes", icon: FileText },
  { to: "/match", label: "Match analyzer", icon: Target },
  { to: "/jobs", label: "Job recommendations", icon: Briefcase },
  { to: "/saved", label: "Saved jobs", icon: Bookmark },
  { to: "/history", label: "History", icon: History },
  { to: "/settings", label: "Settings", icon: Settings },
];

export default function AppLayout() {
  const { user, logout } = useAuth();
  const [open, setOpen] = useState(false);
  const loc = useLocation();
  const navigate = useNavigate();
  useEffect(() => setOpen(false), [loc.pathname]);

  const initials = (user?.full_name || "?").split(" ").map((p) => p[0]).slice(0, 2).join("").toUpperCase();
  const items = user?.is_admin ? [...nav, { to: "/admin", label: "Admin", icon: Shield }] : nav;

  const sidebar = (
    <div className="flex h-full flex-col">
      <div className="flex h-16 items-center px-5"><Logo /></div>
      <nav className="flex-1 space-y-0.5 px-3 py-2" aria-label="Main">
        {items.map(({ to, label, icon: Icon }) => (
          <NavLink key={to} to={to}
            className={({ isActive }) => cx("flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition-colors",
              isActive ? "bg-brand-50 text-brand-800" : "text-ink-600 hover:bg-ink-100 hover:text-ink-900")}>
            <Icon className="h-[18px] w-[18px]" />{label}
          </NavLink>
        ))}
      </nav>
      <div className="m-3 rounded-xl border border-ink-200 bg-ink-50 p-3">
        <div className="flex items-center gap-3">
          <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-ink-900 text-xs font-semibold text-white">{initials}</div>
          <div className="min-w-0 flex-1">
            <p className="truncate text-sm font-medium text-ink-900">{user?.full_name}</p>
            <p className="truncate text-xs text-ink-500">{user?.email}</p>
          </div>
          <button onClick={async () => { await logout(); navigate("/login"); }} aria-label="Sign out" title="Sign out"
            className="rounded-md p-1.5 text-ink-500 hover:bg-white hover:text-ink-900"><LogOut className="h-4 w-4" /></button>
        </div>
      </div>
    </div>
  );

  return (
    <div className="min-h-screen">
      <aside className="fixed inset-y-0 left-0 z-30 hidden w-64 border-r border-ink-200 bg-white lg:block">{sidebar}</aside>
      {open && <div className="fixed inset-0 z-40 bg-ink-950/30 lg:hidden" onClick={() => setOpen(false)} />}
      <aside className={cx("fixed inset-y-0 left-0 z-50 w-72 border-r border-ink-200 bg-white transition-transform lg:hidden", open ? "translate-x-0" : "-translate-x-full")}>
        <button className="absolute right-3 top-4 rounded-md p-1.5 text-ink-500 hover:bg-ink-100" onClick={() => setOpen(false)} aria-label="Close menu"><X className="h-5 w-5" /></button>
        {sidebar}
      </aside>
      <div className="lg:pl-64">
        <header className="sticky top-0 z-20 flex h-14 items-center gap-3 border-b border-ink-200 bg-white/90 px-4 backdrop-blur lg:hidden">
          <button onClick={() => setOpen(true)} aria-label="Open menu" className="rounded-md p-1.5 text-ink-600 hover:bg-ink-100"><Menu className="h-5 w-5" /></button>
          <Logo className="text-base" />
        </header>
        <main className="mx-auto max-w-7xl px-4 py-6 sm:px-6 lg:px-8 lg:py-8 animate-fade-in" key={loc.pathname}>
          <Outlet />
        </main>
      </div>
    </div>
  );
}
