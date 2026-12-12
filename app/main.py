from datetime import datetime, timezone
from collections import Counter
from pathlib import Path
from fastapi import FastAPI, Depends, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session
import os
from .database import Base, engine, get_db, ensure_columns, SessionLocal
from .models import User, Project, Issue, Sprint
from .schemas import RegisterIn, LoginIn, ProjectIn, IssueIn, IssueOut, CommitLinkIn, STATUSES, SEVERITIES, PRIORITIES, TYPES, ROLES
from .auth import hash_password, verify_password, create_token, current_user
from .github_service import list_commits, configured as github_configured
from .api_extra import router as extra_router, month_key, DONE, demo_commits

BASE_DIR = Path(__file__).resolve().parent
Base.metadata.create_all(bind=engine)
ensure_columns()  # upgrades databases created by Milestone 1-2 without losing data

def bootstrap():
    """First start: create the admin account and, if the workspace has no issues, load the sample data."""
    if os.getenv("BUGFLOW_AUTO_SEED", "1") != "1":
        return
    from .seed import ensure_admin, seed_demo
    db = SessionLocal()
    try:
        ensure_admin(db)
        if db.query(Issue).count() == 0:
            seed_demo(db)
    finally:
        db.close()

bootstrap()

app = FastAPI(title="BugFlow API", version="2.0.0", description="Issue tracking, sprint planning, analytics, GitHub and CI/CD integration")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")

# ------------------------------------------------------------------ pages (10 modules)
MODULES = [
    ("dashboard", "Dashboard", "▦"), ("projects", "Projects", "▣"), ("issues", "Issues", "▤"), ("backlog", "Backlog", "☰"),
    ("sprints", "Sprint Planning", "◴"), ("team", "Team", "☺"), ("reports", "Reports", "▧"), ("analytics", "Analytics", "▥"),
    ("github", "GitHub", "⌘"), ("cicd", "CI/CD", "⟳"),
]

def render_page(slug: str) -> str:
    title = next(t for s, t, _ in MODULES if s == slug)
    nav = "".join(f'<a href="/{s}"{" class=active" if s == slug else ""}>{icon} <span>{t}</span></a>' for s, t, icon in MODULES)
    base = (BASE_DIR / "templates" / "base.html").read_text(encoding="utf-8")
    content = (BASE_DIR / "templates" / "pages" / f"{slug}.html").read_text(encoding="utf-8")
    return (base.replace("{{NAV}}", nav).replace("{{TITLE}}", title).replace("{{SLUG}}", slug)
                .replace("{{CONTENT}}", content))

def _register_page(slug: str):
    def page():
        return render_page(slug)
    app.add_api_route(f"/{slug}", page, methods=["GET"], response_class=HTMLResponse, include_in_schema=False)

for _slug, _t, _i in MODULES:
    _register_page(_slug)

@app.get("/", response_class=HTMLResponse, include_in_schema=False)
def home():
    return render_page("dashboard")

@app.get("/login", response_class=HTMLResponse, include_in_schema=False)
def login_page():
    return (BASE_DIR / "templates" / "login.html").read_text(encoding="utf-8")

@app.get("/health")
def health():
    return {"status": "ok", "service": "BugFlow"}

# ------------------------------------------------------------------ auth
@app.post("/api/auth/register")
def register(payload: RegisterIn, db: Session = Depends(get_db)):
    if db.query(User).filter((User.username == payload.username) | (User.email == payload.email)).first():
        raise HTTPException(409, "Username or email already registered")
    first_user = db.query(User).count() == 0
    role = payload.role.upper()
    if role not in ROLES or (role == "ADMIN" and not first_user):
        role = "TESTER"
    user = User(username=payload.username, email=payload.email, password_hash=hash_password(payload.password), role="ADMIN" if first_user else role)
    db.add(user); db.commit()
    return {"message": "User registered", "role": user.role}

@app.post("/api/auth/login")
def login(payload: LoginIn, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == payload.username).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(401, "Incorrect username or password")
    return {"access_token": create_token(user.username), "token_type": "bearer", "username": user.username, "role": user.role}

@app.get("/api/me")
def me(username: str = Depends(current_user), db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == username).first()
    return {"username": username, "role": user.role if user else "UNKNOWN"}

# ------------------------------------------------------------------ projects
@app.get("/api/projects")
def get_projects(db: Session = Depends(get_db)):
    issues = db.query(Issue).all()
    total, open_ = Counter(i.project_id for i in issues), Counter(i.project_id for i in issues if i.status not in DONE)
    return [{"id": p.id, "name": p.name, "description": p.description, "issue_count": total[p.id], "open_count": open_[p.id]}
            for p in db.query(Project).order_by(Project.name).all()]

@app.post("/api/projects")
def create_project(payload: ProjectIn, db: Session = Depends(get_db), username: str = Depends(current_user)):
    if db.query(Project).filter(Project.name == payload.name).first():
        raise HTTPException(409, "Project already exists")
    project = Project(name=payload.name, description=payload.description)
    db.add(project); db.commit(); db.refresh(project)
    return {"id": project.id, "name": project.name, "description": project.description}

# ------------------------------------------------------------------ issues
def _validate_links(db: Session, project_id, sprint_id):
    if project_id is not None and not db.get(Project, project_id):
        raise HTTPException(422, "Project does not exist")
    if sprint_id is not None and not db.get(Sprint, sprint_id):
        raise HTTPException(422, "Sprint does not exist")

