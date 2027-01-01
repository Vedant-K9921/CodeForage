"""JSON API used by the React frontend. Mounted under /api.

Every endpoint reuses the same logic as the old HTML routes in main.py;
only the response format changed (JSON instead of rendered templates).
"""

import markdown
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel
from sqlalchemy.orm import Session

import auth
import database
import git_utils
import models
from deps import REPOS_DIR, load_repo, pick_branch

router = APIRouter(prefix="/api")
get_db = database.get_db

# Usernames that would collide with front-end routes or the API itself.
RESERVED_NAMES = {
    "api", "login", "logout", "register", "dashboard", "search", "repo",
    "static", "assets", "settings",
}


# ---------------------------------------------------------------- helpers
def iso(dt):
    """Datetimes are stored as naive UTC, so add 'Z' for the browser."""
    return dt.isoformat() + "Z" if dt else None


def uname(user):
    return user.username if user else "unknown"


def current_user(request: Request, db: Session):
    return auth.get_current_user(request, db)


def require_user(request: Request, db: Session):
    user = auth.get_current_user(request, db)
    if not user:
        raise HTTPException(401, "Login required")
    return user


def need_repo(db: Session, username: str, repo_name: str, user):
    repo, path = load_repo(db, username, repo_name, user)
    if not repo:
        raise HTTPException(404, "Repository not found")
    return repo, path


def is_repo_owner(user, repo):
    return bool(user and user.id == repo.owner_id)


# ---------------------------------------------------------------- schemas
class RegisterIn(BaseModel):
    username: str
    email: str
    password: str


class LoginIn(BaseModel):
    username: str
    password: str


class RepoIn(BaseModel):
    name: str
    description: str = ""
    is_private: bool = False


class FileIn(BaseModel):
    filename: str
    content: str = ""
    message: str = "Add file"
    branch: str = "main"


class BranchIn(BaseModel):
    name: str
    from_branch: str = "main"


class IssueIn(BaseModel):
    title: str
    description: str = ""


class CommentIn(BaseModel):
    content: str


class PullIn(BaseModel):
    title: str
    description: str = ""
    source_branch: str
    target_branch: str


# ---------------------------------------------------------------- auth
@router.get("/me")
def me(request: Request, db: Session = Depends(get_db)):
    user = current_user(request, db)
    return {"username": user.username, "email": user.email} if user else None


@router.post("/register")
def register(data: RegisterIn, db: Session = Depends(get_db)):
    username = data.username.strip()
    if not git_utils.valid_name(username) or username.lower() in RESERVED_NAMES:
        raise HTTPException(400, "Username: letters, numbers, . _ - only (and not a reserved word)")
    if len(data.password) < 6:
        raise HTTPException(400, "Password must be at least 6 characters")
    exists = (
        db.query(models.User)
        .filter((models.User.username == username) | (models.User.email == data.email))
        .first()
    )
    if exists:
        raise HTTPException(400, "Username or email already taken")
    db.add(
        models.User(
            username=username,
            email=data.email,
            hashed_password=auth.get_password_hash(data.password),
        )
    )
    db.commit()
    return {"username": username}


@router.post("/login")
def login(data: LoginIn, response: Response, db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.username == data.username).first()
    if not user or not auth.verify_password(data.password, user.hashed_password):
        raise HTTPException(401, "Invalid username or password")
    response.set_cookie(
        "access_token", auth.create_access_token(user.username), httponly=True, samesite="lax"
    )
    return {"username": user.username, "email": user.email}


@router.post("/logout")
def logout(response: Response):
    response.delete_cookie("access_token")
    return {"ok": True}


# ---------------------------------------------------------------- users / search / repos
@router.get("/users/{username}")
def user_profile(username: str, request: Request, db: Session = Depends(get_db)):
    user = current_user(request, db)
    owner = db.query(models.User).filter(models.User.username == username).first()
    if not owner:
        raise HTTPException(404, "User not found")
    repos = db.query(models.Repository).filter_by(owner_id=owner.id).all()
    if not user or user.id != owner.id:
        repos = [r for r in repos if not r.is_private]
    return {
        "username": owner.username,
        "repos": [
            {"name": r.name, "description": r.description, "is_private": r.is_private}
            for r in repos
        ],
    }


