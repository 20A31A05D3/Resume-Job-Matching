"""Rank jobs against a resume using skill overlap + TF-IDF text similarity."""
from dataclasses import dataclass, field

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from resume_parser import clean_text, extract_skills, normalize_skills

# Skills matter most to recruiters, so they carry more weight.
SKILL_WEIGHT = 0.7
TEXT_WEIGHT = 0.3


@dataclass
class MatchResult:
    job: dict
    score: float            # 0-100 final score
    skill_score: float      # 0-100 share of required skills you have
    text_score: float       # 0-100 description similarity
    matched_skills: list = field(default_factory=list)
    missing_skills: list = field(default_factory=list)


def _job_document(job):
    """Combine the fields of a job into one text for TF-IDF."""
    return " ".join([job["title"], job["description"], " ".join(job["skills"])])


def rank_jobs(resume_text, jobs, top_n=10):
    """Return the top_n jobs sorted by match score (highest first)."""
    if not jobs or not resume_text.strip():
        return []

    resume_skills = extract_skills(resume_text)

    documents = [clean_text(resume_text)] + [clean_text(_job_document(j)) for j in jobs]
    vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), sublinear_tf=True)
    matrix = vectorizer.fit_transform(documents)
    similarities = cosine_similarity(matrix[0], matrix[1:]).flatten()

    results = []
    for job, similarity in zip(jobs, similarities):
        required = normalize_skills(job["skills"])
        matched = resume_skills & required
        missing = required - resume_skills
        skill_score = len(matched) / len(required) if required else 0.0
        score = SKILL_WEIGHT * skill_score + TEXT_WEIGHT * float(similarity)

        results.append(MatchResult(
            job=job,
            score=round(score * 100, 1),
            skill_score=round(skill_score * 100, 1),
            text_score=round(float(similarity) * 100, 1),
            matched_skills=sorted(matched),
            missing_skills=sorted(missing),
        ))

    results.sort(key=lambda r: r.score, reverse=True)
    return results[:top_n]


def skill_gap_summary(results, limit=5):
    """Skills that appear most often in the 'missing' lists of your top matches."""
    counts = {}
    for r in results:
        for skill in r.missing_skills:
            counts[skill] = counts.get(skill, 0) + 1
    return sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[:limit]
