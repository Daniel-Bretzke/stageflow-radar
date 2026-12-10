"""Public API job fetchers (GitHub BR tech job boards + Remotive public API)."""
import json
import os
import re
import urllib.parse
import urllib.request
from .filters import RawJob, extract_matched_stack, normalize

GITHUB_JOB_REPOS = (
    ("backend-br/vagas", "GitHub (backend-br)"),
    ("frontendbr/vagas", "GitHub (frontendbr)"),
    ("react-brasil/vagas", "GitHub (react-brasil)"),
    ("pydevbr/vagas", "GitHub (pydevbr)"),
    ("datascience-br/vagas", "GitHub (datascience-br)"),
    ("velrino/jobs", "GitHub (velrino)"),
    ("soujava/vagas-java", "GitHub (soujava)"),
    ("qa-brasil/vagas", "GitHub (qa-brasil)"),
)


def _get_json(url: str, headers: dict[str, str] | None = None, timeout: int = 20):
    req = urllib.request.Request(url)
    req.add_header("User-Agent", "stageflow-radar/1.0")
    if headers:
        for k, v in headers.items():
            req.add_header(k, v)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8", "ignore"))


def _infer_work_mode(text: str) -> str:
    norm = normalize(text)
    if "remoto" in norm or "remote" in norm or "home office" in norm:
        return "REMOTO"
    if "hibrido" in norm or "hybrid" in norm:
        return "HIBRIDO"
    return "PRESENCIAL"


def _parse_github_title(title: str) -> tuple[str, str]:
    """Extract (company, role) from common BR GitHub job title formats like '[Remoto] Estagio Dev @ Empresa'."""
    cleaned = re.sub(r"^\[[^\]]+\]\s*", "", title).strip()
    for sep in (" @ ", " na ", " no ", " - ", " | "):
        if sep in cleaned:
            left, right = cleaned.split(sep, 1)
            if len(right.strip()) >= 2 and len(left.strip()) >= 3:
                return right.strip()[:90], left.strip()[:115]
    return "Empresa (GitHub)", cleaned[:115] or title[:115]


def fetch_github_br_jobs(per_repo: int = 25) -> list[RawJob]:
    token = os.environ.get("GITHUB_TOKEN", "").strip()
    headers = {"Accept": "application/vnd.github+json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"

    results: list[RawJob] = []
    for repo, platform in GITHUB_JOB_REPOS:
        url = f"https://api.github.com/repos/{repo}/issues?state=open&per_page={per_repo}&sort=created&direction=desc"
        try:
            issues = _get_json(url, headers=headers)
        except Exception as exc:
            print(f"[radar] warn: failed to fetch {repo}: {exc}")
            continue

        if not isinstance(issues, list):
            continue

        for item in issues:
            if "pull_request" in item:
                continue
            title = str(item.get("title") or "").strip()
            body = str(item.get("body") or "")
            labels = " ".join(str(lbl.get("name", "")) for lbl in item.get("labels", []))
            raw_text = f"{title}\n{labels}\n{body[:2500]}"
            company, role = _parse_github_title(title)
            matched = extract_matched_stack(raw_text)
            results.append(
                RawJob(
                    uid=f"gh:{repo}:{item.get('number')}",
                    company=company,
                    role=role,
                    platform=platform,
                    work_mode=_infer_work_mode(raw_text),
                    job_url=str(item.get("html_url") or ""),
                    stack=", ".join(matched[:6]) if matched else "Desenvolvimento Web",
                    notes=f"[RADAR] Coletada automaticamente de {repo} (#{item.get('number')}).",
                    raw_text=raw_text,
                )
            )
    return results


def fetch_remotive_jobs(limit: int = 25) -> list[RawJob]:
    url = "https://remotive.com/api/remote-jobs?category=software-dev&search=intern"
    try:
        data = _get_json(url)
    except Exception as exc:
        print(f"[radar] warn: failed to fetch Remotive: {exc}")
        return []

    results: list[RawJob] = []
    for item in data.get("jobs", [])[:limit]:
        title = str(item.get("title") or "").strip()
        company = str(item.get("company_name") or "Remote Co").strip()
        loc = str(item.get("candidate_required_location") or "")
        loc_norm = normalize(loc)
        # Keep worldwide / LATAM / Americas / Brazil remote roles
        if loc and not any(k in loc_norm for k in ("worldwide", "anywhere", "latam", "america", "brazil", "brasil")):
            continue
        tags = ", ".join(item.get("tags", [])[:6])
        raw_text = f"{title} {company} {loc} {tags}"
        matched = extract_matched_stack(raw_text)
        results.append(
            RawJob(
                uid=f"remotive:{item.get('id')}",
                company=company[:90],
                role=title[:115],
                platform="Remotive",
                work_mode="REMOTO",
                job_url=str(item.get("url") or ""),
                stack=", ".join(matched[:6]) if matched else (tags or "Software Dev"),
                notes=f"[RADAR] Vaga remota internacional ({loc or 'Worldwide'}). Ideal para Ingles Avancado.",
                raw_text=raw_text,
            )
        )
    return results


def fetch_all_sources() -> list[RawJob]:
    return fetch_github_br_jobs() + fetch_remotive_jobs()
