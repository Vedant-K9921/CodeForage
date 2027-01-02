"""Unit tests for git_utils.py. These run the real `git` command."""

import os

import pytest

import git_utils

AUTHOR = ("Alice", "alice@example.com")


def commit(repo, branch, filename, content, message="msg"):
    return git_utils.add_file(repo, branch, filename, content, message, *AUTHOR)


@pytest.fixture
def repo(tmp_path):
    """An empty bare repository."""
    return git_utils.create_bare_repo(str(tmp_path / "repos"), "alice", "demo")


@pytest.fixture
def filled(repo):
    """A bare repository with README.md and src/app.py on main."""
    assert commit(repo, "main", "README.md", "# Hi\n", "add readme")
    assert commit(repo, "main", "src/app.py", "print('a')\n", "add app")
    return repo


# ---------------------------------------------------------------- names
@pytest.mark.parametrize("name", ["demo", "my-repo", "my_repo", "v1.2.3", "A", "a" * 40])
def test_valid_names_are_accepted(name):
    assert git_utils.valid_name(name)


@pytest.mark.parametrize(
    "name", ["", ".", "..", "a/b", "../etc", "a b", "name;rm -rf", "naïve", "a\\b", "name\n"]
)
def test_invalid_names_are_rejected(name):
    assert not git_utils.valid_name(name)


def test_repo_path_layout():
    assert git_utils.repo_path("repos", "alice", "demo") == os.path.join("repos", "alice", "demo.git")


# ---------------------------------------------------------------- create / delete
def test_create_bare_repo_is_empty(repo):
    assert os.path.isdir(repo)
    assert repo.endswith("demo.git")
    assert git_utils.is_repo_empty(repo)
    assert git_utils.get_branches(repo) == []


def test_delete_repo_removes_the_folder(tmp_path, repo):
    git_utils.delete_repo(str(tmp_path / "repos"), "alice", "demo")
    assert not os.path.exists(repo)


# ---------------------------------------------------------------- add_file and reading
def test_first_file_creates_main_branch(repo):
    assert commit(repo, "main", "a.txt", "hello\n")
    assert not git_utils.is_repo_empty(repo)
    assert git_utils.get_branches(repo) == ["main"]


def test_get_file_content_and_missing_file(filled):
    assert git_utils.get_file_content(filled, "main", "src/app.py") == "print('a')\n"
    assert git_utils.get_file_content(filled, "main", "nope.txt") is None


def test_tree_lists_folders_before_files(filled):
    items = git_utils.get_tree(filled, "main")
    assert [(i["name"], i["type"]) for i in items] == [("src", "dir"), ("README.md", "file")]


def test_subfolder_tree_has_full_paths(filled):
    items = git_utils.get_tree(filled, "main", "src")
    assert items == [{"name": "app.py", "type": "file", "path": "src/app.py"}]


def test_tree_of_unknown_branch_is_empty(filled):
    assert git_utils.get_tree(filled, "ghost") == []


def test_add_file_overwrites_existing_content(filled):
    assert commit(filled, "main", "README.md", "changed\n", "edit")
    assert git_utils.get_file_content(filled, "main", "README.md") == "changed\n"


def test_add_file_rejects_path_traversal(repo):
    assert commit(repo, "main", "ok.txt", "x\n")
    assert commit(repo, "main", "../evil.txt", "x\n") is False


def test_add_file_can_create_a_new_branch(filled):
    assert commit(filled, "dev", "dev.txt", "x\n")
    assert set(git_utils.get_branches(filled)) == {"main", "dev"}


# ---------------------------------------------------------------- commits and diffs
def test_commits_are_newest_first_with_all_fields(filled):
    commits = git_utils.get_commits(filled, "main")
    assert [c["message"] for c in commits] == ["add app", "add readme"]
    first = commits[0]
    assert first["author"] == "Alice"
    assert len(first["short"]) == 7 and first["sha"].startswith(first["short"])
    assert first["when"]


def test_commits_of_unknown_branch_is_empty(filled):
    assert git_utils.get_commits(filled, "ghost") == []


def test_commit_details_include_a_diff(filled):
    sha = git_utils.get_commits(filled, "main")[0]["sha"]
    details = git_utils.get_commit_details(filled, sha)
    assert details["message"] == "add app"
    assert details["author"] == "Alice"
    assert any(line["kind"] == "add" and "print('a')" in line["text"] for line in details["diff"])


def test_commit_details_of_unknown_sha_is_none(filled):
    assert git_utils.get_commit_details(filled, "deadbeef") is None


def test_parse_diff_classifies_every_line():
    patch = "diff --git a/x b/x\nindex 1..2 100644\n--- a/x\n+++ b/x\n@@ -1 +1 @@\n-old\n+new\n same\n"
    kinds = [line["kind"] for line in git_utils.parse_diff(patch)]
    assert kinds == ["meta", "meta", "meta", "meta", "hunk", "del", "add", "ctx"]


def test_parse_diff_of_empty_patch():
    assert git_utils.parse_diff("") == []


# ---------------------------------------------------------------- branches
def test_create_branch_and_reject_duplicates(filled):
    assert git_utils.create_branch(filled, "feature", "main")
    assert "feature" in git_utils.get_branches(filled)
    assert git_utils.create_branch(filled, "feature", "main") is False


def test_create_branch_from_missing_branch_fails(filled):
    assert git_utils.create_branch(filled, "x", "ghost") is False


def test_branch_diff_shows_only_new_changes(filled):
    git_utils.create_branch(filled, "feature", "main")
    commit(filled, "feature", "feat.txt", "brand new\n", "feat")
    diff = git_utils.get_branch_diff(filled, "main", "feature")
    added = [line["text"] for line in diff if line["kind"] == "add"]
    assert "+brand new" in added


# ---------------------------------------------------------------- merging
def test_clean_merge_brings_the_file_into_target(filled):
    git_utils.create_branch(filled, "feature", "main")
    commit(filled, "feature", "feat.txt", "new\n", "feat")
    assert git_utils.can_merge(filled, "main", "feature") is True
    assert git_utils.merge_branches(filled, "main", "feature", *AUTHOR) is True
    names = [i["name"] for i in git_utils.get_tree(filled, "main")]
    assert "feat.txt" in names
    assert git_utils.get_commits(filled, "main")[0]["message"] == "Merge branch 'feature' into main"


def test_can_merge_does_not_change_the_target(filled):
    git_utils.create_branch(filled, "feature", "main")
    commit(filled, "feature", "feat.txt", "new\n", "feat")
    before = git_utils.get_commits(filled, "main")
    git_utils.can_merge(filled, "main", "feature")
    assert git_utils.get_commits(filled, "main") == before


def test_conflicting_branches_cannot_merge(filled):
    git_utils.create_branch(filled, "c1", "main")
    git_utils.create_branch(filled, "c2", "main")
    commit(filled, "c1", "same.txt", "one\n", "c1")
    commit(filled, "c2", "same.txt", "two\n", "c2")

    assert git_utils.can_merge(filled, "c2", "c1") is False
    assert git_utils.merge_branches(filled, "c2", "c1", *AUTHOR) is False
    # the failed merge left the target untouched
    assert git_utils.get_file_content(filled, "c2", "same.txt") == "two\n"
