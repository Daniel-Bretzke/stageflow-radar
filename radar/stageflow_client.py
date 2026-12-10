"""Authenticated REST client to push discovered jobs directly into StageFlow API."""
import json
import urllib.request
from .filters import RawJob, job_fingerprint


class StageFlowClient:
    def __init__(self, api_url: str, email: str, password: str):
        self.api_url = api_url.rstrip("/")
        self.email = email
        self.password = password
        self.token: str | None = None

    def _request(self, method: str, path: str, body: dict | None = None) -> dict:
        data = json.dumps(body).encode("utf-8") if body is not None else None
        req = urllib.request.Request(f"{self.api_url}{path}", data=data, method=method)
        req.add_header("User-Agent", "stageflow-radar/1.0")
        if data is not None:
            req.add_header("Content-Type", "application/json")
        if self.token:
            req.add_header("Authorization", f"Bearer {self.token}")
        with urllib.request.urlopen(req, timeout=20) as resp:
            raw = resp.read().decode("utf-8", "ignore")
            return json.loads(raw) if raw else {}

    def login(self) -> None:
        res = self._request("POST", "/auth/login", {"email": self.email, "password": self.password})
        token = res.get("token")
        if not token:
            raise RuntimeError("StageFlow login succeeded without returning a JWT token.")
        self.token = str(token)

    def existing_keys(self) -> tuple[set[str], set[str]]:
        res = self._request("GET", "/applications")
        apps = res.get("applications", [])
        urls = {str(a.get("jobUrl") or "").strip() for a in apps if a.get("jobUrl")}
        fps = {job_fingerprint(str(a.get("company") or ""), str(a.get("role") or "")) for a in apps}
        return urls, fps

    def push_jobs(self, jobs: list[RawJob]) -> int:
        if not self.token:
            self.login()
        already_urls, already_fps = self.existing_keys()
        created = 0
        for job in jobs:
            fp = job_fingerprint(job.company, job.role)
            if (job.job_url and job.job_url in already_urls) or fp in already_fps:
                continue
            payload = {
                "company": job.company,
                "role": job.role,
                "platform": job.platform,
                "workMode": job.work_mode,
                "status": "SALVA",
                "salary": job.salary,
                "jobUrl": job.job_url or None,
                "stack": job.stack,
                "notes": job.notes,
            }
            self._request("POST", "/applications", payload)
            if job.job_url:
                already_urls.add(job.job_url)
            already_fps.add(fp)
            created += 1
        return created
