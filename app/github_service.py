import os
import httpx
from datetime import datetime

GITHUB_REPOSITORY = os.getenv("GITHUB_REPOSITORY", "")  # owner/repository
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN", "")

def configured() -> bool:
    return bool(GITHUB_REPOSITORY) and "/" in GITHUB_REPOSITORY and not GITHUB_REPOSITORY.startswith("your-github-username")

def _headers():
    headers = {"Accept": "application/vnd.github+json"}
    if GITHUB_TOKEN:
        headers["Authorization"] = f"Bearer {GITHUB_TOKEN}"
    return headers

async def _get(path: str, params: dict | None = None):
    async with httpx.AsyncClient(timeout=15) as client:
        response = await client.get(f"https://api.github.com/repos/{GITHUB_REPOSITORY}{path}", params=params, headers=_headers())
        response.raise_for_status()
        return response.json()

async def list_commits(limit: int = 10):
    if not configured():
        return {"connected": False, "message": "Set GITHUB_REPOSITORY to enable GitHub commit activity.", "commits": []}
    data = await _get("/commits", {"per_page": min(max(limit, 1), 30)})
    return {
        "connected": True,
        "repository": GITHUB_REPOSITORY,
        "commits": [
            {"sha": item["sha"], "short_sha": item["sha"][:7],
             "message": item["commit"]["message"].splitlines()[0],
             "author": (item.get("author") or {}).get("login") or item["commit"]["author"]["name"],
             "url": item["html_url"], "date": item["commit"]["author"]["date"]}
            for item in data
        ],
    }

async def list_pulls(limit: int = 10):
    if not configured():
        return {"connected": False, "pulls": []}
    data = await _get("/pulls", {"per_page": min(max(limit, 1), 30), "state": "all", "sort": "updated", "direction": "desc"})
    return {"connected": True, "pulls": [
        {"number": p["number"], "title": p["title"], "state": "merged" if p.get("merged_at") else p["state"],
         "author": (p.get("user") or {}).get("login", ""), "url": p["html_url"], "updated_at": p["updated_at"]}
        for p in data]}

async def repo_info():
    if not configured():
        return {"connected": False}
    d = await _get("")
    return {"connected": True, "repository": d["full_name"], "description": d.get("description") or "", "url": d["html_url"],
            "default_branch": d["default_branch"], "stars": d["stargazers_count"], "open_issues": d["open_issues_count"],
            "private": d["private"], "has_token": bool(GITHUB_TOKEN)}

def _dt(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))

async def list_workflow_runs(limit: int = 20):
    """GitHub Actions runs mapped to BugFlow pipeline-run fields."""
    if not configured():
        return []
    data = await _get("/actions/runs", {"per_page": min(max(limit, 1), 50)})
    runs = []
    for r in data.get("workflow_runs", []):
        if r["status"] != "completed":
            status = "running" if r["status"] == "in_progress" else "queued"
        else:
            status = {"success": "success", "cancelled": "cancelled"}.get(r.get("conclusion"), "failure")
        started = _dt(r.get("run_started_at") or r["created_at"])
        duration = int((_dt(r["updated_at"]) - started).total_seconds()) if r["status"] == "completed" else None
        runs.append({"external_id": f"gh-{r['id']}", "name": r.get("name") or "Workflow", "branch": r.get("head_branch") or "",
                     "commit_sha": r.get("head_sha") or "", "status": status, "url": r["html_url"],
                     "duration_seconds": duration, "started_at": started})
    return runs
