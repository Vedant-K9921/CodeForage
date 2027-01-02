# Contributing to CodeForage

Thanks for wanting to improve CodeForage. This guide explains how to set up the project, how we work with branches, and what to check before opening a pull request.

## 1. Set up

Follow the **Quick start** section of the [README](README.md). Then install the development tools:

```bash
source venv/Scripts/activate          # Git Bash on Windows (macOS/Linux: source venv/bin/activate)
pip install -r requirements-dev.txt   # adds pytest, httpx and ruff
cd frontend && npm install && cd ..
```

## 2. Work on a branch, never directly on `main`

Create one branch per change. Use a short prefix that says what kind of change it is:

| Prefix | Use for | Example |
|---|---|---|
| `feat/` | A new feature | `feat/repo-settings-page` |
| `fix/` | A bug fix | `fix/branch-name-validation` |
| `docs/` | Documentation only | `docs/explain-merge-flow` |
| `test/` | Adding or improving tests | `test/pull-request-conflicts` |
| `ci/` | GitHub Actions and tooling | `ci/add-frontend-build` |
| `chore/` | Cleanup, dependencies, config | `chore/update-lock-file` |

```bash
git checkout main
git pull
git checkout -b fix/branch-name-validation
# ...make changes...
git add .
git commit -m "fix: reject branch names with trailing newlines"
git push -u origin fix/branch-name-validation
```

Then open a **Pull Request** on GitHub into `main`.

## 3. Commit messages

We follow the [Conventional Commits](https://www.conventionalcommits.org/) style: `type: short summary in the present tense`.

```text
feat: add repository settings page
fix: reject repository names that end with a newline
docs: describe how pull request merging works
test: cover merge conflicts in the API
ci: run the frontend build on every push
```

Keep the first line under about 70 characters. Add a blank line and a longer explanation if the reason is not obvious.

## 4. Run the checks before you push

The same checks run automatically in GitHub Actions. A pull request should be green.

```bash
ruff check .            # lint the Python code
pytest                  # run the test suite (about 15 seconds)
cd frontend && npm run build    # make sure the React app compiles
```

`ruff check . --fix` repairs many lint problems automatically.

## 5. Writing tests

- Tests live in `tests/`. Shared setup is in `tests/conftest.py`.
- Tests **never touch your real data**. `conftest.py` points `DATABASE_URL` and `REPOS_DIR` at a temporary folder and resets them before every test.
- Use the ready-made fixtures instead of repeating set-up code:

| Fixture | What you get |
|---|---|
| `anon` | A visitor who is not logged in |
| `alice`, `bob`, `carl` | Clients logged in as those users |
| `demo` | `alice`, who owns a public repo `demo` containing `README.md` and `src/app.py` |
| `feature` | Like `demo`, plus a `feature` branch with one extra file |

- Name tests after the behaviour, for example `test_only_the_owner_can_merge_or_close`.
- Every bug fix should come with a test that fails without the fix.

## 6. Code style

**Python**

- Keep functions small and give each a one-line docstring when the purpose is not obvious.
- All `git` commands go through `git_utils.py`. Always pass arguments as a list, never build a shell string from user input.
- Validate every name that becomes part of a file path with `git_utils.valid_name`.
- Permission checks belong on the **server** (`api.py`). Hiding a button in React is not security.

**React**

- Function components and hooks only.
- Load data with `useApi`, and send data with `api(...)` from `src/api.js`.
- Put anything used on more than one page in `src/components/`.
- A `.prettierrc` is provided. Use single quotes and semicolons.

## 7. Pull request checklist

- [ ] The branch name and commit messages follow the conventions above
- [ ] `ruff check .` and `pytest` pass
- [ ] `npm run build` passes if you touched `frontend/`
- [ ] New behaviour has tests
- [ ] README or docs updated if behaviour changed
- [ ] `CHANGELOG.md` has a line under **Unreleased**

## 8. Reporting a bug

Open an issue and include:

1. What you did, step by step
2. What you expected to happen
3. What actually happened (error message or screenshot)
4. Your operating system, Python version and Node version

For **security problems**, please do not open a public issue. Contact the maintainer directly instead.
