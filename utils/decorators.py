"""
Custom decorators for SGT Community Bot.
"""

import functools
import logging
from typing import Callable, Any

import discord
from discord.ext import commands

from config.settings import settings
from config.database import get_session
from database.models import User

logger = logging.getLogger(__name__)

def is_mentor_or_lead():
    """Decorator to check if user has mentor or lead role."""
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            # Extract interaction from args
            if len(args) >= 2 and isinstance(args[1], discord.Interaction):
                interaction = args[1]
            else:
                # For traditional commands
                ctx = args[1] if len(args) >= 2 else args[0]
                interaction = getattr(ctx, 'interaction', None)
                if not interaction:
                    return await func(*args, **kwargs)
            
            user = interaction.user
            user_roles = [role.id for role in getattr(user, 'roles', [])]
            
            # Check if user has mentor or lead role
            if (settings.MENTOR_ROLE_ID in user_roles or 
                settings.LEAD_ROLE_ID in user_roles or
                user.guild_permissions.administrator):
                return await func(*args, **kwargs)
            
            # Permission denied
            embed = discord.Embed(
                title="❌ Permission Denied",
                description="This command requires mentor or lead permissions.",
                color=discord.Color.red()
            )
            
            if hasattr(interaction, 'response') and not interaction.response.is_done():
                await interaction.response.send_message(embed=embed, ephemeral=True)
            elif hasattr(interaction, 'followup'):
                await interaction.followup.send(embed=embed, ephemeral=True)
            
            return None
        
        return wrapper
    return decorator

def is_moderator():
    """Decorator to check if user has moderator, mentor, or lead role."""
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            # Extract interaction from args
            if len(args) >= 2 and isinstance(args[1], discord.Interaction):
                interaction = args[1]
            else:
                # For traditional commands
                ctx = args[1] if len(args) >= 2 else args[0]
                interaction = getattr(ctx, 'interaction', None)
                if not interaction:
                    return await func(*args, **kwargs)
            
            user = interaction.user
            user_roles = [role.id for role in getattr(user, 'roles', [])]
            
            # Check if user has moderator, mentor, lead role, or admin permissions
            moderator_roles = []
            if hasattr(settings, 'MODERATOR_ROLE_ID') and settings.MODERATOR_ROLE_ID:
                moderator_roles.append(settings.MODERATOR_ROLE_ID)
            
            if (any(role_id in user_roles for role_id in moderator_roles) or
                settings.MENTOR_ROLE_ID in user_roles or 
                settings.LEAD_ROLE_ID in user_roles or
                user.guild_permissions.administrator):
                return await func(*args, **kwargs)
            
            # Permission denied
            embed = discord.Embed(
                title="❌ Permission Denied",
                description="This command requires moderator permissions.",
                color=discord.Color.red()
            )
            
            if hasattr(interaction, 'response') and not interaction.response.is_done():
                await interaction.response.send_message(embed=embed, ephemeral=True)
            elif hasattr(interaction, 'followup'):
                await interaction.followup.send(embed=embed, ephemeral=True)
            
            return None
        
        return wrapper
    return decorator

def is_registered_user():
    """Decorator to check if user is registered in the database."""
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            # Extract interaction from args
            if len(args) >= 2 and isinstance(args[1], discord.Interaction):
                interaction = args[1]
            else:
                # For traditional commands
                ctx = args[1] if len(args) >= 2 else args[0]
                interaction = getattr(ctx, 'interaction', None)
                if not interaction:
                    return await func(*args, **kwargs)
            
            # Check if user is registered
            async with get_session() as session:
                from services.member_service import MemberService
                member_service = MemberService()
                
                user = await member_service.get_user_by_discord_id(
                    session, interaction.user.id
                )
                
                if not user:
                    embed = discord.Embed(
                        title="❌ Not Registered",
                        description=(
                            "You need to register first to use this command.\n"
                            "Use `/register <github_username> <department>` to get started!"
                        ),
                        color=discord.Color.red()
                    )
                    
                    if hasattr(interaction, 'response') and not interaction.response.is_done():
                        await interaction.response.send_message(embed=embed, ephemeral=True)
                    elif hasattr(interaction, 'followup'):
                        await interaction.followup.send(embed=embed, ephemeral=True)
                    
                    return None
                
                # User is registered, proceed with command
                return await func(*args, **kwargs)
        
        return wrapper
    return decorator

