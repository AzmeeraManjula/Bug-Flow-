import csv, hmac, io, os, random
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta, timezone
from fastapi import APIRouter, Depends, Header, HTTPException, Response
from sqlalchemy.orm import Session
from .database import get_db
from .models import User, Project, Sprint, Issue, Comment, PipelineRun, utcnow
from .schemas import (CommentIn, SprintIn, AssignIn, RoleIn, RunIn, IssueOut, STATUSES, ROLES)
from .auth import current_user, require_roles
from . import github_service as gh

router = APIRouter(prefix="/api")
DONE = {"Resolved", "Closed"}
MANAGERS = ("ADMIN", "MANAGER")

def weight(i: Issue) -> int:
    """Unestimated issues count as 1 point."""
    return i.story_points if i.story_points and i.story_points > 0 else 1

def month_key(dt):
    return dt.strftime("%Y-%m") if dt else "Unknown"

def issue_out(i: Issue):
    return IssueOut.model_validate(i).model_dump()

# ---------------------------------------------------------------- comments
@router.get("/issues/{issue_id}/comments")
def list_comments(issue_id: int, db: Session = Depends(get_db)):
    if not db.get(Issue, issue_id):
        raise HTTPException(404, "Issue not found")
    rows = db.query(Comment).filter(Comment.issue_id == issue_id).order_by(Comment.created_at).all()
    return [{"id": c.id, "author": c.author, "body": c.body, "created_at": c.created_at} for c in rows]

@router.post("/issues/{issue_id}/comments")
def add_comment(issue_id: int, payload: CommentIn, db: Session = Depends(get_db), username: str = Depends(current_user)):
    if not db.get(Issue, issue_id):
        raise HTTPException(404, "Issue not found")
    c = Comment(issue_id=issue_id, author=username, body=payload.body.strip())
    db.add(c); db.commit(); db.refresh(c)
    return {"id": c.id, "author": c.author, "body": c.body, "created_at": c.created_at}

@router.delete("/issues/{issue_id}/github-commit")
def unlink_commit(issue_id: int, db: Session = Depends(get_db), username: str = Depends(current_user)):
    issue = db.get(Issue, issue_id)
    if not issue:
        raise HTTPException(404, "Issue not found")
    issue.github_commit = ""
    db.commit()
    return {"message": "Commit unlinked"}

# ---------------------------------------------------------------- projects
@router.patch("/projects/{project_id}")
def update_project(project_id: int, payload: dict, db: Session = Depends(get_db), username: str = Depends(current_user)):
    p = db.get(Project, project_id)
    if not p:
        raise HTTPException(404, "Project not found")
    name = (payload.get("name") or p.name).strip()
    if name != p.name and db.query(Project).filter(Project.name == name).first():
        raise HTTPException(409, "Project already exists")
    p.name = name
    p.description = payload.get("description", p.description)
    db.commit()
    return {"id": p.id, "name": p.name, "description": p.description}

@router.delete("/projects/{project_id}")
def delete_project(project_id: int, db: Session = Depends(get_db), username: str = Depends(require_roles(*MANAGERS))):
    p = db.get(Project, project_id)
    if not p:
        raise HTTPException(404, "Project not found")
    if db.query(Issue).filter(Issue.project_id == p.id).count():
        raise HTTPException(409, "Project still has issues; move or delete them first")
    db.query(Sprint).filter(Sprint.project_id == p.id).update({Sprint.project_id: None})
    db.delete(p); db.commit()
    return {"message": "Project deleted"}

# ---------------------------------------------------------------- backlog
@router.get("/backlog")
def backlog(project_id: int | None = None, db: Session = Depends(get_db)):
    q = db.query(Issue).filter(Issue.sprint_id.is_(None), Issue.status.notin_(DONE))
    if project_id:
        q = q.filter(Issue.project_id == project_id)
    rows = q.order_by(Issue.priority, Issue.created_at).all()
    return [issue_out(i) for i in rows]

@router.post("/backlog/assign")
def assign_to_sprint(payload: AssignIn, db: Session = Depends(get_db), username: str = Depends(current_user)):
    sprint = None
    if payload.sprint_id is not None:
        sprint = db.get(Sprint, payload.sprint_id)
        if not sprint:
            raise HTTPException(404, "Sprint not found")
        if sprint.status == "Completed":
            raise HTTPException(409, "Cannot add issues to a completed sprint")
    issues = db.query(Issue).filter(Issue.id.in_(payload.issue_ids)).all()
    for i in issues:
        i.sprint_id = payload.sprint_id
    db.commit()
    return {"updated": len(issues), "sprint_id": payload.sprint_id}

