import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { recJob, renderAt } from "../test/utils";
import Jobs from "../pages/Jobs";
import Dashboard from "../pages/Dashboard";
import { dashboardApi, jobApi, resumeApi } from "../services/endpoints";

vi.mock("../services/endpoints", () => ({
  authApi: { me: vi.fn() },
  resumeApi: { list: vi.fn() },
  jobApi: { recommended: vi.fn(), filters: vi.fn(), bookmark: vi.fn(), unbookmark: vi.fn() },
  dashboardApi: { summary: vi.fn(), activity: vi.fn() },
}));

beforeEach(() => {
  vi.clearAllMocks();
  vi.mocked(resumeApi.list).mockResolvedValue([{ id: 3, title: "CV", version: 1 }] as never);
  vi.mocked(jobApi.filters).mockResolvedValue({ locations: ["Patna, India", "Remote"], employment_types: ["Full-time", "Internship"], experience_levels: ["Entry", "Mid"] });
  vi.mocked(jobApi.recommended).mockResolvedValue({ resume_id: 3, resume_title: "CV", method: "tfidf", total: 2,
    items: [recJob(), recJob({ id: 2, title: "ML Intern", employment_type: "Internship", match_score: 40 })] } as never);
});

describe("Recommendation filters", () => {
  it("renders ranked jobs and sends filters to the API", async () => {
    renderAt("/jobs", [{ path: "/jobs", element: <Jobs /> }]);
    expect(await screen.findByText("Backend Engineer")).toBeInTheDocument();
    expect(screen.getByText("ML Intern")).toBeInTheDocument();
    expect(screen.getAllByText("Sample listing").length).toBe(2);

    await userEvent.selectOptions(screen.getByLabelText("Employment type"), "Internship");
    await waitFor(() => expect(jobApi.recommended).toHaveBeenLastCalledWith(expect.objectContaining({ employment_type: "Internship" })));
    await userEvent.selectOptions(screen.getByLabelText("Location"), "Remote");
    await userEvent.selectOptions(screen.getByLabelText("Sort by"), "match");
    await waitFor(() => expect(jobApi.recommended).toHaveBeenLastCalledWith(expect.objectContaining({ location: "Remote", sort: "match", employment_type: "Internship" })));
  });

  it("bookmarks a job optimistically", async () => {
    vi.mocked(jobApi.bookmark).mockResolvedValue({} as never);
    renderAt("/jobs", [{ path: "/jobs", element: <Jobs /> }]);
    const btn = await screen.findByRole("button", { name: "Save Backend Engineer" });
    await userEvent.click(btn);
    expect(jobApi.bookmark).toHaveBeenCalledWith(1);
    expect(await screen.findByRole("button", { name: "Remove Backend Engineer from saved jobs" })).toHaveAttribute("aria-pressed", "true");
  });

  it("shows an empty state when filters match nothing", async () => {
    vi.mocked(jobApi.recommended).mockResolvedValue({ resume_id: 3, resume_title: "CV", method: null, total: 0, items: [] });
    renderAt("/jobs", [{ path: "/jobs", element: <Jobs /> }]);
    expect(await screen.findByText("No jobs match these filters")).toBeInTheDocument();
  });
});

describe("Dashboard", () => {
  it("renders real summary data, activity and recommendations", async () => {
    vi.mocked(dashboardApi.summary).mockResolvedValue({ full_name: "Riya Singh", total_resumes: 2, total_matches: 5, average_score: 61.4, best_score: 80,
      saved_jobs: 3, latest_resume: { id: 3, title: "CV", version: 2, created_at: "2026-01-01T00:00:00Z" } });
    vi.mocked(dashboardApi.activity).mockResolvedValue({
      recent_resumes: [{ id: 3, title: "CV", version: 2, file_type: "pdf", status: "parsed", skill_count: 12, created_at: "2026-01-01T00:00:00Z" }],
      recent_matches: [{ id: 7, job_title: "Data Analyst", company: "Saffron", overall_score: 66, resume_title: "CV", resume_version: 2, created_at: "2026-01-01T00:00:00Z" }],
      score_trend: [{ resume_id: 3, label: "CV v2", created_at: "2026-01-01T00:00:00Z", average_score: 61, best_score: 80, matches: 5 }],
    });
    renderAt("/dashboard", [{ path: "/dashboard", element: <Dashboard /> }]);
    expect(await screen.findByText("Welcome back, Riya")).toBeInTheDocument();
    const stats = screen.getByTestId("stats");
    expect(stats).toHaveTextContent("2"); expect(stats).toHaveTextContent("61%"); expect(stats).toHaveTextContent("Best: 80%");
    expect(await screen.findByText("Data Analyst")).toBeInTheDocument();
    expect(screen.getByText("Backend Engineer")).toBeInTheDocument();
  });

  it("shows empty states for a new user", async () => {
    vi.mocked(dashboardApi.summary).mockResolvedValue({ full_name: "New User", total_resumes: 0, total_matches: 0, average_score: null, best_score: null, saved_jobs: 0, latest_resume: null });
    vi.mocked(dashboardApi.activity).mockResolvedValue({ recent_resumes: [], recent_matches: [], score_trend: [] });
    vi.mocked(jobApi.recommended).mockResolvedValue({ resume_id: null, resume_title: null, method: null, total: 0, items: [] });
    renderAt("/dashboard", [{ path: "/dashboard", element: <Dashboard /> }]);
    expect(await screen.findByText("No trend yet")).toBeInTheDocument();
    expect(screen.getByText("No analyses yet")).toBeInTheDocument();
    expect(screen.getByText("No recommendations yet")).toBeInTheDocument();
  });
});
