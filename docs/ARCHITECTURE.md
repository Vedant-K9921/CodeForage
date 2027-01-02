# Architecture

This document explains **how CodeForage is put together and why**. For setup instructions and the API reference, see the [README](../README.md).

## 1. Goals

1. Use **real Git repositories**, so commits, branches and merges behave exactly like Git.
2. Keep the code **small and readable** enough for one person to understand completely.
3. Keep the **server in charge of security**: the browser is never trusted.

## 2. The big picture

```mermaid
flowchart TB
    subgraph Client["Browser"]
        UI["React app<br/>pages, components, useApi()"]
    end

    subgraph Server["FastAPI process"]
        API["api.py<br/>endpoints and permission checks"]
        AUTH["auth.py<br/>passwords and tokens"]
        DEPS["deps.py<br/>load_repo(), pick_branch()"]
        GIT["git_utils.py<br/>only place that runs git"]
        MODELS["models.py + database.py<br/>SQLAlchemy"]
    end

    DB[("SQLite file")]
    REPOS[("repos/ folder<br/>bare Git repositories")]

    UI -->|"JSON over HTTP"| API
    API --> AUTH
    API --> DEPS
    API --> GIT
    API --> MODELS
    DEPS --> MODELS
    DEPS --> GIT
    MODELS --> DB
    GIT --> REPOS
```

| Layer | File(s) | Knows about | Does **not** know about |
|---|---|---|---|
| Presentation | `frontend/src` | URLs, the API's JSON | Git, SQL, password hashing |
| HTTP API | `api.py` | Requests, permissions, JSON shapes | How Git commands work internally |
| Domain helpers | `deps.py`, `auth.py` | Who can see which repository, tokens | HTTP response formats |
| Git access | `git_utils.py` | The `git` command line | The database, users, HTTP |
| Persistence | `models.py`, `database.py` | Tables and sessions | Git, HTTP |

Each layer talks only to the one below it. This is why `git_utils.py` can be tested without a database, and `auth.py` without a web server.

## 3. Two kinds of storage

| Data | Where it lives | Why |
|---|---|---|
| Users, repository details, issues, comments, stars, pull request records | **SQLite** (`gitclone.db`) | Relational data with ownership and lookups |
| Files, commits, branches, history | **Git** (`repos/<user>/<repo>.git`) | Git is already the best store for these and gives real Git behaviour for free |

A pull request therefore has two halves: a *record* in SQLite (title, status, author) and a *diff and merge result* computed live from Git.

## 4. How a request is handled

1. The browser sends a request with the `access_token` cookie.
2. The endpoint in `api.py` calls `auth.get_current_user` to find out who you are (or `None`).
3. Repository endpoints call `need_repo` → `deps.load_repo`, which returns "not found" for missing repositories **and** for private repositories you may not see. Using the same answer for both avoids revealing that a private repository exists.
4. The endpoint checks any extra rule (owner-only, logged-in-only) and raises `HTTPException` if it fails.
5. The endpoint reads or writes SQLite and/or calls `git_utils`.
6. The result is returned as JSON.

## 5. Writing to Git

A bare repository has no working folder, so files cannot simply be edited in place. Every write follows the same pattern:

```text
clone the bare repo into a temporary folder
  → check out the branch
  → change files
  → commit (author comes from the logged-in user)
  → push back to the bare repo
delete the temporary folder
```

The same pattern is used for merges (`git merge --no-ff`). If Git reports a conflict, the merge is aborted and nothing is pushed. The "can this merge?" check runs the same merge without the final push.

## 6. Design decisions and trade-offs

| Decision | Reason | Trade-off |
|---|---|---|
| Call the `git` CLI instead of a Git library | Exact Git behaviour, very little code | Needs Git installed, and each call starts a process |
| Temporary clones for writes | Works with bare repositories and is easy to reason about | Slower for very large repositories |
| Cookie + JWT sessions | The browser sends the cookie automatically, and `HttpOnly` keeps it away from JavaScript | Needs HTTPS and the `Secure` flag when deployed publicly |
| SQLite | No database server to install | One writer at a time, so not for heavy traffic |
| React app calls a JSON API | Clean separation, and other clients (mobile app, CLI) could use the same API | Two servers in development |
| Vite dev proxy | Browser sees a single origin, so cookies work without CORS | Only applies in development |
| `deps.py` separate from `main.py` | `main.py` imports `api.py`, so `api.py` cannot import from `main.py` (circular import) | One more file |
| API router included **before** the catch-all | A catch-all route such as `/{full_path:path}` would otherwise swallow `/api/...` | Order matters, so it is documented and tested |
| Names validated with one regex (`valid_name`) | One rule protects every file-system path | Names are limited to letters, digits, `.`, `_` and `-` |

## 7. Testing strategy

- `tests/conftest.py` sets `DATABASE_URL` and `REPOS_DIR` to a temporary directory **before** any app module is imported, so tests never touch real data.
- An automatic fixture recreates empty tables and an empty `repos/` folder before each test.
- Git helpers are tested against real temporary repositories, not mocks.
- API tests use FastAPI's `TestClient` with one logged-in client per user, so permission rules are tested from the outside, the way a real browser would experience them.
- GitHub Actions runs `ruff check .` and `pytest` on every push and pull request, and builds the React app.

## 8. How to extend it

### Add a new API endpoint

1. Add the logic to `api.py`. Start with `require_user` and/or `need_repo`, and raise `HTTPException` for errors.
2. If it needs Git, add a function to `git_utils.py` that returns plain Python data.
3. If it needs a new table or column, edit `models.py` (existing databases need a migration or a fresh start).
4. Add tests in `tests/`.
5. Document the endpoint in the README's API reference.

### Add a new page

1. Create `frontend/src/pages/MyPage.jsx` and load data with `useApi(...)`.
2. Add a `<Route>` in `App.jsx`. Wrap it in `<RequireAuth>` if it needs login.
3. Inside a repository, register it as a child of the `:username/:repoName` route so it gets the header, tabs and `useOutletContext()`.
4. Add a link to it (for example in `RepoLayout.jsx`).

## 9. Known limitations

- No `git clone` / `git push` over HTTP or SSH yet (files are added through the website).
- No repository settings page or delete endpoint (a `delete_repo` helper exists but is unused).
- Lists are not paginated, and commit history is capped at 50.
- No CSRF tokens (the app relies on `SameSite=Lax` cookies and JSON-only write endpoints).
- No database migrations. Schema changes need a manual step or a fresh database.
