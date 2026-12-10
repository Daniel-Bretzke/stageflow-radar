"""Job filtering, scoring, and schedule compatibility rules for StageFlow Radar."""
import re
from dataclasses import dataclass

INTERN_PATTERN = re.compile(r"\b(estagio|estagiario|estagiaria|intern|internship|trainee)\b")
SENIOR_TITLE_PATTERN = re.compile(r"\b(senior|sr\.?|pleno|staff|principal|tech lead|lead|cto|head|founding|gerente|coordenador)\b")

TECH_KEYWORDS = (
    "javascript",
    "typescript",
    "react",
    "node",
    "nodejs",
    "express",
    "python",
    "sql",
    "postgres",
    "postgresql",
    "mysql",
    "java",
    "php",
    "full stack",
    "fullstack",
    "front-end",
    "frontend",
    "back-end",
    "backend",
    "desenvolvedor",
    "desenvolvimento",
    "software",
    "automacao",
    "dados",
    "prisma",
    "git",
)

MORNING_BLOCK_PATTERNS = (
    r"\b0?8[:h]0?0?\s*(as|a|-|ate)\s*1[345]",
    r"\b0?9[:h]0?0?\s*(as|a|-|ate)\s*1[456]",
    r"\bturno\s+da\s+manh[aã]\b",
    r"\bper[ií]odo\s+matutino\b",
)


@dataclass
class RawJob:
    uid: str
    company: str
    role: str
    platform: str
    work_mode: str  # REMOTO | HIBRIDO | PRESENCIAL
    job_url: str
    stack: str
    notes: str
    salary: int | None = None
    raw_text: str = ""


def normalize(text: str) -> str:
    repl = str.maketrans(
        "áàâãäéèêëíìîïóòôõöúùûüçÁÀÂÃÄÉÈÊËÍÌÎÏÓÒÔÕÖÚÙÛÜÇ",
        "aaaaaeeeeiiiiooooouuuucaaaaaeeeeiiiiooooouuuuc",
    )
    return text.translate(repl).lower()


def job_fingerprint(company: str, role: str) -> str:
    """Stable key ignoring punctuation/slashes so cross-posted jobs deduplicate cleanly."""
    c = re.sub(r"[^a-z0-9]+", " ", normalize(company)).strip()
    r = re.sub(r"[^a-z0-9]+", " ", normalize(role)).strip()
    return f"{c}::{r}"


def is_morning_incompatible(text: str) -> bool:
    norm = normalize(text)
    return any(re.search(pat, norm) for pat in MORNING_BLOCK_PATTERNS)


def extract_matched_stack(text: str) -> list[str]:
    norm = normalize(text)
    display_map = {
        "typescript": "TypeScript",
        "javascript": "JavaScript",
        "react": "React",
        "nodejs": "Node.js",
        "node": "Node.js",
        "express": "Express",
        "python": "Python",
        "postgresql": "PostgreSQL",
        "postgres": "PostgreSQL",
        "mysql": "MySQL",
        "sql": "SQL",
        "java": "Java",
        "php": "PHP",
        "prisma": "Prisma",
        "git": "Git",
        "automacao": "Automacao",
    }
    found: list[str] = []
    for key, label in display_map.items():
        if re.search(rf"\b{re.escape(key)}\b", norm) and label not in found:
            found.append(label)
    return found


def is_relevant_job(job: RawJob) -> tuple[bool, str]:
    title_norm = normalize(job.role)
    blob = normalize(f"{job.company} {job.role} {job.stack} {job.raw_text}")

    if SENIOR_TITLE_PATTERN.search(title_norm):
        return False, "senior_role"

    if not INTERN_PATTERN.search(title_norm):
        return False, "not_internship"

    if is_morning_incompatible(blob):
        return False, "morning_schedule_conflict"

    location_ok = (
        job.work_mode == "REMOTO"
        or "curitiba" in blob
        or "remoto" in blob
        or "remote" in blob
        or "home office" in blob
    )
    if not location_ok:
        return False, "location_mismatch"

    if not any(k in blob for k in TECH_KEYWORDS):
        return False, "non_tech"

    return True, "ok"