@router.get("/search")
def search(q: str = "", db: Session = Depends(get_db)):
    results = []
    if q.strip():
        results = (
            db.query(models.Repository)
            .join(models.User)
            .filter(models.Repository.is_private == False)  # noqa: E712
            .filter(models.Repository.name.ilike(f"%{q}%"))
            .all()
        )
    return [
        {"owner": r.owner.username, "name": r.name, "description": r.description}
        for r in results
    ]


@router.post("/repos")
def create_repo(data: RepoIn, request: Request, db: Session = Depends(get_db)):
    user = require_user(request, db)
    name = data.name.strip()
    if not git_utils.valid_name(name):
        raise HTTPException(400, "Name: letters, numbers, . _ - only")
    if db.query(models.Repository).filter_by(owner_id=user.id, name=name).first():
        raise HTTPException(400, "You already have a repo with that name")
    db.add(
        models.Repository(
            name=name,
            description=data.description,
            is_private=data.is_private,
            owner_id=user.id,
        )
    )
    db.commit()
    git_utils.create_bare_repo(REPOS_DIR, user.username, name)
    return {"owner": user.username, "name": name}


@router.get("/repos/{username}/{repo_name}")
def repo_meta(username: str, repo_name: str, request: Request, db: Session = Depends(get_db)):
    user = current_user(request, db)
    repo, _ = need_repo(db, username, repo_name, user)
    starred = bool(
        user and db.query(models.Star).filter_by(user_id=user.id, repo_id=repo.id).first()
    )
    return {
        "name": repo.name,
        "description": repo.description,
        "is_private": repo.is_private,
        "owner": username,
        "is_owner": is_repo_owner(user, repo),
        "stars": len(repo.stars),
        "starred": starred,
    }


# ---------------------------------------------------------------- code browser
@router.get("/repos/{username}/{repo_name}/tree")
def repo_tree(
    username: str,
    repo_name: str,
    request: Request,
    branch: str = "main",
    path: str = "",
    db: Session = Depends(get_db),
):
    user = current_user(request, db)
    _, rpath = need_repo(db, username, repo_name, user)
    empty = git_utils.is_repo_empty(rpath)
    branch, branches = pick_branch(rpath, branch)
    items = [] if empty else git_utils.get_tree(rpath, branch, path)
    readme_html = None
    if not path:
        for item in items:
            if item["name"].lower() == "readme.md":
                text = git_utils.get_file_content(rpath, branch, item["path"])
                if text:
                    readme_html = markdown.markdown(text, extensions=["fenced_code"])
    return {
        "empty": empty,
        "branch": branch,
        "branches": branches,
        "items": items,
        "readme_html": readme_html,
    }


@router.get("/repos/{username}/{repo_name}/blob")
def repo_blob(
    username: str,
    repo_name: str,
    request: Request,
    path: str,
    branch: str = "main",
    db: Session = Depends(get_db),
):
    user = current_user(request, db)
    _, rpath = need_repo(db, username, repo_name, user)
    branch, _ = pick_branch(rpath, branch)
    content = git_utils.get_file_content(rpath, branch, path)
    if content is None:
        raise HTTPException(404, "File not found (or it is a binary file)")
    return {
        "path": path,
        "branch": branch,
        "content": content,
        "lines": content.count("\n") + 1,
    }


@router.post("/repos/{username}/{repo_name}/files")
def add_file(
    username: str,
    repo_name: str,
    data: FileIn,
    request: Request,
    db: Session = Depends(get_db),
):
    user = require_user(request, db)
    repo, rpath = need_repo(db, username, repo_name, user)
    if user.username != username:
        raise HTTPException(403, "Only the owner can add files")
    filename = data.filename.strip().lstrip("/")
    ok = (
        bool(filename)
        and git_utils.valid_name(data.branch)
        and git_utils.add_file(
            rpath,
            data.branch,
            filename,
            data.content,
            data.message or "Add file",
            user.username,
            user.email,
        )
    )
    if not ok:
        raise HTTPException(400, "Could not save the file. Check the file name.")
    return {"ok": True, "branch": data.branch}


# ---------------------------------------------------------------- commits
@router.get("/repos/{username}/{repo_name}/commits")
def commits(
    username: str,
    repo_name: str,
    request: Request,
    branch: str = "main",
    db: Session = Depends(get_db),
):
    user = current_user(request, db)
    _, rpath = need_repo(db, username, repo_name, user)
    branch, branches = pick_branch(rpath, branch)
    return {
        "branch": branch,
        "branches": branches,
        "commits": git_utils.get_commits(rpath, branch),
    }


