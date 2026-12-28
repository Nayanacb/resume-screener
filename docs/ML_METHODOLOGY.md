# ML Methodology

This document describes the resume-parsing and matching engine in `ml/` and how it was evaluated.
Nothing here is a trained classifier: the engine is a **transparent hybrid scoring system** built
from pretrained / unsupervised components plus hand-curated knowledge (a skill dictionary).

> The match score is a heuristic similarity measure between 0 and 100. It is **not** a calibrated
> probability of being shortlisted or hired.

## 1. Pipeline overview

```
resume (PDF/DOCX) ──► text extraction (PyMuPDF → pdfplumber fallback / python-docx incl. tables)
                  ──► section detection (header dictionary)  ──► structured fields (regex + rules)
                  ──► skill extraction (curated dictionary, synonyms, context rules)
                                                    │
job description ──► cleaning ──► skill extraction + required/preferred tagging
                ──► experience requirement (regex) ──► education requirement (degree patterns)
                                                    │
                       MatchEngine (ml/scoring/scorer.py)
     semantic  = 0.65·embedding coverage + 0.35·TF-IDF cosine   (TF-IDF only if no model)
     skills    = weighted coverage of job skills (required 1.0, preferred 0.5; partial = ½)
     experience= candidate years vs. required years
     education = degree level & field vs. requirement
     overall   = Σ wᵢ·componentᵢ   (weights sum to 100; N/A components re-normalised)
                                                    │
                     explanation, strengths, improvements, suggestions
```

## 2. Preprocessing (`ml/preprocessing/`)

* **Unicode normalisation** (NFKC), bullet glyphs → `-`, dash/quote normalisation.
* **Noise removal** for similarity: URLs and e-mail addresses are removed; whitespace collapsed.
* **Tokenisation** keeps technical tokens intact (`c++`, `c#`, `node.js`, `ci/cd`) and removes a
  built-in English stop-word list (no downloads needed).
* **Section-wise extraction**: resume lines are grouped under canonical sections
  (summary, education, experience, internships, projects, skills, certifications, achievements)
  using a dictionary of ~90 header variants.

## 3. Skill extraction & normalisation

`ml/preprocessing/skills_taxonomy.py` defines ~190 canonical skills, each with:

* **aliases** (e.g. `JS`, `ECMAScript` → JavaScript; `Postgres`, `psql` → PostgreSQL; `ML` → Machine Learning),
* a **category** (language, framework, database, cloud, ML, concept, soft skill),
* a **family** used only for *partial* matches (e.g. PostgreSQL ~ MySQL are both relational DBs).

Safeguards against false equivalence/false positives:

* Token-boundary regexes, so `Java` never matches inside `JavaScript` and `JS` never matches inside `Node.js`.
* Ambiguous short aliases (`js`, `ml`, `cv`, `rest`, `spring`…) are only trusted inside skill-list
  lines (comma/pipe separated, or labelled "Skills:"), or when written as upper-case acronyms.
  `CV` is never treated as Computer Vision in prose (it usually means résumé).
* Case-sensitive single-word languages (`Go`, `R`, `C`) are only accepted in enumerations
  (e.g. "in Python and Go", "Go, Rust").
* Negative context rules (e.g. "Electronics and **Communication** Engineering" is a degree, not a soft skill).
* **Implications** (`IMPLIES`): demonstrable use of one skill implies another
  (PostgreSQL ⇒ SQL, Django ⇒ Python, PyTorch ⇒ Deep Learning ⇒ Machine Learning). Implied skills
  count as *matched* and the UI shows the evidence ("SQL ↤ PostgreSQL").

Job descriptions are also tagged **required vs. preferred** per sentence: text in a "Nice to have /
Preferred / Bonus" section, after such a marker within a sentence, or in a sentence saying
"X is a plus" is *preferred*; everything else is *required*.

## 4. Similarity components

### 4.1 Semantic similarity (sentence embeddings)

* Model: **`sentence-transformers/all-MiniLM-L6-v2`** (384-dim, ~90 MB, CPU-friendly). Configurable
  through `EMBEDDING_MODEL`; disable with `EMBEDDINGS_ENABLED=false`.
* Both documents are split into paragraph chunks (≤120 words for resumes, ≤60 for JDs) to respect
  the model's input window. For every JD chunk we take the maximum cosine similarity to any resume
  chunk and average these maxima — a **coverage** score: *how much of the job is reflected somewhere
  in the resume*.
* Raw cosine is mapped to 0..1 with `(cos − 0.15) / (0.70 − 0.15)`, clipped.

### 4.2 TF-IDF cosine similarity

* scikit-learn `TfidfVectorizer` (unigrams + bigrams, sublinear TF) fitted on a **background corpus**
  (the 36 bundled job descriptions) plus the two documents, so IDF reflects term distinctiveness
  across typical job text rather than across only two documents.
* Raw cosine is mapped to 0..1 with `(cos − 0.01) / (0.18 − 0.01)`, clipped. These bounds were set
  from measured distributions on the evaluation set: relevant resume/job pairs have median cosine
  ≈ 0.10 (90th percentile ≈ 0.23); non-relevant pairs have 90th percentile ≈ 0.03.

