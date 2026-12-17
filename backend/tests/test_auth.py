import pytest

from app import auth
from app.config import settings

CSRF = {"X-Labdex-CSRF": "1"}


def test_hash_and_verify():
    stored = auth.hash_password("s3cret")
    assert stored.startswith("scrypt$")
    assert auth.verify_password("s3cret", stored)
    assert not auth.verify_password("wrong", stored)
    assert not auth.verify_password("s3cret", "garbage")


def test_session_token_is_signed(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "data_dir", tmp_path)
    token = auth.make_session()
    assert auth.read_session(token) == "admin"
    raw, sig = token.rsplit(".", 1)
    assert auth.read_session(f"{raw}.{'A' * len(sig)}") is None
    assert auth.read_session("nonsense") is None


@pytest.fixture
def password_client(client, tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "data_dir", tmp_path)
    monkeypatch.setattr(settings, "auth", "password")
    monkeypatch.setattr(settings, "password_hash", auth.hash_password("pw"))
    auth._failures.clear()
    return client


def test_password_mode(password_client):
    c = password_client
    assert c.get("/api/health").status_code == 200
    assert c.get("/api/auth/me").json() == {"mode": "password", "user": None}
    assert c.get("/api/entities").status_code == 401

    assert c.post("/api/auth/login", json={"password": "pw"}).status_code == 403  # no CSRF header
    assert c.post("/api/auth/login", json={"password": "no"}, headers=CSRF).status_code == 401
    r = c.post("/api/auth/login", json={"password": "pw"}, headers=CSRF)
    assert r.status_code == 200
    cookie = r.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=strict" in cookie

    assert c.get("/api/entities").status_code == 200
    assert c.post("/api/scans").status_code == 403  # writes need the CSRF header
    assert c.post("/api/scans", headers=CSRF).status_code == 200

    c.post("/api/auth/logout")
    assert c.get("/api/entities").status_code == 401


def test_login_is_rate_limited(password_client):
    for _ in range(auth.MAX_FAILURES):
        password_client.post("/api/auth/login", json={"password": "x"}, headers=CSRF)
    r = password_client.post("/api/auth/login", json={"password": "pw"}, headers=CSRF)
    assert r.status_code == 429


def test_proxy_mode(client, monkeypatch):
    monkeypatch.setattr(settings, "auth", "proxy")
    assert client.get("/api/entities").status_code == 401
    ok = client.get("/api/entities", headers={"Remote-User": "david"})
    assert ok.status_code == 200
    me = client.get("/api/auth/me", headers={"Remote-User": "david"}).json()
    assert me == {"mode": "proxy", "user": "david"}

    monkeypatch.setattr(settings, "auth_trusted_proxies", "10.0.0.0/8")
    # The test client connects from "testclient", which is not in 10.0.0.0/8.
    assert client.get("/api/entities", headers={"Remote-User": "david"}).status_code == 401


def test_password_mode_needs_a_password(engine, monkeypatch):
    from fastapi.testclient import TestClient

    from app.main import app

    monkeypatch.setattr(settings, "auth", "password")
    monkeypatch.setattr(settings, "password_hash", None)
    monkeypatch.setattr(settings, "password", None)
    with pytest.raises(RuntimeError), TestClient(app):
        pass