@router.get("/repos/{username}/{repo_name}/commits/{sha}")
def commit_detail(
    username: str, repo_name: str, sha: str, request: Request, db: Session = Depends(get_db)
):
    user = current_user(request, db)
    _, rpath = need_repo(db, username, repo_name, user)
    details = git_utils.get_commit_details(rpath, sha) if sha.isalnum() else None
    if not details:
        raise HTTPException(404, "Commit not found")
    return details


# ---------------------------------------------------------------- branches
@router.get("/repos/{username}/{repo_name}/branches")
def list_branches(username: str, repo_name: str, request: Request, db: Session = Depends(get_db)):
    user = current_user(request, db)
    repo, rpath = need_repo(db, username, repo_name, user)
    return {
        "branches": git_utils.get_branches(rpath),
        "is_owner": is_repo_owner(user, repo),
    }


@router.post("/repos/{username}/{repo_name}/branches")
def create_branch(
    username: str,
    repo_name: str,
    data: BranchIn,
    request: Request,
    db: Session = Depends(get_db),
):
    user = require_user(request, db)
    repo, rpath = need_repo(db, username, repo_name, user)
    if user.username != username:
        raise HTTPException(403, "Only the owner can create branches")
    if not git_utils.valid_name(data.name):
        raise HTTPException(400, "Branch name: letters, numbers, . _ - only")
    if not git_utils.create_branch(rpath, data.name, data.from_branch):
        raise HTTPException(400, "Could not create branch (does it already exist?)")
    return {"branches": git_utils.get_branches(rpath)}


# ---------------------------------------------------------------- stars
@router.post("/repos/{username}/{repo_name}/star")
def toggle_star(username: str, repo_name: str, request: Request, db: Session = Depends(get_db)):
    user = require_user(request, db)
    repo, _ = need_repo(db, username, repo_name, user)
    star = db.query(models.Star).filter_by(user_id=user.id, repo_id=repo.id).first()
    if star:
        db.delete(star)
    else:
        db.add(models.Star(user_id=user.id, repo_id=repo.id))
    db.commit()
    return {
        "starred": star is None,
        "stars": db.query(models.Star).filter_by(repo_id=repo.id).count(),
    }


# ---------------------------------------------------------------- issues
@router.get("/repos/{username}/{repo_name}/issues")
def list_issues(
    username: str,
    repo_name: str,
    request: Request,
    state: str = "Open",
    db: Session = Depends(get_db),
):
    user = current_user(request, db)
    repo, _ = need_repo(db, username, repo_name, user)
    state = "Closed" if state.lower() == "closed" else "Open"
    items = (
        db.query(models.Issue)
        .filter_by(repo_id=repo.id, status=state)
        .order_by(models.Issue.id.desc())
        .all()
    )
    return {
        "state": state,
        "issues": [{"id": i.id, "title": i.title, "author": uname(i.author)} for i in items],
    }


@router.post("/repos/{username}/{repo_name}/issues")
def create_issue(
    username: str,
    repo_name: str,
    data: IssueIn,
    request: Request,
    db: Session = Depends(get_db),
):
    user = require_user(request, db)
    repo, _ = need_repo(db, username, repo_name, user)
    if not data.title.strip():
        raise HTTPException(400, "Title is required")
    issue = models.Issue(
        title=data.title.strip(),
        description=data.description,
        repo_id=repo.id,
        author_id=user.id,
    )
    db.add(issue)
    db.commit()
    return {"id": issue.id}


@router.get("/repos/{username}/{repo_name}/issues/{issue_id}")
def issue_detail(
    username: str, repo_name: str, issue_id: int, request: Request, db: Session = Depends(get_db)
):
    user = current_user(request, db)
    repo, _ = need_repo(db, username, repo_name, user)
    issue = db.query(models.Issue).filter_by(id=issue_id, repo_id=repo.id).first()
    if not issue:
        raise HTTPException(404, "Issue not found")
    return {
        "id": issue.id,
        "title": issue.title,
        "description": issue.description,
        "status": issue.status,
        "author": uname(issue.author),
        "created_at": iso(issue.created_at),
        "comments": [
            {
                "id": c.id,
                "author": uname(c.author),
                "content": c.content,
                "created_at": iso(c.created_at),
            }
            for c in issue.comments
        ],
    }