`semantic = 100 × (0.65·emb + 0.35·tfidf)` when the embedding model is available, otherwise
`semantic = 100 × tfidf`. The method actually used is stored with every result and shown in the UI.

### 4.3 Skill score

For each skill in the job description: matched = 1, partial (same family) = 0.5, missing = 0;
required skills weigh 1.0 and preferred skills 0.5. `skills = 100 × earned / total`.

### 4.4 Experience compatibility

* Required years parsed from patterns like "3+ years", "2-4 years of experience"; "fresher/entry level"
  maps to 0–1 years. Stored job postings use their structured min/max.
* Candidate months are computed from parsed date ranges (overlaps merged, inclusive months);
  internships count at 50 %. Falls back to explicit statements ("5 years of experience").
* Score: 100 if candidate ≥ required (85 if > max + 4 years, flagged as possibly over-qualified),
  otherwise `100 × candidate / required`.

### 4.5 Education compatibility

Degree levels: 1 diploma/secondary, 2 bachelor's, 3 master's, 4 doctorate. Meets requirement → 100;
one level below → 55; lower → 20; no degree detected → 40. Field of study: exact family match keeps the
score, a related field −10, an unrelated field −25.

### 4.6 Weighted combination

Default weights (env `MATCH_WEIGHTS`, validated to sum to 100):

| Component | Weight |
|-----------|-------:|
| Semantic similarity | 35 |
| Skill match | 40 |
| Experience | 15 |
| Education | 10 |

If the job states no experience (or education) requirement, or contains no recognised skills, that
component is reported as *not applicable* and its weight is redistributed proportionally across the
remaining components (`effective_weights` in the API). This avoids inflating scores with free 100s.

## 5. Explainability

Each result contains: overall and component scores, raw TF-IDF and embedding similarities, nominal and
effective weights, the skill-by-skill breakdown (status, importance, evidence), a textual explanation
of the arithmetic, strengths, areas to improve and suggestions. Suggestions are generated by rules
that read the actual analysis (missing required skills, partial matches, low text similarity,
experience/education gaps, absence of quantified achievements).

## 6. Recommendation engine

`ml/scoring/recommender.py` scores every active job (after SQL-level filters) with the same engine,
sorts by overall score (ties broken by skill score) and returns the top results. The backend caches
rankings per (resume version, job set) and uses a per-key lock so concurrent identical requests share
one computation.

## 7. Evaluation (`python -m ml.evaluation.evaluate`)

**Dataset** (`ml/evaluation/dataset.json`): 10 synthetic, author-written resume summaries covering
different profiles (backend, frontend, ML, NLP, DevOps, Android, analyst, fresher, embedded, designer)
with graded relevance labels (3 target, 2 adjacent, 1 loosely related, 0 unrelated) against the 36
sample jobs, assigned by role intent **before** running the engine; plus 8 annotated sentences for
skill-extraction precision/recall. This is a small sanity-check set written by the developer, **not a
public benchmark**, and the sample jobs were also written by the developer, so results are optimistic.

**Metrics**: NDCG@5, Precision@5 (relevant = label ≥ 2), MRR (first label-3 job), pairwise accuracy
(fraction of relevant/unrelated pairs ordered correctly); micro precision/recall/F1 for skills.

**Results measured in this repository** (TF-IDF mode; the embedding path has not been evaluated yet):

| System | NDCG@5 | P@5 | MRR | Pairwise acc. |
|--------|-------:|----:|----:|--------------:|
| Hybrid engine | 0.941 | 0.500 | 1.000 | 0.955 |
| TF-IDF only | 0.950 | 0.500 | 1.000 | 0.956 |
| Skills only | 0.926 | 0.480 | 0.950 | 0.960 |

Resume skill extraction: precision 0.967, recall 0.967 (8 sentences). Job skill extraction vs. the
sample jobs' structured skill lists: precision 0.989, recall 0.996.

Interpretation: on this tiny set the hybrid is on par with TF-IDF alone for ranking (P@5 is capped
because most resumes have fewer than five label-≥2 jobs). The hybrid's main value is **explainability**
(skill gaps, experience/education checks) rather than a measured ranking gain. The embedding-based
variant has **not** been evaluated here; run the script on a machine where the model can be
downloaded to measure it, and re-check the `EMB_LOW/EMB_HIGH` calibration.

## 8. Limitations

* No OCR: scanned/image-only PDFs are detected and rejected with a clear message.
* No spaCy NER model is used; names,
  sections and entities use rules and dictionaries, which can miss unusual layouts (multi-column PDFs,
  creative templates, non-English resumes).
* Skills outside the dictionary are not detected automatically (users can add them manually; they are
  then matched by exact name).
* Calibration constants are heuristic; the evaluation set is small and synthetic.
* The engine does not model seniority of skills, recency, or quality of experience.
* Scores must not be used as an automated hiring decision.
