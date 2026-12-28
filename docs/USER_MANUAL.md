# User Manual

## 1. Create an account
1. Open the app and click **Get started**.
2. Enter your full name, e-mail and a password (8+ characters with a letter and a number).
3. Verify your e-mail. If the server has no e-mail provider configured (local development), the page
   says **"Development mode — no e-mail was sent"** and shows a one-time link to verify instead.
4. Sign in.

Forgot your password? Use **Forgot password?** on the sign-in page. The reset link is valid for one
hour and signs you out everywhere once used.

## 2. Upload a resume
1. Go to **Resumes** and drop a PDF or DOCX file (max 5 MB) on the upload area, or click to browse.
2. Optionally give it a title. To upload an improved version of an existing resume, choose
   **"New version of …"** in *Save as* — previous versions are kept.
3. After parsing you're taken to the resume page, which shows the extracted name, contact details,
   education, experience, internships, projects, certifications, achievements and skills grouped by
   category, plus any warnings (e.g. "No education entries detected").

Scanned (image-only) PDFs can't be read because OCR is not supported — export a text-based PDF or DOCX.

## 3. Correct extracted information
Click **Edit** on the resume page. You can change any field, add/remove education, roles, internships
and projects, and add skills (comma separated; synonyms such as "postgres" become "PostgreSQL").
Edits are used in future analyses; the parser's original output is preserved.

The **Preview** tab shows the PDF (DOCX files show the extracted text).

## 4. Analyse a job match
1. Open **Match analyzer** (or **Analyze match** on a resume, or **Compare with my resume** on a job).
2. Choose the resume, paste the job description (at least 15 words), and optionally a title and company.
3. Click **Analyze match**.

The result page shows:
* the **overall score** (0–100) with a qualitative label;
* four component scores — text similarity, skill match, experience, education — with their weights.
  A component shows **n/a** when the job doesn't state that requirement; its weight is then shared by
  the others;
* **Why this score?** — the exact arithmetic and the similarity method used;
* matching, partially matching (related skill on your resume) and missing skills (nice-to-have marked);
* strengths, areas to improve and concrete suggestions;
* a skill-by-skill table with the evidence for each decision.

The score measures similarity; it does not predict whether you'll be hired.

## 5. Job recommendations
**Job recommendations** ranks every job in the catalogue against your latest (or a selected) resume.
Filter by role, location, experience level, employment type, skill and minimum match; sort by relevance,
match % or most recent. Bookmark jobs with the bookmark icon; find them in **Saved jobs**.

Jobs marked **Sample listing** are fictional demonstration data and not real vacancies.

## 6. Dashboard & history
* **Dashboard**: totals, average/best score, saved jobs, a chart of match scores per resume version,
  recent analyses and uploads, and top recommendations.
* **History**: every analysis (open, or delete), all resume versions, and **Compare resume versions** —
  skills added/removed and score changes on job descriptions analysed with both versions.

## 7. Settings
Update your name and profile, change your password (signs you out of all sessions), or permanently
delete your account and all associated data.
