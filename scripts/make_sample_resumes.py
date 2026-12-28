"""Create sample resumes (PDF + DOCX) under docs/samples/ for demos and automated tests.
The people described are fictional."""
from pathlib import Path

import docx
import pymupdf as fitz

OUT = Path(__file__).resolve().parent.parent / "docs" / "samples"

RESUMES = {
    "priya_verma_backend": """Priya Verma
Patna, Bihar | priya.verma@example.com | +91 91234 56789 | github.com/priya-v
SUMMARY
Backend-focused software engineer who enjoys building reliable APIs and data-heavy services.
EDUCATION
National Institute of Technology Patna
B.Tech in Computer Science and Engineering, CGPA: 8.4/10    2019 - 2023
EXPERIENCE
Software Engineer | Arcfield Technologies    Jul 2023 - Present
- Designed and shipped REST APIs in Python (FastAPI) serving 2M requests/day.
- Optimised PostgreSQL queries and added Redis caching, cutting p95 latency by 40%.
- Containerised services with Docker and set up CI/CD with GitHub Actions.
Software Engineering Intern | Lumen Labs    May 2022 - Jul 2022
- Built an internal analytics dashboard with React and Node.js.
PROJECTS
Job Tracker - personal project
- Full-stack app with FastAPI, PostgreSQL and React; deployed on AWS.
Distributed Key-Value Store
- Raft-based replicated store written in Go.
TECHNICAL SKILLS
Languages: Python, Go, JavaScript, SQL
Frameworks: FastAPI, Django, React
Tools: Docker, Git, Linux, Redis, PostgreSQL, AWS
CERTIFICATIONS
- AWS Certified Developer - Associate (2024)
ACHIEVEMENTS
- Winner, Smart India Hackathon 2022
""",
    "rahul_kumar_ml": """Rahul Kumar
rahul.kumar@example.com | +91 99887 76655 | linkedin.com/in/rahul-k
OBJECTIVE
Final-year student seeking machine learning roles.
EDUCATION
Indian Institute of Information Technology Bhagalpur
B.Tech in Electronics and Communication Engineering, CGPA 8.9    2022 - 2026
INTERNSHIPS
Machine Learning Intern, Cortex Data Labs    May 2025 - Jul 2025
- Trained gradient boosting models with scikit-learn and XGBoost for churn prediction.
- Built data pipelines in Pandas and NumPy; improved F1 score by 12%.
PROJECTS
Hindi Sentiment Classifier
- Fine-tuned a transformer with PyTorch and Hugging Face for sentiment analysis (NLP).
Plant Disease Detection
- CNN with TensorFlow and OpenCV achieving 94% accuracy.
SKILLS
Python, PyTorch, TensorFlow, scikit-learn, Pandas, NumPy, SQL, Git, Machine Learning, Deep Learning
CERTIFICATIONS
- Deep Learning Specialization - Coursera
ACHIEVEMENTS
- Kaggle Expert; top 5% in two competitions
""",
}


def make_pdf(text: str, path: Path):
    doc = fitz.open()
    page = doc.new_page()
    y = 50
    for line in text.strip().split("\n"):
        if y > 800:
            page, y = doc.new_page(), 50
        size = 13 if line.isupper() or y == 50 else 10
        page.insert_text((50, y), line.replace("•", "-"), fontsize=size, fontname="helv")
        y += size + 5
    doc.save(path)


def make_docx(text: str, path: Path):
    d = docx.Document()
    for i, line in enumerate(text.strip().split("\n")):
        if i == 0:
            d.add_heading(line, 0)
        elif line.isupper():
            d.add_heading(line.title(), level=2)
        elif line.startswith("- "):
            d.add_paragraph(line[2:], style="List Bullet")
        else:
            d.add_paragraph(line)
    d.save(path)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for name, text in RESUMES.items():
        make_pdf(text, OUT / f"{name}.pdf")
        make_docx(text, OUT / f"{name}.docx")
    # a "scanned" (image-only) PDF for negative tests
    doc = fitz.open()
    page = doc.new_page()
    page.draw_rect(fitz.Rect(50, 50, 300, 300), color=(0, 0, 0), fill=(0.8, 0.8, 0.8))
    doc.save(OUT / "image_only.pdf")
    print("written to", OUT)
