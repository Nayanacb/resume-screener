from datetime import date

from ml.preprocessing.profile import (explicit_years, highest_degree_level, months_from_ranges, parse_date_ranges,
                                      required_education, required_experience)
from ml.preprocessing.skills import canonicalize, extract_job_skills, extract_skills, normalize_skill_list
from ml.preprocessing.text import clean_text, is_meaningful, preprocess_for_similarity, tokenize


def test_clean_text_removes_noise():
    t = clean_text("Contact: me@x.com  •  Visit https://site.com\n\n\nHello\tWORLD")
    assert "@" not in t and "http" not in t and "hello world" in t


def test_tokenize_keeps_tech_tokens_and_drops_stopwords():
    toks = tokenize("Experience with C++, C#, Node.js and the REST APIs")
    assert {"c++", "c#", "node.js", "rest", "apis"} <= set(toks)
    assert "the" not in toks and "with" not in toks


def test_empty_inputs():
    assert tokenize("") == [] and extract_skills("") == [] and extract_job_skills("") == {}
    assert preprocess_for_similarity("") == "" and not is_meaningful("  ")


def test_synonyms_normalise():
    assert extract_skills("Skills: JS, Postgres, ML, k8s") == ["JavaScript", "PostgreSQL", "Machine Learning", "Kubernetes"]
    assert canonicalize("reactjs") == "React" and canonicalize("Golang") == "Go"
    assert normalize_skill_list(["python", "Python3", "Some Tool"]) == ["Python", "Some Tool"]


def test_no_false_equivalence_java_vs_javascript():
    assert extract_skills("I know Java.") == ["Java"]
    assert extract_skills("I know JavaScript.") == ["JavaScript"]


def test_ambiguous_words_not_extracted_from_prose():
    assert extract_skills("Let's go to the meeting and update my CV.") == []
    assert "Communication" not in extract_skills("B.Tech in Electronics and Communication Engineering")


def test_job_skill_importance():
    jd = "Requirements:\n- Python and SQL\nNice to have:\n- Docker\nExperience with AWS is a plus."
    assert extract_job_skills(jd) == {"Python": "required", "SQL": "required", "Docker": "preferred", "AWS": "preferred"}


def test_date_ranges_and_overlap_merge():
    today = date(2025, 1, 1)
    r = parse_date_ranges("Jan 2020 - Dec 2020; June 2020 – Present; 03/2018 - 05/2018", today)
    assert len(r) == 3
    assert months_from_ranges(r) == 3 + 61  # Mar-May 2018 + merged Jan 2020..Jan 2025 (inclusive months)


def test_required_experience_and_explicit_years():
    assert required_experience("Need 3+ years of experience in backend") == (3.0, None)
    assert required_experience("2-4 years experience") == (2.0, 4.0)
    assert required_experience("Freshers welcome! Entry-level role") == (0.0, 1.0)
    assert required_experience("Great culture") == (None, None)
    assert explicit_years("I have 5 years of professional experience") == 5.0


def test_education_levels():
    assert highest_degree_level("B.Tech in CSE, M.Tech in AI") == 3
    assert highest_degree_level("no degree here") == 0
    level, fields = required_education("Bachelor's or Master's degree in Computer Science")
    assert level == 2 and "computer science" in fields
