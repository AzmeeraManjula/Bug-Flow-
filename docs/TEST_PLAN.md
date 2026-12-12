# Test plan

| Area | Check | Automated |
|---|---|---|
| Pages | All 10 module pages render with the sidebar and static scripts | `tests/test_health.py` |
| Auth & roles | First user is ADMIN; non-managers cannot create sprints; 401 without a token | `tests/test_api.py` |
| Issues | Create, validate, update, resolve/reopen, comment, delete | `tests/test_api.py` |
| Backlog & sprints | Assign, start, complete, board, burndown, velocity | `tests/test_api.py` |
| Team, reports, analytics | Roles, CSV export, flow/breakdown endpoints | `tests/test_api.py` |
| GitHub & CI/CD | Demo mode, commit linking, webhook token, run summary | `tests/test_api.py` |
| Sample data | Admin `Azmeera Manjula`, 11 sprints, 140+ issues, 60 CI runs | `tests/test_api.py` |

Manual UAT: sign in, create an issue, drag it across the sprint board, complete the sprint, check Analytics and Reports update.
