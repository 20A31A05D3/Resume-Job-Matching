import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from matcher import rank_jobs, skill_gap_summary
from resume_parser import extract_contact, extract_skills, normalize_skills


def test_java_is_not_found_inside_javascript():
    assert extract_skills("I know JavaScript and React") == {"javascript", "react"}


def test_aliases_map_to_one_skill():
    skills = extract_skills("Worked with JS, Postgres, k8s and sklearn.")
    assert {"javascript", "postgresql", "kubernetes", "scikit-learn"} <= skills


def test_symbols_in_skill_names():
    assert {"c++", "c#", "node.js", "ci/cd"} <= extract_skills("C++, C#, Node.js, CI/CD pipelines")


def test_normalize_job_skills():
    assert normalize_skills([" Py ", "ReactJS", "Docker"]) == {"python", "react", "docker"}


def test_contact_extraction():
    info = extract_contact("Ravi Kumar | ravi.k@example.com | +91 98765 43210")
    assert info["email"] == "ravi.k@example.com"
    assert info["phone"] is not None


JOBS = [
    {"title": "Python Developer", "description": "Build APIs with Flask and SQL.",
     "skills": ["python", "flask", "sql"]},
    {"title": "Android Developer", "description": "Build mobile apps in Kotlin.",
     "skills": ["android", "kotlin"]},
]


def test_best_match_comes_first():
    results = rank_jobs("Python developer skilled in Flask and SQL", JOBS)
    assert results[0].job["title"] == "Python Developer"
    assert results[0].skill_score == 100.0
    assert results[0].score > results[1].score


def test_missing_skills_are_reported():
    results = rank_jobs("Python and Flask projects", JOBS)
    top = results[0]
    assert top.missing_skills == ["sql"]
    assert skill_gap_summary(results)[0][0] in {"sql", "android", "kotlin"}


def test_empty_resume_returns_nothing():
    assert rank_jobs("   ", JOBS) == []
