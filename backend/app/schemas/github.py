from pydantic import BaseModel, ConfigDict
from typing import Optional, List
from datetime import datetime

class GitHubAuthUrlOut(BaseModel):
    auth_url: str
    client_id_configured: bool

class GitHubOAuthCallbackRequest(BaseModel):
    code: str

class GitHubConnectionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    github_username: str
    avatar_url: Optional[str] = None
    profile_url: Optional[str] = None
    scopes: str
    connected_at: datetime
    last_synced_at: datetime

class GitHubRepositoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    project_id: Optional[int] = None
    repo_name: str
    repo_url: str
    clone_url: Optional[str] = None
    is_private: bool
    default_branch: str
    last_published_at: datetime

class PublishProjectRequest(BaseModel):
    repo_name: Optional[str] = None
    is_private: bool = False
    commit_message: Optional[str] = "Initial commit by AI Career Copilot"

class PublishProjectResponse(BaseModel):
    success: bool
    message: str
    repository: GitHubRepositoryOut
    files_committed: int
