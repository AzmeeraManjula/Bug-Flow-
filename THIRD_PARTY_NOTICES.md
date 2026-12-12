# Third-party software

BugFlow depends on packages listed in `requirements.txt` (FastAPI, Uvicorn, SQLAlchemy, Pydantic, python-jose, pwdlib, httpx, pytest)
and loads Chart.js and the Inter font from public CDNs in the browser. Each keeps its own license; they are not relicensed by BugFlow's MIT license.

Before a release, review them, for example:
```bash
pip install pip-licenses
pip-licenses --format=markdown --with-urls > docs/DEPENDENCY_LICENSES.md
```
