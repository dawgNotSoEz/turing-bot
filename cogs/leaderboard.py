"""
Leaderboard and Ranking System Cog
Handles user rankings, points tracking, and leaderboard display.
"""

import logging
from typing import Optional, List

import discord
from discord.ext import commands
from discord import app_commands

from config.settings import settings
from config.database import get_session
from database.models import User, Department, RankLevel
from services.ranking_service import RankingService
from utils.decorators import is_registered_user
from utils.helpers import create_embed, format_rank_emoji, format_department_emoji

logger = logging.getLogger(__name__)

class LeaderboardCog(commands.Cog):
    """Leaderboard and ranking functionality."""
    
    def __init__(self, bot):
        self.bot = bot
        self.ranking_service = RankingService()
    
    @app_commands.command(name="leaderboard", description="View community leaderboards")
    @app_commands.describe(
        scope="Leaderboard scope",
        department="Filter by department (optional)"
    )
    @app_commands.choices(scope=[
        app_commands.Choice(name="Current Week", value="weekly"),
        app_commands.Choice(name="This Month", value="monthly"),
        app_commands.Choice(name="All Time", value="alltime"),
        app_commands.Choice(name="My Stats", value="me")
    ])
    @app_commands.choices(department=[
        app_commands.Choice(name="Computer Science (CSE)", value="CSE"),
        app_commands.Choice(name="Electronics (ECE)", value="ECE"),
        app_commands.Choice(name="BCA", value="BCA")
    ])
    async def leaderboard(
        self,
        interaction: discord.Interaction,
        scope: str = "alltime",
        department: Optional[str] = None
    ):
        """Display leaderboard based on scope and filters."""
        
        if scope == "me":
            await self._show_personal_stats(interaction)
        else:
            await self._show_leaderboard(interaction, scope, department)
    
    async def _show_leaderboard(
        self, 
        interaction: discord.Interaction, 
        scope: str, 
        department: Optional[str]
    ):
        """Display the main leaderboard."""
        async with get_session() as session:
            # Get leaderboard data
            users = await self.ranking_service.get_leaderboard(
                session=session,
                scope=scope,
                department=Department(department) if department else None,
                limit=10
            )
            
            if not users:
                embed = create_embed(
                    "Empty Leaderboard",
                    "No users found for this leaderboard scope.",
                    discord.Color.orange()
                )
                await interaction.response.send_message(embed=embed)
                return
            
            # Create leaderboard embed
            title_map = {
                "weekly": "📅 Weekly Leaderboard",
                "monthly": "📊 Monthly Leaderboard", 
                "alltime": "🏆 All-Time Leaderboard"
            }
            
            title = title_map.get(scope, "🏆 Leaderboard")
            if department:
                title += f" - {format_department_emoji(department)} {department}"
            
            embed = create_embed(
                title,
                f"Top {len(users)} community members",
                discord.Color.gold()
            )
            
            # Build leaderboard text
            leaderboard_text = ""
            for i, user in enumerate(users, 1):
                rank_emoji = format_rank_emoji(i)
                dept_emoji = format_department_emoji(user.department)
                rank_badge = f"`{user.current_rank.replace('_', ' ').title()}`"
                
                # Get Discord user for display name
                discord_user = self.bot.get_user(user.user_id)
                display_name = discord_user.display_name if discord_user else user.username
                
                points = user.current_points if scope != "alltime" else user.total_points
                
                leaderboard_text += (
                    f"{rank_emoji} **{display_name}** {dept_emoji}\n"
                    f"    {rank_badge} • **{points:,}** points\n\n"
                )
            
            embed.add_field(
                name="Rankings",
                value=leaderboard_text or "No data available",
                inline=False
            )
            
            # Add statistics
            total_users = await self.ranking_service.get_total_users(session, department)
            total_points = await self.ranking_service.get_total_points_distributed(session)
            
            embed.add_field(
                name="📈 Community Stats",
                value=(
                    f"**Total Members:** {total_users:,}\n"
                    f"**Points Distributed:** {total_points:,}\n"
                    f"**Last Updated:** <t:{int(discord.utils.utcnow().timestamp())}:R>"
                ),
                inline=True
            )
            
            # Add rank distribution
            rank_dist = await self.ranking_service.get_rank_distribution(session)
            rank_text = ""
            for rank, count in rank_dist.items():
                rank_name = rank.replace('_', ' ').title()
                rank_text += f"**{rank_name}:** {count}\n"
            
            embed.add_field(
                name="🎯 Rank Distribution", 
                value=rank_text or "No data",
                inline=True
            )
            
            embed.set_footer(text=f"🏆 Want to climb the ranks? Participate in weekly challenges!")
            
            await interaction.response.send_message(embed=embed)
    
    async def _show_personal_stats(self, interaction: discord.Interaction):
        """Show personal statistics for the user."""
        async with get_session() as session:
            user = await self.ranking_service.get_user_by_discord_id(session, interaction.user.id)
            
            if not user:
                embed = create_embed(
                    "Not Registered",
                    "You're not registered yet! Use `/register` to join the community.",
                    discord.Color.red()
                )
                await interaction.response.send_message(embed=embed, ephemeral=True)
                return
            
            # Get user's rank position
            rank_position = await self.ranking_service.get_user_rank_position(session, user.id)
            
            # Get next rank information
            next_rank, points_needed = settings.get_next_rank_threshold(user.current_points)
            
            embed = create_embed(
                f"📊 {interaction.user.display_name}'s Profile",
                f"Member since <t:{int(user.join_date.timestamp())}:D>",
                discord.Color.blue()
            )
            
            # User avatar as thumbnail
            embed.set_thumbnail(url=interaction.user.display_avatar.url)
            
            # Points and ranking
            embed.add_field(
                name="🏆 Points & Ranking",
                value=(
                    f"**Current Points:** {user.current_points:,}\n"
                    f"**Total Points:** {user.total_points:,}\n"
                    f"**Current Rank:** `{user.current_rank.replace('_', ' ').title()}`\n"
                    f"**Global Position:** #{rank_position}"
                ),
                inline=True
            )
            
            # Department and progress
            dept_emoji = format_department_emoji(user.department)
            embed.add_field(
                name="🎓 Department & Progress",
                value=(
                    f"**Department:** {dept_emoji} {user.department}\n"
                    f"**Best Rank:** `{user.best_rank.replace('_', ' ').title()}`\n"
                    f"**Success Rate:** {user.success_rate:.1f}%\n"
                    f"**Active:** {'✅' if user.is_active else '❌'}"
                ),
                inline=True
            )
            
            # Submissions stats
            embed.add_field(
                name="📝 Submission Stats",
                value=(
                    f"**Total Submissions:** {user.total_submissions}\n"
                    f"**Successful:** {user.successful_submissions}\n"
                    f"**Last Active:** <t:{int(user.last_active.timestamp())}:R>"
                ),
                inline=True
            )
            
            # Next rank progress
            if points_needed > 0:
                progress_bar = await self._create_progress_bar(user.current_points, settings.RANK_THRESHOLDS[next_rank])
                embed.add_field(
                    name=f"⏭️ Next Rank: {next_rank.replace('_', ' ').title()}",
                    value=(
                        f"**Points Needed:** {points_needed:,}\n"
                        f"**Progress:** {progress_bar}\n"
                        f"**Target:** {settings.RANK_THRESHOLDS[next_rank]:,} points"
                    ),
                    inline=False
                )
            else:
                embed.add_field(
                    name="🎉 Congratulations!",
                    value="You've reached the highest rank! Keep participating to maintain your position.",
                    inline=False
                )
            
            # Recent achievements
            recent_achievements = await self.ranking_service.get_recent_achievements(session, user.id, limit=3)
            if recent_achievements:
                achievement_text = ""
                for achievement in recent_achievements:
                    achievement_text += f"{achievement.icon_emoji} **{achievement.title}**\n"
                
                embed.add_field(
                    name="🏅 Recent Achievements",
                    value=achievement_text,
                    inline=False
                )
            
            embed.set_footer(text=f"User ID: {user.id} • Keep coding and climbing! 🚀")
            
            await interaction.response.send_message(embed=embed, ephemeral=True)
    
    @app_commands.command(name="rank", description="Check your current rank and progress")
    @is_registered_user()
    async def rank(self, interaction: discord.Interaction):
        """Quick rank check command."""
        async with get_session() as session:
            user = await self.ranking_service.get_user_by_discord_id(session, interaction.user.id)
            
            if not user:
                embed = create_embed(
                    "Not Found",
                    "User data not found. Please contact an administrator.",
                    discord.Color.red()
                )
                await interaction.response.send_message(embed=embed, ephemeral=True)
                return
            
            rank_position = await self.ranking_service.get_user_rank_position(session, user.id)
            next_rank, points_needed = settings.get_next_rank_threshold(user.current_points)
            
            embed = create_embed(
                f"🎯 Rank: {user.current_rank.replace('_', ' ').title()}",
                f"You're #{rank_position} in the community!",
                discord.Color.green()
            )
            
            embed.add_field(
                name="📊 Current Stats",
                value=(
                    f"**Points:** {user.current_points:,}\n"
                    f"**Position:** #{rank_position}\n"
                    f"**Department:** {user.department}"
                ),
                inline=True
            )
            
            if points_needed > 0:
                embed.add_field(
                    name=f"⏭️ Next: {next_rank.replace('_', ' ').title()}",
                    value=f"**{points_needed:,}** more points needed",
                    inline=True
                )
            
            await interaction.response.send_message(embed=embed, ephemeral=True)
    
    @app_commands.command(name="top", description="Show top performers in specific categories")
    @app_commands.describe(
        category="Category to show top performers for",
        count="Number of users to show (1-20)"
    )
    @app_commands.choices(category=[
        app_commands.Choice(name="Most Active This Week", value="active_week"),
        app_commands.Choice(name="Best Success Rate", value="success_rate"),
        app_commands.Choice(name="Most Submissions", value="submissions"),
        app_commands.Choice(name="Newest Members", value="newest"),
        app_commands.Choice(name="Rising Stars", value="rising")
    ])
    async def top_performers(
        self,
        interaction: discord.Interaction,
        category: str,
        count: int = 5
    ):
        """Show top performers in various categories."""
        count = max(1, min(count, 20))  # Limit between 1-20
        
        async with get_session() as session:
            users = await self.ranking_service.get_top_performers(
                session=session,
                category=category,
                limit=count
            )
            
            if not users:
                embed = create_embed(
                    "No Data Available",
                    f"No users found for category: {category}",
                    discord.Color.orange()
                )
                await interaction.response.send_message(embed=embed)
                return
            
            # Category title mapping
            titles = {
                "active_week": "🔥 Most Active This Week",
                "success_rate": "🎯 Best Success Rate",
                "submissions": "📝 Most Submissions",
                "newest": "👋 Newest Members",
                "rising": "⭐ Rising Stars"
            }
            
            embed = create_embed(
                titles.get(category, "🏆 Top Performers"),
                f"Top {len(users)} community members",
                discord.Color.purple()
            )
            
            users_text = ""
            for i, user in enumerate(users, 1):
                rank_emoji = format_rank_emoji(i)
                dept_emoji = format_department_emoji(user.department)
                
                discord_user = self.bot.get_user(user.user_id)
                display_name = discord_user.display_name if discord_user else user.username
                
                # Category-specific value
                if category == "success_rate":
                    value = f"{user.success_rate:.1f}%"
                elif category == "submissions":
                    value = f"{user.total_submissions} submissions"
                elif category == "newest":
                    value = f"Joined <t:{int(user.join_date.timestamp())}:R>"
                else:
                    value = f"{user.current_points:,} points"
                
                users_text += f"{rank_emoji} **{display_name}** {dept_emoji}\n    {value}\n\n"
            
            embed.add_field(
                name="Rankings",
                value=users_text,
                inline=False
            )
            
            await interaction.response.send_message(embed=embed)
    
    async def _create_progress_bar(self, current: int, target: int, length: int = 10) -> str:
        """Create a visual progress bar."""
        if target <= 0:
            return "█" * length
        
        progress = min(current / target, 1.0)
        filled = int(progress * length)
        empty = length - filled
        
        bar = "█" * filled + "░" * empty
        percentage = int(progress * 100)
        
        return f"{bar} {percentage}%"

async def setup(bot):
    """Setup function for loading the cog."""
    await bot.add_cog(LeaderboardCog(bot))
