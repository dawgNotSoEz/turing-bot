"""
Enhanced GitHub Search Cog
Universal GitHub user and repository search and analysis.
"""

import logging
from datetime import datetime
from typing import Optional

import discord
from discord.ext import commands
from discord import app_commands

from config.settings import settings
from services.enhanced_github_service import EnhancedGitHubService
from utils.helpers import create_embed

logger = logging.getLogger(__name__)

class GitHubSearchCog(commands.Cog):
    """Enhanced GitHub search and analysis commands."""
    
    def __init__(self, bot):
        self.bot = bot
        # Initialize with GitHub token from settings if available
        github_token = getattr(settings, 'GITHUB_TOKEN', None)
        self.github_service = EnhancedGitHubService(token=github_token)
    
    @app_commands.command(name="github-search", description="Search any GitHub user")
    @app_commands.describe(username="GitHub username to search for")
    async def github_search(self, interaction: discord.Interaction, username: str):
        """Search for any GitHub user."""
        await interaction.response.defer()
        
        user = await self.github_service.search_user(username)
        
        if not user:
            embed = create_embed(
                "❌ User Not Found",
                f"GitHub user `{username}` was not found.",
                discord.Color.red()
            )
            await interaction.followup.send(embed=embed)
            return
        
        embed = create_embed(
            f"🐙 GitHub User: {user.login}",
            user.bio or "No bio available",
            discord.Color.blue()
        )
        
        embed.set_thumbnail(url=user.avatar_url)
        
        # Basic info
        embed.add_field(
            name="📊 Profile Info",
            value=(
                f"**Name:** {user.name or 'Not provided'}\n"
                f"**Username:** [{user.login}]({user.html_url})\n"
                f"**Location:** {user.location or 'Not provided'}\n"
                f"**Company:** {user.company or 'Not provided'}"
            ),
            inline=True
        )
        
        # Stats
        embed.add_field(
            name="📈 GitHub Stats",
            value=(
                f"**Public Repos:** {user.public_repos:,}\n"
                f"**Followers:** {user.followers:,}\n"
                f"**Following:** {user.following:,}\n"
                f"**Public Gists:** {user.public_gists:,}"
            ),
            inline=True
        )
        
        # Account info
        if user.created_at:
            created_date = datetime.fromisoformat(user.created_at.replace('Z', '+00:00'))
            embed.add_field(
                name="📅 Account Info",
                value=(
                    f"**Created:** <t:{int(created_date.timestamp())}:D>\n"
                    f"**Blog:** {user.blog or 'None'}\n"
                    f"**Profile:** [View on GitHub]({user.html_url})"
                ),
                inline=False
            )
        
        embed.set_footer(text="Use /github-repos to see their repositories")
        
        await interaction.followup.send(embed=embed)
    
    @app_commands.command(name="github-repos", description="List user's repositories")
    @app_commands.describe(
        username="GitHub username",
        language="Filter by programming language (optional)",
        limit="Number of repos to show (1-20)"
    )
    async def github_repos(
        self, 
        interaction: discord.Interaction, 
        username: str,
        language: Optional[str] = None,
        limit: int = 10
    ):
        """List user's public repositories."""
        await interaction.response.defer()
        
        limit = max(1, min(limit, 20))  # Limit between 1-20
        
        repos = await self.github_service.get_user_repositories(
            username, 
            per_page=limit,
            language_filter=language
        )
        
        if not repos:
            embed = create_embed(
                "📂 No Repositories Found",
                f"No repositories found for user `{username}`" + 
                (f" with language `{language}`" if language else ""),
                discord.Color.orange()
            )
            await interaction.followup.send(embed=embed)
            return
        
        # Create main embed
        title = f"📂 {username}'s Repositories"
        if language:
            title += f" ({language})"
        
        embed = create_embed(
            title,
            f"Showing {len(repos)} repositories",
            discord.Color.green()
        )
        
        # Add repository list
        repos_text = ""
        for i, repo in enumerate(repos[:limit], 1):
            stars = f"⭐ {repo.stars}" if repo.stars > 0 else ""
            forks = f"🍴 {repo.forks}" if repo.forks > 0 else ""
            language_tag = f"`{repo.language}`" if repo.language else ""
            fork_tag = "🔀" if repo.is_fork else ""
            
            stats = " • ".join(filter(None, [stars, forks, language_tag, fork_tag]))
            
            repos_text += (
                f"**{i}. [{repo.name}]({repo.html_url})**\n"
                f"{repo.description[:100] + '...' if repo.description and len(repo.description) > 100 else repo.description or 'No description'}\n"
                f"{stats}\n\n"
            )
        
        # Split into multiple fields if too long
        if len(repos_text) > 1024:
            # Split repos into chunks
            chunk_size = 5
            for i in range(0, len(repos), chunk_size):
                chunk_repos = repos[i:i + chunk_size]
                chunk_text = ""
                
                for j, repo in enumerate(chunk_repos, i + 1):
                    stars = f"⭐ {repo.stars}" if repo.stars > 0 else ""
                    forks = f"🍴 {repo.forks}" if repo.forks > 0 else ""
                    language_tag = f"`{repo.language}`" if repo.language else ""
                    fork_tag = "🔀" if repo.is_fork else ""
                    
                    stats = " • ".join(filter(None, [stars, forks, language_tag, fork_tag]))
                    
                    chunk_text += (
                        f"**{j}. [{repo.name}]({repo.html_url})**\n"
                        f"{repo.description[:80] + '...' if repo.description and len(repo.description) > 80 else repo.description or 'No description'}\n"
                        f"{stats}\n\n"
                    )
                
                field_name = f"Repositories {i+1}-{min(i+chunk_size, len(repos))}"
                embed.add_field(name=field_name, value=chunk_text, inline=False)
        else:
            embed.add_field(name="Repositories", value=repos_text, inline=False)
        
        embed.set_footer(text=f"Use /github-stats {username} for detailed statistics")
        
        await interaction.followup.send(embed=embed)
    
    @app_commands.command(name="github-stats", description="Detailed GitHub user statistics")
    @app_commands.describe(username="GitHub username to analyze")
    async def github_stats(self, interaction: discord.Interaction, username: str):
        """Show detailed GitHub user statistics."""
        await interaction.response.defer()
        
        stats = await self.github_service.get_user_stats(username)
        
        if not stats:
            embed = create_embed(
                "❌ User Not Found",
                f"Could not fetch statistics for GitHub user `{username}`",
                discord.Color.red()
            )
            await interaction.followup.send(embed=embed)
            return
        
        user = stats['user']
        embed = create_embed(
            f"📊 GitHub Statistics: {user.login}",
            "Comprehensive analysis of GitHub activity",
            discord.Color.purple()
        )
        
        embed.set_thumbnail(url=user.avatar_url)
        
        # Repository statistics
        repo_stats = stats['repository_stats']
        embed.add_field(
            name="📂 Repository Stats",
            value=(
                f"**Total Repos:** {repo_stats['total_repos']:,}\n"
                f"**Original:** {repo_stats['original_repos']:,}\n"
                f"**Forks:** {repo_stats['forked_repos']:,}\n"
                f"**Total Stars:** ⭐ {repo_stats['total_stars_received']:,}\n"
                f"**Total Forks:** 🍴 {repo_stats['total_forks_received']:,}"
            ),
            inline=True
        )
        
        # Social statistics
        social_stats = stats['social_stats']
        embed.add_field(
            name="👥 Social Stats",
            value=(
                f"**Followers:** {social_stats['followers']:,}\n"
                f"**Following:** {social_stats['following']:,}\n"
                f"**Public Gists:** {social_stats['public_gists']:,}"
            ),
            inline=True
        )
        
        # Size statistics
        total_size_mb = repo_stats['total_size_kb'] / 1024
        avg_size_mb = repo_stats['average_repo_size_kb'] / 1024
        embed.add_field(
            name="💾 Size Stats",
            value=(
                f"**Total Size:** {total_size_mb:.1f} MB\n"
                f"**Avg Repo Size:** {avg_size_mb:.1f} MB"
            ),
            inline=True
        )
        
        # Top programming languages
        languages = stats['languages']
        if languages:
            lang_text = ""
            total_repos = sum(languages.values())
            
            for lang, count in list(languages.items())[:8]:
                percentage = (count / total_repos * 100) if total_repos > 0 else 0
                lang_text += f"**{lang}:** {count} repos ({percentage:.1f}%)\n"
            
            embed.add_field(
                name="💻 Top Languages",
                value=lang_text or "No data available",
                inline=False
            )
        
        # Most starred repository
        most_starred = stats.get('most_starred_repo')
        if most_starred and most_starred['name']:
            embed.add_field(
                name="🌟 Most Starred Repository",
                value=(
                    f"**[{most_starred['name']}]({most_starred['url']})**\n"
                    f"⭐ {most_starred['stars']:,} stars"
                ),
                inline=False
            )
        
        # Activity information
        activity = stats['activity']
        if activity['account_created']:
            created_date = datetime.fromisoformat(activity['account_created'].replace('Z', '+00:00'))
            embed.add_field(
                name="📅 Activity Timeline",
                value=(
                    f"**Account Created:** <t:{int(created_date.timestamp())}:D>\n"
                    f"**Years Active:** {(datetime.now().year - created_date.year)} years"
                ),
                inline=False
            )
        
        embed.set_footer(text=f"Data fetched from GitHub API • Profile: github.com/{username}")
        
        await interaction.followup.send(embed=embed)
    
    @app_commands.command(name="github-compare", description="Compare two GitHub users")
    @app_commands.describe(
        user1="First GitHub username",
        user2="Second GitHub username"
    )
    async def github_compare(
        self, 
        interaction: discord.Interaction, 
        user1: str, 
        user2: str
    ):
        """Compare two GitHub users side by side."""
        await interaction.response.defer()
        
        comparison = await self.github_service.compare_users(user1, user2)
        
        if not comparison:
            embed = create_embed(
                "❌ Comparison Failed",
                "Could not fetch data for one or both users.",
                discord.Color.red()
            )
            await interaction.followup.send(embed=embed)
            return
        
        users = comparison['users']
        repo_comp = comparison['repository_comparison']
        lang_comp = comparison['language_comparison']
        
        embed = create_embed(
            f"⚖️ GitHub Comparison: {user1} vs {user2}",
            "Side-by-side comparison of GitHub profiles",
            discord.Color.gold()
        )
        
        # Basic comparison
        embed.add_field(
            name=f"👤 {user1}",
            value=(
                f"**Name:** {users['user1'].name or 'Not provided'}\n"
                f"**Followers:** {users['user1'].followers:,}\n"
                f"**Public Repos:** {users['user1'].public_repos:,}\n"
                f"**Profile:** [View]({users['user1'].html_url})"
            ),
            inline=True
        )
        
        embed.add_field(
            name=f"👤 {user2}",
            value=(
                f"**Name:** {users['user2'].name or 'Not provided'}\n"
                f"**Followers:** {users['user2'].followers:,}\n"
                f"**Public Repos:** {users['user2'].public_repos:,}\n"
                f"**Profile:** [View]({users['user2'].html_url})"
            ),
            inline=True
        )
        
        # Comparison results
        embed.add_field(
            name="🏆 Comparison Results",
            value=(
                f"**Most Repos:** {repo_comp['total_repos']['winner']} "
                f"({repo_comp['total_repos'][repo_comp['total_repos']['winner'].replace(user1, 'user1').replace(user2, 'user2')]:,})\n"
                f"**Most Stars:** {repo_comp['total_stars']['winner']} "
                f"({repo_comp['total_stars'][repo_comp['total_stars']['winner'].replace(user1, 'user1').replace(user2, 'user2')]:,})\n"
                f"**Most Followers:** {repo_comp['followers']['winner']} "
                f"({repo_comp['followers'][repo_comp['followers']['winner'].replace(user1, 'user1').replace(user2, 'user2')]:,})"
            ),
            inline=False
        )
        
        # Language comparison
        if lang_comp['common_languages']:
            embed.add_field(
                name="💻 Common Languages",
                value=", ".join(f"`{lang}`" for lang in lang_comp['common_languages'][:10]),
                inline=False
            )
        
        # Top languages for each user
        if lang_comp['user1_top_languages']:
            embed.add_field(
                name=f"🔥 {user1}'s Top Languages",
                value=", ".join(f"`{lang}`" for lang in lang_comp['user1_top_languages']),
                inline=True
            )
        
        if lang_comp['user2_top_languages']:
            embed.add_field(
                name=f"🔥 {user2}'s Top Languages",
                value=", ".join(f"`{lang}`" for lang in lang_comp['user2_top_languages']),
                inline=True
            )
        
        embed.set_footer(text="Data comparison based on public repositories only")
        
        await interaction.followup.send(embed=embed)
    
    @app_commands.command(name="github-search-repos", description="Search repositories globally")
    @app_commands.describe(
        query="Search query for repositories",
        language="Filter by programming language (optional)",
        limit="Number of results (1-20)"
    )
    async def github_search_repos(
        self, 
        interaction: discord.Interaction, 
        query: str,
        language: Optional[str] = None,
        limit: int = 10
    ):
        """Search for repositories globally on GitHub."""
        await interaction.response.defer()
        
        limit = max(1, min(limit, 20))  # Limit between 1-20
        
        repos = await self.github_service.search_repositories(
            query=query,
            language=language,
            limit=limit
        )
        
        if not repos:
            embed = create_embed(
                "📂 No Repositories Found",
                f"No repositories found for query: `{query}`" + 
                (f" with language `{language}`" if language else ""),
                discord.Color.orange()
            )
            await interaction.followup.send(embed=embed)
            return
        
        # Create main embed
        title = f"🔍 Repository Search: {query}"
        if language:
            title += f" ({language})"
        
        embed = create_embed(
            title,
            f"Found {len(repos)} repositories",
            discord.Color.blue()
        )
        
        # Add repository list
        repos_text = ""
        for i, repo in enumerate(repos[:limit], 1):
            stars = f"⭐ {repo.stars:,}" if repo.stars > 0 else ""
            forks = f"🍴 {repo.forks:,}" if repo.forks > 0 else ""
            language_tag = f"`{repo.language}`" if repo.language else ""
            
            stats = " • ".join(filter(None, [stars, forks, language_tag]))
            
            repos_text += (
                f"**{i}. [{repo.name}]({repo.html_url})** by `{repo.full_name.split('/')[0]}`\n"
                f"{repo.description[:100] + '...' if repo.description and len(repo.description) > 100 else repo.description or 'No description'}\n"
                f"{stats}\n\n"
            )
        
        # Split into fields if too long
        if len(repos_text) > 1024:
            chunk_size = 3
            for i in range(0, len(repos), chunk_size):
                chunk_repos = repos[i:i + chunk_size]
                chunk_text = ""
                
                for j, repo in enumerate(chunk_repos, i + 1):
                    stars = f"⭐ {repo.stars:,}" if repo.stars > 0 else ""
                    forks = f"🍴 {repo.forks:,}" if repo.forks > 0 else ""
                    language_tag = f"`{repo.language}`" if repo.language else ""
                    
                    stats = " • ".join(filter(None, [stars, forks, language_tag]))
                    
                    chunk_text += (
                        f"**{j}. [{repo.name}]({repo.html_url})**\n"
                        f"{repo.description[:60] + '...' if repo.description and len(repo.description) > 60 else repo.description or 'No description'}\n"
                        f"{stats}\n\n"
                    )
                
                field_name = f"Results {i+1}-{min(i+chunk_size, len(repos))}"
                embed.add_field(name=field_name, value=chunk_text, inline=False)
        else:
            embed.add_field(name="Search Results", value=repos_text, inline=False)
        
        embed.set_footer(text="Sorted by stars • Use /github-search <username> to search users")
        
        await interaction.followup.send(embed=embed)
    
    @app_commands.command(name="github-rate-limit", description="Check GitHub API rate limit status")
    async def github_rate_limit(self, interaction: discord.Interaction):
        """Check current GitHub API rate limit status."""
        rate_limit = await self.github_service.get_rate_limit_status()
        
        embed = create_embed(
            "🔄 GitHub API Rate Limit",
            "Current API usage status",
            discord.Color.blue()
        )
        
        embed.add_field(
            name="📊 Current Status",
            value=(
                f"**Limit:** {rate_limit['limit']:,} requests/hour\n"
                f"**Used:** {rate_limit['used']:,} requests\n"
                f"**Remaining:** {rate_limit['remaining']:,} requests"
            ),
            inline=True
        )
        
        # Calculate percentage used
        percentage_used = (rate_limit['used'] / rate_limit['limit'] * 100) if rate_limit['limit'] > 0 else 0
        
        # Create visual progress bar
        progress_bar = "█" * int(percentage_used / 10) + "░" * (10 - int(percentage_used / 10))
        
        embed.add_field(
            name="📈 Usage",
            value=(
                f"**{percentage_used:.1f}% used**\n"
                f"`{progress_bar}` {percentage_used:.1f}%"
            ),
            inline=True
        )
        
        # Reset time
        if rate_limit['reset_time'] > 0:
            reset_timestamp = rate_limit['reset_time']
            embed.add_field(
                name="🔄 Reset Time",
                value=f"<t:{reset_timestamp}:R>",
                inline=False
            )
        
        color = discord.Color.green()
        if percentage_used > 80:
            color = discord.Color.red()
        elif percentage_used > 60:
            color = discord.Color.orange()
        
        embed.color = color
        
        await interaction.response.send_message(embed=embed)

async def setup(bot):
    """Setup function for loading the cog."""
    await bot.add_cog(GitHubSearchCog(bot))
