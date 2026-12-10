"""Markdown report writer and optional Discord Webhook notifier."""
import datetime as dt
import json
import urllib.request
from .filters import RawJob


def write_markdown_report(path: str, jobs: list[RawJob]) -> None:
    now = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    lines = [
        "# StageFlow Radar — Vagas Encontradas",
        "",
        f"Ultima execucao: `{now}` | Novas vagas filtradas: **{len(jobs)}**",
        "",
    ]
    if not jobs:
        lines.append("Nenhuma vaga nova encontrada nesta execucao.")
    else:
        for idx, job in enumerate(jobs, start=1):
            lines.append(f"### {idx}. {job.company} — {job.role}")
            lines.append(f"- **Modalidade:** {job.work_mode} | **Fonte:** {job.platform}")
            lines.append(f"- **Stack:** `{job.stack}`")
            lines.append(f"- **Link:** {job.job_url}")
            lines.append("")

    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines).strip() + "\n")


def notify_discord(webhook_url: str, jobs: list[RawJob]) -> None:
    if not webhook_url or not jobs:
        return
    summary_lines = [f"**StageFlow Radar** encontrou **{len(jobs)}** nova(s) vaga(s):"]
    for job in jobs[:8]:
        summary_lines.append(f"- **{job.company}** ({job.work_mode}) — {job.role}\n  {job.job_url}")
    payload = json.dumps({"content": "\n".join(summary_lines)[:1950]}).encode("utf-8")
    req = urllib.request.Request(webhook_url, data=payload, method="POST")
    req.add_header("Content-Type", "application/json")
    req.add_header("User-Agent", "stageflow-radar/1.0")
    with urllib.request.urlopen(req, timeout=15):
        pass
