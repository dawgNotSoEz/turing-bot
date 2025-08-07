"""
SGT Programming Community Discord Bot
Main entry point for the bot application.
"""

import asyncio
import logging
import os
import sys
from pathlib import Path

import discord
from discord.ext import commands, tasks
from dotenv import load_dotenv

# Add the project root to the Python path
sys.path.append(str(Path(__file__).parent))

from config.settings import settings
from config.database import init_database
from utils.helpers import setup_logging

# Load environment variables
load_dotenv()

class SGTBot(commands.Bot):
    """Main Bot class for SGT Programming Community."""
    
    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True
        intents.members = True
        intents.guilds = True
        intents.reactions = True
        
        super().__init__(
            command_prefix=settings.BOT_PREFIX,
            intents=intents,
            description="SGT Programming Community Bot - Empowering coders through challenges and collaboration!"
        )
        
        self.logger = logging.getLogger(__name__)
        
    async def setup_hook(self):
        """Called when the bot is starting up."""
        self.logger.info("Bot is starting up...")
        
        # Initialize database
        await init_database()
        
        # Load all cogs
        cogs_to_load = [
            'cogs.help_system',  # Load help system first
            'cogs.embed_commands',  # Enhanced embed commands
            'cogs.challenges',
            'cogs.leaderboard', 
            'cogs.members',
            'cogs.github_integration',
            'cogs.github_search',  # Enhanced GitHub search capabilities
            'cogs.moderation',
            'cogs.admin',
            'cogs.achievements',  # Achievement system
            'cogs.feedback',     # Feedback system
            'cogs.events'        # Event management
        ]
        
        for cog in cogs_to_load:
            try:
                await self.load_extension(cog)
                self.logger.info(f"Loaded cog: {cog}")
            except Exception as e:
                self.logger.error(f"Failed to load cog {cog}: {e}")
        
        # Start background tasks
        self.daily_maintenance.start()
        self.weekly_challenge_monitor.start()
        
        # Sync command tree
        try:
            synced = await self.tree.sync()
            self.logger.info(f"Synced {len(synced)} command(s)")
        except Exception as e:
            self.logger.error(f"Failed to sync commands: {e}")
    
    async def on_ready(self):
        """Called when the bot has successfully connected to Discord."""
        self.logger.info(f"Bot {self.user} is ready!")
        self.logger.info(f"Connected to {len(self.guilds)} guilds")
        
        # Set bot status
        activity = discord.Activity(
            type=discord.ActivityType.watching,
            name="SGT Programming Community | /help"
        )
        await self.change_presence(activity=activity)
        
        # Log some basic info
        for guild in self.guilds:
            self.logger.info(f"Guild: {guild.name} (ID: {guild.id})")
    
    async def on_guild_join(self, guild):
        """Called when the bot joins a new guild."""
        self.logger.info(f"Joined new guild: {guild.name} (ID: {guild.id})")
        
        # Send welcome message to system channel if available
        if guild.system_channel:
            embed = discord.Embed(
                title="🎉 SGT Programming Community Bot",
                description=(
                    "Thanks for adding me to your server! I'm here to help manage "
                    "coding challenges, leaderboards, and community engagement.\n\n"
                    "**Getting Started:**\n"
                    "• Use `/help` to see all commands\n"
                    "• Use `/register` to join the community\n"
                    "• Check out `/challenge current` for active challenges\n\n"
                    "**Need help?** Contact your server administrators!"
                ),
                color=discord.Color.green()
            )
            try:
                await guild.system_channel.send(embed=embed)
            except discord.Forbidden:
                pass
    
    async def on_member_join(self, member):
        """Called when a new member joins the guild."""
        self.logger.info(f"New member joined: {member.name} (ID: {member.id})")
        
        # Send welcome DM
        embed = discord.Embed(
            title="🎉 Welcome to SGT Programming Community!",
            description=(
                f"Hey {member.mention}! Welcome to our amazing programming community!\n\n"
                "**To get started:**\n"
                "1. Use `/register <github_username> <department>` to join\n"
                "2. Check out the current challenge with `/challenge current`\n"
                "3. View the leaderboard with `/leaderboard`\n"
                "4. Connect your GitHub with `/github link`\n\n"
                "**Departments:** CSE, ECE, BCA\n"
                "**Need help?** Ask in the general channel or DM a mentor!"
            ),
            color=discord.Color.blue()
        )
        
        try:
            await member.send(embed=embed)
        except discord.Forbidden:
            # If we can't DM them, try to send in a welcome channel
            guild = member.guild
            welcome_channel = discord.utils.get(guild.channels, name="welcome")
            if welcome_channel:
                await welcome_channel.send(f"{member.mention}", embed=embed)
    
    async def on_command_error(self, ctx, error):
        """Global error handler for traditional commands."""
        if isinstance(error, commands.CommandNotFound):
            return
        
        if isinstance(error, commands.MissingPermissions):
            await ctx.send("❌ You don't have permission to use this command.")
            return
        
        if isinstance(error, commands.CommandOnCooldown):
            await ctx.send(f"⏰ Command is on cooldown. Try again in {error.retry_after:.1f} seconds.")
            return
        
        self.logger.error(f"Command error in {ctx.command}: {error}")
        await ctx.send("❌ An error occurred while processing your command.")
    
    async def on_application_command_error(self, interaction: discord.Interaction, error):
        """Global error handler for slash commands."""
        if isinstance(error, discord.app_commands.MissingPermissions):
            await interaction.response.send_message(
                "❌ You don't have permission to use this command.", 
                ephemeral=True
            )
            return
        
        if isinstance(error, discord.app_commands.CommandOnCooldown):
            await interaction.response.send_message(
                f"⏰ Command is on cooldown. Try again in {error.retry_after:.1f} seconds.",
                ephemeral=True
            )
            return
        
        self.logger.error(f"Slash command error: {error}")
        
        if not interaction.response.is_done():
            await interaction.response.send_message(
                "❌ An error occurred while processing your command.", 
                ephemeral=True
            )
    
    @tasks.loop(hours=24)
    async def daily_maintenance(self):
        """Daily maintenance tasks."""
        self.logger.info("Running daily maintenance...")
        
        # Import here to avoid circular imports
        from tasks.daily_maintenance import run_daily_maintenance
        
        try:
            await run_daily_maintenance(self)
        except Exception as e:
            self.logger.error(f"Daily maintenance failed: {e}")
    
    @tasks.loop(hours=1)
    async def weekly_challenge_monitor(self):
        """Monitor weekly challenge status."""
        # Import here to avoid circular imports
        from tasks.weekly_challenge import monitor_challenge_status
        
        try:
            await monitor_challenge_status(self)
        except Exception as e:
            self.logger.error(f"Weekly challenge monitoring failed: {e}")
    
    @daily_maintenance.before_loop
    @weekly_challenge_monitor.before_loop
    async def before_loops(self):
        """Wait until the bot is ready before starting loops."""
        await self.wait_until_ready()

async def main():
    """Main function to run the bot."""
    # Setup logging
    setup_logging()
    
    # Create and run bot
    bot = SGTBot()
    
    try:
        await bot.start(settings.DISCORD_TOKEN)
    except KeyboardInterrupt:
        logging.info("Bot stopped by user.")
    except Exception as e:
        logging.error(f"Bot crashed: {e}")
    finally:
        await bot.close()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nBot stopped by user.")
    except Exception as e:
        print(f"Fatal error: {e}")
        sys.exit(1)
