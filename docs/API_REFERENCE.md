# BugFlow API reference

Interactive docs: `/docs` (Swagger) and `/openapi.json`. Write endpoints need `Authorization: Bearer <token>` from `POST /api/auth/login`.
Roles: ADMIN, MANAGER, DEVELOPER, TESTER (see README).

| Method | Path | Summary |
|---|---|---|
| GET | `/api/analytics/breakdown` | Breakdown |
| GET | `/api/analytics/flow` | Flow |
| GET | `/api/analytics/summary` | Analytics Summary |
| GET | `/api/analytics/trends` | Analytics Trends |
| GET | `/api/analytics/velocity` | Velocity |
| POST | `/api/auth/login` | Login |
| POST | `/api/auth/register` | Register |
| GET | `/api/backlog` | Backlog |
| POST | `/api/backlog/assign` | Assign To Sprint |
| GET | `/api/cicd/runs` | List Runs |
| POST | `/api/cicd/runs` | Record Run |
| DELETE | `/api/cicd/runs/{run_id}` | Delete Run |
| GET | `/api/cicd/summary` | Cicd Summary |
| POST | `/api/cicd/sync` | Sync Runs |
| POST | `/api/cicd/webhook` | Cicd Webhook |
| GET | `/api/cicd/workflow` | Workflow File |
| POST | `/api/demo/seed` | Seed Demo Endpoint |
| GET | `/api/github/commits` | Github Commits |
| GET | `/api/github/links` | Github Links |
| GET | `/api/github/pulls` | Github Pulls |
| GET | `/api/github/status` | Github Status |
| GET | `/api/issues` | Get Issues |
| POST | `/api/issues` | Create Issue |
| GET | `/api/issues/{issue_id}` | Get Issue |
| PATCH | `/api/issues/{issue_id}` | Update Issue |
| DELETE | `/api/issues/{issue_id}` | Delete Issue |
| GET | `/api/issues/{issue_id}/comments` | List Comments |
| POST | `/api/issues/{issue_id}/comments` | Add Comment |
| POST | `/api/issues/{issue_id}/github-commit` | Link Commit |
| DELETE | `/api/issues/{issue_id}/github-commit` | Unlink Commit |
| GET | `/api/me` | Me |
| GET | `/api/projects` | Get Projects |
| POST | `/api/projects` | Create Project |
| PATCH | `/api/projects/{project_id}` | Update Project |
| DELETE | `/api/projects/{project_id}` | Delete Project |
| GET | `/api/reports/export/{kind}.csv` | Export Csv |
| GET | `/api/reports/monthly` | Monthly Report |
| GET | `/api/reports/sprints` | Sprint Report |
| GET | `/api/sprints` | List Sprints |
| POST | `/api/sprints` | Create Sprint |
| PATCH | `/api/sprints/{sprint_id}` | Update Sprint |
| DELETE | `/api/sprints/{sprint_id}` | Delete Sprint |
| GET | `/api/sprints/{sprint_id}/board` | Sprint Board |
| POST | `/api/sprints/{sprint_id}/complete` | Complete Sprint |
| POST | `/api/sprints/{sprint_id}/start` | Start Sprint |
| GET | `/api/team` | Team |
| PATCH | `/api/team/{user_id}/role` | Change Role |
| GET | `/health` | Health |
