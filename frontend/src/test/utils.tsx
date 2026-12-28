import { render } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import type { ReactElement } from "react";
import { ToastProvider } from "../context/ToastContext";
import { AuthProvider } from "../context/AuthContext";

export function renderAt(path: string, routes: { path: string; element: ReactElement }[]) {
  return render(
    <MemoryRouter initialEntries={[path]} future={{ v7_startTransition: true, v7_relativeSplatPath: true }}>
      <ToastProvider>
        <AuthProvider>
          <Routes>
            {routes.map((r) => <Route key={r.path} path={r.path} element={r.element} />)}
            <Route path="*" element={<div>navigated-elsewhere</div>} />
          </Routes>
        </AuthProvider>
      </ToastProvider>
    </MemoryRouter>,
  );
}

export const recJob = (over: Record<string, unknown> = {}) => ({
  id: 1, title: "Backend Engineer", company: "Nimbus Ledger", location: "Bengaluru, India", employment_type: "Full-time",
  experience_min: 2, experience_max: 4, experience_level: "Mid", summary: "Build APIs.", apply_url: null, source: "sample",
  is_sample: true, created_at: "2026-01-01T00:00:00Z", required_skills: ["Python"], preferred_skills: [], is_bookmarked: false,
  match_score: 72, skill_score: 80, matched_skills: ["Python"], missing_skills: ["Kubernetes"], ...over,
});
