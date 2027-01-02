<div align="center">

# CodeForage

**Host Git repositories, review changes, and track issues from your browser.**

![Python](https://img.shields.io/badge/Python-3.10%2B-315B7D?style=flat-square)
![FastAPI](https://img.shields.io/badge/API-FastAPI-087F73?style=flat-square)
![React](https://img.shields.io/badge/React-19-146C88?style=flat-square)
![SQLite](https://img.shields.io/badge/Storage-SQLite-335573?style=flat-square)

[Quick start](#quick-start) · [First pull request](#first-pull-request) · [Architecture](#architecture) · [API reference](#api-reference) · [Troubleshooting](#troubleshooting)

</div>

CodeForage is a full-stack learning project that connects a React interface to the Git command line through FastAPI. Each file you save creates a Git commit. You can inspect the diff, compare branches, and merge changes without leaving the browser.

| Workflow | What you can do |
| --- | --- |
| **Organize repositories** | Create public or private projects, manage your dashboard, search public repositories by name, and star projects. |
| **Explore code** | Navigate folders, switch branches, read rendered READMEs, and inspect the latest 50 commits on a branch. |
| **Make changes** | Create a branch, add a text file at a nested path, or overwrite an existing file with a new commit. |
| **Review work** | Compare branches, check for conflicts, and merge or close pull requests. |
| **Track issues** | Open discussions, add comments, and filter issues by status. |

> [!NOTE]
> CodeForage currently supports browser-based changes. Remote clone and push over HTTP or SSH are unavailable. Any local repository path shown in the interface works only on the server machine.

## Quick start

Install **Python 3.10+**, **Git**, and **Node.js with npm** (Node 20.19+ in the 20.x series or 22.12+). Keep Git on the server's `PATH` because the API invokes it at runtime.

Open two terminals in the project root, the directory containing `main.py` and `requirements.txt`.

### 1. Start the API

In the first terminal, use the commands for your shell. These commands create a virtual environment and generate a temporary signing key for local development.

**Windows PowerShell**

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:SECRET_KEY = .\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_hex(32))"
.\.venv\Scripts\python.exe -m uvicorn main:app --reload
```

**macOS or Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
export SECRET_KEY="$(python -c 'import secrets; print(secrets.token_hex(32))')"
python -m uvicorn main:app --reload
```

Open [the interactive API documentation](http://localhost:8000/docs) to confirm that FastAPI is running. Generating a new key invalidates existing sessions. To keep sessions across restarts, supply the same secret through your environment.

### 2. Start the web interface

In the second terminal, run the following commands.

```sh
cd frontend
npm install
npm run dev
```

Open **[CodeForage on localhost](http://localhost:5173)** and register an account. Vite forwards requests under `/api` to Uvicorn on port `8000`.

<details>
<summary><strong>Run the built interface and API on one server</strong></summary>

From the project root, build the React application.

```sh
cd frontend
npm run build
cd ..
```

Restart Uvicorn using the last command for your shell above, omitting `--reload`. FastAPI detects `frontend/dist/` at startup and serves the built application at [http://localhost:8000](http://localhost:8000). Rebuild after changing the frontend.

</details>

## First pull request

Try this workflow as the repository owner. It exercises file creation, branch isolation, diff rendering, and merging.

1. Create a repository named `demo`. Add `README.md` with the heading `# Demo` and commit it to `main`.
2. Create a branch named `add-greeting` from `main` and switch to it.
3. Add `src/hello.py` with the line `print("Hello, CodeForage!")`. Commit the file.
4. Switch back to `main`. The new file should appear only on `add-greeting` at this point.
5. Open a pull request with **add-greeting** as the source and **main** as the target. Review the added line and the conflict check.
6. Merge the pull request. On `main`, open `src/hello.py` and check the commit history for the merge commit.

## Architecture

```mermaid
flowchart TD
    UI["React 19 · React Router"] -->|JSON over HTTP| API["FastAPI · Uvicorn"]
    API --> Auth["Session and permission checks"]
    API -->|SQLAlchemy| DB[("SQLite · gitclone.db")]
    API --> Git["git_utils.py · Git CLI"]
    Git --> Disk[("Bare repositories on disk")]
```

**SQLite** stores accounts, repository metadata, stars, issues, comments, and pull requests. **Git** stores files, branches, and commit history in `repos/<username>/<repository>.git`. The application creates both storage locations on startup. Back up both together to preserve the project and its discussion history.

### How changes reach Git

| Operation | Server behavior |
| --- | --- |
| Browse a branch | Reads the bare repository with `git ls-tree`, `git show`, and `git log`. |
| Create a branch | Runs `git branch` directly in the bare repository. |
| Save a file | Creates a temporary clone, checks out the branch, writes and commits the file, pushes the change back, then removes the clone. |
| Review a pull request | Computes a three-dot diff from the merge base to the source branch and tests the merge in a temporary clone. |
| Merge a pull request | Uses `git merge --no-ff` to preserve a merge commit. A conflict aborts the merge and returns HTTP `409` without pushing changes. |

<details>
<summary><strong>Source code guide</strong></summary>

| Path | Responsibility |
| --- | --- |
| `main.py` | Initializes storage, registers the API router, and serves the React build. |
| `api.py`, `deps.py` | Handle JSON requests, repository access, and branch selection. |
| `auth.py` | Hashes passwords and manages signed session tokens. |
| `database.py`, `models.py` | Define the SQLite connection, SQLAlchemy sessions, and application tables. |
| `git_utils.py` | Runs Git commands and converts their output into structured data. |
| `frontend/vite.config.js` | Configures the development server and API proxy. |
| `frontend/src/App.jsx`, `frontend/src/auth.jsx` | Define routes, session state, and sign-in redirects. |
| `frontend/src/api.js` | Wraps `fetch` and provides the `useApi` hook for loading and refreshing data. |
| `frontend/src/components/` | Contains shared navigation, repository tabs, diff rendering, and error views. |
| `frontend/src/pages/` | Implements account, repository, issue, and pull request screens. |

Register the API router before the React fallback route so that requests such as `/api/me` return JSON. Branch and issue filters live in the URL, so links preserve the selected view.

</details>

## Access and sessions

Anyone can browse public repositories. **Only the owner can access a private repository.** Other visitors receive HTTP `404`. The following permissions apply to public repositories.

| Action | Visitor | Signed-in user | Owner |
| --- | :---: | :---: | :---: |
| Browse code, history, issues, and pull requests | Yes | Yes | Yes |
| Star a repository, open an issue, comment, or propose a merge | No | Yes | Yes |
| Close or reopen an issue | No | Own issues | All issues |
| Commit files or create branches | No | No | Yes |
| Merge or close a pull request | No | No | Yes |

Passwords use PBKDF2-SHA256. Sign-in sets a 24-hour HS256 JWT in the `access_token` cookie with `HttpOnly` and `SameSite=Lax`. React restores the session through `GET /api/me`. Signing out clears the cookie.

> [!WARNING]
> The application includes a fallback signing key and lacks CSRF tokens. Before public deployment, configure a persistent private `SECRET_KEY`, enable HTTPS and the `Secure` cookie flag, and add CSRF protection and login rate limiting.

## API reference

The API accepts JSON. Use [Swagger UI](http://localhost:8000/docs) to inspect request schemas and try endpoints locally. In the paths below, `{u}` is the owner's username and `{r}` is the repository name. Private repository access always requires ownership.

<details>
<summary><strong>Accounts and users</strong></summary>

| Endpoint | Access | Query or JSON fields | Result |
| --- | --- | --- | --- |
| `GET /api/me` | Public | — | The current user, or `null` |
| `POST /api/register` | Public | `username`, `email`, `password` | Create an account (password at least 6 characters) |
| `POST /api/login` | Public | `username`, `password` | Log in and set the cookie |
| `POST /api/logout` | Public | — | Clear the cookie |
| `GET /api/users/{username}` | Public | — | Profile with repositories (private ones only for the owner) |
| `GET /api/search` | Public | `q` | Search public repositories by name |

</details>

<details>
<summary><strong>Repositories and code</strong></summary>

| Endpoint | Access | Query or JSON fields | Result |
| --- | --- | --- | --- |
| `POST /api/repos` | Signed in | `name`, `description`, `is_private` | Create a repository |
| `GET /api/repos/{u}/{r}` | Public | — | Header data: description, owner flag, star count, starred flag |
| `GET /api/repos/{u}/{r}/tree` | Public | `branch`, `path` | Files and folders, branch list, rendered README |
| `GET /api/repos/{u}/{r}/blob` | Public | `path`, `branch` | Contents of one text file |
| `POST /api/repos/{u}/{r}/files` | Owner | `filename`, `content`, `message`, `branch` | Create or overwrite a file and commit it |
| `POST /api/repos/{u}/{r}/star` | Signed in | — | Toggle your star |

</details>

<details>
<summary><strong>Commits and branches</strong></summary>

| Endpoint | Access | Query or JSON fields | Result |
| --- | --- | --- | --- |
| `GET /api/repos/{u}/{r}/commits` | Public | `branch` | The latest 50 commits |
| `GET /api/repos/{u}/{r}/commits/{sha}` | Public | — | One commit with its diff |
| `GET /api/repos/{u}/{r}/branches` | Public | — | Branch names and an `is_owner` flag |
| `POST /api/repos/{u}/{r}/branches` | Owner | `name`, `from_branch` | Create a branch |

</details>

<details>
<summary><strong>Issues</strong></summary>

| Endpoint | Access | Query or JSON fields | Result |
| --- | --- | --- | --- |
| `GET /api/repos/{u}/{r}/issues` | Public | `state` (`Open` or `Closed`) | List issues |
| `POST /api/repos/{u}/{r}/issues` | Signed in | `title`, `description` | Open an issue (returns its `id`) |
| `GET /api/repos/{u}/{r}/issues/{id}` | Public | — | Issue with all comments |
| `POST /api/repos/{u}/{r}/issues/{id}/comment` | Signed in | `content` | Add a comment |
| `POST /api/repos/{u}/{r}/issues/{id}/toggle` | Author or owner | — | Close or reopen |

</details>

<details>
<summary><strong>Pull requests</strong></summary>

| Endpoint | Access | Query or JSON fields | Result |
| --- | --- | --- | --- |
| `GET /api/repos/{u}/{r}/pulls` | Public | — | List pull requests |
| `POST /api/repos/{u}/{r}/pulls` | Signed in | `title`, `description`, `source_branch`, `target_branch` | Open one (the branches must differ and both exist) |
| `GET /api/repos/{u}/{r}/pulls/{id}` | Public | — | Details, plus `diff` and `mergeable` while the pull request is open |
| `POST /api/repos/{u}/{r}/pulls/{id}/merge` | Owner | — | Merge (409 on conflict) |
| `POST /api/repos/{u}/{r}/pulls/{id}/close` | Owner | — | Close without merging |

</details>

**Example request** for the root directory of a public repository owned by `alice`.

```sh
curl "http://localhost:8000/api/repos/alice/demo/tree?branch=main"
```

Replace `alice/demo` with an existing owner and repository. The response includes the directory entries, available branches, and rendered README when present.

| HTTP status | Meaning |
| --- | --- |
| `400` / `422` | Invalid input or request schema. Inspect the response's `detail` field. |
| `401` / `403` | Sign-in required or insufficient permissions. |
| `404` | Resource missing or private repository hidden from the caller. |
| `409` | Git detected a merge conflict. |

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| Git or npm is unavailable | Run `git --version` and `npm -v` in a new terminal. Confirm the tools are on your `PATH`. |
| Python reports a missing package | Install the requirements with the same virtual environment interpreter used to start Uvicorn. |
| Vite reports `ECONNREFUSED` | Check [the API docs](http://localhost:8000/docs). If you changed the backend port, update the proxy in `frontend/vite.config.js`. |
| An API request returns HTML | Register the API router before the frontend fallback in `main.py`. |
| Refreshing a nested page returns 404 | Rebuild the frontend, confirm `frontend/dist/index.html` exists, and restart FastAPI from the project root. |
| Saving a file fails | Check that Git is installed and the file path stays inside the repository. Use a branch name such as `add-greeting` without slashes. |
| Sessions end after a restart | Reuse the same `SECRET_KEY` across server runs. |

<details>
<summary><strong>Additional manual checks</strong></summary>

- [ ] Register two accounts and confirm that an incorrect password produces an error.
- [ ] Create a private repository and confirm the second account receives a 404.
- [ ] Find a public repository by name, star it, and verify the count changes when you remove the star.
- [ ] Open an issue, post a comment, close the issue, and reopen it. Check both status filters.
- [ ] Change the same line differently on two branches from a common commit. Confirm the pull request displays a conflict and the target remains unchanged.
- [ ] Refresh an issue detail page in the built application and confirm the same issue loads.
- [ ] Sign out and confirm the dashboard redirects to sign-in.

</details>

## Current limits and roadmap

The browser supports text files and renders Markdown in repository READMEs only. File renaming, deletion, binary previews, and repository settings are unavailable. Lists have no pagination.

Planned improvements include Git over Smart HTTP, repository settings, file management, Markdown discussions, issue labels and assignees, pagination, code search, automated tests, and Docker support.

## Author and license

Created by **[Vedant Kamble , Prathamesh Deshmane](https://github.com/Vedant-K9921)** as a full-stack learning project.

The project currently has no license file.
