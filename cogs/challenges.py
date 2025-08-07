"""
Challenge Management Cog
Handles weekly coding challenges, submissions, and evaluation.
"""

import logging
from datetime import datetime, timezone, timedelta
from typing import Optional

import discord
from discord.ext import commands
from discord import app_commands
from sqlalchemy import select, and_

from config.settings import settings
from config.database import get_session
from database.models import Challenge, Submission, User, DifficultyLevel, SubmissionStatus
from services.challenge_service import ChallengeService
from utils.decorators import is_mentor_or_lead, is_registered_user
from utils.helpers import create_embed, parse_github_url

logger = logging.getLogger(__name__)

class ChallengesCog(commands.Cog):
    """Challenge management commands and functionality."""
    
    def __init__(self, bot):
        self.bot = bot
        self.challenge_service = ChallengeService()
    
    @app_commands.command(name="challenge", description="Challenge management commands")
    @app_commands.describe(
        action="Action to perform",
        title="Challenge title (for create)",
        description="Challenge description (for create)",
        difficulty="Difficulty level (for create)",
        github_link="GitHub repository link (for submit)"
    )
    @app_commands.choices(action=[
        app_commands.Choice(name="current", value="current"),
        app_commands.Choice(name="create", value="create"),
        app_commands.Choice(name="start", value="start"),
        app_commands.Choice(name="end", value="end"),
        app_commands.Choice(name="submit", value="submit"),
        app_commands.Choice(name="status", value="status"),
        app_commands.Choice(name="history", value="history")
    ])
    @app_commands.choices(difficulty=[
        app_commands.Choice(name="Easy", value="easy"),
        app_commands.Choice(name="Medium", value="medium"),
        app_commands.Choice(name="Hard", value="hard"),
        app_commands.Choice(name="Expert", value="expert")
    ])
    async def challenge_command(
        self,
        interaction: discord.Interaction,
        action: str,
        title: Optional[str] = None,
        description: Optional[str] = None,
        difficulty: Optional[str] = None,
        github_link: Optional[str] = None
    ):
        """Main challenge command with subcommands."""
        
        if action == "current":
            await self._handle_current_challenge(interaction)
        elif action == "create":
            await self._handle_create_challenge(interaction, title, description, difficulty)
        elif action == "start":
            await self._handle_start_challenge(interaction)
        elif action == "end":
            await self._handle_end_challenge(interaction)
        elif action == "submit":
            await self._handle_submit_solution(interaction, github_link)
        elif action == "status":
            await self._handle_submission_status(interaction)
        elif action == "history":
            await self._handle_challenge_history(interaction)
    
    async def _handle_current_challenge(self, interaction: discord.Interaction):
        """Display the current active challenge."""
        async with get_session() as session:
            current_challenge = await self.challenge_service.get_current_challenge(session)
            
            if not current_challenge:
                embed = create_embed(
                    "No Active Challenge",
                    "There's currently no active challenge. Check back soon!",
                    discord.Color.orange()
                )
                await interaction.response.send_message(embed=embed)
                return
            
            # Calculate time remaining
            time_remaining = current_challenge.end_date - datetime.now(timezone.utc)
            days = time_remaining.days
            hours, remainder = divmod(time_remaining.seconds, 3600)
            minutes, _ = divmod(remainder, 60)
            
            embed = create_embed(
                f"📋 {current_challenge.title}",
                current_challenge.description,
                discord.Color.blue()
            )
            
            embed.add_field(
                name="📊 Challenge Info",
                value=(
                    f"**Week:** {current_challenge.week_number}/{current_challenge.year}\n"
                    f"**Difficulty:** {current_challenge.difficulty_level.title()}\n"
                    f"**Max Points:** {current_challenge.max_points}\n"
                    f"**Submissions:** {current_challenge.total_submissions}"
                ),
                inline=True
            )
            
            embed.add_field(
                name="⏰ Time Remaining",
                value=(
                    f"**{days}** days, **{hours}** hours, **{minutes}** minutes\n"
                    f"**Deadline:** <t:{int(current_challenge.end_date.timestamp())}:F>"
                ),
                inline=True
            )
            
            embed.add_field(
                name="📝 How to Submit",
                value=(
                    "Use `/challenge submit <github_link>` with your repository link.\n"
                    "Make sure your code is well-documented and follows best practices!"
                ),
                inline=False
            )
            
            embed.set_footer(text=f"Challenge ID: {current_challenge.id}")
            
            await interaction.response.send_message(embed=embed)
    
    @is_mentor_or_lead()
    async def _handle_create_challenge(
        self, 
        interaction: discord.Interaction, 
        title: Optional[str], 
        description: Optional[str], 
        difficulty: Optional[str]
    ):
        """Create a new challenge (mentor/lead only)."""
        if not all([title, description, difficulty]):
            embed = create_embed(
                "Missing Information",
                "Please provide title, description, and difficulty level to create a challenge.",
                discord.Color.red()
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return
        
        try:
            # Calculate week number and year
            now = datetime.now(timezone.utc)
            week_number = now.isocalendar()[1]
            year = now.year
            
            # Set challenge dates (Monday to Sunday)
            days_since_monday = now.weekday()
            start_date = now - timedelta(days=days_since_monday)
            start_date = start_date.replace(hour=0, minute=0, second=0, microsecond=0)
            end_date = start_date + timedelta(days=6, hours=23, minutes=59, seconds=59)
            
            # Calculate points based on difficulty
            max_points = settings.get_points_for_difficulty(difficulty)
            
            async with get_session() as session:
                challenge = await self.challenge_service.create_challenge(
                    session=session,
                    week_number=week_number,
                    year=year,
                    title=title,
                    description=description,
                    difficulty_level=DifficultyLevel(difficulty),
                    start_date=start_date,
                    end_date=end_date,
                    max_points=max_points
                )
                
                embed = create_embed(
                    "✅ Challenge Created",
                    f"Challenge '{title}' has been created successfully!",
                    discord.Color.green()
                )
                
                embed.add_field(
                    name="📊 Details",
                    value=(
                        f"**Week:** {week_number}/{year}\n"
                        f"**Difficulty:** {difficulty.title()}\n"
                        f"**Max Points:** {max_points}\n"
                        f"**Start:** <t:{int(start_date.timestamp())}:F>\n"
                        f"**End:** <t:{int(end_date.timestamp())}:F>"
                    ),
                    inline=False
                )
                
                embed.set_footer(text=f"Challenge ID: {challenge.id}")
                
                await interaction.response.send_message(embed=embed)
                
                logger.info(f"Challenge created by {interaction.user}: {title}")
                
        except Exception as e:
            logger.error(f"Error creating challenge: {e}")
            embed = create_embed(
                "Error",
                "Failed to create challenge. Please try again later.",
                discord.Color.red()
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
    
    @is_mentor_or_lead()
    async def _handle_start_challenge(self, interaction: discord.Interaction):
        """Start the current challenge (mentor/lead only)."""
        async with get_session() as session:
            challenge = await self.challenge_service.get_latest_challenge(session)
            
            if not challenge:
                embed = create_embed(
                    "No Challenge Found",
                    "No challenge available to start. Create one first!",
                    discord.Color.red()
                )
                await interaction.response.send_message(embed=embed, ephemeral=True)
                return
            
            if challenge.is_active:
                embed = create_embed(
                    "Challenge Already Active",
                    f"Challenge '{challenge.title}' is already active!",
                    discord.Color.orange()
                )
                await interaction.response.send_message(embed=embed, ephemeral=True)
                return
            
            # Activate the challenge
            await self.challenge_service.start_challenge(session, challenge.id)
            
            # Post announcement
            await self._post_challenge_announcement(challenge)
            
            embed = create_embed(
                "🚀 Challenge Started",
                f"Challenge '{challenge.title}' is now active!",
                discord.Color.green()
            )
            
            await interaction.response.send_message(embed=embed)
            logger.info(f"Challenge started by {interaction.user}: {challenge.title}")
    
    @is_registered_user()
    async def _handle_submit_solution(self, interaction: discord.Interaction, github_link: Optional[str]):
        """Submit a solution for the current challenge."""
        if not github_link:
            embed = create_embed(
                "Missing GitHub Link",
                "Please provide your GitHub repository link.",
                discord.Color.red()
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return
        
        # Validate GitHub URL
        if not parse_github_url(github_link):
            embed = create_embed(
                "Invalid GitHub Link",
                "Please provide a valid GitHub repository URL.",
                discord.Color.red()
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return
        
        async with get_session() as session:
            # Get current challenge
            current_challenge = await self.challenge_service.get_current_challenge(session)
            if not current_challenge:
                embed = create_embed(
                    "No Active Challenge",
                    "There's no active challenge to submit to.",
                    discord.Color.red()
                )
                await interaction.response.send_message(embed=embed, ephemeral=True)
                return
            
            # Check if user already submitted
            existing_submission = await self.challenge_service.get_user_submission(
                session, interaction.user.id, current_challenge.id
            )
            
            if existing_submission:
                embed = create_embed(
                    "Already Submitted",
                    f"You've already submitted a solution for this challenge.\n"
                    f"**Status:** {existing_submission.review_status.title()}\n"
                    f"**Submitted:** <t:{int(existing_submission.submission_time.timestamp())}:R>",
                    discord.Color.orange()
                )
                await interaction.response.send_message(embed=embed, ephemeral=True)
                return
            
            try:
                # Create submission
                submission = await self.challenge_service.create_submission(
                    session=session,
                    user_id=interaction.user.id,
                    challenge_id=current_challenge.id,
                    github_repo_link=github_link
                )
                
                embed = create_embed(
                    "✅ Submission Received",
                    "Your solution has been submitted successfully!",
                    discord.Color.green()
                )
                
                embed.add_field(
                    name="📊 Submission Details",
                    value=(
                        f"**Challenge:** {current_challenge.title}\n"
                        f"**Repository:** [View Code]({github_link})\n"
                        f"**Status:** {submission.review_status.title()}\n"
                        f"**Submitted:** <t:{int(submission.submission_time.timestamp())}:R>"
                    ),
                    inline=False
                )
                
                embed.add_field(
                    name="⏭️ What's Next?",
                    value=(
                        "Your submission will be reviewed by our mentors. "
                        "You'll be notified once the review is complete!"
                    ),
                    inline=False
                )
                
                embed.set_footer(text=f"Submission ID: {submission.id}")
                
                await interaction.response.send_message(embed=embed)
                
                logger.info(f"Submission received from {interaction.user}: {github_link}")
                
            except Exception as e:
                logger.error(f"Error creating submission: {e}")
                embed = create_embed(
                    "Submission Failed",
                    "Failed to submit your solution. Please try again later.",
                    discord.Color.red()
                )
                await interaction.response.send_message(embed=embed, ephemeral=True)
    
    @is_mentor_or_lead()
    async def _handle_end_challenge(self, interaction: discord.Interaction):
        """End the current challenge (mentor/lead only)."""
        async with get_session() as session:
            current_challenge = await self.challenge_service.get_current_challenge(session)
            
            if not current_challenge:
                embed = create_embed(
                    "No Active Challenge",
                    "There's no active challenge to end.",
                    discord.Color.red()
                )
                await interaction.response.send_message(embed=embed, ephemeral=True)
                return
            
            try:
                # End the challenge
                success = await self.challenge_service.end_challenge(session, current_challenge.id)
                
                if success:
                    # Get final stats
                    stats = await self.challenge_service.get_challenge_stats(session, current_challenge.id)
                    
                    embed = create_embed(
                        "🏁 Challenge Ended",
                        f"Challenge '{current_challenge.title}' has been successfully ended!",
                        discord.Color.green()
                    )
                    
                    embed.add_field(
                        name="📊 Final Statistics",
                        value=(
                            f"**Total Submissions:** {stats['total_submissions']}\n"
                            f"**Approved:** {stats['approved_submissions']}\n"
                            f"**Approval Rate:** {stats['approval_rate']:.1f}%\n"
                            f"**Average Score:** {stats['average_score']:.1f} points"
                        ),
                        inline=True
                    )
                    
                    embed.add_field(
                        name="⏰ Duration",
                        value=(
                            f"**Started:** <t:{int(current_challenge.start_date.timestamp())}:d>\n"
                            f"**Ended:** <t:{int(current_challenge.end_date.timestamp())}:d>\n"
                            f"**Week:** {current_challenge.week_number}/{current_challenge.year}"
                        ),
                        inline=True
                    )
                    
                    # Post results announcement if channel is configured
                    await self._post_challenge_results(current_challenge, stats)
                    
                    await interaction.response.send_message(embed=embed)
                    logger.info(f"Challenge ended by {interaction.user}: {current_challenge.title}")
                else:
                    embed = create_embed(
                        "Error",
                        "Failed to end the challenge. Please try again.",
                        discord.Color.red()
                    )
                    await interaction.response.send_message(embed=embed, ephemeral=True)
                    
            except Exception as e:
                logger.error(f"Error ending challenge: {e}")
                embed = create_embed(
                    "Error",
                    "Failed to end challenge. Please try again later.",
                    discord.Color.red()
                )
                await interaction.response.send_message(embed=embed, ephemeral=True)
    
    @is_registered_user()
    async def _handle_submission_status(self, interaction: discord.Interaction):
        """Display the current challenge status for the user."""
        async with get_session() as session:
            # Get current challenge
            current_challenge = await self.challenge_service.get_current_challenge(session)
            
            if not current_challenge:
                embed = create_embed(
                    "No Active Challenge",
                    "There's currently no active challenge.",
                    discord.Color.orange()
                )
                await interaction.response.send_message(embed=embed, ephemeral=True)
                return
            
            # Get user's submission for current challenge
            user_submission = await self.challenge_service.get_user_submission(
                session, interaction.user.id, current_challenge.id
            )
            
            embed = create_embed(
                f"📊 Challenge Status - {current_challenge.title}",
                f"Week {current_challenge.week_number}/{current_challenge.year}",
                discord.Color.blue()
            )
            
            # Challenge info
            time_remaining = current_challenge.end_date - datetime.now(timezone.utc)
            days = time_remaining.days
            hours, remainder = divmod(time_remaining.seconds, 3600)
            
            embed.add_field(
                name="⏰ Time Remaining",
                value=(
                    f"**{days}** days, **{hours}** hours remaining\n"
                    f"**Deadline:** <t:{int(current_challenge.end_date.timestamp())}:F>"
                ),
                inline=True
            )
            
            embed.add_field(
                name="📈 Challenge Stats",
                value=(
                    f"**Difficulty:** {current_challenge.difficulty_level.title()}\n"
                    f"**Max Points:** {current_challenge.max_points}\n"
                    f"**Total Submissions:** {current_challenge.total_submissions}"
                ),
                inline=True
            )
            
            # User's submission status
            if user_submission:
                status_color = {
                    SubmissionStatus.PENDING: "🟡",
                    SubmissionStatus.APPROVED: "🟢",
                    SubmissionStatus.REJECTED: "🔴",
                    SubmissionStatus.NEEDS_REVISION: "🟠"
                }.get(user_submission.review_status, "⚪")
                
                embed.add_field(
                    name="📝 Your Submission",
                    value=(
                        f"**Status:** {status_color} {user_submission.review_status.title()}\n"
                        f"**Submitted:** <t:{int(user_submission.submission_time.timestamp())}:R>\n"
                        f"**Repository:** [View Code]({user_submission.github_repo_link})\n"
                        f"**Points Awarded:** {user_submission.points_awarded}/{current_challenge.max_points}"
                    ),
                    inline=False
                )
                
                if user_submission.reviewer_notes:
                    embed.add_field(
                        name="💬 Reviewer Notes",
                        value=user_submission.reviewer_notes[:500] + ("..." if len(user_submission.reviewer_notes) > 500 else ""),
                        inline=False
                    )
            else:
                embed.add_field(
                    name="📝 Your Submission",
                    value=(
                        "❌ **No submission yet**\n"
                        f"Use `/challenge submit <github_link>` to submit your solution."
                    ),
                    inline=False
                )
            
            embed.set_footer(text=f"Challenge ID: {current_challenge.id}")
            await interaction.response.send_message(embed=embed, ephemeral=True)
    
    @is_registered_user()
    async def _handle_challenge_history(self, interaction: discord.Interaction):
        """Display the user's challenge history."""
        async with get_session() as session:
            # Get user's submissions (last 10)
            user_submissions = await self.challenge_service.get_user_submissions(
                session, interaction.user.id, limit=10
            )
            
            if not user_submissions:
                embed = create_embed(
                    "No Challenge History",
                    "You haven't submitted any challenges yet. Ready to start?",
                    discord.Color.orange()
                )
                await interaction.response.send_message(embed=embed, ephemeral=True)
                return
            
            embed = create_embed(
                f"📚 Challenge History - {interaction.user.display_name}",
                f"Your last {len(user_submissions)} submissions",
                discord.Color.blue()
            )
            
            # Calculate stats
            total_submissions = len(user_submissions)
            approved_count = sum(1 for sub in user_submissions if sub.review_status == SubmissionStatus.APPROVED)
            total_points = sum(sub.points_awarded for sub in user_submissions)
            success_rate = (approved_count / total_submissions * 100) if total_submissions > 0 else 0
            
            embed.add_field(
                name="📊 Overall Stats",
                value=(
                    f"**Total Submissions:** {total_submissions}\n"
                    f"**Approved:** {approved_count}\n"
                    f"**Success Rate:** {success_rate:.1f}%\n"
                    f"**Total Points Earned:** {total_points}"
                ),
                inline=True
            )
            
            # Recent submissions
            submissions_text = ""
            for i, submission in enumerate(user_submissions[:5], 1):
                # Get challenge info
                challenge = await session.get(Challenge, submission.challenge_id)
                
                if challenge:
                    status_emoji = {
                        SubmissionStatus.PENDING: "🟡",
                        SubmissionStatus.APPROVED: "🟢",
                        SubmissionStatus.REJECTED: "🔴",
                        SubmissionStatus.NEEDS_REVISION: "🟠"
                    }.get(submission.review_status, "⚪")
                    
                    submissions_text += (
                        f"**{i}. {challenge.title}** {status_emoji}\n"
                        f"   Week {challenge.week_number}/{challenge.year} • "
                        f"{submission.points_awarded}/{challenge.max_points} pts • "
                        f"<t:{int(submission.submission_time.timestamp())}:d>\n\n"
                    )
            
            if submissions_text:
                embed.add_field(
                    name="🗂️ Recent Submissions",
                    value=submissions_text.strip(),
                    inline=False
                )
            
            # Performance trend (if we have enough data)
            if len(user_submissions) >= 3:
                recent_3 = user_submissions[:3]
                recent_avg = sum(sub.points_awarded for sub in recent_3) / len(recent_3)
                
                if len(user_submissions) >= 6:
                    older_3 = user_submissions[3:6]
                    older_avg = sum(sub.points_awarded for sub in older_3) / len(older_3)
                    trend = recent_avg - older_avg
                    
                    trend_emoji = "📈" if trend > 0 else "📉" if trend < 0 else "➡️"
                    embed.add_field(
                        name="📈 Performance Trend",
                        value=(
                            f"{trend_emoji} **Recent Average:** {recent_avg:.1f} points\n"
                            f"**Change:** {trend:+.1f} from previous period"
                        ),
                        inline=True
                    )
            
            embed.set_footer(text="Use /challenge current to see the active challenge")
            await interaction.response.send_message(embed=embed, ephemeral=True)
    
    async def _post_challenge_results(self, challenge: Challenge, stats: dict):
        """Post challenge results to the designated channel."""
        if not settings.WEEKLY_CHALLENGE_CHANNEL_ID:
            return
        
        channel = self.bot.get_channel(settings.WEEKLY_CHALLENGE_CHANNEL_ID)
        if not channel:
            return
        
        embed = create_embed(
            f"🏁 Challenge Results - {challenge.title}",
            f"Week {challenge.week_number}/{challenge.year} has concluded!",
            discord.Color.gold()
        )
        
        embed.add_field(
            name="📊 Final Statistics",
            value=(
                f"**Total Participants:** {stats['total_submissions']}\n"
                f"**Successful Submissions:** {stats['approved_submissions']}\n"
                f"**Success Rate:** {stats['approval_rate']:.1f}%\n"
                f"**Average Score:** {stats['average_score']:.1f}/{challenge.max_points}"
            ),
            inline=True
        )
        
        embed.add_field(
            name="🎯 Challenge Details",
            value=(
                f"**Difficulty:** {challenge.difficulty_level.title()}\n"
                f"**Max Points:** {challenge.max_points}\n"
                f"**Duration:** {challenge.week_number} week"
            ),
            inline=True
        )
        
        embed.add_field(
            name="🏆 What's Next?",
            value=(
                "• Points have been awarded to successful submissions\n"
                "• Check your rank progress with `/rank`\n"
                "• Stay tuned for next week's challenge!"
            ),
            inline=False
        )
        
        embed.set_footer(text="Thanks to everyone who participated! 🎉")
        
        try:
            message = await channel.send(embed=embed)
            
            # Update challenge with results message ID
            async with get_session() as session:
                from sqlalchemy import update
                stmt = (
                    update(Challenge)
                    .where(Challenge.id == challenge.id)
                    .values(results_message_id=message.id)
                )
                await session.execute(stmt)
                await session.commit()
                
        except Exception as e:
            logger.error(f"Failed to post challenge results: {e}")
    
    async def auto_end_expired_challenges(self):
        """Auto-end challenges that have expired."""
        async with get_session() as session:
            now = datetime.now(timezone.utc)
            
            # Find active challenges that have expired
            expired_challenges = await session.execute(
                select(Challenge).where(
                    and_(
                        Challenge.is_active == True,
                        Challenge.end_date < now,
                        Challenge.is_completed == False
                    )
                )
            )
            
            for challenge in expired_challenges.scalars():
                try:
                    logger.info(f"Auto-ending expired challenge: {challenge.title}")
                    
                    # End the challenge
                    await self.challenge_service.end_challenge(session, challenge.id)
                    
                    # Get final stats and post results
                    stats = await self.challenge_service.get_challenge_stats(session, challenge.id)
                    await self._post_challenge_results(challenge, stats)
                    
                    logger.info(f"Successfully auto-ended challenge: {challenge.title}")
                    
                except Exception as e:
                    logger.error(f"Failed to auto-end challenge {challenge.id}: {e}")
    
    async def _post_challenge_announcement(self, challenge: Challenge):
        """Post challenge announcement to the designated channel."""
        if not settings.WEEKLY_CHALLENGE_CHANNEL_ID:
            return
        
        channel = self.bot.get_channel(settings.WEEKLY_CHALLENGE_CHANNEL_ID)
        if not channel:
            return
        
        embed = create_embed(
            f"🎯 Week {challenge.week_number} Challenge: {challenge.title}",
            challenge.description,
            discord.Color.gold()
        )
        
        embed.add_field(
            name="📊 Challenge Info",
            value=(
                f"**Difficulty:** {challenge.difficulty_level.title()}\n"
                f"**Max Points:** {challenge.max_points}\n"
                f"**Deadline:** <t:{int(challenge.end_date.timestamp())}:F>"
            ),
            inline=True
        )
        
        embed.add_field(
            name="📝 How to Participate",
            value=(
                "1. Create a GitHub repository with your solution\n"
                "2. Use `/challenge submit <github_link>`\n"
                "3. Wait for mentor review and feedback"
            ),
            inline=True
        )
        
        embed.add_field(
            name="🏆 Rewards",
            value=(
                f"• **{challenge.max_points}** points for perfect solution\n"
                "• Rank progression opportunities\n"
                "• Recognition in leaderboard"
            ),
            inline=False
        )
        
        embed.set_footer(text="Good luck, and happy coding! 🚀")
        
        try:
            message = await channel.send("@everyone", embed=embed)
            await message.pin()
            
            # Update challenge with announcement message ID
            async with get_session() as session:
                await self.challenge_service.update_announcement_message(
                    session, challenge.id, message.id
                )
                
        except Exception as e:
            logger.error(f"Failed to post challenge announcement: {e}")

async def setup(bot):
    """Setup function for loading the cog."""
    await bot.add_cog(ChallengesCog(bot))
