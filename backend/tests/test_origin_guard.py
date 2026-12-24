"""Tests for the websites that may call the API, and for error responses."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from app.config import Settings
from app.main import app

OTHER_WEBSITE = "https://other-website.example"
FRONTEND = "http://localhost:3000"
WEBSOCKET = "/ws/simulation/unknown"


@pytest.fixture
def client():
    return TestClient(app)


def test_other_website_cannot_run_a_command(client):
    from app.api.simulation import _simulations

    before = set(_simulations)
    response = client.post("/api/simulation/create", json={}, headers={"Origin": OTHER_WEBSITE})
    assert response.status_code == 403
    assert response.json() == {"error": "Origin not allowed"}
    assert "access-control-allow-origin" not in response.headers
    assert set(_simulations) == before

    # The same request runs when it comes from the frontend.
    response = client.post("/api/simulation/create", json={}, headers={"Origin": FRONTEND})
    assert response.status_code == 200
    created = set(_simulations) - before
    assert len(created) == 1
    _simulations.pop(created.pop())


@pytest.mark.parametrize(
    "origin", [OTHER_WEBSITE, "null", "http://localhost:3000.other.example", "http://[", ""]
)
def test_unlisted_origins_are_refused(client, origin):
    assert client.get("/health", headers={"Origin": origin}).status_code == 403


def test_other_website_gets_no_preflight_approval(client):
    response = client.options(
        "/api/simulation/create",
        headers={"Origin": OTHER_WEBSITE, "Access-Control-Request-Method": "POST"},
    )
    assert response.status_code == 403


def test_other_website_cannot_open_the_websocket(client):
    with pytest.raises(WebSocketDisconnect) as refused:
        with client.websocket_connect(WEBSOCKET, headers={"Origin": OTHER_WEBSITE}):
            pass
    assert refused.value.code == 1008


@pytest.mark.parametrize("headers", [{"Origin": FRONTEND}, {}])
def test_frontend_and_tools_still_work(client, headers):
    assert client.get("/health", headers=headers).status_code == 200
    with client.websocket_connect(WEBSOCKET, headers=headers) as websocket:
        assert websocket.receive_json()["type"] == "error"  # reached the route


def test_frontend_is_approved_without_credentials(client):
    response = client.get("/health", headers={"Origin": FRONTEND, "Cookie": "a=b"})
    assert response.headers["access-control-allow-origin"] == FRONTEND
    assert "access-control-allow-credentials" not in response.headers


def test_own_documentation_page_still_works(client):
    from app.api.simulation import _simulations

    assert client.get("/docs").status_code == 200
    headers = {"Origin": "http://localhost:8000"}
    assert client.get("/openapi.json", headers=headers).status_code == 200

    before = set(_simulations)
    response = client.post("/api/simulation/create", json={}, headers=headers)
    assert response.status_code == 200
    _simulations.pop((set(_simulations) - before).pop())


def test_a_website_that_points_its_name_at_this_server_is_refused():
    rebound = TestClient(app, base_url="http://other-website.example:8000")
    headers = {"Origin": "http://other-website.example:8000"}
    assert rebound.post("/api/simulation/create", json={}, headers=headers).status_code == 403


def test_scheme_and_port_are_part_of_the_origin(client):
    for origin in ("https://localhost:3000", "http://localhost:3001", "http://localhost"):
        assert client.get("/health", headers={"Origin": origin}).status_code == 403


@pytest.mark.parametrize(
    "value",
    [" https://a.example/ , https://B.example,", '["https://a.example", "https://b.example/"]'],
)
def test_origins_are_read_from_a_comma_separated_or_json_setting(monkeypatch, value):
    monkeypatch.setenv("CORS_ORIGINS", value)
    settings = Settings(_env_file=None)
    assert settings.allowed_origins == ["https://a.example", "https://b.example"]


@pytest.mark.parametrize(
    "value, origin",
    [
        ("https://a.example:443", "https://a.example"),
        ("http://a.example:80/", "http://a.example"),
        ("https://a.example:80", "https://a.example:80"),
        ("http://a.example:443", "http://a.example:443"),
        ("https://a.example:8443", "https://a.example:8443"),
        ("http://[::1]:80", "http://[::1]"),
        ("*", "*"),
    ],
)
def test_default_ports_are_left_out_as_browsers_do(value, origin):
    assert Settings(_env_file=None, cors_origins=value).allowed_origins == [origin]


def test_an_empty_setting_allows_no_website():
    assert Settings(_env_file=None, cors_origins="").allowed_origins == []


def test_the_repository_env_file_is_read_and_a_local_one_wins():
    root = Path(__file__).resolve().parents[2]
    assert [Path(p) for p in Settings.model_config["env_file"]] == [root / ".env", Path(".env")]


def test_the_later_env_file_wins_and_the_environment_wins_over_both(monkeypatch, tmp_path):
    monkeypatch.delenv("CORS_ORIGINS", raising=False)
    files = (tmp_path / "repository.env", tmp_path / "local.env")
    files[0].write_text("CORS_ORIGINS=https://repository.example", encoding="utf-8")
    assert Settings(_env_file=files).allowed_origins == ["https://repository.example"]
    files[1].write_text("CORS_ORIGINS=https://local.example", encoding="utf-8")
    assert Settings(_env_file=files).allowed_origins == ["https://local.example"]
    monkeypatch.setenv("CORS_ORIGINS", "https://environment.example")
    assert Settings(_env_file=files).allowed_origins == ["https://environment.example"]


def test_example_configuration_can_be_loaded(monkeypatch, tmp_path):
    monkeypatch.delenv("CORS_ORIGINS", raising=False)
    example = (Path(__file__).parents[2] / ".env.example").read_text(encoding="utf-8")
    assert FRONTEND in example
    copy = tmp_path / ".env"
    copy.write_text(example.replace(FRONTEND, "https://from-the-file.example"), encoding="utf-8")
    assert "https://from-the-file.example" in Settings(_env_file=copy).allowed_origins


@pytest.mark.parametrize("origin", [FRONTEND, None])
def test_error_response_hides_internal_details(monkeypatch, origin):
    class Broken:
        def __len__(self):
            raise RuntimeError("/srv/private.db")

    monkeypatch.setattr("app.api.simulation._simulations", Broken())
    headers = {"Origin": origin} if origin else {}
    response = TestClient(app, raise_server_exceptions=False).get("/health", headers=headers)
    assert response.status_code == 500
    assert response.json() == {"error": "Internal server error"}
    assert response.headers.get("access-control-allow-origin") == origin
