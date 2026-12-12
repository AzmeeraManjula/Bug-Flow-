"""Sample workspace: admin account, team, projects, sprints, issues, comments and CI runs."""
import os, random
from datetime import date, datetime, time, timedelta, timezone
from sqlalchemy.orm import Session
from .auth import hash_password
from .models import User, Project, Sprint, Issue, Comment, PipelineRun

ADMIN_NAME = "Azmeera Manjula"
ADMIN_EMAIL = "azmeera.manjula@bugflow.local"
DEFAULT_PASSWORD = os.getenv("BUGFLOW_ADMIN_PASSWORD", "BugFlow@123")
TEAM = [("Ravi Kumar", "DEVELOPER"), ("Meera Nair", "DEVELOPER"), ("Kiran Rao", "TESTER"), ("Asha Reddy", "MANAGER")]

def ensure_admin(db: Session):
    u = db.query(User).filter(User.username == ADMIN_NAME).first()
    if not u:
        u = User(username=ADMIN_NAME, email=ADMIN_EMAIL, password_hash=hash_password(DEFAULT_PASSWORD), role="ADMIN")
        db.add(u)
    elif u.role != "ADMIN":
        u.role = "ADMIN"
    db.commit()

def _at(d: date, hour=10) -> datetime:
    return datetime.combine(d, time(hour, 0), tzinfo=timezone.utc)

