"""SQLite storage for job posts."""
import json
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent / "jobs.db"
SEED_FILE = Path(__file__).parent / "data" / "jobs.json"


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Create the table and load sample jobs the first time."""
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS jobs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                company TEXT NOT NULL,
                location TEXT,
                experience TEXT,
                description TEXT NOT NULL,
                skills TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        count = conn.execute("SELECT COUNT(*) FROM jobs").fetchone()[0]
        if count == 0:
            jobs = json.loads(SEED_FILE.read_text(encoding="utf-8"))
            for job in jobs:
                add_job(job, conn)


def _row_to_job(row):
    job = dict(row)
    job["skills"] = [s for s in job["skills"].split(",") if s]
    return job


def get_all_jobs():
    with get_connection() as conn:
        rows = conn.execute("SELECT * FROM jobs ORDER BY created_at DESC, id DESC").fetchall()
    return [_row_to_job(r) for r in rows]


def get_job(job_id):
    with get_connection() as conn:
        row = conn.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
    return _row_to_job(row) if row else None


def add_job(job, conn=None):
    """Insert a job dict. Skills are stored as a comma-separated string."""
    own_conn = conn is None
    conn = conn or get_connection()
    try:
        cur = conn.execute(
            "INSERT INTO jobs (title, company, location, experience, description, skills) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (job["title"], job["company"], job.get("location", ""), job.get("experience", ""),
             job["description"], ",".join(s.strip().lower() for s in job["skills"])),
        )
        if own_conn:
            conn.commit()
        return cur.lastrowid
    finally:
        if own_conn:
            conn.close()
