"""StageFlow Radar CLI — fetches, filters, deduplicates, and syncs internships to StageFlow."""
import argparse
import json
import os
from pathlib import Path
from radar.filters import RawJob, is_relevant_job, job_fingerprint
from radar.notifier import notify_discord, write_markdown_report
from radar.sources import fetch_all_sources
from radar.stageflow_client import StageFlowClient

ROOT = Path(__file__).resolve().parent
SEEN_PATH = ROOT / "data" / "seen.json"
REPORT_PATH = ROOT / "VAGAS_RECENTES.md"


def load_dotenv(env_path: Path) -> None:
    if not env_path.exists():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        os.environ.setdefault(key.strip(), val.strip().strip('"').strip("'"))


def load_seen() -> set[str]:
    if not SEEN_PATH.exists():
        return set()
    try:
        return set(json.loads(SEEN_PATH.read_text(encoding="utf-8")))
    except Exception:
        return set()


def save_seen(seen: set[str]) -> None:
    SEEN_PATH.parent.mkdir(parents=True, exist_ok=True)
    SEEN_PATH.write_text(json.dumps(sorted(seen), indent=2) + "\n", encoding="utf-8")


def main() -> None:
    load_dotenv(ROOT / ".env")
    ap = argparse.ArgumentParser(description="StageFlow Radar — automated internship scanner")
    ap.add_argument("--dry-run", action="store_true", help="Do not update seen.json or push to API")
    ap.add_argument("--push-stageflow", action="store_true", help="Push new jobs to StageFlow REST API")
    ap.add_argument("--limit", type=int, default=15, help="Max new jobs to process per run")
    args = ap.parse_args()

    seen = load_seen()
    raw_jobs = fetch_all_sources()

    fresh: list[RawJob] = []
    batch_fingerprints: set[str] = set()
    for job in raw_jobs:
        fp = job_fingerprint(job.company, job.role)
        if job.uid in seen or fp in seen or fp in batch_fingerprints:
            continue
        ok, _ = is_relevant_job(job)
        if ok:
            batch_fingerprints.add(fp)
            fresh.append(job)
            if len(fresh) >= args.limit:
                break

    print(f"[radar] fetched={len(raw_jobs)} matched_new={len(fresh)}")
    for j in fresh:
        print(f"  - [{j.work_mode}] {j.company} | {j.role} ({j.platform})")

    if args.dry_run:
        return

    write_markdown_report(str(REPORT_PATH), fresh)

    if args.push_stageflow and fresh:
        api_url = os.environ.get("STAGEFLOW_API_URL", "").strip()
        email = os.environ.get("STAGEFLOW_EMAIL", "").strip()
        password = os.environ.get("STAGEFLOW_PASSWORD", "").strip()
        if api_url and email and password:
            try:
                client = StageFlowClient(api_url, email, password)
                created = client.push_jobs(fresh)
                print(f"[radar] pushed {created} new job(s) into StageFlow ({api_url})")
            except Exception as exc:
                print(f"[radar] erro ao enviar para o StageFlow ({exc}). Confira STAGEFLOW_EMAIL e STAGEFLOW_PASSWORD no arquivo .env.")
                return
        else:
            print("[radar] skipped StageFlow push (missing STAGEFLOW_API_URL / EMAIL / PASSWORD)")

    webhook = os.environ.get("DISCORD_WEBHOOK_URL", "").strip()
    if webhook and fresh:
        notify_discord(webhook, fresh)
        print(f"[radar] sent Discord notification for {len(fresh)} job(s)")

    if fresh:
        seen.update(j.uid for j in fresh)
        seen.update(job_fingerprint(j.company, j.role) for j in fresh)
        save_seen(seen)


if __name__ == "__main__":
    main()
