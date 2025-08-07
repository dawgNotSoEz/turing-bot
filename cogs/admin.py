"""
Admin Commands Cog
Administrative commands and system management.
"""

import logging
from typing import Optional

import discord
from discord.ext import commands
from discord import app_commands

from config.settings import settings
from config.database import get_session
from services.member_service import MemberService
from services.challenge_service import ChallengeService
from services.ranking_service import RankingService
from utils.decorators import is_mentor_or_lead, admin_only
from utils.helpers import create_embed

logger = logging.getLogger(__name__)

class AdminCog(commands.Cog):
    """Administrative commands and system management."""
    
    def __init__(self, bot):
        self.bot = bot
        self.member_service = MemberService()
        self.challenge_service = ChallengeService()
        self.ranking_service = RankingService()
    
    @app_commands.command(name="admin", description="Administrative commands")
    @app_commands.describe(
        action="Administrative action to perform"
    )
    @app_commands.choices(action=[
        app_commands.Choice(name="System Stats", value="stats"),
        app_commands.Choice(name="Weekly Report", value="weekly"),
        app_commands.Choice(name="Member Stats", value="members"),
        app_commands.Choice(name="Challenge Analytics", value="challenges"),
        app_commands.Choice(name="Database Status", value="database"),
        app_commands.Choice(name="Bot Health", value="health")
    ])
    @is_mentor_or_lead()
    async def admin_command(
        self,
        interaction: discord.Interaction,
        action: str
    ):
        """Main admin command with various actions."""
        
        if action == "stats":
            await self._show_system_stats(interaction)
        elif action == "weekly":
            await self._show_weekly_report(interaction)
        elif action == "members":
            await self._show_member_stats(interaction)
        elif action == "challenges":
            await self._show_challenge_analytics(interaction)
        elif action == "database":
            await self._show_database_status(interaction)
        elif action == "health":
            await self._show_bot_health(interaction)
    
    async def _show_system_stats(self, interaction: discord.Interaction):
        """Show overall system statistics."""
        async with get_session() as session:
            # Get member statistics
            member_stats = await self.member_service.get_member_statistics(session)
            
            # Get current challenge
            current_challenge = await self.challenge_service.get_current_challenge(session)
            
            embed = create_embed(
                "📊 System Statistics",
                f"Overview of SGT Programming Community",
                discord.Color.blue()
            )
            
            # Member statistics
            embed.add_field(
                name="👥 Members",
                value=(
                    f"**Total:** {member_stats['total_members']}\n"
                    f"**Verified:** {member_stats['verified_members']}\n"
                    f"**Verification Rate:** {member_stats['verification_rate']:.1f}%"
                ),
                inline=True
            )
            
            # Department distribution
            dept_text = ""
            for dept, count in member_stats['department_distribution'].items():
                dept_text += f"**{dept}:** {count}\n"
            
            embed.add_field(
                name="🎓 Departments",
                value=dept_text or "No data",
                inline=True
            )
            
            # Rank distribution
            rank_text = ""
            for rank, count in member_stats['rank_distribution'].items():
                rank_name = rank.replace('_', ' ').title()
                rank_text += f"**{rank_name}:** {count}\n"
            
            embed.add_field(
                name="🏆 Ranks",
                value=rank_text or "No data",
                inline=True
            )
            
            # Current challenge info
            if current_challenge:
                embed.add_field(
                    name="🎯 Active Challenge",
                    value=(
                        f"**Title:** {current_challenge.title}\n"
                        f"**Week:** {current_challenge.week_number}/{current_challenge.year}\n"
                        f"**Submissions:** {current_challenge.total_submissions}"
                    ),
                    inline=False
                )
            
            # Bot info
            embed.add_field(
                name="🤖 Bot Info",
                value=(
                    f"**Guilds:** {len(self.bot.guilds)}\n"
                    f"**Users:** {len(self.bot.users)}\n"
                    f"**Uptime:** <t:{int(self.bot.user.created_at.timestamp())}:R>"
                ),
                inline=False
            )
            
            embed.set_footer(text=f"Requested by {interaction.user.display_name}")
            
            await interaction.response.send_message(embed=embed)
    
    async def _show_weekly_report(self, interaction: discord.Interaction):
        """Show weekly performance report."""
        embed = create_embed(
            "📅 Weekly Report",
            "Performance summary for this week",
            discord.Color.green()
        )
        
        # This would contain weekly metrics
        # For now, show placeholder data
        embed.add_field(
            name="📈 This Week",
            value=(
                "**New Members:** TBD\n"
                "**Challenge Submissions:** TBD\n"
                "**Points Awarded:** TBD\n"
                "**Active Users:** TBD"
            ),
            inline=True
        )
        
        embed.add_field(
            name="📊 Trends",
            value=(
                "**Growth Rate:** TBD\n"
                "**Engagement:** TBD\n"
                "**Completion Rate:** TBD"
            ),
            inline=True
        )
        
        await interaction.response.send_message(embed=embed)
    
    async def _show_member_stats(self, interaction: discord.Interaction):
        """Show detailed member statistics."""
        async with get_session() as session:
            member_stats = await self.member_service.get_member_statistics(session)
            
            embed = create_embed(
                "👥 Member Statistics",
                "Detailed member analytics",
                discord.Color.purple()
            )
            
            embed.add_field(
                name="📊 Overview",
                value=(
                    f"**Total Members:** {member_stats['total_members']}\n"
                    f"**Verified:** {member_stats['verified_members']}\n"
                    f"**Verification Rate:** {member_stats['verification_rate']:.1f}%"
                ),
                inline=False
            )
            
            # Department breakdown
            dept_text = ""
            total = member_stats['total_members']
            for dept, count in member_stats['department_distribution'].items():
                percentage = (count / total * 100) if total > 0 else 0
                dept_text += f"**{dept}:** {count} ({percentage:.1f}%)\n"
            
            embed.add_field(
                name="🎓 Department Distribution",
                value=dept_text,
                inline=True
            )
            
            # Rank breakdown
            rank_text = ""
            for rank, count in member_stats['rank_distribution'].items():
                percentage = (count / total * 100) if total > 0 else 0
                rank_name = rank.replace('_', ' ').title()
                rank_text += f"**{rank_name}:** {count} ({percentage:.1f}%)\n"
            
            embed.add_field(
                name="🏆 Rank Distribution",
                value=rank_text,
                inline=True
            )
            
            await interaction.response.send_message(embed=embed)
    
    async def _show_challenge_analytics(self, interaction: discord.Interaction):
        """Show challenge analytics."""
        embed = create_embed(
            "🎯 Challenge Analytics",
            "Challenge performance metrics",
            discord.Color.gold()
        )
        
        # Placeholder for challenge analytics
        embed.add_field(
            name="📊 Current Challenge",
            value="Analytics would go here",
            inline=False
        )
        
        await interaction.response.send_message(embed=embed)
    
    async def _show_database_status(self, interaction: discord.Interaction):
        """Show database health status."""
        from config.database import check_database_connection
        
        is_connected = await check_database_connection()
        
        embed = create_embed(
            "🗄️ Database Status",
            "Database connection and health",
            discord.Color.green() if is_connected else discord.Color.red()
        )
        
        embed.add_field(
            name="Connection Status",
            value="✅ Connected" if is_connected else "❌ Disconnected",
            inline=True
        )
        
        embed.add_field(
            name="Database Type",
            value="SQLite" if settings.DATABASE_URL.startswith("sqlite") else "PostgreSQL",
            inline=True
        )
        
        await interaction.response.send_message(embed=embed)
    
    async def _show_bot_health(self, interaction: discord.Interaction):
        """Show bot health and status."""
        embed = create_embed(
            "🤖 Bot Health",
            "System health and performance",
            discord.Color.blue()
        )
        
        # Basic bot stats
        embed.add_field(
            name="🔗 Connection",
            value=(
                f"**Latency:** {self.bot.latency * 1000:.0f}ms\n"
                f"**Guilds:** {len(self.bot.guilds)}\n"
                f"**Users:** {len(self.bot.users)}"
            ),
            inline=True
        )
        
        # Memory and performance would go here in production
        embed.add_field(
            name="⚡ Performance",
            value=(
                "**Memory Usage:** N/A\n"
                "**CPU Usage:** N/A\n"
                "**Commands/min:** N/A"
            ),
            inline=True
        )
        
        await interaction.response.send_message(embed=embed)
    
    @app_commands.command(name="maintenance", description="System maintenance commands")
    @app_commands.describe(
        action="Maintenance action to perform"
    )
    @app_commands.choices(action=[
        app_commands.Choice(name="Backup Database", value="backup"),
        app_commands.Choice(name="Clean Logs", value="clean_logs"),
        app_commands.Choice(name="Update Rankings", value="update_rankings"),
        app_commands.Choice(name="Sync Roles", value="sync_roles")
    ])
    @admin_only()
    async def maintenance_command(
        self,
        interaction: discord.Interaction,
        action: str
    ):
        """System maintenance commands."""
        
        embed = create_embed(
            "🔧 Maintenance",
            f"Executing: {action.replace('_', ' ').title()}",
            discord.Color.orange()
        )
        
        await interaction.response.send_message(embed=embed, ephemeral=True)
        
        # Maintenance actions would be implemented here
        logger.info(f"Maintenance action executed: {action} by {interaction.user}")

async def setup(bot):
    """Setup function for loading the cog."""
    await bot.add_cog(AdminCog(bot))
