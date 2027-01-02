"""Shared test setup.

The tests NEVER touch your real gitclone.db or repos/ folder. Before any app
module is imported, the database URL and the repositories folder are pointed
at a temporary directory. Every test then starts from a clean, empty state.
"""

import os
import shutil
import tempfile
from pathlib import Path

_TMP = Path(tempfile.mkdtemp(prefix="codeforage-tests-"))
os.environ["DATABASE_URL"] = f"sqlite:///{(_TMP / 'test.db').as_posix()}"
os.environ["REPOS_DIR"] = str(_TMP / "repos")
os.environ.setdefault("SECRET_KEY", "test-secret-key")

import pytest  # noqa: E402
from fastapi import FastAPI  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

import database  # noqa: E402
import models  # noqa: E402
from api import router  # noqa: E402

REPOS_DIR = os.environ["REPOS_DIR"]


@pytest.fixture(autouse=True)
def clean_state():
    """Empty database and empty repos folder before every test."""
    models.Base.metadata.drop_all(bind=database.engine)
    models.Base.metadata.create_all(bind=database.engine)
    shutil.rmtree(REPOS_DIR, ignore_errors=True)
    os.makedirs(REPOS_DIR, exist_ok=True)
    yield


def pytest_sessionfinish(session, exitstatus):
    database.engine.dispose()
    shutil.rmtree(_TMP, ignore_errors=True)


@pytest.fixture
def app():
    application = FastAPI()
    application.include_router(router)
    return application


def register_and_login(app, username, password="secret1"):
    """Return a TestClient that is logged in as `username`."""
    client = TestClient(app)
    body = {"username": username, "email": f"{username}@example.com", "password": password}
    assert client.post("/api/register", json=body).status_code == 200
    login = client.post("/api/login", json={"username": username, "password": password})
    assert login.status_code == 200
    return client


@pytest.fixture
def anon(app):
    """A visitor who is not logged in."""
    return TestClient(app)


@pytest.fixture
def alice(app):
    return register_and_login(app, "alice")


@pytest.fixture
def bob(app):
    return register_and_login(app, "bob")


@pytest.fixture
def carl(app):
    return register_and_login(app, "carl")


@pytest.fixture
def demo(alice):
    """alice, who owns a public repo `demo` containing README.md and src/app.py."""
    assert alice.post("/api/repos", json={"name": "demo", "description": "A demo"}).status_code == 200
    for name, content in [("README.md", "# Hello\n"), ("src/app.py", "print('hi')\n")]:
        r = alice.post(
            "/api/repos/alice/demo/files",
            json={"filename": name, "content": content, "message": f"add {name}"},
        )
        assert r.status_code == 200, r.text
    return alice


@pytest.fixture
def feature(demo):
    """Like `demo`, plus a `feature` branch that has one extra file (feat.txt)."""
    r = demo.post("/api/repos/alice/demo/branches", json={"name": "feature", "from_branch": "main"})
    assert r.status_code == 200, r.text
    r = demo.post(
        "/api/repos/alice/demo/files",
        json={"filename": "feat.txt", "content": "new\n", "message": "add feat", "branch": "feature"},
    )
    assert r.status_code == 200, r.text
    return demo