@router.post("/repos/{username}/{repo_name}/issues/{issue_id}/comment")
def add_comment(
    username: str,
    repo_name: str,
    issue_id: int,
    data: CommentIn,
    request: Request,
    db: Session = Depends(get_db),
):
    user = require_user(request, db)
    repo, _ = need_repo(db, username, repo_name, user)
    issue = db.query(models.Issue).filter_by(id=issue_id, repo_id=repo.id).first()
    if not issue:
        raise HTTPException(404, "Issue not found")
    if not data.content.strip():
        raise HTTPException(400, "Comment cannot be empty")
    db.add(models.Comment(content=data.content, issue_id=issue.id, author_id=user.id))
    db.commit()
    return {"ok": True}


@router.post("/repos/{username}/{repo_name}/issues/{issue_id}/toggle")
def toggle_issue(
    username: str, repo_name: str, issue_id: int, request: Request, db: Session = Depends(get_db)
):
    user = require_user(request, db)
    repo, _ = need_repo(db, username, repo_name, user)
    issue = db.query(models.Issue).filter_by(id=issue_id, repo_id=repo.id).first()
    if not issue:
        raise HTTPException(404, "Issue not found")
    if user.id not in (issue.author_id, repo.owner_id):
        raise HTTPException(403, "Only the issue author or repo owner can do that")
    issue.status = "Closed" if issue.status == "Open" else "Open"
    db.commit()
    return {"status": issue.status}


# ---------------------------------------------------------------- pull requests
@router.get("/repos/{username}/{repo_name}/pulls")
def list_pulls(username: str, repo_name: str, request: Request, db: Session = Depends(get_db)):
    user = current_user(request, db)
    repo, _ = need_repo(db, username, repo_name, user)
    items = (
        db.query(models.PullRequest)
        .filter_by(repo_id=repo.id)
        .order_by(models.PullRequest.id.desc())
        .all()
    )
    return [
        {
            "id": p.id,
            "title": p.title,
            "status": p.status,
            "source_branch": p.source_branch,
            "target_branch": p.target_branch,
            "author": uname(p.author),
        }
        for p in items
    ]


@router.post("/repos/{username}/{repo_name}/pulls")
def create_pull(
    username: str,
    repo_name: str,
    data: PullIn,
    request: Request,
    db: Session = Depends(get_db),
):
    user = require_user(request, db)
    repo, rpath = need_repo(db, username, repo_name, user)
    branches = git_utils.get_branches(rpath)
    if (
        data.source_branch == data.target_branch
        or data.source_branch not in branches
        or data.target_branch not in branches
    ):
        raise HTTPException(400, "Pick two different, existing branches")
    if not data.title.strip():
        raise HTTPException(400, "Title is required")
    pr = models.PullRequest(
        title=data.title.strip(),
        description=data.description,
        source_branch=data.source_branch,
        target_branch=data.target_branch,
        repo_id=repo.id,
        author_id=user.id,
    )
    db.add(pr)
    db.commit()
    return {"id": pr.id}


@router.get("/repos/{username}/{repo_name}/pulls/{pr_id}")
def pull_detail(
    username: str, repo_name: str, pr_id: int, request: Request, db: Session = Depends(get_db)
):
    user = current_user(request, db)
    repo, rpath = need_repo(db, username, repo_name, user)
    pr = db.query(models.PullRequest).filter_by(id=pr_id, repo_id=repo.id).first()
    if not pr:
        raise HTTPException(404, "Pull request not found")
    diff, mergeable = [], None
    if pr.status == "Open":
        diff = git_utils.get_branch_diff(rpath, pr.target_branch, pr.source_branch)
        mergeable = git_utils.can_merge(rpath, pr.target_branch, pr.source_branch)
    return {
        "id": pr.id,
        "title": pr.title,
        "description": pr.description,
        "status": pr.status,
        "source_branch": pr.source_branch,
        "target_branch": pr.target_branch,
        "author": uname(pr.author),
        "created_at": iso(pr.created_at),
        "diff": diff,
        "mergeable": mergeable,
        "is_owner": is_repo_owner(user, repo),
    }


