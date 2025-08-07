"""
GitHub Integration Cog
Handles GitHub account linking and activity monitoring.
"""

import logging
from typing import Optional

import discord
from discord.ext import commands
from discord import app_commands

from config.settings import settings
from config.database import get_session
from services.github_service import GitHubService
from utils.decorators import is_registered_user
from utils.helpers import create_embed, validate_github_username

logger = logging.getLogger(__name__)

class GitHubIntegrationCog(commands.Cog):
    """GitHub integration functionality."""
    
    def __init__(self, bot):
        self.bot = bot
        self.github_service = GitHubService()
    
    @app_commands.command(name="github", description="GitHub integration commands")
    @app_commands.describe(
        action="Action to perform",
        username="GitHub username (for link action)"
    )
    @app_commands.choices(action=[
        app_commands.Choice(name="Link Account", value="link"),
        app_commands.Choice(name="Profile", value="profile"),
        app_commands.Choice(name="Activity", value="activity"),
        app_commands.Choice(name="Validate", value="validate"),
        app_commands.Choice(name="Unlink", value="unlink")
    ])
    @is_registered_user()
    async def github_command(
        self,
        interaction: discord.Interaction,
        action: str,
        username: Optional[str] = None
    ):
        """Main GitHub command with subcommands."""
        
        if action == "link":
            await self._handle_link_account(interaction, username)
        elif action == "profile":
            await self._handle_show_profile(interaction)
        elif action == "activity":
            await self._handle_show_profile(interaction)
        elif action == "validate":
            await self._handle_validate_account(interaction)
        elif action == "unlink":
            await self._handle_unlink_account(interaction)
    
    async def _handle_link_account(self, interaction: discord.Interaction, username: Optional[str]):
        """Link GitHub account to Discord user."""
        if not username:
            embed = create_embed(
                "Missing Username",
                "Please provide your GitHub username.",
                discord.Color.red()
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return
        
        if not validate_github_username(username):
            embed = create_embed(
                "Invalid Username",
                "Please provide a valid GitHub username.",
                discord.Color.red()
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return
        
        async with get_session() as session:
            try:
                # Check if GitHub account already linked
                existing_link = await self.github_service.get_github_link_by_username(
                    session, username
                )
                
                if existing_link and existing_link.user.user_id != interaction.user.id:
                    embed = create_embed(
                        "Account Already Linked",
                        "This GitHub account is already linked to another Discord user.",
                        discord.Color.red()
                    )
                    await interaction.response.send_message(embed=embed, ephemeral=True)
                    return
                
                # Fetch GitHub profile data
                github_data = await self.github_service.fetch_github_profile(username)
                if not github_data:
                    embed = create_embed(
                        "GitHub Account Not Found",
                        f"Could not find GitHub user: {username}",
                        discord.Color.red()
                    )
                    await interaction.response.send_message(embed=embed, ephemeral=True)
                    return
                
                # Link the account
                github_link = await self.github_service.link_github_account(
                    session, interaction.user.id, github_data
                )
                
                embed = create_embed(
                    "✅ GitHub Account Linked",
                    f"Successfully linked to **{username}**!",
                    discord.Color.green()
                )
                
                embed.add_field(
                    name="📊 GitHub Profile",
                    value=(
                        f"**Username:** [{username}](https://github.com/{username})\n"
                        f"**Repositories:** {github_data.get('public_repos', 0)}\n"
                        f"**Followers:** {github_data.get('followers', 0)}\n"
                        f"**Following:** {github_data.get('following', 0)}"
                    ),
                    inline=False
                )
                
                embed.add_field(
                    name="🔄 Next Steps",
                    value=(
                        "• Your GitHub activity will be monitored\n"
                        "• Contributions may affect your community ranking\n"
                        "• Use `/github profile` to view detailed stats"
                    ),
                    inline=False
                )
                
                await interaction.response.send_message(embed=embed)
                
                logger.info(f"GitHub account linked: {interaction.user} -> {username}")
                
            except Exception as e:
                logger.error(f"GitHub linking failed for {interaction.user}: {e}")
                embed = create_embed(
                    "Linking Failed",
                    "An error occurred while linking your GitHub account.",
                    discord.Color.red()
                )
                await interaction.response.send_message(embed=embed, ephemeral=True)
    
    async def _handle_show_profile(self, interaction: discord.Interaction):
        """Show GitHub profile information."""
        # Defer the interaction first to prevent timeout
        await interaction.response.defer(ephemeral=True)
        
        async with get_session() as session:
            github_link = await self.github_service.get_github_link_by_discord_id(
                session, interaction.user.id
            )
            
            if not github_link:
                embed = create_embed(
                    "No GitHub Account Linked",
                    "Use `/github link <username>` to connect your GitHub account.",
                    discord.Color.orange()
                )
                await interaction.followup.send(embed=embed, ephemeral=True)
                return
            
            # Refresh GitHub data
            updated_data = await self.github_service.refresh_github_data(
                session, github_link.id
            )
            
            embed = create_embed(
                f"📊 GitHub Profile: {github_link.github_username}",
                f"Connected to {interaction.user.display_name}",
                discord.Color.blue()
            )
            
            embed.set_thumbnail(url=f"https://github.com/{github_link.github_username}.png")
            
            embed.add_field(
                name="📈 Repository Stats",
                value=(
                    f"**Total Repos:** {github_link.total_repos}\n"
                    f"**Public Repos:** {github_link.public_repos}\n"
                    f"**Followers:** {github_link.followers}\n"
                    f"**Following:** {github_link.following}"
                ),
                inline=True
            )
            
            embed.add_field(
                name="🔥 Contribution Stats",
                value=(
                    f"**Total Commits:** {github_link.total_commits}\n"
                    f"**Last Year:** {github_link.contributions_last_year}\n"
                    f"**Current Streak:** {github_link.current_streak} days\n"
                    f"**Longest Streak:** {github_link.longest_streak} days"
                ),
                inline=True
            )
            
            embed.add_field(
                name="🔗 Links",
                value=(
                    f"**Profile:** [View on GitHub](https://github.com/{github_link.github_username})\n"
                    f"**Last Updated:** <t:{int(github_link.last_updated.timestamp())}:R>"
                ),
                inline=False
            )
            
            if github_link.is_verified:
                embed.add_field(
                    name="✅ Status",
                    value="Account verified and active",
                    inline=False
                )
            
            await interaction.followup.send(embed=embed)
    
    async def _handle_validate_account(self, interaction: discord.Interaction):
        """Validate GitHub account connection."""
        async with get_session() as session:
            # Get GitHub link from database
            github_link = await self.github_service.get_github_link_by_discord_id(
                session, interaction.user.id
            )
            
            if not github_link:
                embed = create_embed(
                    "No GitHub Account",
                    "You haven't linked a GitHub account yet. Use `/github link` first.",
                    discord.Color.red()
                )
                await interaction.response.send_message(embed=embed, ephemeral=True)
                return
            
            # Try to fetch GitHub data
            try:
                user_data = await self.github_service.fetch_github_profile(github_link.github_username)
                if user_data:
                    embed = create_embed(
                        "GitHub Account Validated",
                        f"✅ Successfully validated GitHub account: **{github_link.github_username}**",
                        discord.Color.green()
                    )
                    embed.add_field(
                        name="Account Details",
                        value=f"**Name:** {user_data.get('name', 'Not set')}\n"
                              f"**Public Repos:** {user_data.get('public_repos', 0)}\n"
                              f"**Followers:** {user_data.get('followers', 0)}",
                        inline=False
                    )
                else:
                    embed = create_embed(
                        "Validation Failed",
                        f"❌ Could not validate GitHub account: **{github_link.github_username}**\n"
                        "Please check if your username is correct.",
                        discord.Color.orange()
                    )
            except Exception as e:
                embed = create_embed(
                    "Validation Error",
                    f"❌ Error validating account: {str(e)}",
                    discord.Color.red()
                )
            
            await interaction.response.send_message(embed=embed, ephemeral=True)
    
    async def _handle_unlink_account(self, interaction: discord.Interaction):
        """Unlink GitHub account from Discord user."""
        async with get_session() as session:
            # Get GitHub link from database
            github_link = await self.github_service.get_github_link_by_discord_id(
                session, interaction.user.id
            )
            
            if not github_link:
                embed = create_embed(
                    "No GitHub Account",
                    "You don't have a GitHub account linked.",
                    discord.Color.red()
                )
                await interaction.response.send_message(embed=embed, ephemeral=True)
                return
            
            # Remove the GitHub link
            old_username = github_link.github_username
            await self.github_service.unlink_github_account(session, interaction.user.id)
            
            embed = create_embed(
                "GitHub Account Unlinked",
                f"✅ Successfully unlinked GitHub account: **{old_username}**",
                discord.Color.green()
            )
            embed.add_field(
                name="Next Steps",
                value="You can link a new GitHub account anytime using `/github link`",
                inline=False
            )
            
            await interaction.response.send_message(embed=embed, ephemeral=True)
            
            # Log the unlinking
            logger.info(f"GitHub account unlinked: {interaction.user.name} unlinked {old_username}")

async def setup(bot):
    """Setup function for loading the cog."""
    await bot.add_cog(GitHubIntegrationCog(bot))
