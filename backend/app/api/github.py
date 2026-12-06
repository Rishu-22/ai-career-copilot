"""
Phase 8: GitHub OAuth & Project Repository Publishing API.
Endpoints:
- GET /github/connect : Returns GitHub OAuth login authorization URL
- POST /github/callback : Exchanges OAuth code for access token and links user profile
- GET /github/status : Checks if current user is connected to GitHub
- DELETE /github/disconnect : Unlinks user's GitHub account
- POST /github/publish/{project_id} : Publishes a generated project directly to a new GitHub repository
- GET /github/repositories : Lists repositories published by the user
"""

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session, joinedload
from typing import List, Optional
from datetime import datetime, timezone

from app.core.database import get_db
from app.api.deps import get_current_active_user
from app.models.user import User
from app.models.github import GitHubConnection, GitHubRepository
from app.models.project import Project, ProjectFile
from app.schemas.github import (
    GitHubAuthUrlOut,
    GitHubOAuthCallbackRequest,
    GitHubConnectionOut,
    GitHubRepositoryOut,
    PublishProjectRequest,
    PublishProjectResponse
)
from app.services.github_service import github_service

router = APIRouter(prefix="/github", tags=["GitHub"])


@router.get("/connect", response_model=GitHubAuthUrlOut)
def get_github_connect_url(
    state: Optional[str] = Query(None, description="Optional CSRF state token"),
    current_user: User = Depends(get_current_active_user)
):
    """
    Get GitHub OAuth authorization URL to initiate account connection.
    """
    res = github_service.get_authorization_url(state=state)
    return res


@router.post("/callback", response_model=GitHubConnectionOut)
async def github_oauth_callback(
    data: GitHubOAuthCallbackRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """
    Exchange OAuth code for GitHub access token, query profile, and persist GitHubConnection.
    """
    try:
        token_data = await github_service.exchange_code_for_token(data.code)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"OAuth code exchange failed: {str(e)}"
        )

    access_token = token_data.get("access_token")
    if not access_token:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No access token returned by GitHub."
        )

    try:
        user_info = await github_service.get_user_profile(access_token)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to fetch GitHub user details: {str(e)}"
        )

    conn = db.query(GitHubConnection).filter(GitHubConnection.user_id == current_user.id).first()
    if not conn:
        conn = GitHubConnection(
            user_id=current_user.id,
            github_username=user_info.get("login", "unknown"),
            access_token_encrypted=access_token,  # In production, encrypt using symmetric cipher
            avatar_url=user_info.get("avatar_url"),
            profile_url=user_info.get("html_url"),
            scopes=token_data.get("scope", "repo,user"),
            connected_at=datetime.now(timezone.utc),
            last_synced_at=datetime.now(timezone.utc)
        )
        db.add(conn)
    else:
        conn.github_username = user_info.get("login", conn.github_username)
        conn.access_token_encrypted = access_token
        conn.avatar_url = user_info.get("avatar_url", conn.avatar_url)
        conn.profile_url = user_info.get("html_url", conn.profile_url)
        conn.last_synced_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(conn)
    return conn


@router.get("/status", response_model=Optional[GitHubConnectionOut])
def get_github_connection_status(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """
    Retrieve user's connected GitHub profile or null if not linked.
    """
    conn = db.query(GitHubConnection).filter(GitHubConnection.user_id == current_user.id).first()
    return conn


@router.delete("/disconnect")
def disconnect_github(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """
    Unlink GitHub connection for the current user.
    """
    conn = db.query(GitHubConnection).filter(GitHubConnection.user_id == current_user.id).first()
    if not conn:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No GitHub account currently linked."
        )

    db.delete(conn)
    db.commit()
    return {"message": "GitHub account unlinked successfully."}


@router.post("/publish/{project_id}", response_model=PublishProjectResponse)
async def publish_project_to_github(
    project_id: int,
    data: PublishProjectRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """
    Publish a project to a new repository on the connected user's GitHub account.
    Creates repository and commits all project files.
    """
    # 1. Verify GitHub connection
    conn = db.query(GitHubConnection).filter(GitHubConnection.user_id == current_user.id).first()
    if not conn:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="GitHub account not connected. Please connect your GitHub account first."
        )

    # 2. Verify project ownership and fetch files
    project = db.query(Project).options(joinedload(Project.files)).filter(
        Project.id == project_id,
        Project.user_id == current_user.id
    ).first()
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found."
        )

    # 3. Create repo via GitHub
    repo_name = data.repo_name or project.slug or project.title.lower().replace(" ", "-")
    try:
        repo_data = await github_service.create_repository(
            access_token=conn.access_token_encrypted,
            name=repo_name,
            description=project.description or f"{project.title} - Built with AI Career Copilot",
            is_private=data.is_private
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"GitHub repository creation failed: {str(e)}"
        )

    # 4. Commit project files to the repository
    files_payload = [
        {"file_path": f.file_path, "content": f.content}
        for f in project.files
    ]
    owner = conn.github_username
    created_repo_name = repo_data.get("name", repo_name)

    try:
        committed_count = await github_service.commit_files(
            access_token=conn.access_token_encrypted,
            owner=owner,
            repo=created_repo_name,
            files=files_payload,
            commit_message=data.commit_message or "Initial release generated by AI Career Copilot"
        )
    except Exception as e:
        committed_count = 0

    # 5. Store published repository record
    published_repo = GitHubRepository(
        user_id=current_user.id,
        project_id=project.id,
        repo_name=created_repo_name,
        repo_url=repo_data.get("html_url", f"https://github.com/{owner}/{created_repo_name}"),
        clone_url=repo_data.get("clone_url", f"https://github.com/{owner}/{created_repo_name}.git"),
        is_private=data.is_private,
        default_branch=repo_data.get("default_branch", "main"),
        last_published_at=datetime.now(timezone.utc)
    )
    db.add(published_repo)
    db.commit()
    db.refresh(published_repo)

    return PublishProjectResponse(
        success=True,
        message=f"Project '{project.title}' successfully published to GitHub!",
        repository=published_repo,
        files_committed=committed_count
    )


@router.get("/repositories", response_model=List[GitHubRepositoryOut])
def list_published_repositories(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """
    List all GitHub repositories published by the user through AI Career Copilot.
    """
    repos = db.query(GitHubRepository).filter(GitHubRepository.user_id == current_user.id).all()
    return repos