@router.post("/repos/{username}/{repo_name}/pulls/{pr_id}/merge")
def merge_pull(
    username: str, repo_name: str, pr_id: int, request: Request, db: Session = Depends(get_db)
):
    user = require_user(request, db)
    repo, rpath = need_repo(db, username, repo_name, user)
    if user.id != repo.owner_id:
        raise HTTPException(403, "Only the repo owner can merge")
    pr = db.query(models.PullRequest).filter_by(id=pr_id, repo_id=repo.id).first()
    if not pr:
        raise HTTPException(404, "Pull request not found")
    if pr.status != "Open":
        raise HTTPException(400, "Pull request is not open")
    if not git_utils.merge_branches(
        rpath, pr.target_branch, pr.source_branch, user.username, user.email
    ):
        raise HTTPException(409, "Merge failed: the branches have conflicts")
    pr.status = "Merged"
    db.commit()
    return {"status": pr.status}


@router.post("/repos/{username}/{repo_name}/pulls/{pr_id}/close")
def close_pull(
    username: str, repo_name: str, pr_id: int, request: Request, db: Session = Depends(get_db)
):
    user = require_user(request, db)
    repo, _ = need_repo(db, username, repo_name, user)
    if user.id != repo.owner_id:
        raise HTTPException(403, "Only the repo owner can close")
    pr = db.query(models.PullRequest).filter_by(id=pr_id, repo_id=repo.id).first()
    if not pr:
        raise HTTPException(404, "Pull request not found")
    if pr.status != "Open":
        raise HTTPException(400, "Pull request is not open")
    pr.status = "Closed"
    db.commit()
    return {"status": pr.status}
'''
# api.py
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel
from sqlalchemy.orm import Session
import auth, database, git_utils, models
from deps import load_repo, pick_branch, REPOS_DIR

router = APIRouter(prefix="/api")
get_db = database.get_db

def iso(dt):                       # your datetimes are naive UTC
    return dt.isoformat() + "Z"

def require_user(request, db):
    user = auth.get_current_user(request, db)
    if not user:
        raise HTTPException(401, "Login required")
    return user

def need_repo(db, username, repo_name, user):
    repo, path = load_repo(db, username, repo_name, user)
    if not repo:
        raise HTTPException(404, "Repository not found")
    return repo, path

class LoginIn(BaseModel):
    username: str
    password: str

@router.get("/me")
def me(request: Request, db: Session = Depends(get_db)):
    u = auth.get_current_user(request, db)
    return {"username": u.username, "email": u.email} if u else None

@router.post("/login")
def login(data: LoginIn, response: Response, db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.username == data.username).first()
    if not user or not auth.verify_password(data.password, user.hashed_password):
        raise HTTPException(401, "Invalid username or password")
    response.set_cookie("access_token", auth.create_access_token(user.username),
                        httponly=True, samesite="lax")
    return {"username": user.username, "email": user.email}

@router.post("/logout")
def logout(response: Response):
    response.delete_cookie("access_token")
    return {"ok": True}

@router.get("/repos/{username}/{repo_name}")          # metadata for RepoLayout
def repo_meta(username: str, repo_name: str, request: Request, db: Session = Depends(get_db)):
    user = auth.get_current_user(request, db)
    repo, _ = need_repo(db, username, repo_name, user)
    starred = bool(user and db.query(models.Star).filter_by(user_id=user.id, repo_id=repo.id).first())
    return {"name": repo.name, "description": repo.description, "is_private": repo.is_private,
            "owner": username, "is_owner": bool(user and user.id == repo.owner_id),
            "stars": len(repo.stars), "starred": starred}

@router.get("/repos/{username}/{repo_name}/tree")      # replaces browse()
def tree(username: str, repo_name: str, request: Request, branch: str = "main",
         path: str = "", db: Session = Depends(get_db)):
    user = auth.get_current_user(request, db)
    _, rpath = need_repo(db, username, repo_name, user)
    empty = git_utils.is_repo_empty(rpath)
    branch, branches = pick_branch(rpath, branch)
    items = [] if empty else git_utils.get_tree(rpath, branch, path)
    readme_html = None
    if not path:
        for item in items:
            if item["name"].lower() == "readme.md":
                text = git_utils.get_file_content(rpath, branch, item["path"])
                if text:
                    import markdown
                    readme_html = markdown.markdown(text, extensions=["fenced_code"])
    return {"empty": empty, "branch": branch, "branches": branches,
            "items": items, "readme_html": readme_html}
'''