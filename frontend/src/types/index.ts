export interface Profile {
  headline: string | null; phone: string | null; location: string | null; bio: string | null;
  desired_role: string | null; linkedin_url: string | null; github_url: string | null;
}
export interface User {
  id: number; email: string; full_name: string; is_verified: boolean; is_admin: boolean;
  created_at: string; profile: Profile | null;
}
export interface AuthFlowResponse {
  message: string; email_sent: boolean; dev_mode: boolean; dev_token: string | null; dev_link: string | null;
}
export interface EducationItem {
  degree: string | null; field: string | null; institution: string | null; year: number | null; score: string | null; level: number;
}
export interface ExperienceItem {
  title: string | null; company: string | null; start: string | null; end: string | null;
  duration_months: number; date_text?: string | null; description: string | null;
}
export interface ProjectItem { name: string; description: string | null; technologies: string[] }
export interface Skill { name: string; category: string; source: string }
export interface ParsedData {
  full_name: string | null; email: string | null; phone: string | null; summary: string | null;
  education: EducationItem[]; experience: ExperienceItem[]; internships: ExperienceItem[]; projects: ProjectItem[];
  certifications: string[]; achievements: string[]; links: string[];
  total_experience_months: number; internship_months: number; highest_degree: string | null;
  is_edited: boolean; edited_at: string | null;
}
export interface ResumeSummary {
  id: number; lineage_id: string; version: number; title: string; original_filename: string; file_type: string;
  file_size: number; status: string; parse_error: string | null; page_count: number | null; parse_ms: number | null;
  created_at: string; updated_at: string; skill_count: number; best_score: number | null; match_count: number;
}
export interface ResumeDetail extends ResumeSummary {
  parsed: ParsedData | null; skills: Skill[]; warnings: string[]; text_preview: string | null;
}
export interface Job {
  id: number; title: string; company: string; location: string; employment_type: string;
  experience_min: number; experience_max: number | null; experience_level: string; summary: string;
  apply_url: string | null; source: string; is_sample: boolean; created_at: string;
  required_skills: string[]; preferred_skills: string[]; is_bookmarked: boolean; match_score: number | null;
}
export interface JobDetail extends Job { description: string }
export interface RecommendedJob extends Job {
  match_score: number; skill_score: number | null; matched_skills: string[]; missing_skills: string[];
}
export interface Recommendations {
  resume_id: number | null; resume_title: string | null; method: string | null; items: RecommendedJob[]; total: number;
}
export interface SkillBreakdown { skill: string; status: "matched" | "partial" | "missing"; importance: "required" | "preferred"; matched_with: string | null }
export interface MatchSummary {
  id: number; resume_id: number; resume_title: string | null; resume_version: number | null; job_posting_id: number | null;
  job_title: string | null; company: string | null; overall_score: number; semantic_score: number;
  skill_score: number | null; experience_score: number | null; education_score: number | null; created_at: string;
}
export interface MatchDetail extends MatchSummary {
  job_description: string; method: string; duration_ms: number | null;
  matched_skills: string[]; partial_skills: { skill: string; related: string }[]; missing_skills: string[];
  skill_breakdown: SkillBreakdown[]; strengths: string[]; improvements: string[]; suggestions: string[];
  explanation: string[]; weights: Record<string, number>; effective_weights: Record<string, number>;
  details: { experience?: Record<string, unknown>; education?: Record<string, unknown> };
  embedding_similarity: number | null; tfidf_similarity: number | null;
}
export interface DashboardSummary {
  full_name: string; total_resumes: number; total_matches: number; average_score: number | null;
  best_score: number | null; saved_jobs: number; latest_resume: { id: number; title: string; version: number; created_at: string } | null;
}
export interface DashboardActivity {
  recent_resumes: { id: number; title: string; version: number; file_type: string; status: string; skill_count: number; created_at: string }[];
  recent_matches: { id: number; job_title: string | null; company: string | null; overall_score: number; resume_title: string | null; resume_version: number | null; created_at: string }[];
  score_trend: { resume_id: number; label: string; created_at: string; average_score: number; best_score: number; matches: number }[];
}
export interface Lineage {
  lineage_id: string; title: string;
  versions: { id: number; version: number; title: string; original_filename: string; created_at: string; skill_count: number; match_count: number; best_score: number | null; status: string }[];
}
export interface Comparison {
  a: CompareSide; b: CompareSide; skills_added: string[]; skills_removed: string[]; skills_common: string[];
  common_jobs: { job_title: string; company: string | null; score_a: number; score_b: number; delta: number }[];
}
export interface CompareSide {
  id: number; title: string; version: number; created_at: string; skill_count: number; average_score: number | null;
  match_count: number; experience_months: number; projects: number; certifications: number;
}
