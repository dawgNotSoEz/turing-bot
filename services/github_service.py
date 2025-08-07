"""
GitHub Service
Business logic for GitHub integration and monitoring.
"""

import logging
from typing import Optional, Dict, Any

from sqlalchemy.ext.asyncio import AsyncSession
from database.models import GithubLink, User

logger = logging.getLogger(__name__)

class GitHubService:
    """Service class for GitHub integration operations."""
    
    async def get_github_link_by_discord_id(
        self, 
        session: AsyncSession, 
        discord_id: int
    ) -> Optional[GithubLink]:
        """Get GitHub link by Discord ID."""
        from sqlalchemy import select
        result = await session.execute(
            select(GithubLink).join(User).where(User.user_id == discord_id)
        )
        return result.scalars().first()
    
    async def get_github_link_by_username(
        self, 
        session: AsyncSession, 
        username: str
    ) -> Optional[GithubLink]:
        """Get GitHub link by username."""
        from sqlalchemy import select
        result = await session.execute(
            select(GithubLink).where(GithubLink.github_username == username)
        )
        return result.scalars().first()
    
    async def fetch_github_profile(self, username: str) -> Optional[Dict[str, Any]]:
        """Fetch GitHub profile data."""
        import aiohttp
        import asyncio
        
        try:
            url = f"https://api.github.com/users/{username}"
            
            async with aiohttp.ClientSession() as session:
                async with session.get(url) as response:
                    if response.status == 200:
                        data = await response.json()
                        return {
                            'login': data.get('login'),
                            'id': data.get('id'),
                            'avatar_url': data.get('avatar_url'),
                            'html_url': data.get('html_url'),
                            'name': data.get('name'),
                            'public_repos': data.get('public_repos', 0),
                            'followers': data.get('followers', 0),
                            'following': data.get('following', 0),
                            'created_at': data.get('created_at')
                        }
        except Exception as e:
            logger.error(f"Failed to fetch GitHub profile for {username}: {e}")
            
        # Fallback data
        return {
            'login': username,
            'public_repos': 0,
            'followers': 0,
            'following': 0
        }
    
    async def link_github_account(
        self, 
        session: AsyncSession, 
        discord_id: int, 
        github_data: Dict[str, Any]
    ) -> GithubLink:
        """Link GitHub account to Discord user."""
        from sqlalchemy import select
        
        # Get the user
        result = await session.execute(
            select(User).where(User.user_id == discord_id)
        )
        user = result.scalars().first()
        
        if not user:
            raise ValueError("User not found")
        
        # Check if GitHub link already exists
        existing_link = await self.get_github_link_by_discord_id(session, discord_id)
        if existing_link:
            # Update existing link
            existing_link.github_username = github_data['login']
            existing_link.github_user_id = github_data.get('id')
            existing_link.profile_url = github_data.get('html_url', f"https://github.com/{github_data['login']}")
            existing_link.total_repos = github_data.get('public_repos', 0)
            existing_link.public_repos = github_data.get('public_repos', 0)
            existing_link.followers = github_data.get('followers', 0)
            existing_link.following = github_data.get('following', 0)
            existing_link.is_verified = True
            await session.commit()
            return existing_link
        else:
            # Create new link
            github_link = GithubLink(
                user_id=user.id,
                github_username=github_data['login'],
                github_user_id=github_data.get('id'),
                profile_url=github_data.get('html_url', f"https://github.com/{github_data['login']}"),
                total_repos=github_data.get('public_repos', 0),
                public_repos=github_data.get('public_repos', 0),
                followers=github_data.get('followers', 0),
                following=github_data.get('following', 0),
                is_verified=True
            )
            session.add(github_link)
            await session.commit()
            return github_link
    
    async def refresh_github_data(
        self, 
        session: AsyncSession, 
        github_link_id: int
    ) -> Optional[Dict[str, Any]]:
        """Refresh GitHub data for a linked account."""
        from sqlalchemy import select
        
        # Get the GitHub link
        result = await session.execute(
            select(GithubLink).where(GithubLink.id == github_link_id)
        )
        github_link = result.scalars().first()
        
        if not github_link:
            return None
        
        # Fetch fresh data from GitHub API
        fresh_data = await self.fetch_github_profile(github_link.github_username)
        
        if fresh_data:
            # Update the link with fresh data
            github_link.total_repos = fresh_data.get('public_repos', 0)
            github_link.public_repos = fresh_data.get('public_repos', 0)
            github_link.followers = fresh_data.get('followers', 0)
            github_link.following = fresh_data.get('following', 0)
            github_link.github_user_id = fresh_data.get('id')
            
            await session.commit()
            
            return {
                'username': github_link.github_username,
                'repos': github_link.total_repos,
                'followers': github_link.followers,
                'following': github_link.following
            }
        
        return None

    async def unlink_github_account(
        self, 
        session: AsyncSession, 
        discord_id: int
    ) -> bool:
        """Unlink GitHub account from Discord user."""
        from sqlalchemy import select, delete
        
        # Get the GitHub link
        github_link = await self.get_github_link_by_discord_id(session, discord_id)
        
        if github_link:
            # Delete the GitHub link
            await session.delete(github_link)
            
            # Also remove GitHub username from user profile
            result = await session.execute(
                select(User).where(User.user_id == discord_id)
            )
            user = result.scalars().first()
            if user:
                user.github_username = None
            
            await session.commit()
            return True
        
        return False
