"""
Feedback System Cog
Handles mentor feedback, reviews, and peer evaluations.
"""

import logging
from datetime import datetime, timezone
from typing import Optional, List

import discord
from discord.ext import commands
from discord import app_commands
from sqlalchemy import select, desc, and_, func

from config.database import get_session
from database.models import Feedback, User, Submission, Challenge, SubmissionStatus
from utils.decorators import is_registered_user, is_mentor_or_lead
from utils.helpers import create_embed

logger = logging.getLogger(__name__)

class FeedbackCog(commands.Cog):
    """Feedback system commands and functionality."""
    
    def __init__(self, bot):
        self.bot = bot
    
    @app_commands.command(name="feedback", description="Feedback management commands")
    @app_commands.describe(
        action="Action to perform",
        user="User to give feedback to or view feedback for",
        comment="Feedback comment",
        rating="Rating from 1-5 (optional)",
        feedback_type="Type of feedback",
        is_public="Make feedback public (default: private)"
    )
    @app_commands.choices(action=[
        app_commands.Choice(name="give", value="give"),
        app_commands.Choice(name="view", value="view"),
        app_commands.Choice(name="my-given", value="my-given"),
        app_commands.Choice(name="my-received", value="my-received")
    ])
    @app_commands.choices(feedback_type=[
        app_commands.Choice(name="Code Review", value="code_review"),
        app_commands.Choice(name="General", value="general"),
        app_commands.Choice(name="Improvement", value="improvement"),
        app_commands.Choice(name="Mentoring", value="mentoring")
    ])
    @is_registered_user()
    async def feedback_command(
        self,
        interaction: discord.Interaction,
        action: str,
        user: Optional[discord.Member] = None,
        comment: Optional[str] = None,
        rating: Optional[int] = None,
        feedback_type: Optional[str] = "general",
        is_public: Optional[bool] = False
    ):
        """Main feedback command with subcommands."""
        
        if action == "give":
            await self._handle_give_feedback(
                interaction, user, comment, rating, feedback_type, is_public
            )
        elif action == "view":
            await self._handle_view_feedback(interaction, user)
        elif action == "my-given":
            await self._handle_my_given_feedback(interaction)
        elif action == "my-received":
            await self._handle_my_received_feedback(interaction)
    
    async def _handle_give_feedback(
        self,
        interaction: discord.Interaction,
        target_user: Optional[discord.Member],
        comment: Optional[str],
        rating: Optional[int],
        feedback_type: str,
        is_public: bool
    ):
        """Handle giving feedback to another user."""
        
        if not target_user:
            embed = create_embed(
                "Missing User",
                "Please specify which user you want to give feedback to.",
                discord.Color.red()
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return
        
        if not comment:
            embed = create_embed(
                "Missing Comment",
                "Please provide a feedback comment.",
                discord.Color.red()
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return
        
        if target_user.id == interaction.user.id:
            embed = create_embed(
                "Invalid Target",
                "You cannot give feedback to yourself.",
                discord.Color.red()
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return
        
        if rating and (rating < 1 or rating > 5):
            embed = create_embed(
                "Invalid Rating",
                "Rating must be between 1 and 5.",
                discord.Color.red()
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return
        
        async with get_session() as session:
            try:
                # Get both users from database
                reviewer_result = await session.execute(
                    select(User).where(User.user_id == interaction.user.id)
                )
                reviewer = reviewer_result.scalar_one_or_none()
                
                target_result = await session.execute(
                    select(User).where(User.user_id == target_user.id)
                )
                target = target_result.scalar_one_or_none()
                
                if not reviewer or not target:
                    embed = create_embed(
                        "User Not Found",
                        "One or both users are not registered in the system.",
                        discord.Color.red()
                    )
                    await interaction.response.send_message(embed=embed, ephemeral=True)
                    return
                
                # Create feedback record
                feedback = Feedback(
                    user_id=target.id,
                    reviewer_id=reviewer.id,
                    feedback_type=feedback_type,
                    content=comment,
                    rating=rating,
                    is_public=is_public
                )
                
                session.add(feedback)
                await session.commit()
                await session.refresh(feedback)
                
                # Create success embed
                embed = create_embed(
                    "✅ Feedback Submitted",
                    f"Your feedback has been given to {target_user.display_name}!",
                    discord.Color.green()
                )
                
                embed.add_field(
                    name="📝 Feedback Details",
                    value=(
                        f"**Type:** {feedback_type.replace('_', ' ').title()}\n"
                        f"**Rating:** {f'{rating}/5 ⭐' if rating else 'No rating'}\n"
                        f"**Visibility:** {'Public' if is_public else 'Private'}\n"
                        f"**Comment:** {comment[:200]}{'...' if len(comment) > 200 else ''}"
                    ),
                    inline=False
                )
                
                await interaction.response.send_message(embed=embed, ephemeral=True)
                
                # Send notification to target user
                await self._send_feedback_notification(target_user, interaction.user, feedback)
                
                logger.info(f"Feedback given by {interaction.user} to {target_user}: {feedback_type}")
                
            except Exception as e:
                logger.error(f"Failed to submit feedback: {e}")
                embed = create_embed(
                    "Error",
                    "Failed to submit feedback. Please try again.",
                    discord.Color.red()
                )
                await interaction.response.send_message(embed=embed, ephemeral=True)
    
    async def _handle_view_feedback(
        self,
        interaction: discord.Interaction,
        target_user: Optional[discord.Member]
    ):
        """Handle viewing feedback for a user."""
        
        user_to_view = target_user if target_user else interaction.user
        
        async with get_session() as session:
            # Get feedback for the target user
            feedback_query = (
                select(Feedback)
                .join(User, Feedback.user_id == User.id)
                .where(User.user_id == user_to_view.id)
            )
            
            # If viewing another user's feedback, only show public feedback
            # unless the viewer is a mentor
            if target_user and target_user != interaction.user:
                # Check if viewer is mentor (simplified check - you might want to use proper role checking)
                viewer_result = await session.execute(
                    select(User).where(User.user_id == interaction.user.id)
                )
                viewer = viewer_result.scalar_one_or_none()
                
                # For now, assume mentors can view all feedback
                # In a real implementation, you'd check roles here
                is_mentor = False  # This should check actual mentor status
                
                if not is_mentor:
                    feedback_query = feedback_query.where(Feedback.is_public == True)
            
            feedback_query = feedback_query.order_by(desc(Feedback.created_at)).limit(10)
            
            result = await session.execute(feedback_query)
            feedback_list = result.scalars().all()
            
            if not feedback_list:
                message = "No feedback found"
                if target_user and target_user != interaction.user:
                    message += f" for {target_user.display_name}"
                message += "."
                
                embed = create_embed(
                    "No Feedback",
                    message,
                    discord.Color.orange()
                )
                await interaction.response.send_message(
                    embed=embed,
                    ephemeral=(target_user != interaction.user)
                )
                return
            
            # Create feedback display
            embed = create_embed(
                f"📝 Feedback for {user_to_view.display_name}",
                f"Showing {len(feedback_list)} recent feedback{'s' if len(feedback_list) != 1 else ''}",
                discord.Color.blue()
            )
            
            # Calculate average rating
            ratings = [fb.rating for fb in feedback_list if fb.rating]
            avg_rating = sum(ratings) / len(ratings) if ratings else None
            
            embed.add_field(
                name="📊 Summary",
                value=(
                    f"**Total Feedback:** {len(feedback_list)}\n"
                    f"**Average Rating:** {f'{avg_rating:.1f}/5 ⭐' if avg_rating else 'No ratings'}\n"
                    f"**Public Feedback:** {sum(1 for fb in feedback_list if fb.is_public)}"
                ),
                inline=True
            )
            
            # Show recent feedback
            feedback_text = ""
            for i, feedback in enumerate(feedback_list[:5], 1):
                # Get reviewer info
                reviewer_result = await session.execute(
                    select(User).where(User.id == feedback.reviewer_id)
                )
                reviewer = reviewer_result.scalar_one_or_none()
                reviewer_name = reviewer.display_name or reviewer.username if reviewer else "Unknown"
                
                feedback_text += (
                    f"**{i}. {feedback.feedback_type.replace('_', ' ').title()}** "
                    f"{'🔒' if not feedback.is_public else '🔓'}\n"
                    f"   From: {reviewer_name} • "
                    f"{f'{feedback.rating}/5 ⭐' if feedback.rating else 'No rating'} • "
                    f"<t:{int(feedback.created_at.timestamp())}:R>\n"
                    f"   *{feedback.content[:100]}{'...' if len(feedback.content) > 100 else ''}*\n\n"
                )
            
            if feedback_text:
                embed.add_field(
                    name="💬 Recent Feedback",
                    value=feedback_text.strip(),
                    inline=False
                )
            
            embed.set_footer(text="Use /feedback give <user> <comment> to give feedback!")
            
            await interaction.response.send_message(
                embed=embed,
                ephemeral=(target_user != interaction.user)
            )
    
    async def _handle_my_given_feedback(self, interaction: discord.Interaction):
        """Handle viewing feedback given by the user."""
        
        async with get_session() as session:
            # Get feedback given by this user
            feedback_result = await session.execute(
                select(Feedback)
                .join(User, Feedback.reviewer_id == User.id)
                .where(User.user_id == interaction.user.id)
                .order_by(desc(Feedback.created_at))
                .limit(10)
            )
            
            feedback_list = feedback_result.scalars().all()
            
            if not feedback_list:
                embed = create_embed(
                    "No Feedback Given",
                    "You haven't given any feedback yet. Use `/feedback give` to start mentoring others!",
                    discord.Color.orange()
                )
                await interaction.response.send_message(embed=embed, ephemeral=True)
                return
            
            embed = create_embed(
                "📤 Feedback You've Given",
                f"Your last {len(feedback_list)} feedback submissions",
                discord.Color.green()
            )
            
            # Show given feedback
            feedback_text = ""
            for i, feedback in enumerate(feedback_list, 1):
                # Get recipient info
                recipient_result = await session.execute(
                    select(User).where(User.id == feedback.user_id)
                )
                recipient = recipient_result.scalar_one_or_none()
                recipient_name = recipient.display_name or recipient.username if recipient else "Unknown"
                
                feedback_text += (
                    f"**{i}. To {recipient_name}** "
                    f"({'Public' if feedback.is_public else 'Private'})\n"
                    f"   {feedback.feedback_type.replace('_', ' ').title()} • "
                    f"{f'{feedback.rating}/5 ⭐' if feedback.rating else 'No rating'} • "
                    f"<t:{int(feedback.created_at.timestamp())}:R>\n"
                    f"   *{feedback.content[:80]}{'...' if len(feedback.content) > 80 else ''}*\n\n"
                )
            
            embed.add_field(
                name="💌 Your Feedback History",
                value=feedback_text.strip(),
                inline=False
            )
            
            # Add stats
            total_given = len(feedback_list)
            public_count = sum(1 for fb in feedback_list if fb.is_public)
            ratings_given = [fb.rating for fb in feedback_list if fb.rating]
            avg_rating_given = sum(ratings_given) / len(ratings_given) if ratings_given else None
            
            embed.add_field(
                name="📊 Your Stats",
                value=(
                    f"**Total Given:** {total_given}\n"
                    f"**Public Feedback:** {public_count}\n"
                    f"**Average Rating Given:** {f'{avg_rating_given:.1f}/5' if avg_rating_given else 'N/A'}"
                ),
                inline=True
            )
            
            await interaction.response.send_message(embed=embed, ephemeral=True)
    
    async def _handle_my_received_feedback(self, interaction: discord.Interaction):
        """Handle viewing feedback received by the user."""
        
        async with get_session() as session:
            # Get feedback received by this user
            feedback_result = await session.execute(
                select(Feedback)
                .join(User, Feedback.user_id == User.id)
                .where(User.user_id == interaction.user.id)
                .order_by(desc(Feedback.created_at))
                .limit(10)
            )
            
            feedback_list = feedback_result.scalars().all()
            
            if not feedback_list:
                embed = create_embed(
                    "No Feedback Received",
                    "You haven't received any feedback yet. Keep participating to get reviews from mentors!",
                    discord.Color.orange()
                )
                await interaction.response.send_message(embed=embed, ephemeral=True)
                return
            
            embed = create_embed(
                "📥 Feedback You've Received",
                f"Your last {len(feedback_list)} feedback items",
                discord.Color.blue()
            )
            
            # Calculate stats
            ratings = [fb.rating for fb in feedback_list if fb.rating]
            avg_rating = sum(ratings) / len(ratings) if ratings else None
            public_count = sum(1 for fb in feedback_list if fb.is_public)
            
            embed.add_field(
                name="📊 Feedback Summary",
                value=(
                    f"**Total Received:** {len(feedback_list)}\n"
                    f"**Average Rating:** {f'{avg_rating:.1f}/5 ⭐' if avg_rating else 'No ratings'}\n"
                    f"**Public Feedback:** {public_count}"
                ),
                inline=True
            )
            
            # Show received feedback
            feedback_text = ""
            for i, feedback in enumerate(feedback_list, 1):
                # Get reviewer info
                reviewer_result = await session.execute(
                    select(User).where(User.id == feedback.reviewer_id)
                )
                reviewer = reviewer_result.scalar_one_or_none()
                reviewer_name = reviewer.display_name or reviewer.username if reviewer else "Anonymous"
                
                feedback_text += (
                    f"**{i}. {feedback.feedback_type.replace('_', ' ').title()}** "
                    f"({'Public' if feedback.is_public else 'Private'})\n"
                    f"   From: {reviewer_name} • "
                    f"{f'{feedback.rating}/5 ⭐' if feedback.rating else 'No rating'} • "
                    f"<t:{int(feedback.created_at.timestamp())}:R>\n"
                    f"   *{feedback.content[:100]}{'...' if len(feedback.content) > 100 else ''}*\n\n"
                )
            
            if feedback_text:
                embed.add_field(
                    name="💬 Your Received Feedback",
                    value=feedback_text.strip(),
                    inline=False
                )
            
            embed.set_footer(text="Keep participating to receive more feedback!")
            
            await interaction.response.send_message(embed=embed, ephemeral=True)
    
    @app_commands.command(name="feedback-stats", description="View community feedback statistics")
    async def feedback_stats(self, interaction: discord.Interaction):
        """View overall feedback statistics for the community."""
        
        async with get_session() as session:
            try:
                # Get overall stats
                total_feedback = await session.execute(select(func.count(Feedback.id)))
                total_count = total_feedback.scalar() or 0
                
                public_feedback = await session.execute(
                    select(func.count(Feedback.id)).where(Feedback.is_public == True)
                )
                public_count = public_feedback.scalar() or 0
                
                rated_feedback = await session.execute(
                    select(func.avg(Feedback.rating)).where(Feedback.rating.isnot(None))
                )
                avg_rating = rated_feedback.scalar() or 0
                
                # Get top feedback givers
                top_givers = await session.execute(
                    select(
                        User.username,
                        User.display_name,
                        func.count(Feedback.id).label('feedback_count')
                    )
                    .join(Feedback, User.id == Feedback.reviewer_id)
                    .group_by(User.id, User.username, User.display_name)
                    .order_by(desc('feedback_count'))
                    .limit(5)
                )
                
                top_givers_list = top_givers.all()
                
                embed = create_embed(
                    "📊 Community Feedback Statistics",
                    "Overview of feedback activity in our community",
                    discord.Color.gold()
                )
                
                embed.add_field(
                    name="📈 Overall Stats",
                    value=(
                        f"**Total Feedback:** {total_count}\n"
                        f"**Public Feedback:** {public_count}\n"
                        f"**Average Rating:** {avg_rating:.1f}/5 ⭐\n"
                        f"**Privacy Rate:** {(total_count - public_count) / total_count * 100:.1f}% private"
                        if total_count > 0 else "No data yet"
                    ),
                    inline=True
                )
                
                if top_givers_list:
                    givers_text = ""
                    for i, (username, display_name, count) in enumerate(top_givers_list, 1):
                        name = display_name or username
                        givers_text += f"{i}. **{name}** - {count} feedback\n"
                    
                    embed.add_field(
                        name="🏆 Top Feedback Givers",
                        value=givers_text.strip(),
                        inline=True
                    )
                
                embed.set_footer(text="Help grow our community by giving constructive feedback!")
                
                await interaction.response.send_message(embed=embed)
                
            except Exception as e:
                logger.error(f"Failed to get feedback stats: {e}")
                embed = create_embed(
                    "Error",
                    "Failed to retrieve feedback statistics.",
                    discord.Color.red()
                )
                await interaction.response.send_message(embed=embed, ephemeral=True)
    
    async def _send_feedback_notification(
        self,
        target_user: discord.Member,
        reviewer: discord.Member,
        feedback: Feedback
    ):
        """Send notification about new feedback."""
        try:
            embed = discord.Embed(
                title="📝 New Feedback Received!",
                description=f"You've received feedback from {reviewer.display_name}",
                color=discord.Color.blue()
            )
            
            embed.add_field(
                name="📋 Feedback Type",
                value=feedback.feedback_type.replace('_', ' ').title(),
                inline=True
            )
            
            if feedback.rating:
                embed.add_field(
                    name="⭐ Rating",
                    value=f"{feedback.rating}/5",
                    inline=True
                )
            
            embed.add_field(
                name="👁️ Visibility",
                value="Public" if feedback.is_public else "Private",
                inline=True
            )
            
            embed.add_field(
                name="💬 Comment",
                value=feedback.content[:500] + ("..." if len(feedback.content) > 500 else ""),
                inline=False
            )
            
            embed.set_footer(text="Use /feedback my-received to see all your feedback!")
            
            await target_user.send(embed=embed)
            
        except discord.Forbidden:
            logger.info(f"Could not send feedback notification to {target_user.id} (DMs disabled)")
        except Exception as e:
            logger.error(f"Failed to send feedback notification: {e}")

async def setup(bot):
    """Setup function for loading the cog."""
    await bot.add_cog(FeedbackCog(bot))
