import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { renderAt } from "../test/utils";
import Match, { MatchResultPage } from "../pages/Match";
import { jobApi, matchApi, resumeApi } from "../services/endpoints";

vi.mock("../services/endpoints", () => ({
  authApi: { me: vi.fn() },
  resumeApi: { list: vi.fn() },
  jobApi: { get: vi.fn() },
  matchApi: { analyze: vi.fn(), get: vi.fn() },
}));
const JD = "We need a backend engineer with three years of Python FastAPI PostgreSQL Docker and Kubernetes experience to build services";
const detail = {
  id: 9, resume_id: 3, resume_title: "CV", resume_version: 1, job_posting_id: null, job_title: "Backend Engineer", company: "Acme",
  overall_score: 74.5, semantic_score: 60, skill_score: 80, experience_score: 100, education_score: null, created_at: "2026-01-01T00:00:00Z",
  job_description: JD, method: "tfidf", duration_ms: 20, matched_skills: ["Python", "SQL"], partial_skills: [{ skill: "MySQL", related: "PostgreSQL" }],
  missing_skills: ["Kubernetes"], skill_breakdown: [
    { skill: "Python", status: "matched", importance: "required", matched_with: null },
    { skill: "SQL", status: "matched", importance: "required", matched_with: "PostgreSQL" },
    { skill: "MySQL", status: "partial", importance: "required", matched_with: "PostgreSQL" },
    { skill: "Kubernetes", status: "missing", importance: "required", matched_with: null }],
  strengths: ["Strong skill coverage"], improvements: ["Missing required skills: Kubernetes."], suggestions: ["Add Kubernetes to a project."],
  explanation: ["Overall 75/100 = semantic 60×41% + skills 80×47% + experience 100×12%"], weights: {}, effective_weights: { semantic: 41, skills: 47, experience: 12, education: 0 },
  details: { experience: { required_min_years: 3, candidate_years: 3.5 } }, embedding_similarity: null, tfidf_similarity: 0.1,
};
beforeEach(() => {
  vi.clearAllMocks();
  vi.mocked(resumeApi.list).mockResolvedValue([{ id: 3, title: "CV", version: 1 }] as never);
});

describe("Matching workflow", () => {
  it("blocks too-short job descriptions", async () => {
    renderAt("/match", [{ path: "/match", element: <Match /> }]);
    await userEvent.type(await screen.findByLabelText("Job description"), "too short");
    await userEvent.click(screen.getByRole("button", { name: "Analyze match" }));
    expect(await screen.findByRole("alert")).toHaveTextContent(/at least 15 words/);
    expect(matchApi.analyze).not.toHaveBeenCalled();
  });

  it("submits the selected resume and job description, then shows the result", async () => {
    vi.mocked(matchApi.analyze).mockResolvedValue(detail as never);
    vi.mocked(matchApi.get).mockResolvedValue(detail as never);
    renderAt("/match", [{ path: "/match", element: <Match /> }, { path: "/match/:id", element: <MatchResultPage /> }]);
    await userEvent.type(await screen.findByLabelText("Job description"), JD);
    await userEvent.type(screen.getByLabelText("Job title (optional)"), "Backend Engineer");
    await userEvent.click(screen.getByRole("button", { name: "Analyze match" }));
    await waitFor(() => expect(matchApi.analyze).toHaveBeenCalledWith({ resume_id: 3, job_description: JD, job_title: "Backend Engineer", company: undefined }));
    expect(await screen.findByRole("img", { name: "Match score 75 out of 100" })).toBeInTheDocument();
    expect(screen.getByText("Missing skills (1)")).toBeInTheDocument();
    expect(screen.getByText("Partially matching (1)")).toBeInTheDocument();
    expect(screen.getByText("Add Kubernetes to a project.")).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: /Why this score/ }));
    expect(screen.getByText(/semantic 60×41%/)).toBeInTheDocument();
  });

  it("asks for a resume when none exist", async () => {
    vi.mocked(resumeApi.list).mockResolvedValue([]);
    renderAt("/match", [{ path: "/match", element: <Match /> }]);
    expect(await screen.findByText("Upload a resume first")).toBeInTheDocument();
    expect(jobApi.get).not.toHaveBeenCalled();
  });
});