# ---------------------------------------------------------------- sprints
def sprint_stats(s: Sprint, issues: list[Issue]):
    done = [i for i in issues if i.status in DONE]
    return {"id": s.id, "name": s.name, "goal": s.goal, "status": s.status, "project_id": s.project_id,
            "start_date": s.start_date, "end_date": s.end_date,
            "total_issues": len(issues), "done_issues": len(done),
            "total_points": sum(weight(i) for i in issues), "done_points": sum(weight(i) for i in done),
            "progress": round(len(done) / len(issues) * 100) if issues else 0}

def _check_dates(start, end):
    if start and end and end < start:
        raise HTTPException(422, "End date must be on or after the start date")

@router.get("/sprints")
def list_sprints(db: Session = Depends(get_db)):
    by_sprint = defaultdict(list)
    for i in db.query(Issue).filter(Issue.sprint_id.isnot(None)).all():
        by_sprint[i.sprint_id].append(i)
    order = {"Active": 0, "Planned": 1, "Completed": 2}
    sprints = db.query(Sprint).all()
    sprints.sort(key=lambda s: (order.get(s.status, 3), -(s.start_date.toordinal() if s.start_date else 0), -s.id))
    return [sprint_stats(s, by_sprint[s.id]) for s in sprints]

@router.post("/sprints")
def create_sprint(payload: SprintIn, db: Session = Depends(get_db), username: str = Depends(require_roles(*MANAGERS))):
    _check_dates(payload.start_date, payload.end_date)
    s = Sprint(**payload.model_dump())
    db.add(s); db.commit(); db.refresh(s)
    return sprint_stats(s, [])

@router.patch("/sprints/{sprint_id}")
def update_sprint(sprint_id: int, payload: SprintIn, db: Session = Depends(get_db), username: str = Depends(require_roles(*MANAGERS))):
    s = db.get(Sprint, sprint_id)
    if not s:
        raise HTTPException(404, "Sprint not found")
    _check_dates(payload.start_date, payload.end_date)
    for k, v in payload.model_dump().items():
        setattr(s, k, v)
    db.commit()
    return sprint_stats(s, db.query(Issue).filter(Issue.sprint_id == s.id).all())

@router.delete("/sprints/{sprint_id}")
def delete_sprint(sprint_id: int, db: Session = Depends(get_db), username: str = Depends(require_roles(*MANAGERS))):
    s = db.get(Sprint, sprint_id)
    if not s:
        raise HTTPException(404, "Sprint not found")
    db.query(Issue).filter(Issue.sprint_id == s.id).update({Issue.sprint_id: None})
    db.delete(s); db.commit()
    return {"message": "Sprint deleted; its issues returned to the backlog"}

@router.post("/sprints/{sprint_id}/start")
def start_sprint(sprint_id: int, db: Session = Depends(get_db), username: str = Depends(require_roles(*MANAGERS))):
    s = db.get(Sprint, sprint_id)
    if not s:
        raise HTTPException(404, "Sprint not found")
    if s.status != "Planned":
        raise HTTPException(409, f"Only a planned sprint can be started (this one is {s.status})")
    if db.query(Sprint).filter(Sprint.status == "Active", Sprint.project_id == s.project_id).first():
        raise HTTPException(409, "Another sprint is already active; complete it first")
    s.status = "Active"
    s.start_date = s.start_date or date.today()
    s.end_date = s.end_date or s.start_date + timedelta(days=13)
    db.commit()
    return {"message": "Sprint started"}

@router.post("/sprints/{sprint_id}/complete")
def complete_sprint(sprint_id: int, db: Session = Depends(get_db), username: str = Depends(require_roles(*MANAGERS))):
    s = db.get(Sprint, sprint_id)
    if not s:
        raise HTTPException(404, "Sprint not found")
    if s.status != "Active":
        raise HTTPException(409, "Only an active sprint can be completed")
    moved = 0
    for i in db.query(Issue).filter(Issue.sprint_id == s.id, Issue.status.notin_(DONE)).all():
        i.sprint_id = None; moved += 1
    s.status = "Completed"
    db.commit()
    return {"message": f"Sprint completed; {moved} unfinished issue(s) returned to the backlog", "returned_to_backlog": moved}

