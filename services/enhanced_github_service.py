"""
Enhanced GitHub Service
Universal GitHub user and repository analysis service.
"""

import logging
import aiohttp
import asyncio
from datetime import datetime, timezone
from typing import Optional, Dict, Any, List, Tuple
from dataclasses import dataclass

logger = logging.getLogger(__name__)

@dataclass
class GitHubRepo:
    """GitHub repository data structure."""
    name: str
    full_name: str
    description: Optional[str]
    language: Optional[str]
    stars: int
    forks: int
    size: int  # in KB
    created_at: str
    updated_at: str
    html_url: str
    is_fork: bool
    is_private: bool
    topics: List[str]

@dataclass 
class GitHubUser:
    """GitHub user data structure."""
    login: str
    id: int
    avatar_url: str
    html_url: str
    name: Optional[str]
    bio: Optional[str]
    location: Optional[str]
    email: Optional[str]
    blog: Optional[str]
    company: Optional[str]
    public_repos: int
    public_gists: int
    followers: int
    following: int
    created_at: str
    updated_at: str

class EnhancedGitHubService:
    """Enhanced service for universal GitHub operations."""
    
    def __init__(self, token: Optional[str] = None):
        self.token = token
        self.base_url = "https://api.github.com"
        self.headers = {
            "Accept": "application/vnd.github.v3+json",
            "User-Agent": "SGT-Discord-Bot"
        }
        
        if self.token:
            self.headers["Authorization"] = f"Bearer {self.token}"
    
    async def _make_request(self, url: str, params: Optional[Dict] = None) -> Optional[Dict[str, Any]]:
        """Make authenticated request to GitHub API."""
        try:
            async with aiohttp.ClientSession(headers=self.headers) as session:
                async with session.get(url, params=params) as response:
                    if response.status == 200:
                        return await response.json()
                    elif response.status == 404:
                        logger.warning(f"GitHub resource not found: {url}")
                        return None
                    elif response.status == 403:
                        # Rate limit exceeded
                        logger.error("GitHub API rate limit exceeded")
                        return None
                    else:
                        logger.error(f"GitHub API error {response.status}: {await response.text()}")
                        return None
        except Exception as e:
            logger.error(f"GitHub API request failed: {e}")
            return None
    
    async def search_user(self, username: str) -> Optional[GitHubUser]:
        """Search for a GitHub user by username."""
        url = f"{self.base_url}/users/{username}"
        data = await self._make_request(url)
        
        if data:
            return GitHubUser(
                login=data.get('login', ''),
                id=data.get('id', 0),
                avatar_url=data.get('avatar_url', ''),
                html_url=data.get('html_url', ''),
                name=data.get('name'),
                bio=data.get('bio'),
                location=data.get('location'),
                email=data.get('email'),
                blog=data.get('blog'),
                company=data.get('company'),
                public_repos=data.get('public_repos', 0),
                public_gists=data.get('public_gists', 0),
                followers=data.get('followers', 0),
                following=data.get('following', 0),
                created_at=data.get('created_at', ''),
                updated_at=data.get('updated_at', '')
            )
        
        return None
    
    async def get_user_repositories(
        self, 
        username: str, 
        per_page: int = 30,
        sort: str = "updated",
        language_filter: Optional[str] = None
    ) -> List[GitHubRepo]:
        """Get user's public repositories."""
        url = f"{self.base_url}/users/{username}/repos"
        params = {
            "type": "owner",
            "sort": sort,
            "per_page": min(per_page, 100),  # GitHub API limit
            "page": 1
        }
        
        repos = []
        data = await self._make_request(url, params)
        
        if data:
            for repo_data in data:
                # Filter by language if specified
                repo_language = repo_data.get('language')
                if language_filter and repo_language:
                    if language_filter.lower() not in repo_language.lower():
                        continue
                
                repo = GitHubRepo(
                    name=repo_data.get('name', ''),
                    full_name=repo_data.get('full_name', ''),
                    description=repo_data.get('description'),
                    language=repo_language,
                    stars=repo_data.get('stargazers_count', 0),
                    forks=repo_data.get('forks_count', 0),
                    size=repo_data.get('size', 0),
                    created_at=repo_data.get('created_at', ''),
                    updated_at=repo_data.get('updated_at', ''),
                    html_url=repo_data.get('html_url', ''),
                    is_fork=repo_data.get('fork', False),
                    is_private=repo_data.get('private', False),
                    topics=repo_data.get('topics', [])
                )
                repos.append(repo)
        
        return repos
    
    async def get_user_languages(self, username: str) -> Dict[str, int]:
        """Get programming languages used by a user across all repos."""
        repos = await self.get_user_repositories(username, per_page=100)
        languages = {}
        
        # Count repositories by language
        for repo in repos:
            if repo.language and not repo.is_fork:  # Skip forks
                language = repo.language
                languages[language] = languages.get(language, 0) + 1
        
        return dict(sorted(languages.items(), key=lambda x: x[1], reverse=True))
    
    async def get_repository_languages(self, username: str, repo_name: str) -> Dict[str, int]:
        """Get detailed language breakdown for a specific repository."""
        url = f"{self.base_url}/repos/{username}/{repo_name}/languages"
        data = await self._make_request(url)
        
        if data:
            # Sort by bytes of code (descending)
            return dict(sorted(data.items(), key=lambda x: x[1], reverse=True))
        
        return {}
    
    async def get_user_stats(self, username: str) -> Dict[str, Any]:
        """Get comprehensive user statistics."""
        user = await self.search_user(username)
        if not user:
            return {}
        
        repos = await self.get_user_repositories(username, per_page=100)
        languages = await self.get_user_languages(username)
        
        # Calculate statistics
        total_stars = sum(repo.stars for repo in repos if not repo.is_fork)
        total_forks = sum(repo.forks for repo in repos if not repo.is_fork)
        original_repos = [repo for repo in repos if not repo.is_fork]
        forked_repos = [repo for repo in repos if repo.is_fork]
        
        # Most starred repository
        most_starred = max(original_repos, key=lambda r: r.stars, default=None)
        
        # Most recent activity
        if repos:
            most_recent = max(repos, key=lambda r: r.updated_at)
            most_recent_activity = most_recent.updated_at
        else:
            most_recent_activity = None
        
        # Repository size analysis
        total_size = sum(repo.size for repo in original_repos)  # in KB
        avg_repo_size = total_size / len(original_repos) if original_repos else 0
        
        return {
            'user': user,
            'repository_stats': {
                'total_repos': user.public_repos,
                'original_repos': len(original_repos),
                'forked_repos': len(forked_repos),
                'total_stars_received': total_stars,
                'total_forks_received': total_forks,
                'total_size_kb': total_size,
                'average_repo_size_kb': round(avg_repo_size, 2)
            },
            'social_stats': {
                'followers': user.followers,
                'following': user.following,
                'public_gists': user.public_gists
            },
            'activity': {
                'account_created': user.created_at,
                'last_updated': user.updated_at,
                'most_recent_repo_activity': most_recent_activity
            },
            'languages': languages,
            'most_starred_repo': {
                'name': most_starred.name if most_starred else None,
                'stars': most_starred.stars if most_starred else 0,
                'url': most_starred.html_url if most_starred else None
            } if most_starred else None
        }
    
    async def compare_users(self, username1: str, username2: str) -> Dict[str, Any]:
        """Compare two GitHub users."""
        user1_stats = await self.get_user_stats(username1)
        user2_stats = await self.get_user_stats(username2)
        
        if not user1_stats or not user2_stats:
            return {}
        
        comparison = {
            'users': {
                'user1': user1_stats['user'],
                'user2': user2_stats['user']
            },
            'repository_comparison': {
                'total_repos': {
                    'user1': user1_stats['repository_stats']['total_repos'],
                    'user2': user2_stats['repository_stats']['total_repos'],
                    'winner': username1 if user1_stats['repository_stats']['total_repos'] > user2_stats['repository_stats']['total_repos'] else username2
                },
                'total_stars': {
                    'user1': user1_stats['repository_stats']['total_stars_received'],
                    'user2': user2_stats['repository_stats']['total_stars_received'],
                    'winner': username1 if user1_stats['repository_stats']['total_stars_received'] > user2_stats['repository_stats']['total_stars_received'] else username2
                },
                'followers': {
                    'user1': user1_stats['social_stats']['followers'],
                    'user2': user2_stats['social_stats']['followers'],
                    'winner': username1 if user1_stats['social_stats']['followers'] > user2_stats['social_stats']['followers'] else username2
                }
            },
            'language_comparison': {
                'user1_top_languages': list(user1_stats['languages'].keys())[:5],
                'user2_top_languages': list(user2_stats['languages'].keys())[:5],
                'common_languages': list(set(user1_stats['languages'].keys()) & set(user2_stats['languages'].keys()))
            }
        }
        
        return comparison
    
    async def search_repositories(
        self, 
        query: str, 
        language: Optional[str] = None,
        sort: str = "stars",
        limit: int = 10
    ) -> List[GitHubRepo]:
        """Search for repositories globally."""
        url = f"{self.base_url}/search/repositories"
        
        # Build search query
        search_query = query
        if language:
            search_query += f" language:{language}"
        
        params = {
            "q": search_query,
            "sort": sort,
            "order": "desc",
            "per_page": min(limit, 100)
        }
        
        data = await self._make_request(url, params)
        repos = []
        
        if data and 'items' in data:
            for repo_data in data['items']:
                repo = GitHubRepo(
                    name=repo_data.get('name', ''),
                    full_name=repo_data.get('full_name', ''),
                    description=repo_data.get('description'),
                    language=repo_data.get('language'),
                    stars=repo_data.get('stargazers_count', 0),
                    forks=repo_data.get('forks_count', 0),
                    size=repo_data.get('size', 0),
                    created_at=repo_data.get('created_at', ''),
                    updated_at=repo_data.get('updated_at', ''),
                    html_url=repo_data.get('html_url', ''),
                    is_fork=repo_data.get('fork', False),
                    is_private=repo_data.get('private', False),
                    topics=repo_data.get('topics', [])
                )
                repos.append(repo)
        
        return repos
    
    async def get_rate_limit_status(self) -> Dict[str, Any]:
        """Get current API rate limit status."""
        url = f"{self.base_url}/rate_limit"
        data = await self._make_request(url)
        
        if data:
            core = data.get('resources', {}).get('core', {})
            return {
                'limit': core.get('limit', 60),
                'used': core.get('used', 0),
                'remaining': core.get('remaining', 60),
                'reset_time': core.get('reset', 0)
            }
        
        return {'limit': 0, 'used': 0, 'remaining': 0, 'reset_time': 0}
    
    async def validate_username(self, username: str) -> bool:
        """Quick validation of GitHub username existence."""
        user = await self.search_user(username)
        return user is not None
