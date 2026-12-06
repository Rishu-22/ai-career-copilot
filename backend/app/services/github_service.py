"""
GitHub Service Layer.
Handles GitHub OAuth flow, connection management, repository creation, and multi-file commit via GitHub REST API.
Includes mock/simulated fallback for testing and offline environments when client credentials are not provisioned.
"""

import httpx
import base64
from typing import Dict, Any, List, Optional
from datetime import datetime, timezone

from app.core.config import settings

GITHUB_OAUTH_AUTHORIZE_URL = "https://github.com/login/oauth/authorize"
GITHUB_OAUTH_ACCESS_TOKEN_URL = "https://github.com/login/oauth/access_token"
GITHUB_API_BASE_URL = "https://api.github.com"


class GitHubService:
    def get_authorization_url(self, state: Optional[str] = None) -> Dict[str, Any]:
        """
        Generate GitHub OAuth authorization URL.
        """
        client_id = settings.GITHUB_CLIENT_ID
        if not client_id:
            # Simulated URL for testing or unconfigured development environment
            return {
                "auth_url": f"https://github.com/login/oauth/authorize?client_id=simulated_client_id&scope=repo,user&state={state or 'dev_state'}",
                "client_id_configured": False
            }

        redirect_uri = settings.GITHUB_REDIRECT_URI
        scope = "repo,user"
        url = (
            f"{GITHUB_OAUTH_AUTHORIZE_URL}?"
            f"client_id={client_id}&"
            f"redirect_uri={redirect_uri}&"
            f"scope={scope}"
        )
        if state:
            url += f"&state={state}"

        return {
            "auth_url": url,
            "client_id_configured": True
        }

    async def exchange_code_for_token(self, code: str) -> Dict[str, Any]:
        """
        Exchange OAuth callback authorization code for a GitHub access token.
        If credentials are not configured or code is simulated/test, return simulated credentials.
        """
        client_id = settings.GITHUB_CLIENT_ID
        client_secret = settings.GITHUB_CLIENT_SECRET

        if not client_id or not client_secret or code.startswith("test_") or code.startswith("simulated_"):
            return {
                "access_token": f"gho_simulated_{code[:12]}",
                "token_type": "bearer",
                "scope": "repo,user"
            }

        async with httpx.AsyncClient(timeout=10.0) as client:
            headers = {"Accept": "application/json"}
            payload = {
                "client_id": client_id,
                "client_secret": client_secret,
                "code": code,
                "redirect_uri": settings.GITHUB_REDIRECT_URI
            }
            res = await client.post(GITHUB_OAUTH_ACCESS_TOKEN_URL, json=payload, headers=headers)
            if res.status_code != 200:
                raise Exception(f"Failed to exchange GitHub authorization code: {res.text}")
            
            data = res.json()
            if "error" in data:
                raise Exception(f"GitHub OAuth error: {data.get('error_description', data['error'])}")
            return data

    async def get_user_profile(self, access_token: str) -> Dict[str, Any]:
        """
        Fetch GitHub user profile details.
        """
        if access_token.startswith("gho_simulated_") or access_token.startswith("test_"):
            return {
                "login": "octocat-dev",
                "id": 583231,
                "avatar_url": "https://avatars.githubusercontent.com/u/583231?v=4",
                "html_url": "https://github.com/octocat-dev",
                "name": "Octocat Developer"
            }

        async with httpx.AsyncClient(timeout=10.0) as client:
            headers = {
                "Authorization": f"Bearer {access_token}",
                "Accept": "application/vnd.github+json",
                "User-Agent": "AI-Career-Copilot-App"
            }
            res = await client.get(f"{GITHUB_API_BASE_URL}/user", headers=headers)
            if res.status_code != 200:
                raise Exception(f"Failed to fetch user from GitHub: {res.text}")
            return res.json()

    async def create_repository(
        self,
        access_token: str,
        name: str,
        description: str,
        is_private: bool = False
    ) -> Dict[str, Any]:
        """
        Create a new repository for the authenticated GitHub user.
        """
        if access_token.startswith("gho_simulated_") or access_token.startswith("test_"):
            clean_name = name.lower().replace(" ", "-")
            return {
                "id": 123456789,
                "name": clean_name,
                "full_name": f"octocat-dev/{clean_name}",
                "private": is_private,
                "html_url": f"https://github.com/octocat-dev/{clean_name}",
                "clone_url": f"https://github.com/octocat-dev/{clean_name}.git",
                "default_branch": "main"
            }

        async with httpx.AsyncClient(timeout=15.0) as client:
            headers = {
                "Authorization": f"Bearer {access_token}",
                "Accept": "application/vnd.github+json",
                "User-Agent": "AI-Career-Copilot-App"
            }
            payload = {
                "name": name,
                "description": description,
                "private": is_private,
                "auto_init": True
            }
            res = await client.post(f"{GITHUB_API_BASE_URL}/user/repos", json=payload, headers=headers)
            if res.status_code not in (200, 201):
                raise Exception(f"Failed to create GitHub repository: {res.text}")
            return res.json()

    async def commit_files(
        self,
        access_token: str,
        owner: str,
        repo: str,
        files: List[Dict[str, str]],
        commit_message: str = "Add project files generated by AI Career Copilot"
    ) -> int:
        """
        Commit project files into repository.
        Supports mock tokens seamlessly or real GitHub PUT /repos/{owner}/{repo}/contents/{path}.
        """
        if access_token.startswith("gho_simulated_") or access_token.startswith("test_"):
            return len(files)

        committed = 0
        async with httpx.AsyncClient(timeout=15.0) as client:
            headers = {
                "Authorization": f"Bearer {access_token}",
                "Accept": "application/vnd.github+json",
                "User-Agent": "AI-Career-Copilot-App"
            }

            for f in files:
                file_path = f["file_path"].lstrip("/")
                content_bytes = f["content"].encode("utf-8")
                b64_content = base64.b64encode(content_bytes).decode("utf-8")

                # Check if file exists to provide sha if updating
                sha = None
                check_res = await client.get(
                    f"{GITHUB_API_BASE_URL}/repos/{owner}/{repo}/contents/{file_path}",
                    headers=headers
                )
                if check_res.status_code == 200:
                    sha = check_res.json().get("sha")

                put_payload: Dict[str, Any] = {
                    "message": f"{commit_message} - {file_path}",
                    "content": b64_content,
                    "branch": "main"
                }
                if sha:
                    put_payload["sha"] = sha

                put_res = await client.put(
                    f"{GITHUB_API_BASE_URL}/repos/{owner}/{repo}/contents/{file_path}",
                    json=put_payload,
                    headers=headers
                )
                if put_res.status_code in (200, 201):
                    committed += 1

        return committed


github_service = GitHubService()
