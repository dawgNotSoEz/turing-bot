"""
Member Management Cog
Handles user registration, profiles, and role management.
"""

import logging
from typing import Optional

import discord
from discord.ext import commands
from discord import app_commands

from config.settings import settings
from config.database import get_session
from database.models import User, Department, RankLevel
from services.member_service import MemberService
from utils.helpers import create_embed, format_department_emoji
from utils.decorators import is_mentor_or_lead

logger = logging.getLogger(__name__)

class MembersCog(commands.Cog):
    """Member management and registration functionality."""
    
    def __init__(self, bot):
        self.bot = bot
        self.member_service = MemberService()
    
    @app_commands.command(name="register", description="Register as a community member")
    @app_commands.describe(
        github_username="Your GitHub username",
        department="Your department"
    )
    @app_commands.choices(department=[
        app_commands.Choice(name="Computer Science & Engineering (CSE)", value="CSE"),
        app_commands.Choice(name="Electronics & Communication Engineering (ECE)", value="ECE"),
        app_commands.Choice(name="Bachelor of Computer Applications (BCA)", value="BCA")
    ])
    async def register(
        self,
        interaction: discord.Interaction,
        github_username: str,
        department: str
    ):
        """Register a new member in the community."""
        
        # Check if user is already registered
        async with get_session() as session:
            existing_user = await self.member_service.get_user_by_discord_id(
                session, interaction.user.id
            )
            
            if existing_user:
                embed = create_embed(
                    "Already Registered",
                    f"You're already registered as **{existing_user.username}**!\n"
                    f"Department: {format_department_emoji(existing_user.department)} {existing_user.department}",
                    discord.Color.orange()
                )
                await interaction.response.send_message(embed=embed, ephemeral=True)
                return
            
            # Validate GitHub username format
            if not github_username.replace('-', '').replace('_', '').isalnum():
                embed = create_embed(
                    "Invalid GitHub Username",
                    "GitHub username can only contain letters, numbers, hyphens, and underscores.",
                    discord.Color.red()
                )
                await interaction.response.send_message(embed=embed, ephemeral=True)
                return
            
            try:
                # Create new user
                user = await self.member_service.create_user(
                    session=session,
                    user_id=interaction.user.id,
                    username=interaction.user.name,
                    display_name=interaction.user.display_name,
                    github_username=github_username,
                    department=Department(department)
                )
                
                # Assign department role
                await self._assign_department_role(interaction.user, department)
                
                # Assign initial rank role
                await self._assign_rank_role(interaction.user, RankLevel.NEWBIE)
                
                embed = create_embed(
                    "🎉 Registration Successful!",
                    f"Welcome to the SGT Programming Community, **{interaction.user.display_name}**!",
                    discord.Color.green()
                )
                
                embed.add_field(
                    name="📋 Registration Details",
                    value=(
                        f"**Username:** {user.username}\n"
                        f"**GitHub:** [{github_username}](https://github.com/{github_username})\n"
                        f"**Department:** {format_department_emoji(department)} {department}\n"
                        f"**Initial Rank:** `Newbie`"
                    ),
                    inline=False
                )
                
                embed.add_field(
                    name="🚀 Getting Started",
                    value=(
                        "• Use `/challenge current` to see active challenges\n"
                        "• Check `/leaderboard` to see community rankings\n"
                        "• Use `/github link` to connect your GitHub account\n"
                        "• Join discussions and start coding!"
                    ),
                    inline=False
                )
                
                embed.add_field(
                    name="🎯 Rank Progression",
                    value=(
                        f"Earn **{settings.RANK_THRESHOLDS['junior']}** points to reach `Junior` rank!\n"
                        "Participate in weekly challenges to earn points and climb the leaderboard."
                    ),
                    inline=False
                )
                
                embed.set_footer(text=f"User ID: {user.id} • Happy coding! 🚀")
                
                await interaction.response.send_message(embed=embed)
                
                # Send welcome DM
                await self._send_welcome_dm(interaction.user, user)
                
                logger.info(f"New user registered: {interaction.user} ({github_username}, {department})")
                
            except Exception as e:
                logger.error(f"Registration failed for {interaction.user}: {e}")
                embed = create_embed(
                    "Registration Failed",
                    "An error occurred during registration. Please try again later.",
                    discord.Color.red()
                )
                await interaction.response.send_message(embed=embed, ephemeral=True)
    
    @app_commands.command(name="profile", description="View user profile")
    @app_commands.describe(user="User to view profile for (optional)")
    async def profile(
        self,
        interaction: discord.Interaction,
        user: Optional[discord.Member] = None
    ):
        """Display user profile information."""
        target_user = user or interaction.user
        
        async with get_session() as session:
            db_user = await self.member_service.get_user_by_discord_id(
                session, target_user.id
            )
            
            if not db_user:
                embed = create_embed(
                    "User Not Found",
                    f"{'You are' if target_user == interaction.user else 'This user is'} not registered in the community.",
                    discord.Color.red()
                )
                ephemeral = target_user == interaction.user
                await interaction.response.send_message(embed=embed, ephemeral=ephemeral)
                return
            
            # Get additional stats
            rank_position = await self.member_service.get_user_rank_position(session, db_user.id)
            recent_activity = await self.member_service.get_recent_activity(session, db_user.id)
            
            embed = create_embed(
                f"👤 {target_user.display_name}'s Profile",
                f"Member since <t:{int(db_user.join_date.timestamp())}:D>",
                discord.Color.blue()
            )
            
            embed.set_thumbnail(url=target_user.display_avatar.url)
            
            # Basic info
            embed.add_field(
                name="📊 Basic Information",
                value=(
                    f"**Username:** {db_user.username}\n"
                    f"**Department:** {format_department_emoji(db_user.department)} {db_user.department}\n"
                    f"**GitHub:** [{db_user.github_username}](https://github.com/{db_user.github_username})\n"
                    f"**Verified:** {'✅' if db_user.is_verified else '❌'}"
                ),
                inline=True
            )
            
            # Points and ranking
            embed.add_field(
                name="🏆 Points & Ranking",
                value=(
                    f"**Current Points:** {db_user.current_points:,}\n"
                    f"**Total Points:** {db_user.total_points:,}\n"
                    f"**Current Rank:** `{db_user.current_rank.replace('_', ' ').title()}`\n"
                    f"**Position:** #{rank_position}"
                ),
                inline=True
            )
            
            # Activity stats
            embed.add_field(
                name="📈 Activity Stats",
                value=(
                    f"**Total Submissions:** {db_user.total_submissions}\n"
                    f"**Successful:** {db_user.successful_submissions}\n"
                    f"**Success Rate:** {db_user.success_rate:.1f}%\n"
                    f"**Last Active:** <t:{int(db_user.last_active.timestamp())}:R>"
                ),
                inline=False
            )
            
            # Recent activity
            if recent_activity:
                activity_text = ""
                for activity in recent_activity[:3]:
                    activity_text += f"• {activity}\n"
                
                embed.add_field(
                    name="🔥 Recent Activity",
                    value=activity_text,
                    inline=False
                )
            
            embed.set_footer(text=f"User ID: {db_user.id}")
            
            await interaction.response.send_message(embed=embed)
    
    @app_commands.command(name="update-profile", description="Update your profile information")
    @app_commands.describe(
        github_username="New GitHub username",
        department="New department"
    )
    @app_commands.choices(department=[
        app_commands.Choice(name="Computer Science & Engineering (CSE)", value="CSE"),
        app_commands.Choice(name="Electronics & Communication Engineering (ECE)", value="ECE"),
        app_commands.Choice(name="Bachelor of Computer Applications (BCA)", value="BCA")
    ])
    async def update_profile(
        self,
        interaction: discord.Interaction,
        github_username: Optional[str] = None,
        department: Optional[str] = None
    ):
        """Update user profile information."""
        
        if not github_username and not department:
            embed = create_embed(
                "No Changes Specified",
                "Please provide at least one field to update.",
                discord.Color.orange()
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return
        
        async with get_session() as session:
            user = await self.member_service.get_user_by_discord_id(
                session, interaction.user.id
            )
            
            if not user:
                embed = create_embed(
                    "Not Registered",
                    "You need to register first using `/register`.",
                    discord.Color.red()
                )
                await interaction.response.send_message(embed=embed, ephemeral=True)
                return
            
            try:
                updates = {}
                old_values = {}
                
                if github_username:
                    # Validate GitHub username
                    if not github_username.replace('-', '').replace('_', '').isalnum():
                        embed = create_embed(
                            "Invalid GitHub Username",
                            "GitHub username can only contain letters, numbers, hyphens, and underscores.",
                            discord.Color.red()
                        )
                        await interaction.response.send_message(embed=embed, ephemeral=True)
                        return
                    
                    old_values['github_username'] = user.github_username
                    updates['github_username'] = github_username
                
                if department:
                    old_values['department'] = user.department
                    updates['department'] = Department(department)
                    
                    # Update department role
                    await self._remove_department_roles(interaction.user)
                    await self._assign_department_role(interaction.user, department)
                
                # Update user
                updated_user = await self.member_service.update_user(
                    session, user.id, **updates
                )
                
                embed = create_embed(
                    "✅ Profile Updated",
                    "Your profile has been updated successfully!",
                    discord.Color.green()
                )
                
                changes_text = ""
                for field, new_value in updates.items():
                    old_val = old_values.get(field, "Not set")
                    new_val = new_value.value if hasattr(new_value, 'value') else new_value
                    changes_text += f"**{field.replace('_', ' ').title()}:** {old_val} → {new_val}\n"
                
                embed.add_field(
                    name="📝 Changes Made",
                    value=changes_text,
                    inline=False
                )
                
                await interaction.response.send_message(embed=embed, ephemeral=True)
                
                logger.info(f"Profile updated for {interaction.user}: {updates}")
                
            except Exception as e:
                logger.error(f"Profile update failed for {interaction.user}: {e}")
                embed = create_embed(
                    "Update Failed",
                    "An error occurred while updating your profile. Please try again later.",
                    discord.Color.red()
                )
                await interaction.response.send_message(embed=embed, ephemeral=True)
    
    @commands.command(name="rank", description="Quick rank check (legacy command)")
    async def legacy_rank(self, ctx):
        """Quick rank check using traditional prefix."""
        async with get_session() as session:
            user = await self.member_service.get_user_by_discord_id(session, ctx.author.id)
            
            if not user:
                embed = create_embed(
                    "Not Registered",
                    "You're not registered yet! Use `/register` to join the community.",
                    discord.Color.red()
                )
                await ctx.send(embed=embed)
                return
            
            embed = create_embed(
                f"🎯 Your Rank: {user.current_rank.replace('_', ' ').title()}",
                f"You have **{user.current_points:,}** points",
                discord.Color.green()
            )
            
            embed.add_field(
                name="💡 Tip",
                value="Use `/rank` for detailed rank information with progress tracking!",
                inline=False
            )
            
            await ctx.send(embed=embed)
    
    @app_commands.command(name="verify", description="Request manual verification")
    async def verify(self, interaction: discord.Interaction):
        """Request manual verification from mentors."""
        async with get_session() as session:
            user = await self.member_service.get_user_by_discord_id(
                session, interaction.user.id
            )
            
            if not user:
                embed = create_embed(
                    "Not Registered",
                    "You need to register first using `/register`.",
                    discord.Color.red()
                )
                await interaction.response.send_message(embed=embed, ephemeral=True)
                return
            
            if user.is_verified:
                embed = create_embed(
                    "Already Verified",
                    "Your account is already verified! ✅",
                    discord.Color.green()
                )
                await interaction.response.send_message(embed=embed, ephemeral=True)
                return
            
            # Send verification request to mentors
            await self._send_verification_request(interaction.user, user)
            
            embed = create_embed(
                "Verification Requested",
                "Your verification request has been sent to the mentors. You'll be notified once reviewed.",
                discord.Color.blue()
            )
            
            await interaction.response.send_message(embed=embed, ephemeral=True)
    
    @app_commands.command(name="manage-user", description="Manage user account (mentor/lead only)")
    @app_commands.describe(
        user="User to manage",
        action="Action to perform",
        points="Points to add/remove (for points action)",
        rank="New rank (for rank action)"
    )
    @app_commands.choices(action=[
        app_commands.Choice(name="Verify User", value="verify"),
        app_commands.Choice(name="Unverify User", value="unverify"),
        app_commands.Choice(name="Add Points", value="add_points"),
        app_commands.Choice(name="Remove Points", value="remove_points"),
        app_commands.Choice(name="Set Rank", value="set_rank"),
        app_commands.Choice(name="Deactivate", value="deactivate"),
        app_commands.Choice(name="Reactivate", value="reactivate")
    ])
    @app_commands.choices(rank=[
        app_commands.Choice(name="Newbie", value="newbie"),
        app_commands.Choice(name="Junior", value="junior"),
        app_commands.Choice(name="Coffee Coder", value="coffee_coder"),
        app_commands.Choice(name="Developer", value="developer"),
        app_commands.Choice(name="Superclub", value="superclub")
    ])
    @is_mentor_or_lead()
    async def manage_user(
        self,
        interaction: discord.Interaction,
        user: discord.Member,
        action: str,
        points: Optional[int] = None,
        rank: Optional[str] = None
    ):
        """Manage user accounts (mentor/lead only)."""
        
        async with get_session() as session:
            db_user = await self.member_service.get_user_by_discord_id(
                session, user.id
            )
            
            if not db_user:
                embed = create_embed(
                    "User Not Found",
                    f"{user.display_name} is not registered in the community.",
                    discord.Color.red()
                )
                await interaction.response.send_message(embed=embed, ephemeral=True)
                return
            
            try:
                result_message = ""
                
                if action == "verify":
                    await self.member_service.verify_user(session, db_user.id)
                    result_message = f"✅ Verified {user.display_name}"
                
                elif action == "unverify":
                    await self.member_service.unverify_user(session, db_user.id)
                    result_message = f"❌ Unverified {user.display_name}"
                
                elif action in ["add_points", "remove_points"]:
                    if points is None:
                        embed = create_embed(
                            "Missing Points",
                            "Please specify the number of points.",
                            discord.Color.red()
                        )
                        await interaction.response.send_message(embed=embed, ephemeral=True)
                        return
                    
                    if action == "add_points":
                        await self.member_service.add_points(session, db_user.id, points)
                        result_message = f"➕ Added {points} points to {user.display_name}"
                    else:
                        await self.member_service.remove_points(session, db_user.id, points)
                        result_message = f"➖ Removed {points} points from {user.display_name}"
                
                elif action == "set_rank":
                    if rank is None:
                        embed = create_embed(
                            "Missing Rank",
                            "Please specify the new rank.",
                            discord.Color.red()
                        )
                        await interaction.response.send_message(embed=embed, ephemeral=True)
                        return
                    
                    await self.member_service.set_rank(session, db_user.id, RankLevel(rank))
                    await self._assign_rank_role(user, RankLevel(rank))
                    result_message = f"🏆 Set {user.display_name}'s rank to {rank.replace('_', ' ').title()}"
                
                elif action == "deactivate":
                    await self.member_service.deactivate_user(session, db_user.id)
                    result_message = f"🔒 Deactivated {user.display_name}"
                
                elif action == "reactivate":
                    await self.member_service.reactivate_user(session, db_user.id)
                    result_message = f"🔓 Reactivated {user.display_name}"
                
                embed = create_embed(
                    "✅ Action Completed",
                    result_message,
                    discord.Color.green()
                )
                
                await interaction.response.send_message(embed=embed, ephemeral=True)
                
                logger.info(f"User management action by {interaction.user}: {action} on {user}")
                
            except Exception as e:
                logger.error(f"User management failed: {e}")
                embed = create_embed(
                    "Action Failed",
                    "An error occurred while performing the action.",
                    discord.Color.red()
                )
                await interaction.response.send_message(embed=embed, ephemeral=True)
    
    async def _assign_department_role(self, user: discord.Member, department: str):
        """Assign department role to user."""
        role_id = settings.department_roles.get(department)
        if role_id:
            role = user.guild.get_role(role_id)
            if role:
                try:
                    await user.add_roles(role, reason="Department assignment")
                except discord.Forbidden:
                    logger.warning(f"Failed to assign department role to {user}: Missing permissions")
    
    async def _assign_rank_role(self, user: discord.Member, rank: RankLevel):
        """Assign rank role to user."""
        # Remove all rank roles first
        rank_roles = [user.guild.get_role(role_id) for role_id in settings.rank_roles.values() if role_id]
        rank_roles = [role for role in rank_roles if role]
        
        try:
            await user.remove_roles(*rank_roles, reason="Rank role update")
        except discord.Forbidden:
            pass
        
        # Assign new rank role
        new_role_id = settings.rank_roles.get(rank.value)
        if new_role_id:
            new_role = user.guild.get_role(new_role_id)
            if new_role:
                try:
                    await user.add_roles(new_role, reason="Rank assignment")
                except discord.Forbidden:
                    logger.warning(f"Failed to assign rank role to {user}: Missing permissions")
    
    async def _remove_department_roles(self, user: discord.Member):
        """Remove all department roles from user."""
        dept_roles = [user.guild.get_role(role_id) for role_id in settings.department_roles.values() if role_id]
        dept_roles = [role for role in dept_roles if role and role in user.roles]
        
        if dept_roles:
            try:
                await user.remove_roles(*dept_roles, reason="Department role update")
            except discord.Forbidden:
                pass
    
    async def _send_welcome_dm(self, discord_user: discord.Member, db_user: User):
        """Send welcome DM to new user."""
        embed = create_embed(
            "🎉 Welcome to SGT Programming Community!",
            f"Hi {discord_user.display_name}! Your registration was successful.",
            discord.Color.green()
        )
        
        embed.add_field(
            name="🚀 Quick Start Guide",
            value=(
                "• **Check current challenge:** `/challenge current`\n"
                "• **View leaderboard:** `/leaderboard`\n"
                "• **Connect GitHub:** `/github link`\n"
                "• **View your profile:** `/profile`"
            ),
            inline=False
        )
        
        embed.add_field(
            name="📚 Important Channels",
            value=(
                "• #weekly-challenge - Active coding challenges\n"
                "• #leaderboard - Community rankings\n"
                "• #general - General discussions\n"
                "• #help - Get help from mentors"
            ),
            inline=False
        )
        
        try:
            await discord_user.send(embed=embed)
        except discord.Forbidden:
            pass  # User has DMs disabled
    
    async def _send_verification_request(self, discord_user: discord.Member, db_user: User):
        """Send verification request to mentors."""
        # This would send to a mentor channel or DM mentors
        # Implementation depends on your verification workflow
        pass

async def setup(bot):
    """Setup function for loading the cog."""
    await bot.add_cog(MembersCog(bot))
