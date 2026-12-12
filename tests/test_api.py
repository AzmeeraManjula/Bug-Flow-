from datetime import date, timedelta
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def auth(username, role="TESTER"):
    client.post("/api/auth/register", json={"username": username, "email": f"{username}@x.io", "password": "password123", "role": role})
    token = client.post("/api/auth/login", json={"username": username, "password": "password123"}).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}

ADMIN = auth("admin1")            # first account becomes ADMIN
DEV = auth("dev1", "DEVELOPER")

def test_first_user_is_admin_and_roles_enforced():
    assert client.get("/api/me", headers=ADMIN).json()["role"] == "ADMIN"
    assert client.get("/api/me", headers=DEV).json()["role"] == "DEVELOPER"
    assert client.post("/api/sprints", json={"name": "S"}, headers=DEV).status_code == 403
    assert client.post("/api/sprints", json={"name": "S"}).status_code == 401

def test_issue_lifecycle_and_validation():
    assert client.post("/api/issues", json={"title": "x"}).status_code == 401
    assert client.post("/api/issues", json={"title": "x", "severity": "Nope"}, headers=DEV).status_code == 422
    i = client.post("/api/issues", json={"title": "Crash on login", "severity": "High", "assignee": "dev1", "story_points": 3}, headers=DEV).json()
    assert i["reporter"] == "dev1" and i["story_points"] == 3
    r = client.patch(f"/api/issues/{i['id']}", json={"status": "Resolved"}, headers=DEV).json()
    assert r["resolved_at"]
    r = client.patch(f"/api/issues/{i['id']}", json={"status": "Open"}, headers=DEV).json()
    assert r["resolved_at"] is None
    c = client.post(f"/api/issues/{i['id']}/comments", json={"body": "Looking"}, headers=DEV)
    assert c.status_code == 200 and len(client.get(f"/api/issues/{i['id']}/comments").json()) == 1
    assert any(x["id"] == i["id"] for x in client.get("/api/issues?assignee=dev1").json())
    assert client.delete(f"/api/issues/{i['id']}", headers=DEV).status_code == 200

def test_backlog_and_sprint_flow():
    a = client.post("/api/issues", json={"title": "A", "story_points": 2}, headers=DEV).json()
    b = client.post("/api/issues", json={"title": "B", "story_points": 3}, headers=DEV).json()
    assert {a["id"], b["id"]} <= {x["id"] for x in client.get("/api/backlog").json()}
    s = client.post("/api/sprints", json={"name": "Sprint X", "start_date": str(date.today()), "end_date": str(date.today() + timedelta(days=7))}, headers=ADMIN).json()
    assert client.post("/api/sprints", json={"name": "bad", "start_date": "2026-02-02", "end_date": "2026-02-01"}, headers=ADMIN).status_code == 422
    assert client.post("/api/backlog/assign", json={"issue_ids": [a["id"], b["id"]], "sprint_id": s["id"]}, headers=DEV).json()["updated"] == 2
    assert a["id"] not in {x["id"] for x in client.get("/api/backlog").json()}
    assert client.post(f"/api/sprints/{s['id']}/start", headers=ADMIN).status_code == 200
    client.patch(f"/api/issues/{a['id']}", json={"status": "Resolved"}, headers=DEV)
    board = client.get(f"/api/sprints/{s['id']}/board").json()
    assert board["sprint"]["done_points"] == 2 and board["sprint"]["total_points"] == 5
    assert len(board["columns"]["Resolved"]) == 1 and len(board["burndown"]["labels"]) == 8
    done = client.post(f"/api/sprints/{s['id']}/complete", headers=ADMIN).json()
    assert done["returned_to_backlog"] == 1
    assert b["id"] in {x["id"] for x in client.get("/api/backlog").json()}
    assert any(v["sprint"] == "Sprint X" for v in client.get("/api/analytics/velocity").json())

def test_team_reports_analytics_exports():
    team = client.get("/api/team").json()
    assert {"admin1", "dev1"} <= {t["username"] for t in team}
    assert client.patch(f"/api/team/{team[0]['id']}/role", json={"role": "MANAGER"}, headers=DEV).status_code == 403
    assert client.get("/api/analytics/flow").status_code == 200 and client.get("/api/analytics/breakdown").status_code == 200
    csv = client.get("/api/reports/export/issues.csv")
    assert csv.status_code == 200 and csv.text.startswith("ID,Title")
    assert client.get("/api/reports/export/nope.csv").status_code == 404
    assert client.get("/api/reports/monthly").status_code == 200

def test_cicd_and_github():
    assert client.post("/api/cicd/runs", json={"status": "failure", "commit_sha": "abc1234def"}, headers=DEV).status_code == 200
    assert client.post("/api/cicd/webhook", json={"status": "success"}, headers={"X-BugFlow-Token": "bad"}).status_code == 401
    assert client.post("/api/cicd/webhook", json={"status": "success"}, headers={"X-BugFlow-Token": "hook-token"}).status_code == 200
    s = client.get("/api/cicd/summary").json()
    assert s["total_runs"] >= 2 and s["success_rate"] == 50.0
    assert "name:" in client.get("/api/cicd/workflow").json()["content"]
    assert client.post("/api/cicd/sync", headers=DEV).status_code == 400  # GitHub not configured
    assert client.get("/api/github/status").json()["connected"] is False
    i = client.post("/api/issues", json={"title": "Linked"}, headers=DEV).json()
    assert client.post(f"/api/issues/{i['id']}/github-commit", json={"commit_sha": "abc1234"}, headers=DEV).status_code == 200
    assert any(l["issue_id"] == i["id"] for l in client.get("/api/github/links").json())
    assert client.delete(f"/api/issues/{i['id']}/github-commit", headers=DEV).status_code == 200

def test_demo_seed_only_on_empty_workspace():
    assert client.post("/api/demo/seed", headers=ADMIN).status_code == 409  # issues already exist

def test_auto_seed_creates_admin_and_data():
    from app.database import SessionLocal
    from app.models import Issue, Sprint, PipelineRun
    from app.seed import ensure_admin, seed_demo
    db = SessionLocal()
    try:
        db.query(PipelineRun).delete(); db.query(Issue).delete(); db.query(Sprint).delete(); db.commit()
        ensure_admin(db); assert seed_demo(db) >= 140
    finally:
        db.close()
    t = client.post("/api/auth/login", json={"username": "Azmeera Manjula", "password": "BugFlow@123"}).json()
    assert t["role"] == "ADMIN"
    s = client.get("/api/analytics/summary").json()
    assert s["total_issues"] >= 140 and s["resolved_issues"] > 10 and s["avg_resolution_days"] is not None
    sprints = client.get("/api/sprints").json()
    assert [x["status"] for x in sprints].count("Active") == 1 and len(sprints) == 11
    assert len(client.get("/api/analytics/velocity").json()) == 9 and len(client.get("/api/analytics/flow").json()) >= 4
    assert client.get("/api/cicd/summary").json()["total_runs"] == 60

def test_github_demo_mode_shows_commits_and_pulls():
    c = client.get("/api/github/commits?limit=15").json()
    assert c["demo"] is True and len(c["commits"]) >= 10 and len(c["commits"][0]["sha"]) == 40
    p = client.get("/api/github/pulls").json()
    assert p["demo"] is True and len(p["pulls"]) >= 8 and {x["state"] for x in p["pulls"]} <= {"open", "merged"}
