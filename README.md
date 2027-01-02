<div align="center">

# CodeForage

**A small GitHub-style platform where you host real Git repositories, browse code, track issues and merge pull requests.**

Python · FastAPI · React · SQLite · Git

<br>

<img alt="Python" src="https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white">
<img alt="FastAPI" src="https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white">
<img alt="React" src="https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=black">
<img alt="Vite" src="https://img.shields.io/badge/Vite-646CFF?logo=vite&logoColor=white">
<img alt="SQLite" src="https://img.shields.io/badge/SQLite-003B57?logo=sqlite&logoColor=white">
<img alt="Git" src="https://img.shields.io/badge/Git-F05032?logo=git&logoColor=white">
<a href="https://github.com/Vedant-K9921/CodeForage/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/Vedant-K9921/CodeForage/actions/workflows/ci.yml/badge.svg"></a>
<a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/License-MIT-green.svg"></a>

<br>

[Features](#features) · [Quick start](#quick-start) · [Tests](#running-the-tests) · [Architecture](#architecture) · [API reference](#api-reference) · [Troubleshooting](#troubleshooting)

</div>

---

## Table of contents

1. [About the project](#about-the-project)
2. [Features](#features)
3. [Tech stack](#tech-stack)
4. [Architecture](#architecture)
5. [Project structure](#project-structure)
6. [Quick start](#quick-start)
7. [Running the tests](#running-the-tests)
8. [How Git works under the hood](#how-git-works-under-the-hood)
9. [Authentication and permissions](#authentication-and-permissions)
10. [Database schema](#database-schema)
11. [API reference](#api-reference)
12. [Frontend guide](#frontend-guide)
13. [Security notes](#security-notes)
14. [Manual test checklist](#manual-test-checklist)
15. [Troubleshooting](#troubleshooting)
16. [Limitations and ideas for the future](#limitations-and-ideas-for-the-future)
17. [Contributing](#contributing)
18. [Author and license](#author-and-license)

---

## About the project

CodeForage is a learning project that rebuilds the core ideas of GitHub from scratch:

- Every repository is a **real bare Git repository** on disk, not a fake folder of files.
- The backend is a **FastAPI JSON API** that runs the `git` command-line tool to read and write those repositories.
- The frontend is a **React single-page app** that talks to the API.
- Accounts, repository details, issues, comments, stars and pull requests live in a **SQLite** database.

It is small enough to read in an afternoon, but it covers a full stack: authentication, a database, working with Git, a REST API and a modern React frontend.

---

## Features

| Area | What you can do |
|---|---|
| **Accounts** | Sign up, log in and log out. Passwords are hashed. Sessions use an HTTP-only cookie. |
| **Repositories** | Create public or private repositories with a description. Browse your own on the dashboard and anyone's public ones on their profile. |
| **Code browser** | Navigate folders with breadcrumbs, switch branches, open any text file, and read a rendered `README.md` on the repository home page. |
| **Adding code** | Create or overwrite a file from the browser, including inside new folders (`src/app.py`). Each save becomes a real Git commit. |
| **Commits** | See the history of any branch and open a commit to view a colour-coded diff. |
| **Branches** | List branches and create a new one from any existing branch. |
| **Stars** | Star and unstar repositories. The count updates instantly. |
| **Issues** | Open issues, comment on them, and close or reopen them. Filter by Open or Closed. |
| **Pull requests** | Open a pull request between two branches, see the diff, see whether it can merge cleanly, and merge or close it. Conflicts are detected before you try. |
| **Search** | Find public repositories by name. |
| **Privacy** | Private repositories are invisible to everyone except their owner. Other people get a "not found" page, so the repository's existence is not revealed. |

---

## Tech stack

| Layer | Technology | Why it is used |
|---|---|---|
| Frontend | **React 19**, **React Router**, **Vite** | Fast development server and a simple build step |
| Sanitising | **DOMPurify** | Makes rendered README HTML safe before it is shown |
| Backend | **FastAPI** + **Uvicorn** | Typed, fast Python API with automatic docs at `/docs` |
| Database | **SQLite** via **SQLAlchemy** | Zero-setup database stored in one file |
| Auth | **python-jose** (JWT), **passlib** (PBKDF2-SHA256) | Signed session tokens and safe password hashing |
| Markdown | **markdown** (Python) | Turns `README.md` files in repositories into HTML |
| Git | The system **`git`** command | Real repositories, real commits, real merges |
| Testing | **pytest** + **httpx** (FastAPI `TestClient`) | Fast unit and API tests against real temporary Git repositories |
| Code quality | **Ruff** (Python linter), **Prettier** settings for the frontend | Consistent, bug-free code |
| CI | **GitHub Actions** | Lint, test and build on every push and pull request |

---

## Architecture

```mermaid
flowchart LR
    subgraph Browser
        R["React app<br/>React Router pages"]
    end

    subgraph Server["FastAPI server (uvicorn)"]
        A["api.py<br/>JSON endpoints"]
        AU["auth.py<br/>JWT and password hashing"]
        G["git_utils.py<br/>runs the git CLI"]
    end

    DB[("SQLite<br/>gitclone.db")]
    FS[("repos/user/name.git<br/>bare Git repositories")]

    R -- "fetch /api/...<br/>cookie: access_token" --> A
    A --> AU
    A -- "SQLAlchemy" --> DB
    A --> G
    G -- "subprocess" --> FS
```

**Two ways to run it**

| Mode | What runs | Where you open the app |
|---|---|---|
| **Development** | Two servers: Uvicorn on port `8000` and the Vite dev server on port `5173`. Vite forwards every `/api` request to Uvicorn, so the browser only ever talks to one origin and cookies work without any CORS setup. | `http://localhost:5173` |
| **Production** | One server: you run `npm run build` once, and FastAPI serves the built files from `frontend/dist` as well as the API. | `http://localhost:8000` |

**Request life cycle (example: viewing a repository)**

1. The browser loads the React app and React Router matches `/alice/demo`.
2. `RepoLayout` calls `GET /api/repos/alice/demo` to get the repository header data.
3. `RepoCode` calls `GET /api/repos/alice/demo/tree?branch=main` to get the file list.
4. FastAPI checks the cookie, looks up the repository in SQLite, and runs `git ls-tree` in the bare repository.
5. JSON goes back and React draws the page.

---

## Project structure

```text
CodeForage/
├── main.py              App setup: includes the API router, serves the React build
├── api.py               All JSON endpoints, mounted under /api
├── deps.py              Shared helpers: REPOS_DIR, load_repo(), pick_branch()
├── auth.py              Password hashing, JWT creation, "who is logged in?"
├── database.py          SQLite engine and per-request session
├── models.py            Database tables (users, repositories, issues, ...)
├── git_utils.py         Every Git operation (read, add file, branch, merge)
│
├── tests/               Automated tests (pytest)
│   ├── conftest.py          Temporary database and repos folder, shared fixtures
│   ├── test_git_utils.py    Git helpers against real temporary repositories
│   ├── test_auth.py         Passwords, tokens, "who is logged in?"
│   ├── test_models.py       Table defaults and constraints
│   ├── test_api_accounts.py       Sign up, login, profiles, search
│   ├── test_api_repos.py          Repos, code, files, commits, branches, stars
│   └── test_api_collaboration.py  Issues, comments, pull requests, merging
│
├── docs/ARCHITECTURE.md   How the pieces fit together and why
├── .github/workflows/ci.yml   Lint + tests + frontend build on every push
│
├── requirements.txt       Python dependencies
├── requirements-dev.txt   + pytest, httpx, ruff
├── pyproject.toml         Project metadata (used by uv)
├── uv.lock                Locked dependency versions
├── pytest.ini             Test settings
├── ruff.toml              Linter settings
├── .prettierrc            Formatter settings for the frontend
├── .editorconfig          Editor defaults
├── .env.example           Environment variables you can set
├── .gitignore
│
├── README.md  CONTRIBUTING.md  CHANGELOG.md  LICENSE
│
├── gitclone.db          Created automatically (ignored by Git)
├── repos/               Created automatically (ignored by Git)
│   └── <user>/<repo>.git    One bare Git repository per project
│
└── frontend/
    ├── index.html
    ├── vite.config.js   Dev server and the /api proxy
    ├── package.json
    └── src/
        ├── main.jsx         Starts React, router and auth provider
        ├── App.jsx          The full route table
        ├── api.js           fetch wrapper, useApi() hook, date formatting
        ├── auth.jsx         Login state (context) and RequireAuth guard
        ├── index.css        All styling
        ├── components/
        │   ├── Layout.jsx       Navbar + page + footer
        │   ├── Navbar.jsx       Links, search box, login/logout
        │   ├── RepoLayout.jsx   Repository header and tabs
        │   ├── RepoCard.jsx     One repository card (lists)
        │   ├── DiffView.jsx     Colour-coded diff
        │   └── ErrorPage.jsx    "Something went wrong" screen
        └── pages/
            ├── Home, Login, Register, Dashboard, UserProfile, SearchResults
            ├── NewRepo, RepoCode, FileView, AddFile
            ├── Commits, CommitDetail, Branches
            ├── Issues, NewIssue, IssueDetail
            └── Pulls, NewPull, PullDetail
```

| File | Responsibility |
|---|---|
| `main.py` | Creates the app, creates the tables, includes the API router **first**, then serves the React build with a catch-all route |
| `api.py` | One function per endpoint. Each one checks login and permissions, then calls the database or `git_utils` |
| `deps.py` | Small helpers shared by `main.py` and `api.py`. They live in their own file to avoid a circular import |
| `git_utils.py` | The only file that runs `git`. It returns plain Python data |
| `models.py` | SQLAlchemy table definitions |
| `auth.py` | The only file that knows about passwords and tokens |

---

## Quick start

### Prerequisites

| Tool | Version | Check with |
|---|---|---|
| **Python** | 3.10 or newer | `python --version` |
| **Git** | any recent version | `git --version` |
| **Node.js** (includes npm) | 20.19+ or 22.12+ (the current LTS) | `node -v` and `npm -v` |

> [!NOTE]
> Git is required at **run time**, not only for cloning. The server runs `git` commands for every repository operation.

### 1. Get the code

```bash
git clone <your-repository-url> CodeForage
cd CodeForage
```

### 2. Set up the backend

```bash
python -m venv venv

# Windows (Git Bash)
source venv/Scripts/activate
# Windows (PowerShell)  venv\Scripts\Activate.ps1
# macOS / Linux
source venv/bin/activate

pip install -r requirements.txt
pip install -r requirements-dev.txt    # optional: adds pytest, httpx and ruff for testing
```

### 3. Set up the frontend

```bash
cd frontend
npm install
cd ..
```

### 4. Configure (optional, but set a secret key)

The app reads these **environment variables**. Every one has a default, so none is required to try the project. A template is in [`.env.example`](.env.example).

| Variable | Default | Purpose |
|---|---|---|
| `SECRET_KEY` | a built-in demo value | Signs login tokens. **Set your own** for anything public |
| `DATABASE_URL` | `sqlite:///./gitclone.db` | Where the SQLite database lives |
| `REPOS_DIR` | `./repos` | Folder that holds the bare Git repositories |

> [!NOTE]
> The app does not load `.env` files by itself. Set the variables in your shell, as shown below.

```bash
# Generate a random key
python -c "import secrets; print(secrets.token_hex(32))"

# Use it (Git Bash / macOS / Linux)
export SECRET_KEY="paste-the-generated-value-here"
```

### 5a. Run in development (two terminals)

```bash
# Terminal 1 (project root, venv active)
uvicorn main:app --reload
```

```bash
# Terminal 2
cd frontend
npm run dev
```

Open **http://localhost:5173**. The interactive API documentation is at **http://localhost:8000/docs**.

### 5b. Run in production mode (one server)

```bash
cd frontend
npm run build          # creates frontend/dist
cd ..
uvicorn main:app --host 0.0.0.0 --port 8000
```

Open **http://localhost:8000**. The final `main.py` looks like this:

```python
import os
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

import database
import models
from api import router as api_router
from deps import REPOS_DIR

os.makedirs(REPOS_DIR, exist_ok=True)
models.Base.metadata.create_all(bind=database.engine)

app = FastAPI(title="CodeForage")
app.include_router(api_router)          # must come BEFORE the catch-all below

DIST = "frontend/dist"
if os.path.isdir(DIST):
    app.mount("/assets", StaticFiles(directory=f"{DIST}/assets"), name="assets")

    # Any other URL returns the React app, so refreshing /alice/demo/issues/3 works.
    @app.get("/{full_path:path}", include_in_schema=False)
    def spa(full_path: str):
        if full_path.startswith("api/"):
            raise HTTPException(404)
        return FileResponse(f"{DIST}/index.html")
```

> [!IMPORTANT]
> The API router must be included **before** any catch-all route. Otherwise a URL such as `/api/me` could be swallowed by a route shaped like `/{username}/{repo_name}`.

### Start fresh

Stop the server, then delete `gitclone.db` and the `repos/` folder. Both are recreated on the next start.

---

## Running the tests

The project has an automated test suite with **160+ tests** that runs in about 15 seconds.

```bash
pip install -r requirements-dev.txt    # once
pytest                                  # run everything
pytest tests/test_api_repos.py          # run one file
pytest -k merge                         # run tests whose name contains "merge"
ruff check .                            # lint the Python code
```

| Test file | What it covers |
|---|---|
| `test_git_utils.py` | Name validation, creating repos, adding files, trees, commits, diffs, branches, clean merges and merge conflicts. These run the real `git` command on temporary repositories |
| `test_auth.py` | Password hashing, token creation, and rejecting missing, garbage, expired, tampered and unknown-user tokens |
| `test_models.py` | Default values (`Open`, public) and unique constraints |
| `test_api_accounts.py` | Sign up rules, reserved names, login, logout, profiles, private-repo hiding, search |
| `test_api_repos.py` | Creating repos, privacy (404 for strangers), tree, README rendering, files, commits, branches, stars |
| `test_api_collaboration.py` | Issues, comments, who may close an issue, pull requests, merging, closing, conflicts |

**Your real data is never touched.** `tests/conftest.py` points `DATABASE_URL` and `REPOS_DIR` at a temporary folder before anything is imported, and resets them before every test.

**Continuous integration.** GitHub Actions (`.github/workflows/ci.yml`) runs `ruff check .` and `pytest` on every push and pull request, and also builds the React app. The badge at the top of this file shows the current status.

---

## How Git works under the hood

Each repository you create is stored at:

```text
repos/<username>/<repository>.git
```

It is a **bare** repository (Git data only, no working folder), created with `git init --bare --initial-branch=main`.

### Reading: run a Git command, return plain data

| Feature | Git command used |
|---|---|
| Is the repo empty? | `git rev-list -n 1 --all` |
| List branches | `git branch --format=%(refname:short)` |
| List files and folders | `git ls-tree <branch>:<path>` (folders are sorted first) |
| Open a file | `git show <branch>:<path>` |
| Commit history (latest 50) | `git log <branch> -n 50` |
| Commit details and diff | `git show <sha> --patch` |
| Pull request diff | `git diff <target>...<source> --patch` |

Raw diffs are turned into `{ text, kind }` lines, where `kind` is `add`, `del`, `hunk`, `meta` or `ctx`. The frontend uses `kind` as a CSS class to colour each line.

### Writing: temporary clone, change, push back

A bare repository has no working folder, so every change is made in a throwaway clone:

```mermaid
sequenceDiagram
    participant API as FastAPI
    participant T as Temp clone
    participant R as Bare repo

    API->>T: git clone
    R-->>T: repository contents
    API->>T: checkout the branch (or create it)
    API->>T: write the file, git add, git commit
    T->>R: git push
    API->>T: delete the temporary folder
```

This is how **Add file** works. Creating a branch uses `git branch` directly in the bare repository.

### Merging pull requests

```mermaid
sequenceDiagram
    actor Owner
    participant UI as React PullDetail
    participant API as FastAPI
    participant Git as git CLI

    Owner->>UI: Open the pull request
    UI->>API: GET pulls/1
    API->>Git: dry-run merge in a temp clone
    API->>Git: branch diff
    API-->>UI: mergeable flag and diff
    Owner->>UI: Click Merge pull request
    UI->>API: POST pulls/1/merge
    API->>Git: temp clone, merge (no fast-forward), push
    Git-->>API: success or conflict
    API-->>UI: Merged, or 409 on conflict
```

- The merge is always a true merge commit (`--no-ff`) with the message `Merge branch '<source>' into <target>`.
- If Git reports a conflict, the merge is aborted, nothing is pushed, and the API answers **409**.
- The "can this merge?" check runs the same merge without pushing.

### Safety rules

- Repository, user and branch names must match `^[A-Za-z0-9._-]+$` and cannot be `.` or `..`. This stops names like `../../etc` from leaving the `repos/` folder.
- Git is always started with a **list** of arguments, never a shell string, so user input cannot inject shell commands.
- File names for new files are checked so that they cannot escape the temporary clone.

---

## Authentication and permissions

### How login works

1. `POST /api/login` checks the password against its PBKDF2-SHA256 hash.
2. The server creates a **JWT** (HS256) containing the username and an expiry of 24 hours, and stores it in a cookie named `access_token`.
3. The cookie is `HttpOnly` (JavaScript cannot read it) and `SameSite=Lax`.
4. On page load, React calls `GET /api/me`. The answer fills the `AuthProvider`, which replaces the `user` variable that server-rendered templates used to receive.
5. `POST /api/logout` deletes the cookie.

### Who can do what

| Action | Anonymous | Logged in | Repository owner |
|---|:---:|:---:|:---:|
| View a public repository, its code, commits, issues and pull requests | yes | yes | yes |
| View a **private** repository | no (404) | no (404) | yes |
| Star or unstar | no | yes | yes |
| Open an issue, comment, open a pull request | no | yes | yes |
| Close or reopen an issue | no | only their own issue | yes |
| Add or edit files, create branches | no | no | yes |
| Merge or close a pull request | no | no | yes |

---

## Database schema

```mermaid
erDiagram
    USERS ||--o{ REPOSITORIES : owns
    USERS ||--o{ ISSUES : opens
    USERS ||--o{ COMMENTS : writes
    USERS ||--o{ STARS : gives
    USERS ||--o{ PULL_REQUESTS : opens
    REPOSITORIES ||--o{ ISSUES : has
    REPOSITORIES ||--o{ STARS : receives
    REPOSITORIES ||--o{ PULL_REQUESTS : has
    ISSUES ||--o{ COMMENTS : has

    USERS {
        int id PK
        string username UK
        string email UK
        string hashed_password
    }
    REPOSITORIES {
        int id PK
        string name
        text description
        boolean is_private
        int owner_id FK
    }
    ISSUES {
        int id PK
        string title
        text description
        string status
        datetime created_at
        int repo_id FK
        int author_id FK
    }
    COMMENTS {
        int id PK
        text content
        datetime created_at
        int issue_id FK
        int author_id FK
    }
    STARS {
        int id PK
        int user_id FK
        int repo_id FK
    }
    PULL_REQUESTS {
        int id PK
        string title
        text description
        string status
        string source_branch
        string target_branch
        datetime created_at
        int repo_id FK
        int author_id FK
    }
```

- **Issue status:** `Open` or `Closed`.
- **Pull request status:** `Open`, `Merged` or `Closed`.
- Timestamps are stored as UTC. The API adds a trailing `Z` so the browser converts them to local time correctly.
- The Git data itself (files, commits, branches) is **not** in the database. It lives only in `repos/`.

---

## API reference

All endpoints live under `/api`. Request and response bodies are JSON. Interactive documentation with a "Try it out" button is available at `/docs` while the server is running.

**Status codes used**

| Code | Meaning |
|---|---|
| `200` | Success |
| `400` | Invalid input, with a readable message in `detail` |
| `401` | You need to log in |
| `403` | You are logged in but not allowed to do this |
| `404` | Not found (this also covers private repositories you cannot see) |
| `409` | A pull request cannot be merged because of conflicts |
| `422` | The request body has the wrong shape |

Errors always look like `{ "detail": "Human readable message" }`.

<details>
<summary><b>Accounts and users</b></summary>

| Method | Path | Login | Body or query | Description |
|---|---|:---:|---|---|
| GET | `/api/me` | | | The current user, or `null` |
| POST | `/api/register` | | `username`, `email`, `password` | Create an account (password at least 6 characters) |
| POST | `/api/login` | | `username`, `password` | Log in and set the cookie |
| POST | `/api/logout` | | | Clear the cookie |
| GET | `/api/users/{username}` | | | Profile with repositories (private ones only for the owner) |
| GET | `/api/search` | | `q` | Search public repositories by name |

Reserved usernames such as `api`, `login`, `register`, `dashboard`, `search` and `repo` are rejected so they cannot clash with front-end pages.

</details>

<details>
<summary><b>Repositories and code</b></summary>

| Method | Path | Login | Body or query | Description |
|---|---|:---:|---|---|
| POST | `/api/repos` | yes | `name`, `description`, `is_private` | Create a repository |
| GET | `/api/repos/{u}/{r}` | | | Header data: description, owner flag, star count, starred flag |
| GET | `/api/repos/{u}/{r}/tree` | | `branch`, `path` | Files and folders, branch list, rendered README |
| GET | `/api/repos/{u}/{r}/blob` | | `path`, `branch` | Contents of one text file |
| POST | `/api/repos/{u}/{r}/files` | owner | `filename`, `content`, `message`, `branch` | Create or overwrite a file and commit it |
| POST | `/api/repos/{u}/{r}/star` | yes | | Toggle your star |

</details>

<details>
<summary><b>Commits and branches</b></summary>

| Method | Path | Login | Body or query | Description |
|---|---|:---:|---|---|
| GET | `/api/repos/{u}/{r}/commits` | | `branch` | The latest 50 commits |
| GET | `/api/repos/{u}/{r}/commits/{sha}` | | | One commit with its diff |
| GET | `/api/repos/{u}/{r}/branches` | | | Branch names and an `is_owner` flag |
| POST | `/api/repos/{u}/{r}/branches` | owner | `name`, `from_branch` | Create a branch |

</details>

<details>
<summary><b>Issues</b></summary>

| Method | Path | Login | Body or query | Description |
|---|---|:---:|---|---|
| GET | `/api/repos/{u}/{r}/issues` | | `state` (`Open` or `Closed`) | List issues |
| POST | `/api/repos/{u}/{r}/issues` | yes | `title`, `description` | Open an issue (returns its `id`) |
| GET | `/api/repos/{u}/{r}/issues/{id}` | | | Issue with all comments |
| POST | `/api/repos/{u}/{r}/issues/{id}/comment` | yes | `content` | Add a comment |
| POST | `/api/repos/{u}/{r}/issues/{id}/toggle` | author or owner | | Close or reopen |

</details>

<details>
<summary><b>Pull requests</b></summary>

| Method | Path | Login | Body or query | Description |
|---|---|:---:|---|---|
| GET | `/api/repos/{u}/{r}/pulls` | | | List pull requests |
| POST | `/api/repos/{u}/{r}/pulls` | yes | `title`, `description`, `source_branch`, `target_branch` | Open one (the branches must differ and both exist) |
| GET | `/api/repos/{u}/{r}/pulls/{id}` | | | Details, plus `diff` and `mergeable` while the pull request is open |
| POST | `/api/repos/{u}/{r}/pulls/{id}/merge` | owner | | Merge (409 on conflict) |
| POST | `/api/repos/{u}/{r}/pulls/{id}/close` | owner | | Close without merging |

</details>

**Example: log in and create a repository with `curl`**

```bash
curl -c cookies.txt -X POST http://localhost:8000/api/login \
  -H "Content-Type: application/json" \
  -d '{"username":"alice","password":"secret1"}'

curl -b cookies.txt -X POST http://localhost:8000/api/repos \
  -H "Content-Type: application/json" \
  -d '{"name":"demo","description":"My first repo","is_private":false}'
```

---

## Frontend guide

### Routes

| URL | Page | Login needed |
|---|---|:---:|
| `/` | Home (redirects to the dashboard if you are logged in) | |
| `/login`, `/register` | Login, Sign up | |
| `/dashboard` | Your repositories | yes |
| `/search?q=...` | Search results | |
| `/repo/new` | Create a repository | yes |
| `/:username` | A user's public profile | |
| `/:username/:repo` | Code browser (repository home) | |
| `/:username/:repo/tree/*` | Browse a folder | |
| `/:username/:repo/blob/*` | View a file | |
| `/:username/:repo/add-file` | Add a file | yes |
| `/:username/:repo/commits` | Commit history | |
| `/:username/:repo/commit/:sha` | One commit and its diff | |
| `/:username/:repo/branches` | Branches | |
| `/:username/:repo/issues` | Issue list | |
| `/:username/:repo/issues/new` | New issue | yes |
| `/:username/:repo/issues/:id` | Issue and comments | |
| `/:username/:repo/pulls` | Pull request list | |
| `/:username/:repo/pull/new` | New pull request | yes |
| `/:username/:repo/pull/:id` | Pull request, diff and merge | |

Fixed paths like `/login` win over `/:username` because React Router ranks static segments higher.

### Key ideas

- **`useApi(path)`** (in `api.js`) is the one data-loading hook. It returns `{ data, error, reload }`. While a new path loads, `data` is `null`, so a page never flashes the previous repository's content. Calling `reload()` refetches after an action such as starring or merging.
- **`api(path, options)`** wraps `fetch`. It sends JSON, turns error responses into exceptions with the server's `detail` message, and exposes `error.status` for special handling (for example redirecting on `401`).
- **`AuthProvider`** (in `auth.jsx`) asks the server who you are once at start-up and shares the answer with the whole app. **`RequireAuth`** wraps a page and redirects to `/login` when nobody is logged in.
- **`RepoLayout`** loads the repository once and shows the header and tabs. Child pages receive `{ repo, base, reload }` through React Router's outlet context, so they do not each reload the repository.
- **Branch and filter choices live in the URL** (`?branch=feature`, `?state=Closed`), so links can be shared and the back button works.
- **README HTML is sanitised** with DOMPurify before it is inserted into the page.
- **Styling** is one plain stylesheet (`index.css`) with no CSS framework.

### Useful commands (inside `frontend/`)

| Command | What it does |
|---|---|
| `npm run dev` | Start the dev server with hot reload on port 5173 |
| `npm run build` | Create the production files in `dist/` |
| `npm run preview` | Preview the built files locally |

---

## Security notes

| Measure | Where |
|---|---|
| Passwords hashed with PBKDF2-SHA256 (never stored in plain text) | `auth.py` |
| Session token in an `HttpOnly`, `SameSite=Lax` cookie, valid for 24 hours | `api.py`, `auth.py` |
| Names validated before they touch the file system | `git_utils.valid_name` |
| `git` started with argument lists, never a shell string | `git_utils.run_git` |
| Private repositories return 404 to everyone except the owner | `deps.load_repo` |
| React escapes all text by default, and README HTML goes through DOMPurify | `frontend/src` |
| Reserved usernames blocked at sign-up | `api.register` |
| Owner-only actions checked on the server, not only hidden in the UI | `api.py` |

> [!WARNING]
> Before deploying anywhere public: set a strong `SECRET_KEY`, serve the site over **HTTPS**, and add the `Secure` flag to the login cookie. Also consider adding rate limiting to the login endpoint.

---

## Manual test checklist

<details>
<summary><b>Click to expand</b></summary>

- [ ] Register two users, log in and log out
- [ ] Wrong password shows an error message
- [ ] Create one public and one private repository
- [ ] The second user gets "Repository not found" for the private one
- [ ] Add a `README.md`: it appears rendered under the file list
- [ ] Add `src/app.py`: the `src` folder appears, and you can click through to the file
- [ ] Switch branches with the drop-down
- [ ] Star and unstar (the count changes)
- [ ] Open a commit and see green and red diff lines
- [ ] Create a branch and add a file to it
- [ ] Open a pull request from that branch into `main`, see "No conflicts", and merge it
- [ ] After merging, the new file appears on `main`
- [ ] Create two branches that change the same file differently, open a pull request between them, and confirm the conflict warning appears
- [ ] Open, comment on, close and reopen an issue
- [ ] Refresh the browser on a deep link such as `/alice/demo/issues/1`
- [ ] Open a URL that does not exist and see the error page

</details>

---

## Troubleshooting

| Problem | Cause and fix |
|---|---|
| `npm: command not found` | Node.js is not installed or the terminal was opened before installing it. Install the LTS version, then **open a new terminal**. |
| `git: command not found`, or repositories are not created | Install Git and make sure it is on your `PATH`. Restart the terminal and the server. |
| `ModuleNotFoundError: No module named 'jose'` (or `fastapi`, `passlib`, ...) | The virtual environment is not active, or dependencies are not installed. Activate it and run `pip install -r requirements.txt`. |
| `pytest: command not found`, or `No module named 'httpx'` | Install the development tools: `pip install -r requirements-dev.txt` (with the virtual environment active). |
| Editor warning: `Import "deps" could not be resolved` | `deps.py` is missing from the project root, or the editor is using the wrong Python. In VS Code run **Python: Select Interpreter** and choose the one in `venv`. |
| Page loads but every request fails with `ECONNREFUSED` or a 500 error in the Vite terminal | Uvicorn is not running on port 8000. Start it. The Vite proxy points to `127.0.0.1` on purpose, because on Windows `localhost` can resolve to IPv6 while Uvicorn listens on IPv4. |
| `Address already in use` | Another program uses the port. Start Uvicorn with `--port 8001` and change the proxy target in `frontend/vite.config.js` to match. |
| `/api/me` returns HTML instead of JSON | The catch-all route is registered before the API router. Include `api_router` first. |
| Refreshing a deep link in production gives "Not Found" | `frontend/dist` is missing (run `npm run build`) or the catch-all route is not in `main.py`. |
| "Could not save the file" | The file name is invalid (for example contains `..` or is empty), the branch name has illegal characters, or `git` is not installed. |
| You are logged out after restarting the server | `SECRET_KEY` changed between runs. Set the same value each time. |
| Something is badly broken and you want a clean slate | Stop the server and delete `gitclone.db` and the `repos/` folder. |

---

## Limitations and ideas for the future

**Current limitations**

- There is no `git clone` or `git push` over HTTP or SSH. Files are added through the website. (The empty-repository page shows a local-path command, which works only on the same machine.)
- The Settings page is not built. A `delete_repo` helper exists in `git_utils.py`, but no endpoint uses it yet.
- Binary files cannot be previewed, and existing files cannot be renamed or deleted from the website.
- Commit history is limited to the latest 50 commits, and lists are not paginated.
- There is no CSRF token. The app relies on `SameSite=Lax` cookies and JSON-only write requests.
- Markdown is supported for repository READMEs only, not in issues or comments.

**Ideas**

- [ ] Repository settings page with rename, visibility toggle and delete
- [ ] Smart-HTTP Git support so that `git clone` and `git push` work normally
- [ ] Edit and delete files from the browser
- [ ] Markdown in issues and comments, plus labels and assignees
- [ ] Pagination and a code search
- [ ] Automated tests for the React pages (the Python side is already covered)
- [ ] Docker setup for one-command deployment

---

## Contributing

Contributions are welcome. Please read [CONTRIBUTING.md](CONTRIBUTING.md) for the branch and commit conventions and the pull request checklist. More documentation:

- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md): how the pieces fit together and why
- [CHANGELOG.md](CHANGELOG.md): what changed in each version

---

## Author and license

Built by **Vedant Kamble** ([@Vedant-K9921](https://github.com/Vedant-K9921)) as a full-stack learning project.

Released under the [MIT License](LICENSE).
