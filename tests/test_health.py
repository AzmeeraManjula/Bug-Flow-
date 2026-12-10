from fastapi.testclient import TestClient
from app.main import app, MODULES

client = TestClient(app)

def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"

def test_dashboard_page():
    response = client.get("/")
    assert response.status_code == 200
    assert "BugFlow" in response.text

def test_all_ten_modules_render_with_sidebar():
    assert len(MODULES) == 10
    for slug, title, _ in MODULES:
        r = client.get(f"/{slug}")
        assert r.status_code == 200, slug
        assert f'<a href="/{slug}" class=active>' in r.text
        assert all(f'href="/{s}"' in r.text for s, _, _ in MODULES)
        assert "{{" not in r.text.replace("${{", "")  # no unreplaced template tokens
        assert client.get(f"/static/js/{slug}.js").status_code == 200