def burndown(s: Sprint, issues: list[Issue]):
    start = s.start_date or s.created_at.date()
    end = s.end_date or start + timedelta(days=13)
    days = min((end - start).days, 90)
    total = sum(weight(i) for i in issues)
    today = date.today()
    labels, ideal, actual = [], [], []
    for n in range(days + 1):
        d = start + timedelta(days=n)
        labels.append(d.isoformat())
        ideal.append(round(total * (1 - n / days), 1) if days else 0)
        if d <= today:
            finished = sum(weight(i) for i in issues if i.resolved_at and i.resolved_at.date() <= d)
            actual.append(total - finished)
        else:
            actual.append(None)
    return {"labels": labels, "ideal": ideal, "actual": actual, "total_points": total}

@router.get("/sprints/{sprint_id}/board")
def sprint_board(sprint_id: int, db: Session = Depends(get_db)):
    s = db.get(Sprint, sprint_id)
    if not s:
        raise HTTPException(404, "Sprint not found")
    issues = db.query(Issue).filter(Issue.sprint_id == s.id).order_by(Issue.priority, Issue.id).all()
    return {"sprint": sprint_stats(s, issues), "columns": {st: [issue_out(i) for i in issues if i.status == st] for st in STATUSES},
            "burndown": burndown(s, issues)}

# ---------------------------------------------------------------- team
@router.get("/team")
def team(db: Session = Depends(get_db)):
    issues = db.query(Issue).all()
    stats = defaultdict(lambda: {"open": 0, "resolved": 0, "points": 0, "reported": 0})
    for i in issues:
        if i.assignee:
            key = stats[i.assignee]
            if i.status in DONE: key["resolved"] += 1
            else: key["open"] += 1; key["points"] += weight(i)
        if i.reporter:
            stats[i.reporter]["reported"] += 1
    users = db.query(User).order_by(User.username).all()
    out, seen = [], set()
    for u in users:
        seen.add(u.username)
        out.append({"id": u.id, "username": u.username, "email": u.email, "role": u.role, "has_account": True, "joined": u.created_at, **stats[u.username]})
    for name in sorted(set(stats) - seen):
        out.append({"id": None, "username": name, "email": "", "role": "—", "has_account": False, "joined": None, **stats[name]})
    return out

@router.patch("/team/{user_id}/role")
def change_role(user_id: int, payload: RoleIn, db: Session = Depends(get_db), username: str = Depends(require_roles("ADMIN"))):
    u = db.get(User, user_id)
    if not u:
        raise HTTPException(404, "User not found")
    if u.role == "ADMIN" and payload.role != "ADMIN" and db.query(User).filter(User.role == "ADMIN").count() <= 1:
        raise HTTPException(409, "There must be at least one administrator")
    u.role = payload.role
    db.commit()
    return {"id": u.id, "username": u.username, "role": u.role}

# ---------------------------------------------------------------- analytics
@router.get("/analytics/flow")
def flow(db: Session = Depends(get_db)):
    created, resolved = Counter(), Counter()
    for i in db.query(Issue).all():
        created[month_key(i.created_at)] += 1
        if i.resolved_at:
            resolved[month_key(i.resolved_at)] += 1
    return [{"month": m, "created": created[m], "resolved": resolved[m]} for m in sorted(set(created) | set(resolved))]

@router.get("/analytics/breakdown")
def breakdown(db: Session = Depends(get_db)):
    issues = db.query(Issue).all()
    by_assignee = defaultdict(lambda: {"open": 0, "resolved": 0})
    for i in issues:
        by_assignee[i.assignee or "Unassigned"]["resolved" if i.status in DONE else "open"] += 1
    return {"by_priority": dict(sorted(Counter(i.priority for i in issues).items())),
            "by_assignee": dict(by_assignee),
            "critical_open": sum(1 for i in issues if i.severity == "Critical" and i.status not in DONE),
            "in_sprint": sum(1 for i in issues if i.sprint_id is not None and i.status not in DONE),
            "backlog": sum(1 for i in issues if i.sprint_id is None and i.status not in DONE)}

@router.get("/analytics/velocity")
def velocity(db: Session = Depends(get_db)):
    sprints = db.query(Sprint).filter(Sprint.status.in_(["Completed", "Active"])).order_by(Sprint.start_date, Sprint.id).all()
    out = []
    for s in sprints:
        issues = db.query(Issue).filter(Issue.sprint_id == s.id).all()
        out.append({"sprint": s.name, "status": s.status, "completed_points": sum(weight(i) for i in issues if i.status in DONE),
                    "committed_points": sum(weight(i) for i in issues)})
    return out

