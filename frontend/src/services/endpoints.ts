import { api } from "./api";
import type {
  AuthFlowResponse, Comparison, DashboardActivity, DashboardSummary, JobDetail, Job, Lineage, MatchDetail,
  MatchSummary, Recommendations, ResumeDetail, ResumeSummary, User,
} from "../types";

export const authApi = {
  register: (body: { full_name: string; email: string; password: string; confirm_password: string }) =>
    api.post<AuthFlowResponse>("/api/auth/register", body).then((r) => r.data),
  login: (email: string, password: string) =>
    api.post<{ access_token: string; user: User }>("/api/auth/login", { email, password }).then((r) => r.data),
  logout: () => api.post("/api/auth/logout"),
  me: () => api.get<User>("/api/auth/me").then((r) => r.data),
  verifyEmail: (token: string) => api.post<{ message: string }>("/api/auth/verify-email", { token }).then((r) => r.data),
  resendVerification: (email: string) => api.post<AuthFlowResponse>("/api/auth/resend-verification", { email }).then((r) => r.data),
  forgotPassword: (email: string) => api.post<AuthFlowResponse>("/api/auth/forgot-password", { email }).then((r) => r.data),
  resetPassword: (token: string, password: string, confirm_password: string) =>
    api.post<{ message: string }>("/api/auth/reset-password", { token, password, confirm_password }).then((r) => r.data),
};

export const userApi = {
  update: (body: Record<string, string | null>) => api.put<User>("/api/users/me", body).then((r) => r.data),
  changePassword: (body: { current_password: string; new_password: string; confirm_password: string }) =>
    api.post<{ message: string }>("/api/users/me/change-password", body).then((r) => r.data),
  deleteAccount: (password: string) => api.delete("/api/users/me", { data: { password } }).then((r) => r.data),
};

export const resumeApi = {
  list: () => api.get<ResumeSummary[]>("/api/resumes").then((r) => r.data),
  get: (id: number) => api.get<ResumeDetail>(`/api/resumes/${id}`).then((r) => r.data),
  upload: (file: File, opts: { title?: string; replacesId?: number }, onProgress?: (pct: number) => void) => {
    const fd = new FormData();
    fd.append("file", file);
    if (opts.title) fd.append("title", opts.title);
    if (opts.replacesId) fd.append("replaces_id", String(opts.replacesId));
    return api.post<ResumeDetail>("/api/resumes/upload", fd, {
      onUploadProgress: (e) => onProgress?.(e.total ? Math.round((e.loaded / e.total) * 100) : 0),
    }).then((r) => r.data);
  },
  update: (id: number, body: Record<string, unknown>) => api.put<ResumeDetail>(`/api/resumes/${id}`, body).then((r) => r.data),
  remove: (id: number) => api.delete(`/api/resumes/${id}`),
  fileBlob: (id: number) => api.get<Blob>(`/api/resumes/${id}/file`, { responseType: "blob" }).then((r) => r.data),
};

export const matchApi = {
  analyze: (body: { resume_id: number; job_description?: string; job_title?: string; company?: string; job_id?: number }) =>
    api.post<MatchDetail>("/api/matching/analyze", body).then((r) => r.data),
  history: (params?: { resume_id?: number; limit?: number }) =>
    api.get<{ items: MatchSummary[]; total: number }>("/api/matching/history", { params }).then((r) => r.data),
  get: (id: number) => api.get<MatchDetail>(`/api/matching/${id}`).then((r) => r.data),
  remove: (id: number) => api.delete(`/api/matching/${id}`),
};

export interface JobFilters {
  q?: string; location?: string; employment_type?: string; experience_level?: string; skill?: string;
  min_score?: number; sort?: "relevance" | "match" | "recent"; resume_id?: number; limit?: number;
}

const clean = (o: object) => Object.fromEntries(Object.entries(o).filter(([, v]) => v !== "" && v !== undefined && v !== null));

export const jobApi = {
  list: (params: JobFilters & { page?: number; page_size?: number }) =>
    api.get<{ items: Job[]; total: number }>("/api/jobs", { params: clean(params) }).then((r) => r.data),
  recommended: (params: JobFilters) => api.get<Recommendations>("/api/jobs/recommended", { params: clean(params) }).then((r) => r.data),
  filters: () => api.get<{ locations: string[]; employment_types: string[]; experience_levels: string[] }>("/api/jobs/filters").then((r) => r.data),
  get: (id: number) => api.get<JobDetail>(`/api/jobs/${id}`).then((r) => r.data),
  bookmarks: () => api.get<Job[]>("/api/jobs/bookmarks").then((r) => r.data),
  bookmark: (id: number) => api.post(`/api/jobs/${id}/bookmark`),
  unbookmark: (id: number) => api.delete(`/api/jobs/${id}/bookmark`),
};

export const dashboardApi = {
  summary: () => api.get<DashboardSummary>("/api/dashboard/summary").then((r) => r.data),
  activity: () => api.get<DashboardActivity>("/api/dashboard/activity").then((r) => r.data),
};

export const historyApi = {
  lineages: () => api.get<Lineage[]>("/api/history/resumes").then((r) => r.data),
  compare: (a: number, b: number) => api.get<Comparison>("/api/history/compare", { params: { a, b } }).then((r) => r.data),
};

export const adminApi = {
  stats: () => api.get<Record<string, number>>("/api/admin/stats").then((r) => r.data),
  jobs: () => api.get<JobDetail[]>("/api/admin/jobs").then((r) => r.data),
  createJob: (body: Record<string, unknown>) => api.post<JobDetail>("/api/admin/jobs", body).then((r) => r.data),
  deleteJob: (id: number) => api.delete(`/api/admin/jobs/${id}`),
  importSample: () => api.post<{ message: string }>("/api/admin/jobs/import/sample").then((r) => r.data),
};
