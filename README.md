# JobMatch: Resume-to-Job Matching Portal

Upload a resume (PDF, DOCX or TXT) and JobMatch ranks open jobs by how well they fit,
shows which required skills you already have, and tells you which skills to learn next.
Employers can post jobs, and a JSON API exposes the matching engine.

## Features
- Resume parsing for PDF (pdfplumber), DOCX (python-docx, including tables) and TXT
- Skill extraction with an alias dictionary (`js` → javascript, `k8s` → kubernetes) and
  word-boundary rules so "Java" isn't found inside "JavaScript"
- Hybrid ranking: 70% skill overlap + 30% TF-IDF cosine similarity of resume vs job description
- Skill-gap report across your top matches
- Job posting form backed by SQLite
- REST API: `POST /api/match`, `GET /api/jobs`
- Unit tests with pytest

## How the score works
```
skill_score = matched required skills / total required skills
text_score  = cosine_similarity(TF-IDF(resume), TF-IDF(job title + description + skills))
final_score = 0.7 * skill_score + 0.3 * text_score
```
Weights are in `matcher.py` (`SKILL_WEIGHT`, `TEXT_WEIGHT`).

## Project structure
```
app.py             Flask routes (web pages + JSON API)
matcher.py         Ranking logic (TF-IDF + skill overlap)
resume_parser.py   Text extraction, skill and contact extraction
database.py        SQLite storage, seeds sample jobs on first run
data/skills.txt    Skill dictionary with aliases (edit to add skills)
data/jobs.json     Sample jobs loaded into the database
templates/, static/  HTML and CSS
tests/             pytest unit tests
```

## Run it locally
```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
python app.py
```
Open http://127.0.0.1:5000 and try `sample_resume.txt`.

Run the tests:
```bash
pytest -q
```

Try the API:
```bash
curl -X POST http://127.0.0.1:5000/api/match \
  -H "Content-Type: application/json" \
  -d '{"resume_text": "Python, Flask, SQL, Docker", "top_n": 3}'
```

## Deploy (Render free tier)
1. Push to GitHub.
2. New Web Service on Render, connect the repo.
3. Build command: `pip install -r requirements.txt`
4. Start command: `gunicorn app:app`
5. Add an environment variable `SECRET_KEY` with a random value.

## Ideas to extend
- Replace TF-IDF with sentence embeddings (`sentence-transformers`, model `all-MiniLM-L6-v2`) for semantic matching
- User accounts (Flask-Login) so candidates can save matches and apply
- Recruiter view: rank candidates for a job (the same engine, reversed)
- Pull real job listings from a public jobs API
- Dockerfile + GitHub Actions to run tests on every push
