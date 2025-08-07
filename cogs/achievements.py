"""
Achievement System Cog
Handles user achievements, badges, and milestone tracking.
"""

import logging
from datetime import datetime, timezone
from typing import Optional, List

import discord
from discord.ext import commands
from discord import app_commands
from sqlalchemy import select, func, desc, and_

from config.database import get_session
from database.models import Achievement, User, Submission, Challenge, SubmissionStatus
from utils.decorators import is_registered_user
from utils.helpers import create_embed

logger = logging.getLogger(__name__)

class AchievementsCog(commands.Cog):
    """Achievement system commands and functionality."""
    
    def __init__(self, bot):
        self.bot = bot
    
    @app_commands.command(name="achievements", description="View your achievements")
    @app_commands.describe(user="User to view achievements for (optional)")
    @is_registered_user()
    async def view_achievements(
        self, 
        interaction: discord.Interaction, 
        user: Optional[discord.Member] = None
    ):
        """View achievements for yourself or another user."""
        
        target_user = user if user else interaction.user
        
        async with get_session() as session:
            # Get user achievements
            achievements = await session.execute(
                select(Achievement)
                .join(User, Achievement.user_id == User.id)
                .where(
                    and_(
                        User.user_id == target_user.id,
                        Achievement.is_displayed == True
                    )
                )
                .order_by(desc(Achievement.earned_at))
            )
            
            user_achievements = achievements.scalars().all()
            
            if not user_achievements:
                embed = create_embed(
                    "No Achievements Yet",
                    f"{'You haven\'t' if target_user == interaction.user else f'{target_user.display_name} hasn\'t'} "
                    f"earned any achievements yet. Keep participating to unlock some!",
                    discord.Color.orange()
                )
                await interaction.response.send_message(embed=embed, ephemeral=True)
                return
            
            # Create achievement display
            embed = create_embed(
                f"🏆 {target_user.display_name}'s Achievements",
                f"Showing {len(user_achievements)} achievement{'s' if len(user_achievements) != 1 else ''}",
                discord.Color.gold()
            )
            
            # Calculate total points from achievements
            total_achievement_points = sum(ach.points_value for ach in user_achievements)
            
            embed.add_field(
                name="📊 Achievement Stats",
                value=(
                    f"**Total Achievements:** {len(user_achievements)}\n"
                    f"**Achievement Points:** {total_achievement_points}\n"
                    f"**Latest:** <t:{int(user_achievements[0].earned_at.timestamp())}:R>"
                ),
                inline=True
            )
            
            # Group achievements by rarity
            rarity_counts = {}
            for ach in user_achievements:
                rarity_counts[ach.rarity] = rarity_counts.get(ach.rarity, 0) + 1
            
            rarity_text = ""
            rarity_emojis = {
                "common": "⚪",
                "rare": "🔵",
                "epic": "🟣", 
                "legendary": "🟡"
            }
            
            for rarity, count in rarity_counts.items():
                emoji = rarity_emojis.get(rarity, "⭐")
                rarity_text += f"{emoji} {rarity.title()}: {count}\n"
            
            if rarity_text:
                embed.add_field(
                    name="🎖️ By Rarity",
                    value=rarity_text.strip(),
                    inline=True
                )
            
            # Show recent achievements (up to 10)
            recent_achievements = ""
            for i, achievement in enumerate(user_achievements[:10], 1):
                recent_achievements += (
                    f"**{i}. {achievement.icon_emoji} {achievement.title}**\n"
                    f"   {achievement.description}\n"
                    f"   {rarity_emojis.get(achievement.rarity, '⭐')} {achievement.rarity.title()} • "
                    f"+{achievement.points_value} pts • "
                    f"<t:{int(achievement.earned_at.timestamp())}:d>\n\n"
                )
            
            if recent_achievements:
                embed.add_field(
                    name="🗂️ Recent Achievements",
                    value=recent_achievements.strip(),
                    inline=False
                )
            
            embed.set_footer(text=f"User ID: {target_user.id}")
            
            await interaction.response.send_message(
                embed=embed, 
                ephemeral=(target_user != interaction.user)
            )
    
    @app_commands.command(name="achievement-leaderboard", description="View top achievers")
    @app_commands.describe(
        category="Filter by achievement category",
        limit="Number of users to show (default: 10)"
    )
    async def achievement_leaderboard(
        self,
        interaction: discord.Interaction,
        category: Optional[str] = None,
        limit: Optional[int] = 10
    ):
        """View leaderboard of top achievers."""
        
        if limit > 25:
            limit = 25  # Cap at 25 to avoid huge messages
        
        async with get_session() as session:
            # Build query for achievement counts and points
            base_query = (
                select(
                    User.user_id,
                    User.username,
                    User.display_name,
                    func.count(Achievement.id).label('achievement_count'),
                    func.sum(Achievement.points_value).label('achievement_points')
                )
                .join(Achievement, User.id == Achievement.user_id)
                .where(
                    and_(
                        User.is_active == True,
                        Achievement.is_displayed == True
                    )
                )
                .group_by(User.id, User.user_id, User.username, User.display_name)
            )
            
            if category:
                base_query = base_query.where(Achievement.achievement_type.like(f"%{category}%"))
            
            # Order by achievement points, then by count
            base_query = base_query.order_by(
                desc('achievement_points'),
                desc('achievement_count')
            ).limit(limit)
            
            result = await session.execute(base_query)
            leaderboard = result.all()
            
            if not leaderboard:
                embed = create_embed(
                    "No Achievement Data",
                    "No users have earned achievements yet" + (f" in category '{category}'" if category else "") + ".",
                    discord.Color.orange()
                )
                await interaction.response.send_message(embed=embed)
                return
            
            # Create leaderboard embed
            title = "🏆 Achievement Leaderboard"
            if category:
                title += f" - {category.title()}"
            
            embed = create_embed(
                title,
                f"Top {len(leaderboard)} achievers by points earned",
                discord.Color.gold()
            )
            
            # Build leaderboard text
            leaderboard_text = ""
            position_emojis = ["🥇", "🥈", "🥉"] + ["🏅"] * 22
            
            for i, (user_id, username, display_name, count, points) in enumerate(leaderboard, 1):
                emoji = position_emojis[i-1] if i <= len(position_emojis) else "🏅"
                name = display_name or username
                
                leaderboard_text += (
                    f"{emoji} **{i}. {name}**\n"
                    f"   {int(points or 0)} points • {int(count or 0)} achievements\n\n"
                )
            
            embed.add_field(
                name="🏆 Top Achievers",
                value=leaderboard_text.strip(),
                inline=False
            )
            
            # Add summary stats
            total_users = len(leaderboard)
            total_achievements = sum(row[3] for row in leaderboard)
            total_points = sum(row[4] or 0 for row in leaderboard)
            
            embed.add_field(
                name="📊 Summary",
                value=(
                    f"**Active Achievers:** {total_users}\n"
                    f"**Total Achievements:** {total_achievements}\n"
                    f"**Total Points:** {int(total_points)}"
                ),
                inline=True
            )
            
            embed.set_footer(text="Use /achievements to view your personal achievements!")
            
            await interaction.response.send_message(embed=embed)
    
    @app_commands.command(name="achievement-progress", description="View your progress toward achievements")
    @is_registered_user()
    async def achievement_progress(self, interaction: discord.Interaction):
        """Show progress toward unlocking achievements."""
        
        async with get_session() as session:
            # Get user data
            user = await session.execute(
                select(User).where(User.user_id == interaction.user.id)
            )
            user_data = user.scalar_one_or_none()
            
            if not user_data:
                embed = create_embed(
                    "User Not Found",
                    "Please register first using `/register`.",
                    discord.Color.red()
                )
                await interaction.response.send_message(embed=embed, ephemeral=True)
                return
            
            # Get existing achievements
            existing = await session.execute(
                select(Achievement.achievement_type).where(Achievement.user_id == user_data.id)
            )
            earned_types = set(existing.scalars())
            
            embed = create_embed(
                "🎯 Achievement Progress",
                f"Your progress toward unlocking achievements",
                discord.Color.blue()
            )
            
            # Define achievement milestones and check progress
            progress_items = []
            
            # Submission-based achievements
            if "first_submission" not in earned_types:
                progress_items.append({
                    "name": "👶 First Steps",
                    "description": "Submit your first challenge",
                    "progress": min(user_data.total_submissions, 1),
                    "target": 1,
                    "emoji": "👶"
                })
            
            if "regular_contributor" not in earned_types:
                progress_items.append({
                    "name": "📝 Regular Contributor", 
                    "description": "Submit 5 challenges",
                    "progress": user_data.total_submissions,
                    "target": 5,
                    "emoji": "📝"
                })
            
            if "challenge_master" not in earned_types:
                progress_items.append({
                    "name": "🎯 Challenge Master",
                    "description": "Submit 20 challenges", 
                    "progress": user_data.total_submissions,
                    "target": 20,
                    "emoji": "🎯"
                })
            
            if "skilled_coder" not in earned_types:
                progress_items.append({
                    "name": "💻 Skilled Coder",
                    "description": "Get 3 submissions approved",
                    "progress": user_data.successful_submissions,
                    "target": 3,
                    "emoji": "💻"
                })
            
            # Points-based achievements
            if "century_club" not in earned_types:
                progress_items.append({
                    "name": "💯 Century Club",
                    "description": "Earn 100 total points",
                    "progress": user_data.total_points,
                    "target": 100,
                    "emoji": "💯"
                })
            
            if "point_collector" not in earned_types:
                progress_items.append({
                    "name": "💎 Point Collector",
                    "description": "Earn 500 total points",
                    "progress": user_data.total_points,
                    "target": 500,
                    "emoji": "💎"
                })
            
            # Show progress for nearest achievements
            progress_text = ""
            progress_items.sort(key=lambda x: (x["progress"] / x["target"]), reverse=True)
            
            for item in progress_items[:8]:  # Show top 8 closest achievements
                percentage = min(100, (item["progress"] / item["target"]) * 100)
                progress_bar = self._create_progress_bar(percentage)
                
                progress_text += (
                    f"{item['emoji']} **{item['name']}**\n"
                    f"   {item['description']}\n"
                    f"   {progress_bar} {item['progress']}/{item['target']} "
                    f"({percentage:.0f}%)\n\n"
                )
            
            if progress_text:
                embed.add_field(
                    name="🎖️ Achievement Progress",
                    value=progress_text.strip(),
                    inline=False
                )
            else:
                embed.add_field(
                    name="🏆 All Caught Up!",
                    value="You've earned all the currently available achievements! More coming soon.",
                    inline=False
                )
            
            # Add current stats
            embed.add_field(
                name="📊 Your Stats",
                value=(
                    f"**Total Submissions:** {user_data.total_submissions}\n"
                    f"**Successful:** {user_data.successful_submissions}\n"
                    f"**Total Points:** {user_data.total_points}\n"
                    f"**Success Rate:** {user_data.success_rate:.1f}%"
                ),
                inline=True
            )
            
            embed.set_footer(text="Keep participating to unlock more achievements!")
            
            await interaction.response.send_message(embed=embed, ephemeral=True)
    
    def _create_progress_bar(self, percentage: float, length: int = 10) -> str:
        """Create a visual progress bar."""
        filled = int(length * percentage / 100)
        empty = length - filled
        
        bar = "█" * filled + "░" * empty
        return f"[{bar}]"
    
    async def award_achievement(
        self, 
        user_id: int, 
        achievement_type: str, 
        title: str, 
        description: str,
        icon_emoji: str = "🏆",
        points_value: int = 0,
        rarity: str = "common"
    ) -> Optional[Achievement]:
        """Award an achievement to a user (helper method for other cogs)."""
        
        async with get_session() as session:
            try:
                # Check if user already has this achievement
                existing = await session.execute(
                    select(Achievement)
                    .join(User, Achievement.user_id == User.id)
                    .where(
                        and_(
                            User.user_id == user_id,
                            Achievement.achievement_type == achievement_type
                        )
                    )
                )
                
                if existing.scalar_one_or_none():
                    return None  # Already has this achievement
                
                # Get user
                user_result = await session.execute(
                    select(User).where(User.user_id == user_id)
                )
                user = user_result.scalar_one_or_none()
                
                if not user:
                    return None
                
                # Create achievement
                achievement = Achievement(
                    user_id=user.id,
                    achievement_type=achievement_type,
                    title=title,
                    description=description,
                    icon_emoji=icon_emoji,
                    points_value=points_value,
                    rarity=rarity
                )
                
                session.add(achievement)
                await session.commit()
                await session.refresh(achievement)
                
                logger.info(f"Awarded achievement '{title}' to user {user_id}")
                
                # Send notification
                await self._send_achievement_notification(user_id, achievement)
                
                return achievement
                
            except Exception as e:
                logger.error(f"Failed to award achievement to user {user_id}: {e}")
                return None
    
    async def _send_achievement_notification(self, user_id: int, achievement: Achievement):
        """Send achievement notification to user."""
        try:
            user = self.bot.get_user(user_id)
            if not user:
                return
            
            embed = discord.Embed(
                title=f"{achievement.icon_emoji} Achievement Unlocked!",
                description=f"**{achievement.title}**\n{achievement.description}",
                color=discord.Color.gold()
            )
            
            rarity_colors = {
                "common": discord.Color.light_grey(),
                "rare": discord.Color.blue(),
                "epic": discord.Color.purple(),
                "legendary": discord.Color.gold()
            }
            
            embed.color = rarity_colors.get(achievement.rarity, discord.Color.gold())
            
            embed.add_field(
                name="Reward",
                value=f"+{achievement.points_value} points",
                inline=True
            )
            
            embed.add_field(
                name="Rarity",
                value=achievement.rarity.title(),
                inline=True
            )
            
            embed.set_footer(text="Use /achievements to see all your achievements!")
            
            await user.send(embed=embed)
            
        except discord.Forbidden:
            # User has DMs disabled
            logger.info(f"Could not send achievement notification to {user_id} (DMs disabled)")
        except Exception as e:
            logger.error(f"Failed to send achievement notification to {user_id}: {e}")

async def setup(bot):
    """Setup function for loading the cog."""
    await bot.add_cog(AchievementsCog(bot))