# ---------------------------------------------------------------- reports
@router.get("/reports/sprints")
def sprint_report(db: Session = Depends(get_db)):
    return list_sprints(db)

def _csv(rows: list[list], filename: str) -> Response:
    buf = io.StringIO()
    csv.writer(buf).writerows(rows)
    return Response(buf.getvalue(), media_type="text/csv", headers={"Content-Disposition": f'attachment; filename="{filename}"'})

@router.get("/reports/export/{kind}.csv")
def export_csv(kind: str, db: Session = Depends(get_db)):
    def safe(v):  # neutralise spreadsheet formula injection
        v = "" if v is None else str(v)
        return "'" + v if v[:1] in "=+-@" else v
    if kind == "issues":
        rows = [["ID", "Title", "Type", "Severity", "Priority", "Status", "Module", "Project", "Sprint", "Points", "Reporter", "Assignee", "Created", "Resolved", "Commit"]]
        projects = {p.id: p.name for p in db.query(Project).all()}
        sprints = {s.id: s.name for s in db.query(Sprint).all()}
        for i in db.query(Issue).order_by(Issue.id).all():
            rows.append([f"BUG-{i.id:04d}", *map(safe, [i.title, i.issue_type, i.severity, i.priority, i.status, i.module,
                         projects.get(i.project_id, ""), sprints.get(i.sprint_id, ""), i.story_points, i.reporter, i.assignee,
                         i.created_at, i.resolved_at, i.github_commit])])
        return _csv(rows, "bugflow-issues.csv")
    if kind == "monthly":
        counts = Counter(month_key(i.created_at) for i in db.query(Issue).all())
        return _csv([["Month", "Issues"], *[[m, counts[m]] for m in sorted(counts)]], "bugflow-monthly-report.csv")
    if kind == "sprints":
        rows = [["Sprint", "Status", "Start", "End", "Issues", "Done", "Points", "Done points", "Progress %"]]
        for s in list_sprints(db):
            rows.append([safe(s["name"]), s["status"], s["start_date"], s["end_date"], s["total_issues"], s["done_issues"], s["total_points"], s["done_points"], s["progress"]])
        return _csv(rows, "bugflow-sprints.csv")
    raise HTTPException(404, "Unknown report. Use issues, monthly or sprints")

# ---------------------------------------------------------------- GitHub
@router.get("/github/status")
async def github_status():
    try:
        return await gh.repo_info()
    except Exception as exc:
        return {"connected": True, "error": f"GitHub request failed: {exc}", "repository": gh.GITHUB_REPOSITORY}

def demo_commits(db: Session, limit: int):
    rows = db.query(Issue).filter(Issue.github_commit != "").order_by(Issue.resolved_at.desc(), Issue.id.desc()).limit(limit).all()
    return [{"sha": i.github_commit, "short_sha": i.github_commit[:7],
             "message": f"{'fix' if i.issue_type == 'Bug' else 'feat'}: {i.title} (BUG-{i.id:04d})",
             "author": i.assignee or i.reporter, "url": "", "date": (i.resolved_at or i.created_at).isoformat()} for i in rows]

def demo_pulls(db: Session, limit: int):
    rows = db.query(Issue).filter(Issue.assignee != "", Issue.status != "Open").order_by(Issue.id.desc()).limit(limit).all()
    return [{"number": 100 + i.id, "title": f"{i.title} (BUG-{i.id:04d})", "state": "merged" if i.status in DONE else "open",
             "author": i.assignee, "url": "", "updated_at": (i.resolved_at or i.created_at).isoformat()} for i in rows]

@router.get("/github/pulls")
async def github_pulls(limit: int = 10, db: Session = Depends(get_db)):
    if not gh.configured():
        return {"connected": False, "demo": True, "pulls": demo_pulls(db, min(max(limit, 1), 30))}
    try:
        return await gh.list_pulls(limit)
    except Exception as exc:
        raise HTTPException(502, f"GitHub request failed: {exc}")

@router.get("/github/links")
def github_links(db: Session = Depends(get_db)):
    rows = db.query(Issue).filter(Issue.github_commit != "").order_by(Issue.id.desc()).all()
    return [{"issue_id": i.id, "title": i.title, "status": i.status, "commit": i.github_commit,
             "url": f"https://github.com/{gh.GITHUB_REPOSITORY}/commit/{i.github_commit}" if gh.configured() else ""} for i in rows]

