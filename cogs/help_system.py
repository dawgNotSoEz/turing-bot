"""
Help System Cog
Comprehensive help system showing all commands and their usage.
"""

import logging
from typing import Optional, List, Dict, Any

import discord
from discord.ext import commands
from discord import app_commands

from utils.helpers import create_embed

logger = logging.getLogger(__name__)

class HelpSystem(commands.Cog):
    """Comprehensive help system for the bot."""
    
    def __init__(self, bot):
        self.bot = bot
        # Remove default help command
        bot.remove_command('help')
    
    @commands.hybrid_command(name="help", description="Show all commands and their usage")
    async def help_command(self, ctx, *, command: Optional[str] = None):
        """
        Comprehensive help command showing all available commands.
        
        Usage:
        .help - Show all commands
        .help <command> - Show detailed help for a specific command
        .help <category> - Show commands in a specific category
        """
        
        if command:
            await self._show_specific_help(ctx, command.lower())
        else:
            await self._show_all_commands(ctx)
    
    @commands.command(name="commands", aliases=['cmds'])
    async def legacy_commands(self, ctx):
        """Legacy command list for traditional prefix users."""
        
        embed = create_embed(
            "🤖 SGT Bot Commands (Legacy View)",
            "Available commands with `.` prefix",
            discord.Color.blue()
        )
        
        commands_list = [
            "**Registration & Profile:**",
            "• Use `/register` (slash command recommended)",
            "• `.help register` - Get registration help",
            "",
            "**Quick Commands:**",
            "• `.rank` - Check your rank",
            "• `.help` - Full help system",
            "• `.commands` - This command list",
            "",
            "**💡 Recommendation:**",
            "Use **slash commands** (/) instead of prefix commands (.) for the best experience!",
            "Type `/` to see all available slash commands."
        ]
        
        embed.add_field(
            name="📋 Available Commands",
            value="\n".join(commands_list),
            inline=False
        )
        
        embed.set_footer(text="For complete help, use: .help or /help")
        
        await ctx.send(embed=embed)
    
    async def _show_all_commands(self, ctx):
        """Show all available commands organized by category."""
        
        embed = create_embed(
            "🤖 SGT Programming Community Bot - Help",
            "Complete list of all available commands",
            discord.Color.blue()
        )
        
        embed.set_thumbnail(url=self.bot.user.display_avatar.url if self.bot.user else None)
        
        # Member Commands
        member_commands = [
            "**`/register <github_username> <department>`** - Register as a community member",
            "**`/profile [user]`** - View user profile information",
            "**`/update-profile [github_username] [department]`** - Update your profile",
            "**`/status`** - Show your complete progress overview",
            "**`/rank`** - Check your current rank and progress",
            "**`/verify`** - Request manual verification"
        ]
        
        embed.add_field(
            name="👥 **Member Commands**",
            value="\n".join(member_commands),
            inline=False
        )
        
        # General Commands
        general_commands = [
            "**`/quickstats`** - Quick overview of community statistics",
            "**`/motivation`** - Get daily motivation and coding tips", 
            "**`/resources [category]`** - Get curated programming resources",
            "**`/help [command]`** - Get help for specific commands",
            "**`/commands`** - Quick command list"
        ]
        
        embed.add_field(
            name="📊 **General Commands**",
            value="\n".join(general_commands),
            inline=False
        )
        
        # Challenge Commands
        challenge_commands = [
            "**`/challenge current`** - View the current active challenge",
            "**`/challenge submit <github_link>`** - Submit your solution",
            "**`/challenge status`** - Check your submission status",
            "**`/challenge history`** - View past challenges"
        ]
        
        embed.add_field(
            name="🎯 **Challenge Commands**",
            value="\n".join(challenge_commands),
            inline=False
        )
        
        # Leaderboard Commands
        leaderboard_commands = [
            "**`/leaderboard [scope] [department]`** - View community leaderboards",
            "**`/top <category> [count]`** - Show top performers in categories",
            "**`.rank`** - Quick rank check (legacy command)"
        ]
        
        embed.add_field(
            name="🏆 **Leaderboard & Ranking**",
            value="\n".join(leaderboard_commands),
            inline=False
        )
        
        # GitHub Commands
        github_commands = [
            "**`/github link <username>`** - Link your GitHub account",
            "**`/github profile`** - View your GitHub profile stats",
            "**`/github activity`** - View your GitHub activity",
            "**`/github validate`** - Validate your GitHub connection",
            "**`/github unlink`** - Unlink your GitHub account"
        ]
        
        embed.add_field(
            name="🐙 **GitHub Integration**",
            value="\n".join(github_commands),
            inline=False
        )
        
        # Admin Commands (for mentors/leads)
        admin_commands = [
            "**`/challenge create`** - Create a new challenge *(Mentor+)*",
            "**`/challenge start`** - Start the current challenge *(Mentor+)*",
            "**`/challenge end`** - End the current challenge *(Mentor+)*",
            "**`/manage-user <action>`** - Manage user accounts *(Mentor+)*",
            "**`/admin <action>`** - Administrative commands *(Mentor+)*",
            "**`/maintenance <action>`** - System maintenance *(Admin only)*"
        ]
        
        embed.add_field(
            name="⚙️ **Administrative Commands**",
            value="\n".join(admin_commands),
            inline=False
        )
        
        # General Information
        general_info = [
            "**`/help [command]`** - Show this help or specific command help",
            "**Prefix:** `.` (for legacy commands)",
            "**Slash Commands:** `/` (recommended, works everywhere)",
            "**Parameters:** `<required>` `[optional]`"
        ]
        
        embed.add_field(
            name="ℹ️ **General Information**",
            value="\n".join(general_info),
            inline=False
        )
        
        # Quick Start Guide
        quick_start = (
            "**New to the community?** Start here:\n"
            "1️⃣ Use `/register <github_username> <department>`\n"
            "2️⃣ Check `/challenge current` for active challenges\n"
            "3️⃣ View `/leaderboard` to see community rankings\n"
            "4️⃣ Use `/github link <username>` to connect GitHub\n"
            "5️⃣ Start coding and earning points! 🚀"
        )
        
        embed.add_field(
            name="🚀 **Quick Start Guide**",
            value=quick_start,
            inline=False
        )
        
        # Footer with additional help
        embed.set_footer(
            text="💡 Use '/help <command>' for detailed help on any command | 🏆 Join challenges to climb the leaderboard!"
        )
        
        await ctx.send(embed=embed)
    
    async def _show_specific_help(self, ctx, command_name: str):
        """Show detailed help for a specific command or category."""
        
        # Define detailed command help
        command_details = {
            # Member Commands
            "register": {
                "title": "👥 Register Command",
                "usage": "`/register <github_username> <department>`",
                "description": "Register as a community member to start participating in challenges and earning points.",
                "parameters": [
                    "**github_username** (required) - Your GitHub username",
                    "**department** (required) - Choose from: CSE, ECE, BCA"
                ],
                "examples": [
                    "`/register johndoe CSE`",
                    "`/register alice_codes ECE`"
                ],
                "notes": "You can only register once. Use `/update-profile` to change information later."
            },
            
            "profile": {
                "title": "👤 Profile Command",
                "usage": "`/profile [user]`",
                "description": "View detailed profile information including points, rank, and activity stats.",
                "parameters": [
                    "**user** (optional) - User to view profile for. If not provided, shows your own profile"
                ],
                "examples": [
                    "`/profile` - View your own profile",
                    "`/profile @username` - View another user's profile"
                ]
            },
            
            "status": {
                "title": "📊 Status Command",
                "usage": "`/status`",
                "description": "Show your complete progress overview with detailed statistics, current challenge status, and rank progress.",
                "examples": ["`/status`"],
                "notes": "Displays comprehensive information about your profile, activity, and progress towards next rank."
            },
            
            "quickstats": {
                "title": "📈 Quick Stats Command", 
                "usage": "`/quickstats`",
                "description": "Get a quick overview of community statistics including member counts, active challenges, and bot information.",
                "examples": ["`/quickstats`"],
                "notes": "Real-time statistics about the entire community."
            },
            
            "motivation": {
                "title": "💡 Motivation Command",
                "usage": "`/motivation`",
                "description": "Get daily motivation quotes, coding tips, and challenges to inspire your programming journey.",
                "examples": ["`/motivation`"],
                "notes": "Perfect for daily inspiration and staying motivated to code!"
            },
            
            "resources": {
                "title": "📚 Resources Command",
                "usage": "`/resources [category]`",
                "description": "Access curated programming resources organized by category.",
                "parameters": [
                    "**category** (optional) - Choose from: learning, practice, docs, tools, opensource, career"
                ],
                "examples": [
                    "`/resources` - Show learning resources",
                    "`/resources practice` - Coding practice platforms",
                    "`/resources tools` - Development tools and IDEs"
                ],
                "notes": "Comprehensive collection of the best programming resources on the web."
            },
            
            "challenge": {
                "title": "🎯 Challenge Commands",
                "usage": "`/challenge <action> [parameters]`",
                "description": "Manage and participate in weekly coding challenges.",
                "parameters": [
                    "**current** - View the active challenge",
                    "**submit <github_link>** - Submit your solution",
                    "**status** - Check your submission status",
                    "**history** - View past challenges",
                    "**create** *(Mentor+)* - Create a new challenge"
                ],
                "examples": [
                    "`/challenge current`",
                    "`/challenge submit https://github.com/user/repo`",
                    "`/challenge create \"Array Problems\" \"Solve these array challenges\" easy`"
                ],
                "notes": "Challenges run weekly. Submit before the deadline to earn points!"
            },
            
            "leaderboard": {
                "title": "🏆 Leaderboard Commands",
                "usage": "`/leaderboard [scope] [department]`",
                "description": "View community rankings and statistics.",
                "parameters": [
                    "**scope** (optional) - Current Week, This Month, All Time, My Stats",
                    "**department** (optional) - Filter by CSE, ECE, or BCA"
                ],
                "examples": [
                    "`/leaderboard` - All-time leaderboard",
                    "`/leaderboard weekly CSE` - Weekly CSE leaderboard",
                    "`/leaderboard me` - Your personal stats"
                ]
            },
            
            "github": {
                "title": "🐙 GitHub Integration",
                "usage": "`/github <action> [parameters]`",
                "description": "Connect and manage your GitHub account integration.",
                "parameters": [
                    "**link <username>** - Link your GitHub account",
                    "**profile** - View your GitHub stats",
                    "**activity** - View recent GitHub activity",
                    "**validate** - Check your GitHub connection",
                    "**unlink** - Remove GitHub connection"
                ],
                "examples": [
                    "`/github link johndoe`",
                    "`/github profile`",
                    "`/github unlink`"
                ],
                "notes": "Linking GitHub helps track your coding activity and contributions."
            },
            
            "rank": {
                "title": "🎖️ Rank Command",
                "usage": "`/rank` or `.rank`",
                "description": "Quick check of your current rank and progress to next level.",
                "examples": ["`/rank`"],
                "notes": "Ranks: Newbie → Junior → Coffee Coder → Developer → Superclub"
            },
            
            "top": {
                "title": "⭐ Top Performers",
                "usage": "`/top <category> [count]`",
                "description": "Show top performers in various categories.",
                "parameters": [
                    "**category** (required) - Most Active This Week, Best Success Rate, Most Submissions, Newest Members, Rising Stars",
                    "**count** (optional) - Number of users to show (1-20, default: 5)"
                ],
                "examples": [
                    "`/top active_week 10`",
                    "`/top success_rate 5`"
                ]
            },
            
            # Categories
            "member": {
                "title": "👥 Member Commands Category",
                "description": "Commands for user registration and profile management.",
                "commands": ["register", "profile", "update-profile", "rank", "verify"]
            },
            
            "challenges": {
                "title": "🎯 Challenge Commands Category", 
                "description": "Commands for participating in weekly coding challenges.",
                "commands": ["challenge current", "challenge submit", "challenge status", "challenge history"]
            },
            
            "leaderboards": {
                "title": "🏆 Leaderboard Commands Category",
                "description": "Commands for viewing rankings and statistics.",
                "commands": ["leaderboard", "top", "rank"]
            },
            
            "github": {
                "title": "🐙 GitHub Commands Category",
                "description": "Commands for GitHub integration and activity tracking.",
                "commands": ["github link", "github profile", "github activity", "github validate", "github unlink"]
            },
            
            "admin": {
                "title": "⚙️ Administrative Commands Category",
                "description": "Commands for mentors and administrators.",
                "commands": ["challenge create", "manage-user", "admin", "maintenance"],
                "notes": "These commands require special permissions (Mentor/Lead/Admin roles)."
            }
        }
        
        # Check if command exists
        if command_name not in command_details:
            # Try to find similar commands
            similar = [cmd for cmd in command_details.keys() if command_name in cmd or cmd in command_name]
            
            embed = create_embed(
                "❓ Command Not Found",
                f"Command `{command_name}` not found.",
                discord.Color.red()
            )
            
            if similar:
                embed.add_field(
                    name="🔍 Did you mean?",
                    value="\n".join([f"• `{cmd}`" for cmd in similar[:5]]),
                    inline=False
                )
            
            embed.add_field(
                name="💡 Available Categories",
                value="member, challenges, leaderboards, github, admin",
                inline=False
            )
            
            embed.set_footer(text="Use '/help' to see all commands")
            
            await ctx.send(embed=embed)
            return
        
        # Get command details
        details = command_details[command_name]
        
        embed = create_embed(
            details["title"],
            details["description"],
            discord.Color.green()
        )
        
        # Add usage
        if "usage" in details:
            embed.add_field(
                name="📝 Usage",
                value=f"`{details['usage']}`",
                inline=False
            )
        
        # Add parameters
        if "parameters" in details:
            embed.add_field(
                name="📋 Parameters",
                value="\n".join(details["parameters"]),
                inline=False
            )
        
        # Add examples
        if "examples" in details:
            embed.add_field(
                name="💡 Examples",
                value="\n".join(details["examples"]),
                inline=False
            )
        
        # Add commands for categories
        if "commands" in details:
            embed.add_field(
                name="🔧 Available Commands",
                value="\n".join([f"• `{cmd}`" for cmd in details["commands"]]),
                inline=False
            )
        
        # Add notes
        if "notes" in details:
            embed.add_field(
                name="📌 Notes",
                value=details["notes"],
                inline=False
            )
        
        embed.set_footer(text="Use '/help' to see all commands")
        
        await ctx.send(embed=embed)
    
    @app_commands.command(name="commands", description="Quick list of all available commands")
    async def commands_list(self, interaction: discord.Interaction):
        """Quick command list for slash command users."""
        
        embed = create_embed(
            "⚡ Quick Command Reference",
            "Most commonly used commands",
            discord.Color.gold()
        )
        
        commands_text = """
**👤 Essential Commands:**
• `/register <github_username> <department>` - Join the community
• `/profile` - View your profile and stats
• `/status` - Complete progress overview
• `/rank` - Check your current rank

**📊 Quick Info:**
• `/quickstats` - Community statistics
• `/motivation` - Daily coding inspiration
• `/resources [category]` - Programming resources

**🎯 Challenge Commands:**
• `/challenge current` - View active challenge
• `/challenge submit <link>` - Submit your solution

**🏆 Rankings:**
• `/leaderboard` - View community rankings
• `/top <category>` - Top performers

**🐙 GitHub:**
• `/github link <username>` - Connect GitHub account
• `/github profile` - View GitHub stats

**❓ Help:**
• `/help` - Complete help guide
• `/help <command>` - Specific command help
        """
        
        embed.add_field(
            name="📱 Command List",
            value=commands_text,
            inline=False
        )
        
        embed.set_footer(text="💡 Use '/help' for detailed information on all commands")
        
        await interaction.response.send_message(embed=embed)

async def setup(bot):
    """Setup function for loading the cog."""
    await bot.add_cog(HelpSystem(bot))
