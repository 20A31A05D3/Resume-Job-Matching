"""JobMatch: upload a resume and see which jobs fit you best."""
import os
import tempfile
from pathlib import Path

from flask import Flask, flash, jsonify, redirect, render_template, request, url_for

import database
from matcher import rank_jobs, skill_gap_summary
from resume_parser import ALLOWED_EXTENSIONS, extract_contact, extract_skills, extract_text

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-only-change-me")
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024  # 5 MB upload limit

database.init_db()


def _read_resume_from_request():
    """Get resume text from an uploaded file or the pasted-text box."""
    uploaded = request.files.get("resume")
    if uploaded and uploaded.filename:
        ext = Path(uploaded.filename).suffix.lower()
        if ext not in ALLOWED_EXTENSIONS:
            raise ValueError("That file type isn't supported. Upload a PDF, DOCX or TXT file.")
        with tempfile.NamedTemporaryFile(suffix=ext, delete=False) as tmp:
            uploaded.save(tmp.name)
            tmp_path = tmp.name
        try:
            return extract_text(tmp_path)
        finally:
            os.remove(tmp_path)
    return request.form.get("resume_text", "")


@app.route("/")
def index():
    return render_template("index.html", job_count=len(database.get_all_jobs()))


@app.route("/match", methods=["POST"])
def match():
    try:
        resume_text = _read_resume_from_request()
    except ValueError as e:
        flash(str(e))
        return redirect(url_for("index"))
    except Exception:
        flash("We couldn't read that file. Try saving it as PDF again, or paste the text instead.")
        return redirect(url_for("index"))

    if len(resume_text.strip()) < 30:
        flash("Your resume looks empty. Upload a file with text, or paste your resume below.")
        return redirect(url_for("index"))

    results = rank_jobs(resume_text, database.get_all_jobs())
    return render_template(
        "results.html",
        results=results,
        skills=sorted(extract_skills(resume_text)),
        contact=extract_contact(resume_text),
        gaps=skill_gap_summary(results[:5]),
    )


@app.route("/jobs")
def jobs():
    return render_template("jobs.html", jobs=database.get_all_jobs())


@app.route("/jobs/new", methods=["GET", "POST"])
def new_job():
    if request.method == "POST":
        form = request.form
        skills = [s for s in form.get("skills", "").split(",") if s.strip()]
        if not form.get("title") or not form.get("company") or not form.get("description") or not skills:
            flash("Fill in the title, company, description and at least one skill.")
            return render_template("post_job.html", form=form)
        database.add_job({
            "title": form["title"].strip(),
            "company": form["company"].strip(),
            "location": form.get("location", "").strip(),
            "experience": form.get("experience", "").strip(),
            "description": form["description"].strip(),
            "skills": skills,
        })
        flash("Job posted.")
        return redirect(url_for("jobs"))
    return render_template("post_job.html", form={})


# ---------- JSON API (useful for a mobile app or for testing with Postman) ----------

@app.route("/api/match", methods=["POST"])
def api_match():
    data = request.get_json(silent=True) or {}
    resume_text = data.get("resume_text", "")
    if not resume_text.strip():
        return jsonify({"error": "resume_text is required"}), 400
    top_n = int(data.get("top_n", 5))
    results = rank_jobs(resume_text, database.get_all_jobs(), top_n=top_n)
    return jsonify({
        "skills_found": sorted(extract_skills(resume_text)),
        "matches": [{
            "job_id": r.job["id"],
            "title": r.job["title"],
            "company": r.job["company"],
            "score": r.score,
            "skill_score": r.skill_score,
            "text_score": r.text_score,
            "matched_skills": r.matched_skills,
            "missing_skills": r.missing_skills,
        } for r in results],
    })


@app.route("/api/jobs")
def api_jobs():
    return jsonify(database.get_all_jobs())


@app.errorhandler(413)
def too_large(_):
    flash("That file is over 5 MB. Upload a smaller file.")
    return redirect(url_for("index"))


if __name__ == "__main__":
    app.run(debug=True)
