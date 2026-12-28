import { Link, Route, Routes } from "react-router-dom";
import AppLayout from "./layouts/AppLayout";
import { GuestRoute, ProtectedRoute } from "./components/ProtectedRoute";
import Landing from "./pages/Landing";
import { ForgotPassword, Login, Register, ResetPassword, VerifyEmail } from "./pages/Auth";
import Dashboard from "./pages/Dashboard";
import Resumes from "./pages/Resumes";
import ResumeDetail from "./pages/ResumeDetail";
import Match, { MatchResultPage } from "./pages/Match";
import Jobs, { JobDetailPage, SavedJobs } from "./pages/Jobs";
import History from "./pages/History";
import Settings from "./pages/Settings";
import Admin from "./pages/Admin";
import { buttonClass } from "./components/ui";

function NotFound() {
  return (
    <div className="flex min-h-[60vh] flex-col items-center justify-center text-center">
      <p className="font-display text-6xl font-bold text-ink-200">404</p>
      <p className="mt-2 text-ink-600">This page doesn't exist.</p>
      <Link to="/" className={buttonClass("primary", "md", "mt-6")}>Go home</Link>
    </div>
  );
}

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<Landing />} />
      <Route element={<GuestRoute />}>
        <Route path="/login" element={<Login />} />
        <Route path="/register" element={<Register />} />
        <Route path="/forgot-password" element={<ForgotPassword />} />
      </Route>
      <Route path="/verify-email" element={<VerifyEmail />} />
      <Route path="/reset-password" element={<ResetPassword />} />
      <Route element={<ProtectedRoute />}>
        <Route element={<AppLayout />}>
          <Route path="/dashboard" element={<Dashboard />} />
          <Route path="/resumes" element={<Resumes />} />
          <Route path="/resumes/:id" element={<ResumeDetail />} />
          <Route path="/match" element={<Match />} />
          <Route path="/match/:id" element={<MatchResultPage />} />
          <Route path="/jobs" element={<Jobs />} />
          <Route path="/jobs/:id" element={<JobDetailPage />} />
          <Route path="/saved" element={<SavedJobs />} />
          <Route path="/history" element={<History />} />
          <Route path="/settings" element={<Settings />} />
          <Route element={<ProtectedRoute admin />}>
            <Route path="/admin" element={<Admin />} />
          </Route>
          <Route path="*" element={<NotFound />} />
        </Route>
      </Route>
    </Routes>
  );
}