# (title, type, severity, priority, module, points, assignee, project, sprint, status)
A, R, M, K, S = ADMIN_NAME, "Ravi Kumar", "Meera Nair", "Kiran Rao", "Asha Reddy"
ISSUES = [
 # Sprint 1 (completed)
 ("Login button unresponsive on Safari", "Bug", "High", "P1", "Login", 3, R, 0, 1, "Closed"),
 ("Password reset link can be reused", "Bug", "Critical", "P1", "Login", 5, M, 0, 1, "Closed"),
 ("Session expires too early", "Bug", "Medium", "P2", "Login", 2, R, 0, 1, "Resolved"),
 ("Payment retry creates duplicate charge", "Bug", "Critical", "P1", "Payment", 8, A, 0, 1, "Closed"),
 ("Add rate limiting to auth endpoints", "Enhancement", "High", "P2", "Backend", 5, M, 0, 1, "Resolved"),
 ("Dashboard KPI cards misaligned on tablets", "Bug", "Low", "P3", "Dashboard", 1, K, 0, 1, "Resolved"),
 # Sprint 2 (completed)
 ("CSV export is missing header row", "Bug", "Medium", "P2", "Reports", 2, R, 0, 2, "Closed"),
 ("Report totals off by one for month end", "Bug", "High", "P1", "Reports", 3, A, 0, 2, "Closed"),
 ("Search ignores accented characters", "Bug", "Medium", "P2", "Search", 3, M, 0, 2, "Resolved"),
 ("Email notification delayed by 10 minutes", "Bug", "High", "P2", "Notifications", 5, R, 0, 2, "Resolved"),
 ("Add bulk status update on issue list", "Feature Request", "Medium", "P3", "UI", 5, A, 0, 2, "Closed"),
 ("Dark mode contrast too low on tables", "Bug", "Low", "P3", "UI", 2, K, 0, 2, "Resolved"),
 ("Upgrade SQLAlchemy to latest 2.x", "Technical Debt", "Low", "P3", "Backend", 3, M, 0, 2, "Resolved"),
 # Sprint 3 (active)
 ("API returns 500 on empty filter value", "Bug", "High", "P1", "Backend", 3, R, 0, 3, "Resolved"),
 ("Burndown chart ignores weekends", "Enhancement", "Medium", "P2", "Reports", 3, A, 0, 3, "Resolved"),
 ("Timezone mismatch in monthly trends", "Bug", "Medium", "P2", "Dashboard", 2, M, 0, 3, "Testing"),
 ("Tooltip overlaps modal on small screens", "Bug", "Low", "P3", "UI", 1, K, 0, 3, "Testing"),
 ("Webhook retries are not logged", "Bug", "High", "P2", "Backend", 5, R, 0, 3, "In Progress"),
 ("Slow query on issue list with 10k rows", "Bug", "Critical", "P1", "Backend", 8, A, 0, 3, "In Progress"),
 ("Mobile sidebar overlaps page content", "Bug", "Medium", "P2", "UI", 2, M, 0, 3, "Open"),
 ("Pagination resets active filters", "Bug", "Medium", "P2", "Search", 3, K, 0, 3, "Open"),
 # Sprint 4 (planned)
 ("Saved filters for the issue list", "Feature Request", "Medium", "P2", "Search", 5, "", 0, 4, "Open"),
 ("Slack notification for critical issues", "Feature Request", "High", "P2", "Notifications", 8, "", 0, 4, "Open"),
 ("Improve validation error messages", "Enhancement", "Low", "P3", "Backend", 2, "", 0, 4, "Open"),
 ("Keyboard shortcuts for board", "Enhancement", "Low", "P4", "UI", 3, "", 0, 4, "Open"),
 # Backlog, current
 ("Two-factor authentication", "Feature Request", "High", "P2", "Login", 13, "", 0, None, "Open"),
 ("Audit log for admin actions", "Feature Request", "Medium", "P3", "Backend", 8, "", 0, None, "Open"),
 ("Export dashboard as PDF", "Feature Request", "Low", "P4", "Reports", 5, "", 0, None, "Open"),
 ("Email digest of weekly sprint summary", "Feature Request", "Medium", "P3", "Notifications", 5, "", 0, None, "Open"),
 ("Replace inline styles with design tokens", "Technical Debt", "Low", "P4", "UI", 5, "", 0, None, "Open"),
 ("Customer reports crash on login screen", "Support Ticket", "High", "P1", "Login", 3, K, 0, None, "In Progress"),
 # Mobile app project
 ("Push notifications not received on Android 14", "Bug", "Critical", "P1", "Notifications", 5, R, 1, None, "In Progress"),
 ("App freezes when uploading large screenshot", "Bug", "High", "P2", "UI", 5, M, 1, None, "Open"),
 ("Biometric login option", "Feature Request", "Medium", "P2", "Login", 8, "", 1, None, "Open"),
 ("Offline mode for issue list", "Feature Request", "Medium", "P3", "Backend", 13, "", 1, None, "Open"),
 ("Wrong date format on iOS", "Bug", "Low", "P3", "UI", 1, K, 1, None, "Testing"),
 # Older resolved history (feeds the monthly trend)
 ("Checkout total rounds incorrectly", "Bug", "High", "P1", "Payment", 3, A, 0, None, "Closed"),
 ("Broken link in welcome email", "Bug", "Low", "P4", "Notifications", 1, M, 0, None, "Closed"),
 ("Logout does not clear session cache", "Bug", "Medium", "P2", "Login", 2, R, 0, None, "Closed"),
 ("Chart legend overflows on narrow screens", "Bug", "Low", "P3", "Dashboard", 1, K, 0, None, "Resolved"),
 ("Search results slow for long queries", "Bug", "Medium", "P2", "Search", 3, R, 0, None, "Closed"),
 ("Invoice PDF shows wrong currency symbol", "Bug", "High", "P2", "Payment", 3, A, 0, None, "Closed"),
]
EXTRA = [  # (title, type, module)
 ("Avatar upload fails for PNG over 2 MB", "Bug", "UI"), ("Filter dropdown loses selection after refresh", "Bug", "Search"),
 ("Duplicate emails sent on issue assignment", "Bug", "Notifications"), ("Refund amount not shown in payment history", "Bug", "Payment"),
 ("Dashboard loads slowly with many projects", "Bug", "Dashboard"), ("Login page shows raw error JSON", "Bug", "Login"),
 ("Report date picker ignores locale", "Bug", "Reports"), ("500 error when title contains emoji", "Bug", "Backend"),
 ("Table header not sticky on scroll", "Enhancement", "UI"), ("Add CSV import for issues", "Feature Request", "Backend"),
 ("Sort issues by severity and priority together", "Enhancement", "Search"), ("Remember last used dashboard filters", "Feature Request", "Dashboard"),
 ("Unit tests for sprint burndown maths", "Technical Debt", "Reports"), ("Remove unused CSS rules", "Technical Debt", "UI"),
 ("Webhook signature validation missing", "Bug", "Backend"), ("Currency rounding in invoice export", "Bug", "Payment"),
 ("Notification bell count wrong after read", "Bug", "Notifications"), ("Autocomplete lag in assignee field", "Bug", "Search"),
 ("Cannot clear assignee on an issue", "Bug", "Backend"), ("Session token not refreshed on tab restore", "Bug", "Login"),
 ("Add issue templates for bug reports", "Feature Request", "UI"), ("Monthly report needs severity split", "Enhancement", "Reports"),
 ("Customer cannot reset password via mobile", "Support Ticket", "Login"), ("Support: export does not open in Excel", "Support Ticket", "Reports"),
 ("Burndown legend overlaps chart", "Bug", "Reports"), ("Cache invalidation on project rename", "Bug", "Backend"),
 ("Improve empty state illustrations", "Enhancement", "UI"), ("Add health check for database", "Enhancement", "Backend"),
 ("Time-on-task not saved on resolve", "Bug", "Dashboard"), ("Missing alt text on icons", "Bug", "UI"),
 ("Large attachment blocks the request thread", "Bug", "Backend"), ("Search highlights wrong keyword", "Bug", "Search"),
 ("Notification preferences not persisted", "Bug", "Notifications"), ("Gateway timeout on payment confirmation", "Bug", "Payment"),
 ("Split dashboard into lazy-loaded widgets", "Technical Debt", "Dashboard"), ("Add dark theme toggle", "Feature Request", "UI"),
]
MODULE_LABELS = [("Login", "Login form"), ("Payment", "Payment flow"), ("Backend", "Issue API"), ("Dashboard", "Dashboard widget"),
                 ("Reports", "Monthly report"), ("Search", "Search filter"), ("Notifications", "Email notification"), ("UI", "Sidebar menu")]
