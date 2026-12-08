"""Extract text and skills from resumes (PDF, DOCX or TXT)."""
import re
from pathlib import Path

import docx
import pdfplumber

DATA_DIR = Path(__file__).parent / "data"
ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt"}


def load_skill_aliases(path=DATA_DIR / "skills.txt"):
    """Return a dict mapping every alias (and canonical name) to its canonical skill."""
    aliases = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            names = [n.strip().lower() for n in line.split("|") if n.strip()]
            canonical = names[0]
            for name in names:
                aliases[name] = canonical
    return aliases


SKILL_ALIASES = load_skill_aliases()

# Pre-compile one regex per alias. The look-arounds stop "java" matching inside
# "javascript" and "c" matching inside other words, while still allowing
# symbols such as c++, c#, node.js and ci/cd.
_BOUNDARY_BEFORE = r"(?<![a-z0-9+#])"
_BOUNDARY_AFTER = r"(?![a-z0-9+#])"
SKILL_PATTERNS = [
    (re.compile(_BOUNDARY_BEFORE + re.escape(alias) + _BOUNDARY_AFTER), canonical)
    for alias, canonical in sorted(SKILL_ALIASES.items(), key=lambda kv: -len(kv[0]))
]

EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
PHONE_RE = re.compile(r"(?:\+91[\s-]?)?[6-9]\d{4}[\s-]?\d{5}")


def extract_text(file_path):
    """Read the raw text from a resume file."""
    path = Path(file_path)
    ext = path.suffix.lower()
    if ext == ".pdf":
        with pdfplumber.open(path) as pdf:
            return "\n".join(page.extract_text() or "" for page in pdf.pages)
    if ext == ".docx":
        document = docx.Document(path)
        parts = [p.text for p in document.paragraphs]
        for table in document.tables:  # many resumes put skills in tables
            for row in table.rows:
                parts.extend(cell.text for cell in row.cells)
        return "\n".join(parts)
    if ext == ".txt":
        return path.read_text(encoding="utf-8", errors="ignore")
    raise ValueError(f"Unsupported file type: {ext}. Use PDF, DOCX or TXT.")


def clean_text(text):
    """Lowercase and strip characters that are not useful for matching."""
    text = text.lower()
    text = re.sub(r"[^a-z0-9+#./\s-]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def extract_skills(text):
    """Return the set of canonical skills mentioned in the text."""
    cleaned = clean_text(text)
    return {canonical for pattern, canonical in SKILL_PATTERNS if pattern.search(cleaned)}


def normalize_skills(skills):
    """Map a list of skill names (e.g. from a job post) to canonical names."""
    result = set()
    for skill in skills:
        key = skill.strip().lower()
        if key:
            result.add(SKILL_ALIASES.get(key, key))
    return result


def extract_contact(text):
    """Pull out an email and phone number if present."""
    email = EMAIL_RE.search(text)
    phone = PHONE_RE.search(text)
    return {
        "email": email.group(0) if email else None,
        "phone": phone.group(0) if phone else None,
    }
