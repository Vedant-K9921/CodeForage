"""API tests: sign up, login, logout, profiles and search."""

import pytest


def register(client, username="alice", email=None, password="secret1"):
    return client.post(
        "/api/register",
        json={"username": username, "email": email or f"{username}@example.com", "password": password},
    )


# ---------------------------------------------------------------- register
def test_me_is_null_when_logged_out(anon):
    assert anon.get("/api/me").json() is None


def test_register_creates_an_account(anon):
    r = register(anon)
    assert r.status_code == 200
    assert r.json() == {"username": "alice"}


def test_duplicate_username_is_rejected(anon):
    register(anon, "alice", "a@example.com")
    r = register(anon, "alice", "other@example.com")
    assert r.status_code == 400
    assert "already taken" in r.json()["detail"]


def test_duplicate_email_is_rejected(anon):
    register(anon, "alice", "same@example.com")
    assert register(anon, "bob", "same@example.com").status_code == 400


@pytest.mark.parametrize("name", ["api", "login", "register", "dashboard", "search", "repo", "Login"])
def test_reserved_usernames_are_rejected(anon, name):
    assert register(anon, name).status_code == 400


@pytest.mark.parametrize("name", ["bad name", "a/b", "../x", "x;y", ""])
def test_invalid_usernames_are_rejected(anon, name):
    assert register(anon, name).status_code == 400


def test_short_password_is_rejected(anon):
    r = register(anon, password="123")
    assert r.status_code == 400
    assert "at least 6" in r.json()["detail"]


def test_register_with_missing_fields_is_422(anon):
    assert anon.post("/api/register", json={"username": "alice"}).status_code == 422


# ---------------------------------------------------------------- login / logout
def test_login_sets_cookie_and_me_returns_the_user(anon):
    register(anon)
    r = anon.post("/api/login", json={"username": "alice", "password": "secret1"})
    assert r.status_code == 200
    assert r.json()["username"] == "alice"
    assert "access_token" in r.headers["set-cookie"]
    assert "httponly" in r.headers["set-cookie"].lower()
    assert anon.get("/api/me").json()["username"] == "alice"


def test_wrong_password_is_401(anon):
    register(anon)
    r = anon.post("/api/login", json={"username": "alice", "password": "nope"})
    assert r.status_code == 401
    assert r.json()["detail"] == "Invalid username or password"


def test_unknown_user_is_401(anon):
    assert anon.post("/api/login", json={"username": "ghost", "password": "secret1"}).status_code == 401


def test_logout_clears_the_session(alice):
    assert alice.get("/api/me").json() is not None
    r = alice.post("/api/logout")
    assert r.status_code == 200
    assert alice.get("/api/me").json() is None


def test_passwords_are_never_returned(alice):
    assert "password" not in str(alice.get("/api/me").json()).lower()


# ---------------------------------------------------------------- profiles
def test_profile_lists_repositories(alice, anon):
    alice.post("/api/repos", json={"name": "one"})
    alice.post("/api/repos", json={"name": "two"})
    data = anon.get("/api/users/alice").json()
    assert data["username"] == "alice"
    assert sorted(r["name"] for r in data["repos"]) == ["one", "two"]


def test_private_repos_only_show_for_the_owner(alice, bob, anon):
    alice.post("/api/repos", json={"name": "public"})
    alice.post("/api/repos", json={"name": "secret", "is_private": True})
    assert len(alice.get("/api/users/alice").json()["repos"]) == 2
    assert [r["name"] for r in bob.get("/api/users/alice").json()["repos"]] == ["public"]
    assert [r["name"] for r in anon.get("/api/users/alice").json()["repos"]] == ["public"]


def test_unknown_profile_is_404(anon):
    assert anon.get("/api/users/nobody").status_code == 404


# ---------------------------------------------------------------- search
def test_search_finds_public_repositories(alice, anon):
    alice.post("/api/repos", json={"name": "Weather-App", "description": "forecast"})
    results = anon.get("/api/search", params={"q": "weather"}).json()
    assert [(r["owner"], r["name"]) for r in results] == [("alice", "Weather-App")]


def test_search_never_returns_private_repositories(alice, anon):
    alice.post("/api/repos", json={"name": "secret-stuff", "is_private": True})
    assert anon.get("/api/search", params={"q": "secret"}).json() == []


def test_empty_search_returns_nothing(alice, anon):
    alice.post("/api/repos", json={"name": "demo"})
    assert anon.get("/api/search", params={"q": ""}).json() == []
    assert anon.get("/api/search", params={"q": "   "}).json() == []
