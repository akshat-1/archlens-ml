"""The local dashboard API reads files and starts workers that run repo code, so it must only
answer this machine (DNS rebinding) and only take changes from the dashboard itself (CSRF)."""

import pytest
from fastapi.testclient import TestClient

from archlens.server import create_app, make_state

pytestmark = pytest.mark.notorch


@pytest.fixture
def app(examples):
    return create_app(make_state([examples / "mini_dit"], tier="1"))


def _client(app, host="127.0.0.1:8765"):
    return TestClient(app, base_url=f"http://{host}")


@pytest.mark.parametrize("host", ["127.0.0.1:8765", "localhost:8765", "[::1]:8765"])
def test_dashboard_reads_work_on_this_machine(app, host):
    assert _client(app, host).get("/api/meta").status_code == 200


def test_foreign_host_is_refused_for_reads_and_writes(app):
    # DNS rebinding: evil.example resolves to 127.0.0.1, so the browser sends its own name as Host
    c = _client(app, "evil.example:8765")
    assert c.get("/api/meta").status_code == 400
    assert c.get("/api/fs/browse").status_code == 400
    assert c.post("/api/projects", json={"path": "/tmp"}, headers={"X-ArchLens": "1"}).status_code == 400


@pytest.mark.parametrize("headers", [
    {},                                                        # a plain cross-site form / fetch
    {"Content-Type": "text/plain"},
    {"X-ArchLens": "1", "Origin": "https://evil.example"},     # header present but foreign origin
    {"X-ArchLens": "1", "Sec-Fetch-Site": "cross-site"},
])
def test_changes_without_the_dashboard_header_or_from_other_sites_are_refused(app, headers):
    c = _client(app)
    pid = c.get("/api/meta").json()["projects"][0]["id"]
    for method, path in [("POST", f"/api/projects/{pid}/reanalyze"), ("POST", f"/api/projects/{pid}/jobs"),
                         ("PUT", f"/api/projects/{pid}/layout-overrides"),
                         ("POST", f"/api/projects/{pid}/edit/apply")]:
        r = c.request(method, path, content=b"{}", headers=headers)
        assert r.status_code == 403, (method, path, headers)


def test_the_dashboard_itself_can_make_changes(app):
    c = _client(app)
    pid = c.get("/api/meta").json()["projects"][0]["id"]
    for origin in (None, "http://127.0.0.1:8765", "http://localhost:5173"):  # app, and the vite dev server
        h = {"X-ArchLens": "1", **({"Origin": origin} if origin else {})}
        assert c.post(f"/api/projects/{pid}/reanalyze", headers=h).status_code == 200


def test_all_interfaces_mode_skips_the_host_check_but_still_guards_changes(examples):
    c = TestClient(create_app(make_state([examples / "mini_dit"], tier="1"), allowed_hosts=None),
                   base_url="http://192.168.1.20:8765")
    assert c.get("/api/meta").status_code == 200
    pid = c.get("/api/meta").json()["projects"][0]["id"]
    assert c.post(f"/api/projects/{pid}/reanalyze").status_code == 403