def is_active_user():
    """Decorator to check if user is active (not deactivated)."""
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            # Extract interaction from args
            if len(args) >= 2 and isinstance(args[1], discord.Interaction):
                interaction = args[1]
            else:
                ctx = args[1] if len(args) >= 2 else args[0]
                interaction = getattr(ctx, 'interaction', None)
                if not interaction:
                    return await func(*args, **kwargs)
            
            # Check if user is active
            async with get_session() as session:
                from services.member_service import MemberService
                member_service = MemberService()
                
                user = await member_service.get_user_by_discord_id(
                    session, interaction.user.id
                )
                
                if user and not user.is_active:
                    embed = discord.Embed(
                        title="❌ Account Deactivated",
                        description=(
                            "Your account has been deactivated. "
                            "Please contact a mentor for assistance."
                        ),
                        color=discord.Color.red()
                    )
                    
                    if hasattr(interaction, 'response') and not interaction.response.is_done():
                        await interaction.response.send_message(embed=embed, ephemeral=True)
                    elif hasattr(interaction, 'followup'):
                        await interaction.followup.send(embed=embed, ephemeral=True)
                    
                    return None
                
                return await func(*args, **kwargs)
        
        return wrapper
    return decorator

def require_verification():
    """Decorator to check if user is verified."""
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            # Extract interaction from args
            if len(args) >= 2 and isinstance(args[1], discord.Interaction):
                interaction = args[1]
            else:
                ctx = args[1] if len(args) >= 2 else args[0]
                interaction = getattr(ctx, 'interaction', None)
                if not interaction:
                    return await func(*args, **kwargs)
            
            # Check if user is verified
            async with get_session() as session:
                from services.member_service import MemberService
                member_service = MemberService()
                
                user = await member_service.get_user_by_discord_id(
                    session, interaction.user.id
                )
                
                if not user or not user.is_verified:
                    embed = discord.Embed(
                        title="❌ Verification Required",
                        description=(
                            "This command requires account verification.\n"
                            "Use `/verify` to request verification from mentors."
                        ),
                        color=discord.Color.orange()
                    )
                    
                    if hasattr(interaction, 'response') and not interaction.response.is_done():
                        await interaction.response.send_message(embed=embed, ephemeral=True)
                    elif hasattr(interaction, 'followup'):
                        await interaction.followup.send(embed=embed, ephemeral=True)
                    
                    return None
                
                return await func(*args, **kwargs)
        
        return wrapper
    return decorator

def cooldown(rate: int, per: float, bucket: commands.BucketType = commands.BucketType.user):
    """Custom cooldown decorator for slash commands."""
    def decorator(func: Callable) -> Callable:
        cooldowns = {}
        
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            # Extract interaction from args
            if len(args) >= 2 and isinstance(args[1], discord.Interaction):
                interaction = args[1]
            else:
                return await func(*args, **kwargs)
            
            # Determine bucket key based on bucket type
            if bucket == commands.BucketType.user:
                key = interaction.user.id
            elif bucket == commands.BucketType.guild:
                key = interaction.guild.id if interaction.guild else interaction.user.id
            elif bucket == commands.BucketType.channel:
                key = interaction.channel.id if interaction.channel else interaction.user.id
            else:
                key = interaction.user.id
            
            import time
            current_time = time.time()
            
            # Check cooldown
            if key in cooldowns:
                last_used, count = cooldowns[key]
                
                # Reset if cooldown period has passed
                if current_time - last_used >= per:
                    cooldowns[key] = (current_time, 1)
                else:
                    # Check if rate limit exceeded
                    if count >= rate:
                        remaining_time = per - (current_time - last_used)
                        
                        embed = discord.Embed(
                            title="⏰ Cooldown Active",
                            description=f"Please wait {remaining_time:.1f} seconds before using this command again.",
                            color=discord.Color.orange()
                        )
                        
                        if hasattr(interaction, 'response') and not interaction.response.is_done():
                            await interaction.response.send_message(embed=embed, ephemeral=True)
                        elif hasattr(interaction, 'followup'):
                            await interaction.followup.send(embed=embed, ephemeral=True)
                        
                        return None
                    else:
                        cooldowns[key] = (last_used, count + 1)
            else:
                cooldowns[key] = (current_time, 1)
            
            return await func(*args, **kwargs)
        
        return wrapper
    return decorator

