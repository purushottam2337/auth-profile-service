"""Automated tests. Run with:  python -m pytest"""
import sqlite3
from contextlib import closing

import jwt
import pytest

from app import create_app

SECRET = "test-only-secret-key-that-is-long-enough-123"
CREDS = {"email": "asha@example.com", "password": "Secret123"}


@pytest.fixture
def app(tmp_path):
    return create_app({"SECRET_KEY": SECRET, "DATABASE_PATH": str(tmp_path / "test.db")})


@pytest.fixture
def client(app):
    return app.test_client()


def login(client, creds=CREDS):
    client.post("/api/v1/auth/register", json=creds)
    token = client.post("/api/v1/auth/login", json=creds).get_json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_register_returns_user_without_password(client):
    res = client.post("/api/v1/auth/register", json=CREDS)
    assert res.status_code == 201
    assert set(res.get_json()["user"]) == {"id", "email", "created_at"}


def test_duplicate_email_is_rejected_ignoring_case(client):
    client.post("/api/v1/auth/register", json=CREDS)
    res = client.post("/api/v1/auth/register", json={**CREDS, "email": "ASHA@example.com"})
    assert res.status_code == 409


@pytest.mark.parametrize("body", [
    {},
    {"email": "not-an-email", "password": "Secret123"},
    {"email": "a@b.com", "password": "short1"},
    {"email": "a@b.com", "password": "onlyletters"},
    {"email": "a@b.com", "password": "Secret123", "is_admin": True},
    {"email": 5, "password": "Secret123"},
    {"email": "a\ud800@b.com", "password": "Secret123"},
    {"email": "a@b.com", "password": "Secret123\ud800"},
])
def test_bad_registration_input(client, body):
    assert client.post("/api/v1/auth/register", json=body).status_code == 422


@pytest.mark.parametrize("raw", ["{broken", "[1, 2]", ""])
def test_body_must_be_a_json_object(client, raw):
    res = client.post("/api/v1/auth/register", data=raw, content_type="application/json")
    assert res.status_code == 400


def test_password_is_stored_hashed_and_salted(app, client):
    client.post("/api/v1/auth/register", json=CREDS)
    client.post("/api/v1/auth/register", json={**CREDS, "email": "ravi@example.com"})
    with closing(sqlite3.connect(app.config["DATABASE_PATH"])) as db:
        hashes = [row[0] for row in db.execute("SELECT password_hash FROM users")]
    assert all(h.startswith("scrypt:") and CREDS["password"] not in h for h in hashes)
    assert hashes[0] != hashes[1]  # same password, different salt


def test_wrong_password_and_unknown_email_look_identical(client):
    client.post("/api/v1/auth/register", json=CREDS)
    wrong = client.post("/api/v1/auth/login", json={**CREDS, "password": "Wrong1234"})
    unknown = client.post("/api/v1/auth/login", json={**CREDS, "email": "x@example.com"})
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.get_json() == unknown.get_json()


@pytest.mark.parametrize("method,url", [
    ("get", "/api/v1/auth/me"),
    ("post", "/api/v1/auth/logout"),
    ("get", "/api/v1/profile"),
    ("post", "/api/v1/profile"),
    ("patch", "/api/v1/profile"),
])
def test_protected_routes_need_a_token(client, method, url):
    assert getattr(client, method)(url).status_code == 401


@pytest.mark.parametrize("token,code", [
    ("garbage", "invalid_token"),
    (jwt.encode({"sub": "1", "jti": "a", "iat": 1, "exp": 9999999999},
                "attacker-secret-key-of-sufficient-length", "HS256"), "invalid_token"),
    (jwt.encode({"sub": "1", "jti": "a", "iat": 1, "exp": 2}, SECRET, "HS256"), "token_expired"),
    (jwt.encode({"sub": "1", "jti": "a", "iat": 1, "exp": 9999999999}, None, "none"), "invalid_token"),
])
def test_bad_tokens_are_rejected(client, token, code):
    login(client)
    res = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 401
    assert res.get_json()["error"]["code"] == code


def test_logout_revokes_only_that_token(client):
    first, second = login(client), login(client)
    assert client.post("/api/v1/auth/logout", headers=first).status_code == 204
    assert client.get("/api/v1/auth/me", headers=first).status_code == 401
    assert client.get("/api/v1/auth/me", headers=second).status_code == 200


def test_profile_create_read_update(client):
    headers = login(client)
    url = "/api/v1/profile"
    assert client.get(url, headers=headers).status_code == 404
    assert client.patch(url, headers=headers, json={"bio": "x"}).status_code == 404

    res = client.post(url, headers=headers, json={"full_name": "  Asha Rao ", "location": "Pune"})
    assert res.status_code == 201
    assert res.get_json()["profile"]["full_name"] == "Asha Rao"
    assert client.post(url, headers=headers, json={"full_name": "Again"}).status_code == 409

    res = client.patch(url, headers=headers, json={"bio": "Developer", "location": None})
    profile = res.get_json()["profile"]
    assert res.status_code == 200
    assert (profile["full_name"], profile["bio"], profile["location"]) == ("Asha Rao", "Developer", None)
    assert client.get(url, headers=headers).get_json()["profile"] == profile


@pytest.mark.parametrize("body", [
    {},
    {"full_name": None},
    {"full_name": "A"},
    {"phone": "abc"},
    {"date_of_birth": "2001-02-30"},
    {"date_of_birth": "2999-01-01"},
    {"website": "javascript:alert(1)"},
    {"user_id": 99},
    {"bio": "x" * 501},
    {"bio": "bad \ud800 text"},
])
def test_bad_profile_updates(client, body):
    headers = login(client)
    client.post("/api/v1/profile", headers=headers, json={"full_name": "Asha Rao"})
    assert client.patch("/api/v1/profile", headers=headers, json=body).status_code == 422


def test_users_only_see_their_own_profile(client):
    asha = login(client)
    client.post("/api/v1/profile", headers=asha, json={"full_name": "Asha Rao"})
    ravi = login(client, {"email": "ravi@example.com", "password": "Secret123"})
    assert client.get("/api/v1/profile", headers=ravi).status_code == 404


def test_general_errors_are_json(client):
    for res, status in [
        (client.get("/nope"), 404),
        (client.get("/api/v1/auth/login"), 405),
        (client.post("/api/v1/auth/register", json={"email": "a" * 20000}), 413),
    ]:
        assert res.status_code == status
        assert "error" in res.get_json()


def test_app_refuses_to_start_without_a_secret(tmp_path):
    with pytest.raises(RuntimeError):
        create_app({"SECRET_KEY": "", "DATABASE_PATH": str(tmp_path / "x.db")})
