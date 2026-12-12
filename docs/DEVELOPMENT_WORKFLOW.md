# Development workflow

* `main` is always releasable. Work on short branches: `feature/<name>`, `fix/<name>`.
* Commit messages: `type: summary (BUG-123)`, with types `feat`, `fix`, `docs`, `test`, `chore`. Include the issue id so commits can be linked in BugFlow.
* Open a pull request into `main`; CI (`pytest -q`) must pass before merging.
* Keep API changes backward compatible (add, do not rename or remove) and update `docs/API_REFERENCE.md`.
* Run locally: `python -m uvicorn app.main:app --reload --env-file .env`. Tests: `pytest -q` (temporary database; never touches `bugflow.db`).
