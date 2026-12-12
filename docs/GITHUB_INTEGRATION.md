# GitHub integration

1. Create a repository and (for private repos) a fine-grained token with **read-only** access to Contents, Pull requests and Actions.
2. In `.env`:
   ```
   GITHUB_REPOSITORY=owner/repository
   GITHUB_TOKEN=github_pat_xxx
   ```
3. Start with `python -m uvicorn app.main:app --reload --env-file .env`.
4. The **GitHub** page then shows live repository info, commits and pull requests. Without these settings it shows clearly labelled demo data.
5. Link a commit to an issue from the GitHub page or `POST /api/issues/{id}/github-commit`.

Never commit `.env` or put the token in frontend code.

## CI/CD reporting
* `.github/workflows/ci.yml` runs the tests on every push and pull request.
* **Sync GitHub Actions** on the CI/CD page imports recent workflow runs.
* Optional callback: set `CICD_WEBHOOK_TOKEN` in `.env`, and add repository secrets `BUGFLOW_BASE_URL` (a publicly reachable HTTPS URL) and
  `BUGFLOW_TOKEN` (same value). The workflow then posts each result to `/api/cicd/webhook`. A local `127.0.0.1` URL is not reachable from GitHub runners.
