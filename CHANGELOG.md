# Changelog

All notable changes to this project are documented in this file.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project uses [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added
- Nothing yet.

## [2.0.0] - 2027-01-02

### Added
- **React frontend** (Vite, React Router) with a page for every feature: accounts, dashboard, code browser, commits, branches, issues and pull requests.
- **JSON API** under `/api` (`api.py`) that the React app uses.
- `deps.py` with helpers shared by `main.py` and `api.py`.
- **Automated test suite** with pytest: unit tests for Git helpers, authentication and models, plus API tests for accounts, repositories, issues and pull requests.
- **GitHub Actions** workflow that lints and tests the backend and builds the frontend on every push and pull request.
- `DATABASE_URL` and `REPOS_DIR` environment variables (defaults unchanged), so tests and deployments can use their own locations.
- Ruff, Prettier and EditorConfig settings.
- `uv.lock` and `requirements-dev.txt` for repeatable installs.
- README, CONTRIBUTING, ARCHITECTURE documentation, MIT license and `.env.example`.

### Changed
- The server-rendered Jinja2 pages were replaced by the React single-page app.
- Logging out is now a `POST` request instead of a link.
- Password length (minimum 6 characters) is now enforced on the server, not only in the form.
- Creating a branch that already exists now reports an error instead of silently doing nothing.
- README HTML is sanitised with DOMPurify before it is displayed.

### Fixed
- `valid_name` accepted names that ended with a newline character (for example `"demo\n"`). It now requires the whole name to match.
- Usernames such as `api`, `login` and `dashboard` are now reserved so they cannot clash with front-end routes.

## [1.0.0]

### Added
- First version, built with FastAPI, Jinja2 templates and SQLite.
- Accounts with hashed passwords and cookie-based login.
- Public and private repositories stored as real bare Git repositories.
- Code browser with branches, file viewer and rendered `README.md`.
- Add-file form that creates real Git commits.
- Commit history with coloured diffs.
- Branch creation.
- Stars, search and user profiles.
- Issues with comments, and pull requests with merge-conflict detection.
