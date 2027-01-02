"""API tests: issues, comments and pull requests."""

import pytest

ISSUES = "/api/repos/alice/demo/issues"
PULLS = "/api/repos/alice/demo/pulls"


def open_issue(client, title="Bug", description="it breaks"):
    r = client.post(ISSUES, json={"title": title, "description": description})
    assert r.status_code == 200, r.text
    return r.json()["id"]


def open_pull(client, title="Add feat", source="feature", target="main"):
    r = client.post(PULLS, json={"title": title, "source_branch": source, "target_branch": target})
    assert r.status_code == 200, r.text
    return r.json()["id"]


# ================================================================ issues
def test_creating_an_issue_requires_login(demo, anon):
    assert anon.post(ISSUES, json={"title": "x"}).status_code == 401


def test_blank_issue_title_is_rejected(demo, bob):
    assert bob.post(ISSUES, json={"title": "   "}).status_code == 400


def test_issue_numbers_start_at_one(demo, bob):
    assert open_issue(bob) == 1
    assert open_issue(bob, "Second") == 2


def test_issue_detail(demo, bob, anon):
    issue_id = open_issue(bob)
    data = anon.get(f"{ISSUES}/{issue_id}").json()
    assert data["title"] == "Bug"
    assert data["description"] == "it breaks"
    assert data["status"] == "Open"
    assert data["author"] == "bob"
    assert data["comments"] == []
    assert data["created_at"].endswith("Z")


def test_missing_issue_is_404(demo, anon):
    assert anon.get(f"{ISSUES}/99").status_code == 404


def test_issue_list_filters_by_state(demo, bob):
    first = open_issue(bob, "First")
    open_issue(bob, "Second")
    bob.post(f"{ISSUES}/{first}/toggle")
    open_titles = [i["title"] for i in bob.get(ISSUES, params={"state": "Open"}).json()["issues"]]
    closed_titles = [i["title"] for i in bob.get(ISSUES, params={"state": "Closed"}).json()["issues"]]
    assert open_titles == ["Second"]
    assert closed_titles == ["First"]


def test_issue_list_defaults_to_open_and_newest_first(demo, bob):
    open_issue(bob, "Old")
    open_issue(bob, "New")
    data = bob.get(ISSUES).json()
    assert data["state"] == "Open"
    assert [i["title"] for i in data["issues"]] == ["New", "Old"]


# ---------------------------------------------------------------- comments
def test_comment_requires_login(demo, bob, anon):
    issue_id = open_issue(bob)
    assert anon.post(f"{ISSUES}/{issue_id}/comment", json={"content": "hi"}).status_code == 401


def test_blank_comment_is_rejected(demo, bob):
    issue_id = open_issue(bob)
    assert bob.post(f"{ISSUES}/{issue_id}/comment", json={"content": "  "}).status_code == 400


def test_comments_appear_in_order_with_their_author(demo, bob):
    issue_id = open_issue(bob)
    bob.post(f"{ISSUES}/{issue_id}/comment", json={"content": "first"})
    demo.post(f"{ISSUES}/{issue_id}/comment", json={"content": "second"})
    comments = bob.get(f"{ISSUES}/{issue_id}").json()["comments"]
    assert [(c["author"], c["content"]) for c in comments] == [("bob", "first"), ("alice", "second")]


# ---------------------------------------------------------------- closing and reopening
def test_author_can_close_and_reopen(demo, bob):
    issue_id = open_issue(bob)
    assert bob.post(f"{ISSUES}/{issue_id}/toggle").json()["status"] == "Closed"
    assert bob.post(f"{ISSUES}/{issue_id}/toggle").json()["status"] == "Open"


def test_repo_owner_can_close_someone_elses_issue(demo, bob):
    issue_id = open_issue(bob)
    assert demo.post(f"{ISSUES}/{issue_id}/toggle").json()["status"] == "Closed"


def test_strangers_cannot_close_issues(demo, bob, carl):
    issue_id = open_issue(bob)
    assert carl.post(f"{ISSUES}/{issue_id}/toggle").status_code == 403


def test_toggle_requires_login(demo, bob, anon):
    issue_id = open_issue(bob)
    assert anon.post(f"{ISSUES}/{issue_id}/toggle").status_code == 401