@app.get("/api/issues", response_model=list[IssueOut])
def get_issues(status: str | None = None, severity: str | None = None, q: str | None = None, project_id: int | None = None,
               sprint_id: int | None = None, assignee: str | None = None, issue_type: str | None = None,
               db: Session = Depends(get_db)):
    query = db.query(Issue)
    if status: query = query.filter(Issue.status == status)
    if severity: query = query.filter(Issue.severity == severity)
    if q: query = query.filter(Issue.title.ilike(f"%{q}%"))
    if project_id: query = query.filter(Issue.project_id == project_id)
    if sprint_id: query = query.filter(Issue.sprint_id == sprint_id)
    if assignee: query = query.filter(Issue.assignee == assignee)
    if issue_type: query = query.filter(Issue.issue_type == issue_type)
    return query.order_by(Issue.created_at.desc()).all()

@app.get("/api/issues/{issue_id}", response_model=IssueOut)
def get_issue(issue_id: int, db: Session = Depends(get_db)):
    issue = db.get(Issue, issue_id)
    if not issue: raise HTTPException(404, "Issue not found")
    return issue

@app.post("/api/issues", response_model=IssueOut)
def create_issue(payload: IssueIn, db: Session = Depends(get_db), username: str = Depends(current_user)):
    _validate_links(db, payload.project_id, payload.sprint_id)
    issue = Issue(**payload.model_dump(), reporter=username)
    if issue.status in DONE: issue.resolved_at = datetime.now(timezone.utc)
    db.add(issue); db.commit(); db.refresh(issue)
    return issue

@app.patch("/api/issues/{issue_id}", response_model=IssueOut)
def update_issue(issue_id: int, payload: dict, db: Session = Depends(get_db), username: str = Depends(current_user)):
    issue = db.get(Issue, issue_id)
    if not issue: raise HTTPException(404, "Issue not found")
    allowed = {"title", "description", "issue_type", "severity", "priority", "status", "module", "project_id", "sprint_id", "story_points", "assignee"}
    checks = {"status": STATUSES, "severity": SEVERITIES, "priority": PRIORITIES, "issue_type": TYPES}
    for key, value in payload.items():
        if key not in allowed: continue
        if key in checks and value not in checks[key]:
            raise HTTPException(422, f"{key} must be one of: {', '.join(checks[key])}")
        if key == "title" and not str(value).strip():
            raise HTTPException(422, "title cannot be empty")
        if key == "story_points":
            try: value = max(0, min(100, int(value)))
            except (TypeError, ValueError): raise HTTPException(422, "story_points must be a number")
        if key in {"project_id", "sprint_id"}:
            value = int(value) if value not in (None, "") else None
            _validate_links(db, value if key == "project_id" else None, value if key == "sprint_id" else None)
        setattr(issue, key, value)
    if issue.status in DONE and not issue.resolved_at:
        issue.resolved_at = datetime.now(timezone.utc)
    elif issue.status not in DONE:
        issue.resolved_at = None  # reopened
    db.commit(); db.refresh(issue)
    return issue

@app.delete("/api/issues/{issue_id}")
def delete_issue(issue_id: int, db: Session = Depends(get_db), username: str = Depends(current_user)):
    from .models import Comment
    issue = db.get(Issue, issue_id)
    if not issue: raise HTTPException(404, "Issue not found")
    db.query(Comment).filter(Comment.issue_id == issue_id).delete()
    db.delete(issue); db.commit()
    return {"message": "Issue deleted"}

# ------------------------------------------------------------------ analytics / reports (Milestone 2 endpoints, kept)
@app.get("/api/analytics/summary")
def analytics_summary(db: Session = Depends(get_db)):
    issues = db.query(Issue).all()
    total = len(issues)
    resolved = sum(i.status in DONE for i in issues)
    open_count = total - resolved
    durations = [(i.resolved_at - i.created_at).total_seconds() / 86400 for i in issues if i.resolved_at and i.created_at]
    return {
        "total_issues": total, "resolved_issues": resolved, "open_issues": open_count,
        "resolution_rate": round((resolved / total * 100), 1) if total else 0,
        "avg_resolution_days": round(sum(durations) / len(durations), 1) if durations else None,
        "by_status": dict(Counter(i.status for i in issues)),
        "by_severity": dict(Counter(i.severity for i in issues)),
        "by_type": dict(Counter(i.issue_type for i in issues)),
        "by_module": dict(Counter(i.module for i in issues)),
    }

def _monthly(db: Session):
    counts = Counter(month_key(i.created_at) for i in db.query(Issue).all())
    return [(m, counts[m]) for m in sorted(counts)]

@app.get("/api/analytics/trends")
def analytics_trends(db: Session = Depends(get_db)):
    return [{"month": m, "created": c} for m, c in _monthly(db)]

@app.get("/api/reports/monthly")
def monthly_report(db: Session = Depends(get_db)):
    return [{"month": m, "issues": c} for m, c in _monthly(db)]

# ------------------------------------------------------------------ GitHub (Milestone 2 endpoints, kept)
@app.get("/api/github/commits")
async def github_commits(limit: int = Query(10, ge=1, le=30), db: Session = Depends(get_db)):
    if not github_configured():  # no repository set: show demo commits derived from linked issues
        return {"connected": False, "demo": True, "message": "Demo data", "commits": demo_commits(db, limit)}
    try: return await list_commits(limit)
    except Exception as exc: raise HTTPException(502, f"GitHub request failed: {exc}")

@app.post("/api/issues/{issue_id}/github-commit")
def link_commit(issue_id: int, payload: CommitLinkIn, db: Session = Depends(get_db), username: str = Depends(current_user)):
    issue = db.get(Issue, issue_id)
    if not issue: raise HTTPException(404, "Issue not found")
    issue.github_commit = payload.commit_sha
    db.commit()
    return {"message": "Commit linked", "issue_id": issue_id, "commit": payload.commit_sha}

app.include_router(extra_router)
