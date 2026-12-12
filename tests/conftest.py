import os, tempfile
# Use an isolated database for tests; must be set before the app is imported.
_tmp = tempfile.mkdtemp()
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp}/test.db"
os.environ["SECRET_KEY"] = "test-secret"
os.environ["CICD_WEBHOOK_TOKEN"] = "hook-token"
os.environ["BUGFLOW_AUTO_SEED"] = "0"
# GitHub Actions sets GITHUB_REPOSITORY itself, which would switch BugFlow's GitHub connector on during tests.
os.environ["GITHUB_REPOSITORY"] = ""
os.environ["GITHUB_TOKEN"] = ""
# GitHub Actions sets GITHUB_REPOSITORY itself, which would switch BugFlow's GitHub connector on during tests.
os.environ["GITHUB_REPOSITORY"] = ""
os.environ["GITHUB_TOKEN"] = ""