SYMPTOMS = ["fails intermittently", "shows wrong totals", "is slow under load", "throws an unhandled error", "does not save changes",
            "displays stale data", "breaks on mobile", "ignores user permissions", "returns duplicate records", "loses focus unexpectedly",
            "has a misaligned layout", "times out after 30 seconds"]
COMMENTS = ["Reproduced on staging, investigating.", "Fix is in review.", "Root cause found, patch coming today.", "Verified on the latest build.",
            "Needs a regression test before closing.", "Customer confirmed it works now.", "Blocked until the API change is deployed."]

def seed_demo(db: Session, reporter: str = ADMIN_NAME):
    rnd = random.Random(2026)
    today = date.today(); now = datetime.now(timezone.utc)
    for name, role in TEAM:
        if not db.query(User).filter(User.username == name).first():
            db.add(User(username=name, email=name.lower().replace(" ", ".") + "@bugflow.local", password_hash=hash_password(DEFAULT_PASSWORD), role=role))
    projects = []
    for name, desc in [("BugFlow Platform", "Core issue tracking web application"), ("Customer Mobile App", "iOS and Android companion app")]:
        p = db.query(Project).filter(Project.name == name).first() or Project(name=name, description=desc)
        db.add(p); projects.append(p)
    db.flush()
    sp_def = {  # key: (name, goal, status, start offset, end offset in days)
        10: ("Sprint 1", "Project setup and authentication", "Completed", -126, -113),
        11: ("Sprint 2", "Issue CRUD and validation", "Completed", -112, -99),
        12: ("Sprint 3", "Projects, roles and permissions", "Completed", -98, -85),
        13: ("Sprint 4", "Comments and activity history", "Completed", -84, -71),
        0: ("Sprint 5", "Foundation and CI setup", "Completed", -70, -57),
        14: ("Sprint 6", "Dashboard and first analytics", "Completed", -56, -43),
        1: ("Sprint 7", "Stabilise login and payments", "Completed", -42, -29),
        2: ("Sprint 8", "Reporting and notifications", "Completed", -28, -15),
        3: ("Sprint 9", "Performance and UI polish", "Active", -6, 7),
        4: ("Sprint 10", "Search, filters and alerts", "Planned", 8, 21),
        15: ("Sprint 11", "Mobile app and integrations", "Planned", 22, 35),
    }
    sprints = {}
    for key, (name, goal, status, a, b) in sp_def.items():
        sp_row = Sprint(name=name, goal=goal, status=status, project_id=projects[0].id, start_date=today + timedelta(days=a), end_date=today + timedelta(days=b))
        db.add(sp_row); sprints[key] = sp_row
    db.flush()
    created_issues = []
    people = [A, R, M, K, S]
    extras = []
    for n, (title, typ, mod) in enumerate(EXTRA):
        sp = 0 if n < 7 else None
        status = rnd.choice(["Closed", "Resolved"]) if (sp == 0 or n % 3 != 0) else rnd.choice(["Open", "In Progress", "Testing"])
        extras.append((title, typ, rnd.choice(["Critical", "High", "High", "Medium", "Medium", "Low"]), rnd.choice(["P1", "P2", "P2", "P3", "P4"]), mod,
                       rnd.choice([1, 2, 3, 5, 8]), rnd.choice(people[:4]) if status != "Open" or n % 2 else "", n % 3 == 2 and 1 or (2 if n % 7 == 6 else 0), sp, status))
    used = {e[0] for e in extras} | {i[0] for i in ISSUES}
    combos = [(f"{label} {symptom}", mod) for mod, label in MODULE_LABELS for symptom in SYMPTOMS]
    rnd.shuffle(combos)
    combos = [c for c in combos if c[0] not in used]
    def gen(sp, statuses, project=0):
        title, mod = combos.pop()
        status = rnd.choice(statuses)
        who = rnd.choice(people[:4]) if status != "Open" or rnd.random() < .4 else ""
        typ = rnd.choice(["Bug", "Bug", "Bug", "Enhancement", "Feature Request", "Technical Debt", "Support Ticket"])
        return (title, typ, rnd.choice(["Critical", "High", "High", "Medium", "Medium", "Low"]), rnd.choice(["P1", "P2", "P2", "P3", "P4"]), mod,
                rnd.choice([1, 2, 3, 3, 5, 5, 8]), who, project, sp, status)
    for key in (10, 11, 12, 13, 14):          # completed sprints: 7-10 finished issues each
        extras += [gen(key, ["Closed", "Resolved"], rnd.choice([0, 0, 0, 1])) for _ in range(rnd.randint(7, 10))]
    extras += [gen(3, ["Resolved", "Testing", "In Progress", "Open"]) for _ in range(5)]   # active sprint
    extras += [gen(4, ["Open"]) for _ in range(4)] + [gen(15, ["Open"]) for _ in range(6)]   # planned sprints
    extras += [gen(None, ["Open", "Open", "In Progress", "Testing"], rnd.choice([0, 1, 2])) for _ in range(14)]  # backlog
    extras += [gen(None, ["Closed", "Resolved"], rnd.choice([0, 1, 2])) for _ in range(12)]  # older resolved history
    projects.append(db.query(Project).filter(Project.name == "Admin Console").first() or Project(name="Admin Console", description="Back-office tools for administrators"))
    db.add(projects[2]); db.flush()
    for title, typ, sev, pri, mod, pts, who, proj, sp, status in ISSUES + extras:
        s = sprints.get(sp) if sp is not None else None
        if s and s.status == "Planned" and status in {"Resolved", "Closed"}: status = "Open"
        done = status in {"Resolved", "Closed"}
        if s and s.status != "Planned":
            created = _at(s.start_date - timedelta(days=rnd.randint(1, 8)), rnd.randint(8, 17))
        else:
            created = _at(today - timedelta(days=rnd.randint(2, 40) if not done else rnd.randint(8, 150)), rnd.randint(8, 17))
        resolved = None
        if done:
            if s and s.status != "Planned":
                last = min(s.end_date, today)
                span = max((last - s.start_date).days, 1)
                resolved = _at(s.start_date + timedelta(days=rnd.randint(1, span)), rnd.randint(11, 18))
            else:
                resolved = min(now, created + timedelta(days=rnd.randint(1, 10)))
            resolved = max(resolved, created + timedelta(hours=4))
        i = Issue(title=title, description=f"{title}. Raised during QA review; see comments for investigation notes and fix status.", issue_type=typ, severity=sev,
                  priority=pri, status=status, module=mod, project_id=projects[proj].id, sprint_id=s.id if s else None, story_points=pts,
                  reporter=rnd.choice([A, K, S]), assignee=who, created_at=created, resolved_at=resolved,
                  github_commit=("%040x" % rnd.getrandbits(160)) if done and rnd.random() < .6 else "")
        db.add(i); created_issues.append(i)
    db.flush()
    for i in rnd.sample(created_issues, 70):
        for _ in range(rnd.randint(1, 3)):
            db.add(Comment(issue_id=i.id, author=rnd.choice([A, R, M, K, S]), body=rnd.choice(COMMENTS), created_at=i.created_at + timedelta(hours=rnd.randint(2, 70))))
    for n in range(60):
        ok = rnd.random() > .2
        db.add(PipelineRun(name="BugFlow CI", branch=rnd.choice(["main", "main", "develop", "feature/sprint-board"]), commit_sha="%040x" % rnd.getrandbits(160),
                           status="success" if ok else "failure", source=rnd.choice(["manual", "webhook"]), duration_seconds=rnd.randint(48, 190) if ok else rnd.randint(20, 90),
                           started_at=now - timedelta(days=n * 1.5, hours=rnd.randint(0, 6))))
    db.commit()
    return len(created_issues)
