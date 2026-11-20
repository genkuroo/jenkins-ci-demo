import importlib

import pytest


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("GIT_COMMIT", "a" * 40)
    monkeypatch.setenv("BUILD_NUMBER", "42")
    monkeypatch.setenv("BUILT_AT", "2026-11-09T12:00:00+00:00")
    import app as app_module

    importlib.reload(app_module)
    return app_module.app.test_client()


def test_page_shows_build_number_and_commit(client):
    html = client.get("/").get_data(as_text=True)
    assert "#42" in html
    assert "aaaaaaa" in html
    assert "/commit/" + "a" * 40 in html


def test_build_json_matches_env(client):
    data = client.get("/build.json").get_json()
    assert data["commit"] == "a" * 40
    assert data["build_number"] == 42
    assert data["built_at"] == "2026-11-09T12:00:00+00:00"
    assert data["deployed_at"]


def test_healthz(client):
    assert client.get("/healthz").get_json() == {"status": "ok"}


def test_missing_build_info_does_not_crash(monkeypatch):
    for var in ("GIT_COMMIT", "BUILD_NUMBER", "BUILT_AT"):
        monkeypatch.delenv(var, raising=False)
    import app as app_module

    importlib.reload(app_module)
    client = app_module.app.test_client()
    assert client.get("/").status_code == 200
    assert client.get("/build.json").get_json()["build_number"] is None
