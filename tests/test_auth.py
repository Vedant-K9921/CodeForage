"""Unit tests for auth.py: password hashing, tokens and 'who is logged in?'."""

from datetime import datetime, timedelta, timezone

import pytest
from jose import jwt
from starlette.requests import Request

import auth
import database
import models


def request_with_cookie(token=None):
    headers = [(b"cookie", f"access_token={token}".encode())] if token else []
    return Request({"type": "http", "headers": headers})


@pytest.fixture
def db():
    session = database.SessionLocal()
    yield session
    session.close()


@pytest.fixture
def user(db):
    u = models.User(username="alice", email="a@example.com", hashed_password="x")
    db.add(u)
    db.commit()
    return u


# ---------------------------------------------------------------- passwords
def test_password_is_not_stored_in_plain_text():
    hashed = auth.get_password_hash("secret1")
    assert hashed != "secret1"
    assert "secret1" not in hashed


def test_correct_password_verifies():
    assert auth.verify_password("secret1", auth.get_password_hash("secret1"))


def test_wrong_password_is_rejected():
    assert not auth.verify_password("other", auth.get_password_hash("secret1"))


def test_same_password_gets_a_different_hash_each_time():
    assert auth.get_password_hash("secret1") != auth.get_password_hash("secret1")


# ---------------------------------------------------------------- tokens
def test_token_contains_username_and_a_future_expiry():
    token = auth.create_access_token("alice")
    payload = jwt.decode(token, auth.SECRET_KEY, algorithms=[auth.ALGORITHM])
    assert payload["sub"] == "alice"
    assert datetime.fromtimestamp(payload["exp"], timezone.utc) > datetime.now(timezone.utc)


def test_token_cannot_be_read_with_the_wrong_key():
    token = auth.create_access_token("alice")
    with pytest.raises(Exception):
        jwt.decode(token, "a-different-key", algorithms=[auth.ALGORITHM])


# ---------------------------------------------------------------- get_current_user
def test_valid_cookie_returns_the_user(db, user):
    request = request_with_cookie(auth.create_access_token("alice"))
    assert auth.get_current_user(request, db).username == "alice"


def test_no_cookie_means_not_logged_in(db):
    assert auth.get_current_user(request_with_cookie(), db) is None


def test_garbage_token_means_not_logged_in(db, user):
    assert auth.get_current_user(request_with_cookie("not-a-token"), db) is None


def test_token_for_unknown_user_means_not_logged_in(db):
    request = request_with_cookie(auth.create_access_token("ghost"))
    assert auth.get_current_user(request, db) is None


def test_expired_token_means_not_logged_in(db, user):
    expired = datetime.now(timezone.utc) - timedelta(minutes=1)
    token = jwt.encode({"sub": "alice", "exp": expired}, auth.SECRET_KEY, algorithm=auth.ALGORITHM)
    assert auth.get_current_user(request_with_cookie(token), db) is None


def test_token_signed_with_another_key_means_not_logged_in(db, user):
    future = datetime.now(timezone.utc) + timedelta(hours=1)
    token = jwt.encode({"sub": "alice", "exp": future}, "wrong-key", algorithm=auth.ALGORITHM)
    assert auth.get_current_user(request_with_cookie(token), db) is None