def log_command_usage():
    """Decorator to log command usage."""
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            # Extract interaction from args
            if len(args) >= 2 and isinstance(args[1], discord.Interaction):
                interaction = args[1]
                command_name = getattr(func, '__name__', 'unknown')
                
                logger.info(
                    f"Command used: {command_name} by {interaction.user} "
                    f"({interaction.user.id}) in {interaction.guild.name if interaction.guild else 'DM'}"
                )
            
            return await func(*args, **kwargs)
        
        return wrapper
    return decorator

def handle_errors():
    """Decorator to handle and log errors gracefully."""
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            try:
                return await func(*args, **kwargs)
            except Exception as e:
                logger.error(f"Error in {func.__name__}: {e}", exc_info=True)
                
                # Try to send error message to user
                if len(args) >= 2:
                    interaction = None
                    
                    if isinstance(args[1], discord.Interaction):
                        interaction = args[1]
                    elif hasattr(args[1], 'interaction'):
                        interaction = args[1].interaction
                    
                    if interaction:
                        embed = discord.Embed(
                            title="❌ Command Error",
                            description="An unexpected error occurred. Please try again later.",
                            color=discord.Color.red()
                        )
                        
                        try:
                            if hasattr(interaction, 'response') and not interaction.response.is_done():
                                await interaction.response.send_message(embed=embed, ephemeral=True)
                            elif hasattr(interaction, 'followup'):
                                await interaction.followup.send(embed=embed, ephemeral=True)
                        except Exception:
                            pass  # Ignore if we can't send error message
                
                return None
        
        return wrapper
    return decorator

def admin_only():
    """Decorator to restrict command to server administrators."""
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            # Extract interaction from args
            if len(args) >= 2 and isinstance(args[1], discord.Interaction):
                interaction = args[1]
            else:
                return await func(*args, **kwargs)
            
            if not interaction.user.guild_permissions.administrator:
                embed = discord.Embed(
                    title="❌ Administrator Required",
                    description="This command requires administrator permissions.",
                    color=discord.Color.red()
                )
                
                if hasattr(interaction, 'response') and not interaction.response.is_done():
                    await interaction.response.send_message(embed=embed, ephemeral=True)
                elif hasattr(interaction, 'followup'):
                    await interaction.followup.send(embed=embed, ephemeral=True)
                
                return None
            
            return await func(*args, **kwargs)
        
        return wrapper
    return decorator

def in_specific_channel(channel_ids: list):
    """Decorator to restrict command to specific channels."""
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            # Extract interaction from args
            if len(args) >= 2 and isinstance(args[1], discord.Interaction):
                interaction = args[1]
            else:
                return await func(*args, **kwargs)
            
            if interaction.channel.id not in channel_ids:
                embed = discord.Embed(
                    title="❌ Wrong Channel",
                    description="This command can only be used in specific channels.",
                    color=discord.Color.red()
                )
                
                if hasattr(interaction, 'response') and not interaction.response.is_done():
                    await interaction.response.send_message(embed=embed, ephemeral=True)
                elif hasattr(interaction, 'followup'):
                    await interaction.followup.send(embed=embed, ephemeral=True)
                
                return None
            
            return await func(*args, **kwargs)
        
        return wrapper
    return decorator
