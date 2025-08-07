"""
Enhanced Moderation Cog
Advanced moderation with infractions, warnings, and automated enforcement.
"""

import logging
from datetime import datetime, timezone, timedelta
from typing import Optional, List

import discord
from discord.ext import commands
from discord import app_commands
from sqlalchemy import select, desc, and_, func

from config.database import get_session
from database.models import Infraction, User
from utils.decorators import is_mentor_or_lead, is_moderator
from utils.helpers import create_embed

logger = logging.getLogger(__name__)

class ModerationCog(commands.Cog):
    """Enhanced moderation and community management."""
    
    def __init__(self, bot):
        self.bot = bot
        self.spam_tracker = {}  # Track message frequency per user
        self.warning_thresholds = {
            "low": 3,      # 3 low warnings = temp mute
            "medium": 2,   # 2 medium warnings = temp mute
            "high": 1,     # 1 high warning = temp mute
            "critical": 0  # Critical = immediate ban
        }
    
    @app_commands.command(name="warn", description="Issue a warning to a user")
    @app_commands.describe(
        user="User to warn",
        reason="Reason for the warning",
        severity="Severity level of the infraction"
    )
    @app_commands.choices(severity=[
        app_commands.Choice(name="Low", value="low"),
        app_commands.Choice(name="Medium", value="medium"),
        app_commands.Choice(name="High", value="high"),
        app_commands.Choice(name="Critical", value="critical")
    ])
    @is_moderator()
    async def warn_user(
        self,
        interaction: discord.Interaction,
        user: discord.Member,
        reason: str,
        severity: str = "low"
    ):
        """Issue a warning to a user."""
        
        if user.id == interaction.user.id:
            embed = create_embed(
                "Invalid Action",
                "You cannot warn yourself.",
                discord.Color.red()
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return
        
        if user.bot:
            embed = create_embed(
                "Invalid Target",
                "You cannot warn bots.",
                discord.Color.red()
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return
        
        async with get_session() as session:
            try:
                # Get both users from database
                moderator_result = await session.execute(
                    select(User).where(User.user_id == interaction.user.id)
                )
                moderator = moderator_result.scalar_one_or_none()
                
                target_result = await session.execute(
                    select(User).where(User.user_id == user.id)
                )
                target = target_result.scalar_one_or_none()
                
                if not moderator:
                    embed = create_embed(
                        "Moderator Not Found",
                        "Your account is not registered in the system.",
                        discord.Color.red()
                    )
                    await interaction.response.send_message(embed=embed, ephemeral=True)
                    return
                
                # Create target user if they don't exist
                if not target:
                    target = User(
                        user_id=user.id,
                        username=user.name,
                        display_name=user.display_name,
                        department="UNKNOWN"  # Will need to be updated
                    )
                    session.add(target)
                    await session.flush()
                
                # Create infraction record
                infraction = Infraction(
                    user_id=target.id,
                    moderator_id=moderator.id,
                    infraction_type="warning",
                    reason=reason,
                    severity=severity,
                    action_taken=f"Warning issued - {severity} severity"
                )
                
                session.add(infraction)
                await session.commit()
                await session.refresh(infraction)
                
                # Check if additional action is needed based on warning count
                total_warnings = await self._get_active_warning_count(session, target.id)
                action_needed = await self._check_escalation_needed(session, target.id, severity)
                
                embed = create_embed(
                    "⚠️ Warning Issued",
                    f"Warning issued to {user.display_name}",
                    discord.Color.orange()
                )
                
                embed.add_field(
                    name="📋 Warning Details",
                    value=(
                        f"**User:** {user.display_name} ({user.mention})\n"
                        f"**Reason:** {reason}\n"
                        f"**Severity:** {severity.title()}\n"
                        f"**Total Warnings:** {total_warnings + 1}"
                    ),
                    inline=False
                )
                
                if action_needed:
                    # Take escalation action
                    escalation_action = await self._handle_escalation(session, user, target, severity, total_warnings + 1)
                    embed.add_field(
                        name="🚨 Escalation Action",
                        value=escalation_action,
                        inline=False
                    )
                
                embed.set_footer(text=f"Infraction ID: {infraction.id}")
                
                await interaction.response.send_message(embed=embed)
                
                # Send DM to warned user
                await self._send_warning_dm(user, infraction, moderator)
                
                logger.info(f"Warning issued by {interaction.user} to {user}: {reason} ({severity})")
                
            except Exception as e:
                logger.error(f"Failed to issue warning: {e}")
                embed = create_embed(
                    "Error",
                    "Failed to issue warning. Please try again.",
                    discord.Color.red()
                )
                await interaction.response.send_message(embed=embed, ephemeral=True)
    
    @app_commands.command(name="mute", description="Temporarily mute a user")
    @app_commands.describe(
        user="User to mute",
        duration="Duration in minutes",
        reason="Reason for the mute"
    )
    @is_moderator()
    async def mute_user(
        self,
        interaction: discord.Interaction,
        user: discord.Member,
        duration: int,
        reason: str
    ):
        """Temporarily mute a user."""
        
        if duration <= 0 or duration > 10080:  # Max 1 week
            embed = create_embed(
                "Invalid Duration",
                "Duration must be between 1 and 10080 minutes (1 week).",
                discord.Color.red()
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return
        
        try:
            # Apply timeout
            timeout_until = discord.utils.utcnow() + timedelta(minutes=duration)
            await user.timeout(timeout_until, reason=reason)
            
            # Record infraction
            async with get_session() as session:
                moderator_result = await session.execute(
                    select(User).where(User.user_id == interaction.user.id)
                )
                moderator = moderator_result.scalar_one_or_none()
                
                target_result = await session.execute(
                    select(User).where(User.user_id == user.id)
                )
                target = target_result.scalar_one_or_none()
                
                if moderator and target:
                    infraction = Infraction(
                        user_id=target.id,
                        moderator_id=moderator.id,
                        infraction_type="mute",
                        reason=reason,
                        severity="medium",
                        action_taken=f"Temporary mute for {duration} minutes",
                        duration=duration,
                        expires_at=datetime.now(timezone.utc) + timedelta(minutes=duration)
                    )
                    
                    session.add(infraction)
                    await session.commit()
            
            embed = create_embed(
                "🔇 User Muted",
                f"{user.display_name} has been muted for {duration} minutes.",
                discord.Color.red()
            )
            
            embed.add_field(
                name="Details",
                value=(
                    f"**User:** {user.mention}\n"
                    f"**Duration:** {duration} minutes\n"
                    f"**Reason:** {reason}\n"
                    f"**Expires:** <t:{int(timeout_until.timestamp())}:R>"
                ),
                inline=False
            )
            
            await interaction.response.send_message(embed=embed)
            
            # Send DM to muted user
            try:
                dm_embed = create_embed(
                    "🔇 You've Been Muted",
                    f"You have been temporarily muted in {interaction.guild.name}.",
                    discord.Color.red()
                )
                
                dm_embed.add_field(
                    name="Details",
                    value=(
                        f"**Duration:** {duration} minutes\n"
                        f"**Reason:** {reason}\n"
                        f"**Expires:** <t:{int(timeout_until.timestamp())}:R>"
                    ),
                    inline=False
                )
                
                await user.send(embed=dm_embed)
            except discord.Forbidden:
                pass
            
            logger.info(f"User {user} muted by {interaction.user} for {duration} minutes: {reason}")
            
        except discord.Forbidden:
            embed = create_embed(
                "Permission Error",
                "I don't have permission to mute this user.",
                discord.Color.red()
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
        except Exception as e:
            logger.error(f"Failed to mute user: {e}")
            embed = create_embed(
                "Error",
                "Failed to mute user. Please try again.",
                discord.Color.red()
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
    
    @app_commands.command(name="infractions", description="View user's infraction history")
    @app_commands.describe(user="User to check infractions for")
    @is_moderator()
    async def view_infractions(
        self,
        interaction: discord.Interaction,
        user: discord.Member
    ):
        """View a user's infraction history."""
        
        async with get_session() as session:
            try:
                # Get user from database
                target_result = await session.execute(
                    select(User).where(User.user_id == user.id)
                )
                target = target_result.scalar_one_or_none()
                
                if not target:
                    embed = create_embed(
                        "User Not Found",
                        f"{user.display_name} is not registered in the system.",
                        discord.Color.orange()
                    )
                    await interaction.response.send_message(embed=embed, ephemeral=True)
                    return
                
                # Get infractions
                infractions_result = await session.execute(
                    select(Infraction)
                    .where(Infraction.user_id == target.id)
                    .order_by(desc(Infraction.created_at))
                    .limit(15)
                )
                
                infractions = infractions_result.scalars().all()
                
                if not infractions:
                    embed = create_embed(
                        "Clean Record",
                        f"{user.display_name} has no infractions on record.",
                        discord.Color.green()
                    )
                    await interaction.response.send_message(embed=embed, ephemeral=True)
                    return
                
                # Create infraction display
                embed = create_embed(
                    f"📋 Infractions - {user.display_name}",
                    f"Showing {len(infractions)} recent infractions",
                    discord.Color.red()
                )
                
                # Calculate stats
                active_count = sum(1 for inf in infractions if inf.is_active)
                warning_count = sum(1 for inf in infractions if inf.infraction_type == "warning")
                mute_count = sum(1 for inf in infractions if inf.infraction_type == "mute")
                
                embed.add_field(
                    name="📊 Summary",
                    value=(
                        f"**Total Infractions:** {len(infractions)}\n"
                        f"**Active:** {active_count}\n"
                        f"**Warnings:** {warning_count}\n"
                        f"**Mutes:** {mute_count}"
                    ),
                    inline=True
                )
                
                # Show recent infractions
                infractions_text = ""
                for i, infraction in enumerate(infractions[:10], 1):
                    status = "🔴" if infraction.is_active else "⚪"
                    
                    infractions_text += (
                        f"**{i}. {status} {infraction.infraction_type.title()}** "
                        f"({infraction.severity})\n"
                        f"   {infraction.reason[:60]}{'...' if len(infraction.reason) > 60 else ''}\n"
                        f"   <t:{int(infraction.created_at.timestamp())}:R>\n\n"
                    )
                
                if infractions_text:
                    embed.add_field(
                        name="📝 Recent Infractions",
                        value=infractions_text.strip(),
                        inline=False
                    )
                
                embed.set_footer(text=f"User ID: {user.id}")
                
                await interaction.response.send_message(embed=embed, ephemeral=True)
                
            except Exception as e:
                logger.error(f"Failed to view infractions: {e}")
                embed = create_embed(
                    "Error",
                    "Failed to retrieve infractions. Please try again.",
                    discord.Color.red()
                )
                await interaction.response.send_message(embed=embed, ephemeral=True)
    
    @commands.Cog.listener()
    async def on_message(self, message):
        """Monitor messages for moderation."""
        if message.author.bot:
            return
        
        # Enhanced spam detection
        if await self._check_enhanced_spam(message):
            await self._handle_spam_with_infraction(message)
            return
        
        # Content filtering
        if await self._check_inappropriate_content(message):
            await self._handle_inappropriate_content_with_infraction(message)
            return
        
        # Track message frequency for spam detection
        await self._track_message_frequency(message)
    
    async def _check_enhanced_spam(self, message) -> bool:
        """Enhanced spam detection."""
        content = message.content.lower()
        
        # Check for excessive links
        if content.count('http') > 5:
            return True
        
        # Check for excessive caps
        if len(message.content) > 20 and sum(1 for c in message.content if c.isupper()) / len(message.content) > 0.7:
            return True
        
        # Check for repeated characters
        if any(char * 10 in content for char in 'abcdefghijklmnopqrstuvwxyz'):
            return True
        
        # Check message frequency
        user_id = message.author.id
        now = datetime.now(timezone.utc)
        
        if user_id not in self.spam_tracker:
            self.spam_tracker[user_id] = []
        
        # Clean old messages (older than 30 seconds)
        self.spam_tracker[user_id] = [
            timestamp for timestamp in self.spam_tracker[user_id]
            if (now - timestamp).total_seconds() < 30
        ]
        
        # Check if user sent too many messages recently
        if len(self.spam_tracker[user_id]) >= 8:  # 8 messages in 30 seconds
            return True
        
        return False
    
    async def _check_inappropriate_content(self, message) -> bool:
        """Enhanced inappropriate content detection."""
        content = message.content.lower()
        
        # Expanded inappropriate words list (placeholder)
        inappropriate_words = [
            'spam', 'scam', 'hack', 'cheat',  # Basic terms
            # Add more comprehensive filtering as needed
        ]
        
        # Check for inappropriate words
        for word in inappropriate_words:
            if word in content:
                return True
        
        # Check for excessive mentions
        if len(message.mentions) > 5:
            return True
        
        # Check for role ping abuse
        if len(message.role_mentions) > 2:
            return True
        
        return False
    
    async def _handle_spam_with_infraction(self, message):
        """Handle spam with infraction recording."""
        try:
            await message.delete()
            
            # Record infraction
            async with get_session() as session:
                target_result = await session.execute(
                    select(User).where(User.user_id == message.author.id)
                )
                target = target_result.scalar_one_or_none()
                
                if target:
                    infraction = Infraction(
                        user_id=target.id,
                        moderator_id=target.id,  # Auto-moderation
                        infraction_type="auto_warning",
                        reason="Automatic spam detection",
                        severity="low",
                        action_taken="Message deleted, warning issued",
                        message_id=message.id,
                        channel_id=message.channel.id
                    )
                    
                    session.add(infraction)
                    await session.commit()
            
            embed = create_embed(
                "⚠️ Message Removed",
                "Your message was removed for spam detection. Repeated violations may result in temporary mute.",
                discord.Color.orange()
            )
            
            await message.author.send(embed=embed)
            logger.info(f"Spam message removed from {message.author}")
            
        except discord.Forbidden:
            pass
        except Exception as e:
            logger.error(f"Error handling spam: {e}")
    
    async def _handle_inappropriate_content_with_infraction(self, message):
        """Handle inappropriate content with infraction recording."""
        try:
            await message.delete()
            
            # Record infraction
            async with get_session() as session:
                target_result = await session.execute(
                    select(User).where(User.user_id == message.author.id)
                )
                target = target_result.scalar_one_or_none()
                
                if target:
                    infraction = Infraction(
                        user_id=target.id,
                        moderator_id=target.id,  # Auto-moderation
                        infraction_type="auto_warning",
                        reason="Inappropriate content detected",
                        severity="medium",
                        action_taken="Message deleted, warning issued",
                        message_id=message.id,
                        channel_id=message.channel.id
                    )
                    
                    session.add(infraction)
                    await session.commit()
            
            embed = create_embed(
                "❌ Content Filtered",
                "Your message contained inappropriate content and was removed. Please keep discussions respectful.",
                discord.Color.red()
            )
            
            await message.author.send(embed=embed)
            logger.info(f"Inappropriate content removed from {message.author}")
            
        except discord.Forbidden:
            pass
        except Exception as e:
            logger.error(f"Error handling inappropriate content: {e}")
    
    async def _track_message_frequency(self, message):
        """Track message frequency for spam detection."""
        user_id = message.author.id
        now = datetime.now(timezone.utc)
        
        if user_id not in self.spam_tracker:
            self.spam_tracker[user_id] = []
        
        self.spam_tracker[user_id].append(now)
    
    async def _get_active_warning_count(self, session, user_id: int) -> int:
        """Get count of active warnings for a user."""
        result = await session.execute(
            select(func.count(Infraction.id))
            .where(
                and_(
                    Infraction.user_id == user_id,
                    Infraction.infraction_type.in_(["warning", "auto_warning"]),
                    Infraction.is_active == True
                )
            )
        )
        
        return result.scalar() or 0
    
    async def _check_escalation_needed(self, session, user_id: int, severity: str) -> bool:
        """Check if escalation action is needed based on warnings."""
        warning_count = await self._get_active_warning_count(session, user_id)
        threshold = self.warning_thresholds.get(severity, 3)
        
        return warning_count >= threshold
    
    async def _handle_escalation(self, session, discord_user: discord.Member, db_user: User, severity: str, warning_count: int) -> str:
        """Handle escalation action based on warning count and severity."""
        
        if severity == "critical":
            # Immediate ban for critical infractions
            try:
                await discord_user.ban(reason="Critical infraction - automatic ban", delete_message_days=1)
                return "❌ User banned immediately due to critical infraction"
            except discord.Forbidden:
                return "⚠️ Failed to ban user - insufficient permissions"
        
        elif warning_count >= self.warning_thresholds.get(severity, 3):
            # Temporary mute based on severity
            duration_map = {
                "low": 30,      # 30 minutes
                "medium": 120,  # 2 hours
                "high": 720     # 12 hours
            }
            
            duration = duration_map.get(severity, 60)
            
            try:
                timeout_until = discord.utils.utcnow() + timedelta(minutes=duration)
                await discord_user.timeout(timeout_until, reason=f"Automatic mute - {warning_count} {severity} warnings")
                
                # Record mute infraction
                mute_infraction = Infraction(
                    user_id=db_user.id,
                    moderator_id=db_user.id,  # Auto-moderation
                    infraction_type="auto_mute",
                    reason=f"Automatic escalation - {warning_count} {severity} warnings",
                    severity=severity,
                    action_taken=f"Temporary mute for {duration} minutes",
                    duration=duration,
                    expires_at=datetime.now(timezone.utc) + timedelta(minutes=duration)
                )
                
                session.add(mute_infraction)
                await session.commit()
                
                return f"🔇 User automatically muted for {duration} minutes"
                
            except discord.Forbidden:
                return "⚠️ Failed to mute user - insufficient permissions"
        
        return "No escalation needed"
    
    async def _send_warning_dm(self, user: discord.Member, infraction: Infraction, moderator: User):
        """Send warning DM to user."""
        try:
            embed = create_embed(
                "⚠️ Warning Issued",
                f"You have received a warning in {user.guild.name}.",
                discord.Color.orange()
            )
            
            embed.add_field(
                name="Warning Details",
                value=(
                    f"**Reason:** {infraction.reason}\n"
                    f"**Severity:** {infraction.severity.title()}\n"
                    f"**Issued by:** {moderator.display_name or moderator.username}"
                ),
                inline=False
            )
            
            embed.add_field(
                name="Important",
                value="Accumulating warnings may result in temporary mutes or other disciplinary actions. Please review the community guidelines.",
                inline=False
            )
            
            embed.set_footer(text=f"Infraction ID: {infraction.id}")
            
            await user.send(embed=embed)
            
        except discord.Forbidden:
            logger.info(f"Could not send warning DM to {user.id} (DMs disabled)")
        except Exception as e:
            logger.error(f"Failed to send warning DM: {e}")

async def setup(bot):
    """Setup function for loading the cog."""
    await bot.add_cog(ModerationCog(bot))