# ================================================================ pull requests
def test_opening_a_pull_request_requires_login(feature, anon):
    body = {"title": "x", "source_branch": "feature", "target_branch": "main"}
    assert anon.post(PULLS, json=body).status_code == 401


@pytest.mark.parametrize(
    "source, target", [("main", "main"), ("ghost", "main"), ("feature", "ghost")]
)
def test_pull_request_needs_two_different_existing_branches(feature, bob, source, target):
    r = bob.post(PULLS, json={"title": "x", "source_branch": source, "target_branch": target})
    assert r.status_code == 400


def test_pull_request_needs_a_title(feature, bob):
    body = {"title": " ", "source_branch": "feature", "target_branch": "main"}
    assert bob.post(PULLS, json=body).status_code == 400


def test_pull_request_list(feature, bob, anon):
    pr_id = open_pull(bob)
    listing = anon.get(PULLS).json()
    assert listing == [
        {
            "id": pr_id,
            "title": "Add feat",
            "status": "Open",
            "source_branch": "feature",
            "target_branch": "main",
            "author": "bob",
        }
    ]


def test_open_pull_request_shows_diff_and_mergeable(feature, bob, anon):
    pr_id = open_pull(bob)
    pr = anon.get(f"{PULLS}/{pr_id}").json()
    assert pr["status"] == "Open"
    assert pr["mergeable"] is True
    assert any(line["kind"] == "add" for line in pr["diff"])
    assert pr["is_owner"] is False


def test_is_owner_flag_for_the_repo_owner(feature, bob):
    pr_id = open_pull(bob)
    assert feature.get(f"{PULLS}/{pr_id}").json()["is_owner"] is True


def test_missing_pull_request_is_404(feature, anon):
    assert anon.get(f"{PULLS}/99").status_code == 404


def test_only_the_owner_can_merge_or_close(feature, bob):
    pr_id = open_pull(bob)
    assert bob.post(f"{PULLS}/{pr_id}/merge").status_code == 403
    assert bob.post(f"{PULLS}/{pr_id}/close").status_code == 403


def test_merging_brings_the_changes_into_main(feature, bob, anon):
    pr_id = open_pull(bob)
    r = feature.post(f"{PULLS}/{pr_id}/merge")
    assert r.status_code == 200 and r.json()["status"] == "Merged"

    names = [i["name"] for i in anon.get("/api/repos/alice/demo/tree").json()["items"]]
    assert "feat.txt" in names

    merged = anon.get(f"{PULLS}/{pr_id}").json()
    assert merged["status"] == "Merged"
    assert merged["diff"] == [] and merged["mergeable"] is None


def test_a_merged_pull_request_cannot_be_merged_again(feature, bob):
    pr_id = open_pull(bob)
    feature.post(f"{PULLS}/{pr_id}/merge")
    assert feature.post(f"{PULLS}/{pr_id}/merge").status_code == 400
    assert feature.post(f"{PULLS}/{pr_id}/close").status_code == 400


def test_closing_a_pull_request(feature, bob, anon):
    pr_id = open_pull(bob)
    assert feature.post(f"{PULLS}/{pr_id}/close").json()["status"] == "Closed"
    names = [i["name"] for i in anon.get("/api/repos/alice/demo/tree").json()["items"]]
    assert "feat.txt" not in names


def test_conflicts_are_detected_and_block_the_merge(demo):
    for branch in ("c1", "c2"):
        demo.post("/api/repos/alice/demo/branches", json={"name": branch, "from_branch": "main"})
    demo.post("/api/repos/alice/demo/files", json={"filename": "same.txt", "content": "one\n", "branch": "c1"})
    demo.post("/api/repos/alice/demo/files", json={"filename": "same.txt", "content": "two\n", "branch": "c2"})

    pr_id = open_pull(demo, "Conflict", source="c1", target="c2")
    assert demo.get(f"{PULLS}/{pr_id}").json()["mergeable"] is False

    r = demo.post(f"{PULLS}/{pr_id}/merge")
    assert r.status_code == 409
    assert "conflict" in r.json()["detail"].lower()
    assert demo.get(f"{PULLS}/{pr_id}").json()["status"] == "Open"