# ---------------------------------------------------------------- CI/CD
def run_out(r: PipelineRun):
    return {"id": r.id, "name": r.name, "branch": r.branch, "commit_sha": r.commit_sha, "short_sha": r.commit_sha[:7], "status": r.status,
            "source": r.source, "url": r.url, "duration_seconds": r.duration_seconds, "started_at": r.started_at}

@router.get("/cicd/runs")
def list_runs(limit: int = 50, db: Session = Depends(get_db)):
    return [run_out(r) for r in db.query(PipelineRun).order_by(PipelineRun.started_at.desc(), PipelineRun.id.desc()).limit(min(max(limit, 1), 200)).all()]

@router.get("/cicd/summary")
def cicd_summary(db: Session = Depends(get_db)):
    runs = db.query(PipelineRun).order_by(PipelineRun.started_at.desc()).all()
    finished = [r for r in runs if r.status in {"success", "failure"}]
    durations = [r.duration_seconds for r in runs if r.duration_seconds is not None]
    return {"total_runs": len(runs), "success_rate": round(sum(r.status == "success" for r in finished) / len(finished) * 100, 1) if finished else None,
            "avg_duration_seconds": round(sum(durations) / len(durations)) if durations else None,
            "failed_runs": sum(r.status == "failure" for r in runs), "last_run": run_out(runs[0]) if runs else None,
            "github_configured": gh.configured(), "webhook_configured": bool(os.getenv("CICD_WEBHOOK_TOKEN"))}

@router.post("/cicd/runs")
def record_run(payload: RunIn, db: Session = Depends(get_db), username: str = Depends(require_roles("ADMIN", "MANAGER", "DEVELOPER"))):
    r = PipelineRun(**payload.model_dump(), source="manual")
    db.add(r); db.commit(); db.refresh(r)
    return run_out(r)

@router.delete("/cicd/runs/{run_id}")
def delete_run(run_id: int, db: Session = Depends(get_db), username: str = Depends(require_roles(*MANAGERS))):
    r = db.get(PipelineRun, run_id)
    if not r:
        raise HTTPException(404, "Run not found")
    db.delete(r); db.commit()
    return {"message": "Run deleted"}

@router.post("/cicd/sync")
async def sync_runs(db: Session = Depends(get_db), username: str = Depends(require_roles("ADMIN", "MANAGER", "DEVELOPER"))):
    if not gh.configured():
        raise HTTPException(400, "Set GITHUB_REPOSITORY in .env to sync GitHub Actions runs")
    try:
        remote = await gh.list_workflow_runs(30)
    except Exception as exc:
        raise HTTPException(502, f"GitHub request failed: {exc}")
    added = updated = 0
    for item in remote:
        existing = db.query(PipelineRun).filter(PipelineRun.external_id == item["external_id"]).first()
        if existing:
            existing.status, existing.duration_seconds = item["status"], item["duration_seconds"]; updated += 1
        else:
            db.add(PipelineRun(source="github", **item)); added += 1
    db.commit()
    return {"added": added, "updated": updated}

@router.post("/cicd/webhook")
def cicd_webhook(payload: RunIn, db: Session = Depends(get_db), x_bugflow_token: str = Header(default="")):
    """Lets any CI system (e.g. a GitHub Actions step with curl) report a run. Requires CICD_WEBHOOK_TOKEN."""
    expected = os.getenv("CICD_WEBHOOK_TOKEN", "")
    if not expected:
        raise HTTPException(503, "Webhook disabled: set CICD_WEBHOOK_TOKEN in .env")
    if not hmac.compare_digest(x_bugflow_token, expected):
        raise HTTPException(401, "Invalid webhook token")
    r = PipelineRun(**payload.model_dump(), source="webhook")
    db.add(r); db.commit(); db.refresh(r)
    return run_out(r)

@router.get("/cicd/workflow")
def workflow_file():
    path = os.path.join(os.path.dirname(os.path.dirname(__file__)), ".github", "workflows", "ci.yml")
    try:
        with open(path, encoding="utf-8") as f:
            return {"path": ".github/workflows/ci.yml", "content": f.read()}
    except OSError:
        return {"path": ".github/workflows/ci.yml", "content": "Workflow file not found."}

# ---------------------------------------------------------------- demo data
@router.post("/demo/seed")
def seed_demo_endpoint(db: Session = Depends(get_db), username: str = Depends(require_roles(*MANAGERS))):
    from .seed import seed_demo
    if db.query(Issue).count():
        raise HTTPException(409, "Demo data can only be loaded into an empty workspace")
    return {"message": "Demo data loaded", "issues": seed_demo(db, username)}
