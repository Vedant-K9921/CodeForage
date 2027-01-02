"""Tests for the database models and their default values."""

import pytest
from sqlalchemy.exc import IntegrityError

import database
import models


@pytest.fixture
def db():
    session = database.SessionLocal()
    yield session
    session.close()


@pytest.fixture
def owner_and_repo(db):
    owner = models.User(username="alice", email="a@example.com", hashed_password="x")
    db.add(owner)
    db.commit()
    repo = models.Repository(name="demo", owner_id=owner.id)
    db.add(repo)
    db.commit()
    return owner, repo


def test_timestamps_are_naive_utc():
    assert models.now().tzinfo is None


def test_repository_defaults_to_public(owner_and_repo):
    assert owner_and_repo[1].is_private is False


def test_issue_defaults_to_open_with_a_timestamp(db, owner_and_repo):
    owner, repo = owner_and_repo
    issue = models.Issue(title="Bug", repo_id=repo.id, author_id=owner.id)
    db.add(issue)
    db.commit()
    assert issue.status == "Open"
    assert issue.created_at is not None


def test_pull_request_defaults_to_open(db, owner_and_repo):
    owner, repo = owner_and_repo
    pr = models.PullRequest(
        title="PR", source_branch="a", target_branch="b", repo_id=repo.id, author_id=owner.id
    )
    db.add(pr)
    db.commit()
    assert pr.status == "Open"


def test_comments_belong_to_their_issue(db, owner_and_repo):
    owner, repo = owner_and_repo
    issue = models.Issue(title="Bug", repo_id=repo.id, author_id=owner.id)
    db.add(issue)
    db.commit()
    db.add(models.Comment(content="hi", issue_id=issue.id, author_id=owner.id))
    db.commit()
    assert [c.content for c in issue.comments] == ["hi"]


def test_usernames_must_be_unique(db, owner_and_repo):
    db.add(models.User(username="alice", email="other@example.com", hashed_password="x"))
    with pytest.raises(IntegrityError):
        db.commit()
