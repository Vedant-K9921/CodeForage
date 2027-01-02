"""API tests: repositories, code browser, files, commits, branches and stars."""

import pytest


# ---------------------------------------------------------------- creating repositories
def test_create_repo_requires_login(anon):
    assert anon.post("/api/repos", json={"name": "x"}).status_code == 401


def test_create_repo_returns_owner_and_name(alice):
    r = alice.post("/api/repos", json={"name": "demo", "description": "hello"})
    assert r.status_code == 200
    assert r.json() == {"owner": "alice", "name": "demo"}


def test_duplicate_repo_name_is_rejected(alice):
    alice.post("/api/repos", json={"name": "demo"})
    assert alice.post("/api/repos", json={"name": "demo"}).status_code == 400


def test_two_users_can_use_the_same_repo_name(alice, bob):
    assert alice.post("/api/repos", json={"name": "demo"}).status_code == 200
    assert bob.post("/api/repos", json={"name": "demo"}).status_code == 200


@pytest.mark.parametrize("name", ["../x", "a b", "x/y", "", "   "])
def test_invalid_repo_names_are_rejected(alice, name):
    assert alice.post("/api/repos", json={"name": name}).status_code == 400


# ---------------------------------------------------------------- metadata and privacy
def test_repo_meta(demo, anon):
    meta = anon.get("/api/repos/alice/demo").json()
    assert meta["name"] == "demo"
    assert meta["description"] == "A demo"
    assert meta["owner"] == "alice"
    assert meta["is_private"] is False
    assert meta["is_owner"] is False
    assert meta["stars"] == 0 and meta["starred"] is False


def test_owner_flag_is_true_for_the_owner(demo):
    assert demo.get("/api/repos/alice/demo").json()["is_owner"] is True


def test_missing_repo_is_404(anon):
    assert anon.get("/api/repos/alice/ghost").status_code == 404


@pytest.fixture
def secret(alice):
    alice.post("/api/repos", json={"name": "secret", "is_private": True})
    alice.post("/api/repos/alice/secret/files", json={"filename": "a.txt", "content": "x\n"})
    return alice


@pytest.mark.parametrize(
    "path", ["", "/tree", "/blob?path=a.txt", "/commits", "/branches", "/issues", "/pulls"]
)
def test_private_repo_is_hidden_from_strangers(secret, bob, anon, path):
    url = f"/api/repos/alice/secret{path}"
    assert bob.get(url).status_code == 404
    assert anon.get(url).status_code == 404


def test_private_repo_is_visible_to_its_owner(secret):
    assert secret.get("/api/repos/alice/secret").status_code == 200
    assert secret.get("/api/repos/alice/secret/tree").status_code == 200


# ---------------------------------------------------------------- tree
def test_new_repo_is_empty(alice):
    alice.post("/api/repos", json={"name": "empty"})
    tree = alice.get("/api/repos/alice/empty/tree").json()
    assert tree["empty"] is True and tree["items"] == []


def test_tree_lists_folders_first(demo, anon):
    tree = anon.get("/api/repos/alice/demo/tree").json()
    assert tree["empty"] is False
    assert tree["branch"] == "main" and tree["branches"] == ["main"]
    assert [i["name"] for i in tree["items"]] == ["src", "README.md"]


def test_readme_is_rendered_as_html(demo, anon):
    html = anon.get("/api/repos/alice/demo/tree").json()["readme_html"]
    assert "<h1>Hello</h1>" in html


def test_readme_is_only_shown_at_the_top_level(demo, anon):
    tree = anon.get("/api/repos/alice/demo/tree", params={"path": "src"}).json()
    assert tree["readme_html"] is None


def test_sub_folder_tree(demo, anon):
    tree = anon.get("/api/repos/alice/demo/tree", params={"path": "src"}).json()
    assert tree["items"] == [{"name": "app.py", "type": "file", "path": "src/app.py"}]


def test_unknown_branch_falls_back_to_main(demo, anon):
    tree = anon.get("/api/repos/alice/demo/tree", params={"branch": "ghost"}).json()
    assert tree["branch"] == "main"


# ---------------------------------------------------------------- blob
def test_blob_returns_content_and_line_count(demo, anon):
    data = anon.get("/api/repos/alice/demo/blob", params={"path": "src/app.py"}).json()
    assert data["content"] == "print('hi')\n"
    assert data["lines"] == 2 and data["branch"] == "main"


def test_missing_file_is_404(demo, anon):
    assert anon.get("/api/repos/alice/demo/blob", params={"path": "nope.txt"}).status_code == 404


