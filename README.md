# BugFlow – Issue Tracking Platform

FastAPI + SQLAlchemy backend, multi-page HTML/CSS/JS frontend, Chart.js analytics, JWT auth with roles,
GitHub integration, CI/CD tracking and GitHub Actions CI.

## Screenshots
Captured from the running app with the built-in sample data (162 issues, 11 sprints, 60 CI/CD runs).

**Dashboard**
![Dashboard](docs/screenshots/dashboard.png)

**Analytics**
![Analytics](docs/screenshots/analytics.png)

**Sprint Planning (sprints and board)**
![Sprint Planning](docs/screenshots/sprints.png)

<details><summary>More pages: Projects, Issues, Backlog, Team, Reports, GitHub, CI/CD</summary>

![Projects](docs/screenshots/projects.png)
![Issues](docs/screenshots/issues.png)
![Backlog](docs/screenshots/backlog.png)
![Team](docs/screenshots/team.png)
![Reports](docs/screenshots/reports.png)
![GitHub](docs/screenshots/github.png)
![CI/CD](docs/screenshots/cicd.png)
</details>

## Modules (left sidebar)
| # | Module | URL | What it does |
|---|--------|-----|--------------|
| 1 | Dashboard | `/dashboard` (also `/`) | KPIs, trends, active sprint, latest CI run, recent issues |
| 2 | Projects | `/projects` | Create / edit / delete projects with issue counts |
| 3 | Issues | `/issues` | Create, filter, edit, delete, comment, change status, link commits |
| 4 | Backlog | `/backlog` | Unplanned open issues: prioritise, estimate, bulk-add to a sprint |
| 5 | Sprint Planning | `/sprints` | Create / start / complete sprints, drag-and-drop board, burndown |
| 6 | Team | `/team` | Members, roles, workload |
| 7 | Reports | `/reports` | Monthly volume, sprint report, CSV exports |
| 8 | Analytics | `/analytics` | Created vs resolved, velocity, severity/type/priority/module/assignee |
| 9 | GitHub | `/github` | Repo status, commits, pull requests, commit-to-issue links |
| 10 | CI/CD | `/cicd` | Pipeline runs (GitHub Actions sync, webhook, manual), workflow viewer |

API docs: `/docs`. Sign in / create account: `/login`.

## Run locally (Windows PowerShell)
```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
uvicorn app.main:app --reload
```
macOS/Linux: `python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt && cp .env.example .env && uvicorn app.main:app --reload`

Open http://127.0.0.1:8000/. Environment variables from `.env` are read by your shell/IDE; with plain `uvicorn`, use
`uvicorn app.main:app --reload --env-file .env`.

## First use (data is preloaded)
On first start, if the workspace has no issues, BugFlow creates the admin account and loads sample data automatically:
160+ issues across 3 projects, 11 sprints (8 completed, 1 active, 2 planned), comments, linked commits, 60 CI/CD runs and a 5-person team.

* **Admin login:** username `Azmeera Manjula`, password `BugFlow@123` (change via `BUGFLOW_ADMIN_PASSWORD` before first start).
* Teammates (`Ravi Kumar`, `Meera Nair`, `Kiran Rao`, `Asha Reddy`) use the same demo password.
* If you already have a `bugflow.db` with real issues, nothing is overwritten; only the admin account is added.
* To start clean with fresh sample data, stop the server and delete `bugflow.db`.
* Set `BUGFLOW_AUTO_SEED=0` in `.env` to disable auto-loading.
* Pages can be viewed without signing in; creating/editing requires a login at `/login`.

## Roles
ADMIN: everything, incl. changing roles. MANAGER: sprints, deleting projects/runs, demo data. DEVELOPER: record/sync CI runs.
TESTER: issues, comments, backlog. Later accounts cannot self-register as ADMIN.

## Upgrading from Milestone 1–2
Start the app against your existing `bugflow.db`: new tables are created and the two new issue columns
(`sprint_id`, `story_points`) are added automatically. Existing issues, users and projects are untouched, and all earlier
endpoints (`/api/issues`, `/api/analytics/summary`, `/api/analytics/trends`, `/api/reports/monthly`,
`/api/github/commits`, `/api/issues/{id}/github-commit`, auth) behave as before.

## GitHub
```env
GITHUB_REPOSITORY=owner/repository
GITHUB_TOKEN=github_pat_xxx
```
Token is optional for public repos. Restart the server. Never put the token in frontend code.

## CI/CD
* `.github/workflows/ci.yml` runs `pytest` on every push/PR.
* **Sync GitHub Actions** (CI/CD page) imports recent workflow runs (needs GitHub configured).
* **Webhook**: set `CICD_WEBHOOK_TOKEN`, then `POST /api/cicd/webhook` with header `X-BugFlow-Token` (example on the CI/CD page).
* **Record run** adds one manually.

## Tests
```powershell
pytest -q
```
Tests use a temporary database and never touch `bugflow.db`.

## PostgreSQL (optional)
`pip install "psycopg[binary]"`, then `DATABASE_URL=postgresql+psycopg://postgres:PASSWORD@localhost:5432/bugflow`.

## Notes
* Charts and KPIs are computed from the database; nothing is hardcoded. Unestimated issues count as 1 point in sprint maths.
* Before public deployment: set a strong `SECRET_KEY`, restrict CORS in `app/main.py`, use HTTPS, add migrations (Alembic) and audit logging.
* Charts load Chart.js from a CDN, so an internet connection is needed for the browser.

## Documentation
`docs/API_REFERENCE.md`, `docs/GITHUB_INTEGRATION.md`, `docs/DEVELOPMENT_WORKFLOW.md`, `docs/TEST_PLAN.md`,
`postman/BugFlow_API.postman_collection.json`, `LICENSE` (MIT), `THIRD_PARTY_NOTICES.md`.

## Publish to your GitHub
1. On github.com create a **new empty repository** (no README, no .gitignore, no license).
2. Run `.\push_to_github.ps1 -RepoUrl https://github.com/YOUR_USERNAME/BugFlow.git` (PowerShell, from this folder), or run the commands in that script by hand.
3. When Git asks you to sign in, use the browser prompt or a personal access token as the password.