# ---------------------------------------------------------------- adding files
def test_adding_a_file_requires_login(demo, anon):
    r = anon.post("/api/repos/alice/demo/files", json={"filename": "x.txt"})
    assert r.status_code == 401


def test_only_the_owner_can_add_files(demo, bob):
    r = bob.post("/api/repos/alice/demo/files", json={"filename": "x.txt"})
    assert r.status_code == 403


def test_added_file_shows_up(demo, anon):
    demo.post("/api/repos/alice/demo/files", json={"filename": "notes/todo.txt", "content": "a\n"})
    blob = anon.get("/api/repos/alice/demo/blob", params={"path": "notes/todo.txt"}).json()
    assert blob["content"] == "a\n"


def test_leading_slash_in_file_name_is_ignored(demo, anon):
    assert demo.post("/api/repos/alice/demo/files", json={"filename": "/lead.txt", "content": "x"}).status_code == 200
    assert anon.get("/api/repos/alice/demo/blob", params={"path": "lead.txt"}).status_code == 200


@pytest.mark.parametrize("filename", ["", "   ", "../../evil.txt"])
def test_bad_file_names_are_rejected(demo, filename):
    r = demo.post("/api/repos/alice/demo/files", json={"filename": filename, "content": "x"})
    assert r.status_code == 400


def test_bad_branch_name_is_rejected(demo):
    r = demo.post("/api/repos/alice/demo/files", json={"filename": "a.txt", "branch": "bad name"})
    assert r.status_code == 400


# ---------------------------------------------------------------- commits
def test_commit_list(demo, anon):
    data = anon.get("/api/repos/alice/demo/commits").json()
    assert data["branch"] == "main"
    assert [c["message"] for c in data["commits"]] == ["add src/app.py", "add README.md"]


def test_commit_detail_has_a_coloured_diff(demo, anon):
    sha = anon.get("/api/repos/alice/demo/commits").json()["commits"][0]["sha"]
    detail = anon.get(f"/api/repos/alice/demo/commits/{sha}").json()
    assert detail["message"] == "add src/app.py"
    assert any(line["kind"] == "add" for line in detail["diff"])


@pytest.mark.parametrize("sha", ["zzzz", "abc;ls", "deadbeef"])
def test_bad_commit_id_is_404(demo, anon, sha):
    assert anon.get(f"/api/repos/alice/demo/commits/{sha}").status_code == 404


# ---------------------------------------------------------------- branches
def test_branch_list_tells_if_you_are_the_owner(demo, bob):
    assert demo.get("/api/repos/alice/demo/branches").json() == {"branches": ["main"], "is_owner": True}
    assert bob.get("/api/repos/alice/demo/branches").json()["is_owner"] is False


def test_owner_can_create_a_branch(demo):
    r = demo.post("/api/repos/alice/demo/branches", json={"name": "feature", "from_branch": "main"})
    assert r.status_code == 200
    assert set(r.json()["branches"]) == {"main", "feature"}


def test_only_the_owner_can_create_branches(demo, bob):
    r = bob.post("/api/repos/alice/demo/branches", json={"name": "x", "from_branch": "main"})
    assert r.status_code == 403


def test_duplicate_branch_is_rejected(demo):
    demo.post("/api/repos/alice/demo/branches", json={"name": "feature", "from_branch": "main"})
    r = demo.post("/api/repos/alice/demo/branches", json={"name": "feature", "from_branch": "main"})
    assert r.status_code == 400


def test_bad_branch_name_is_rejected_on_create(demo):
    r = demo.post("/api/repos/alice/demo/branches", json={"name": "a b", "from_branch": "main"})
    assert r.status_code == 400


def test_commits_can_be_made_on_another_branch(feature, anon):
    main_files = [i["name"] for i in anon.get("/api/repos/alice/demo/tree").json()["items"]]
    feat_files = [
        i["name"] for i in anon.get("/api/repos/alice/demo/tree", params={"branch": "feature"}).json()["items"]
    ]
    assert "feat.txt" not in main_files
    assert "feat.txt" in feat_files


# ---------------------------------------------------------------- stars
def test_starring_requires_login(demo, anon):
    assert anon.post("/api/repos/alice/demo/star").status_code == 401


def test_star_and_unstar(demo, bob):
    assert bob.post("/api/repos/alice/demo/star").json() == {"starred": True, "stars": 1}
    assert bob.get("/api/repos/alice/demo").json()["starred"] is True
    assert bob.post("/api/repos/alice/demo/star").json() == {"starred": False, "stars": 0}


def test_stars_from_different_users_add_up(demo, bob):
    demo.post("/api/repos/alice/demo/star")
    assert bob.post("/api/repos/alice/demo/star").json()["stars"] == 2
