"""
Enhanced Embed Commands Cog
Provides beautiful embedded slash commands for better user experience.
"""

import logging
from datetime import datetime, timezone
from typing import Optional

import discord
from discord.ext import commands
from discord import app_commands

from config.settings import settings
from config.database import get_session
from database.models import User, Challenge, Submission, Department, RankLevel
from services.member_service import MemberService
from services.challenge_service import ChallengeService
from services.ranking_service import RankingService
from utils.decorators import is_registered_user
from utils.helpers import create_embed, format_rank_emoji, format_department_emoji

logger = logging.getLogger(__name__)

class EmbedCommandsCog(commands.Cog):
    """Enhanced embedded commands for better user experience."""
    
    def __init__(self, bot):
        self.bot = bot
        self.member_service = MemberService()
        self.challenge_service = ChallengeService()
        self.ranking_service = RankingService()
    
    @app_commands.command(name="status", description="Show your current status and progress")
    async def user_status(self, interaction: discord.Interaction):
        """Show comprehensive user status with beautiful embed."""
        async with get_session() as session:
            user = await self.member_service.get_user_by_discord_id(session, interaction.user.id)
            
            if not user:
                embed = create_embed(
                    "Not Registered",
                    "You're not registered yet! Use `/register` to join the community.",
                    discord.Color.red()
                )
                await interaction.response.send_message(embed=embed, ephemeral=True)
                return
            
            # Get current challenge info
            current_challenge = await self.challenge_service.get_current_challenge(session)
            
            # Get user's recent submissions
            recent_submissions = await self.challenge_service.get_user_submissions(
                session, user.id, limit=3
            )
            
            # Create main embed
            embed = create_embed(
                f"📊 Status for {user.display_name or user.username}",
                f"Here's your complete progress overview!",
                discord.Color.blue()
            )
            
            # Add user avatar
            embed.set_thumbnail(url=interaction.user.display_avatar.url)
            
            # Profile section
            embed.add_field(
                name="👤 Profile",
                value=(
                    f"**Rank:** {format_rank_emoji(user.current_rank)} `{user.current_rank.replace('_', ' ').title()}`\n"
                    f"**Department:** {format_department_emoji(user.department)} {user.department}\n"
                    f"**GitHub:** [{user.github_username}](https://github.com/{user.github_username})\n"
                    f"**Verified:** {'✅ Yes' if user.is_verified else '❌ No'}"
                ),
                inline=True
            )
            
            # Points and ranking
            embed.add_field(
                name="🏆 Points & Ranking",
                value=(
                    f"**Current Points:** {user.current_points:,}\n"
                    f"**Total Points:** {user.total_points:,}\n"
                    f"**Best Rank:** `{user.best_rank.replace('_', ' ').title()}`\n"
                    f"**Active:** {'Yes' if user.is_active else 'No'}"
                ),
                inline=True
            )
            
            # Activity stats
            embed.add_field(
                name="📈 Activity Stats",
                value=(
                    f"**Submissions:** {user.total_submissions}\n"
                    f"**Successful:** {user.successful_submissions}\n"
                    f"**Success Rate:** {(user.successful_submissions/max(user.total_submissions, 1)*100):.1f}%\n"
                    f"**Last Active:** <t:{int(user.last_active.timestamp())}:R>"
                ),
                inline=True
            )
            
            # Current challenge status
            if current_challenge:
                user_submission = next(
                    (sub for sub in recent_submissions if sub.challenge_id == current_challenge.id), 
                    None
                )
                
                challenge_status = "Not Submitted" if not user_submission else f"Submitted ({user_submission.review_status.title()})"
                time_remaining = current_challenge.end_date - datetime.now(timezone.utc)
                
                embed.add_field(
                    name="🎯 Current Challenge",
                    value=(
                        f"**Title:** {current_challenge.title}\n"
                        f"**Status:** {challenge_status}\n"
                        f"**Time Left:** {time_remaining.days}d {time_remaining.seconds//3600}h\n"
                        f"**Max Points:** {current_challenge.max_points}"
                    ),
                    inline=False
                )
            
            # Recent activity
            if recent_submissions:
                recent_text = ""
                for sub in recent_submissions[:3]:
                    status_emoji = "✅" if sub.review_status.value == "approved" else "⏳" if sub.review_status.value == "pending" else "❌"
                    recent_text += f"{status_emoji} Week {sub.challenge.week_number} - {sub.points_awarded} pts\n"
                
                embed.add_field(
                    name="📝 Recent Submissions",
                    value=recent_text or "No submissions yet",
                    inline=False
                )
            
            # Progress to next rank
            current_points = user.current_points
            next_rank_info = self._get_next_rank_info(user.current_rank, current_points)
            if next_rank_info:
                embed.add_field(
                    name="🎯 Next Rank Progress",
                    value=(
                        f"**Target:** {next_rank_info['rank'].replace('_', ' ').title()}\n"
                        f"**Progress:** {current_points}/{next_rank_info['points']} points\n"
                        f"**Remaining:** {next_rank_info['points'] - current_points} points\n"
                        f"**Progress Bar:** {self._create_progress_bar(current_points, next_rank_info['points'])}"
                    ),
                    inline=False
                )
            
            embed.set_footer(text=f"Member since {user.join_date.strftime('%B %Y')} • ID: {user.id}")
            
            await interaction.response.send_message(embed=embed)
    
    @app_commands.command(name="quickstats", description="Quick overview of community stats")
    async def quick_stats(self, interaction: discord.Interaction):
        """Show quick community statistics."""
        async with get_session() as session:
            # Get basic stats
            total_users = await self.member_service.get_total_user_count(session)
            active_users = await self.member_service.get_active_user_count(session)
            current_challenge = await self.challenge_service.get_current_challenge(session)
            
            embed = create_embed(
                "📊 Community Quick Stats",
                "Real-time community overview",
                discord.Color.green()
            )
            
            embed.add_field(
                name="👥 Community",
                value=(
                    f"**Total Members:** {total_users}\n"
                    f"**Active Members:** {active_users}\n"
                    f"**Activity Rate:** {(active_users/max(total_users, 1)*100):.1f}%"
                ),
                inline=True
            )
            
            if current_challenge:
                embed.add_field(
                    name="🎯 Current Challenge",
                    value=(
                        f"**Title:** {current_challenge.title}\n"
                        f"**Week:** {current_challenge.week_number}/{current_challenge.year}\n"
                        f"**Submissions:** {current_challenge.total_submissions}"
                    ),
                    inline=True
                )
            
            embed.add_field(
                name="🤖 Bot Info",
                value=(
                    f"**Guilds:** {len(self.bot.guilds)}\n"
                    f"**Users:** {len(self.bot.users)}\n"
                    f"**Latency:** {self.bot.latency*1000:.0f}ms"
                ),
                inline=True
            )
            
            embed.set_footer(text="Updated in real-time")
            
            await interaction.response.send_message(embed=embed)
    
    @app_commands.command(name="motivation", description="Get daily motivation and tips")
    async def daily_motivation(self, interaction: discord.Interaction):
        """Send daily motivation with coding tips."""
        motivational_quotes = [
            ("💡", "Code is like humor. When you have to explain it, it's bad.", "Focus on writing clean, self-documenting code!"),
            ("🚀", "The best time to plant a tree was 20 years ago. The second best time is now.", "Start that project you've been thinking about!"),
            ("⚡", "Every expert was once a beginner. Every pro was once an amateur.", "Keep learning and growing your skills!"),
            ("🎯", "It's not a bug, it's an undocumented feature.", "Embrace challenges as learning opportunities!"),
            ("🔥", "Programs must be written for people to read, and only incidentally for machines to execute.", "Always think about code readability!"),
            ("💪", "The most dangerous phrase in the language is 'we've always done it this way.'", "Stay open to new technologies and methods!"),
            ("🌟", "Programming isn't about what you know; it's about what you can figure out.", "Problem-solving is your superpower!"),
            ("🎨", "Coding is an art form that fights back.", "Every bug you fix makes you a better developer!"),
        ]
        
        import random
        emoji, quote, tip = random.choice(motivational_quotes)
        
        embed = create_embed(
            f"{emoji} Daily Motivation",
            f"*\"{quote}\"*",
            discord.Color.gold()
        )
        
        embed.add_field(
            name="💡 Today's Coding Tip",
            value=tip,
            inline=False
        )
        
        embed.add_field(
            name="🎯 Challenge Yourself",
            value=(
                "• Try a new programming language today\n"
                "• Refactor some old code\n"
                "• Contribute to an open-source project\n"
                "• Solve a coding problem on LeetCode\n"
                "• Learn about a new design pattern"
            ),
            inline=False
        )
        
        embed.set_footer(text="Stay motivated and keep coding! 🚀")
        
        await interaction.response.send_message(embed=embed)
    
    @app_commands.command(name="resources", description="Get curated programming resources and links")
    @app_commands.describe(category="Resource category to explore")
    @app_commands.choices(category=[
        app_commands.Choice(name="Learning Platforms", value="learning"),
        app_commands.Choice(name="Practice Problems", value="practice"),
        app_commands.Choice(name="Documentation", value="docs"),
        app_commands.Choice(name="Tools & IDEs", value="tools"),
        app_commands.Choice(name="Open Source", value="opensource"),
        app_commands.Choice(name="Career Resources", value="career")
    ])
    async def programming_resources(self, interaction: discord.Interaction, category: str = "learning"):
        """Provide curated programming resources."""
        resources = {
            "learning": {
                "title": "📚 Learning Platforms",
                "description": "Best platforms to learn programming",
                "items": [
                    ("🎓 **freeCodeCamp**", "https://www.freecodecamp.org", "Comprehensive web development curriculum"),
                    ("📖 **MDN Web Docs**", "https://developer.mozilla.org", "The ultimate web development reference"),
                    ("💻 **Codecademy**", "https://www.codecademy.com", "Interactive coding courses"),
                    ("🎯 **The Odin Project**", "https://www.theodinproject.com", "Full-stack web development path"),
                    ("📺 **CS50**", "https://cs50.harvard.edu", "Harvard's intro to computer science")
                ]
            },
            "practice": {
                "title": "🧩 Practice Problems",
                "description": "Sharpen your coding skills with these platforms",
                "items": [
                    ("⚡ **LeetCode**", "https://leetcode.com", "Algorithm and data structure problems"),
                    ("🏆 **HackerRank**", "https://www.hackerrank.com", "Coding challenges and competitions"),
                    ("🎮 **Codewars**", "https://www.codewars.com", "Coding kata and martial arts approach"),
                    ("🔴 **Codeforces**", "https://codeforces.com", "Competitive programming contests"),
                    ("🎯 **Project Euler**", "https://projecteuler.net", "Mathematical programming problems")
                ]
            },
            "docs": {
                "title": "📋 Documentation",
                "description": "Essential documentation and references",
                "items": [
                    ("🐍 **Python Docs**", "https://docs.python.org", "Official Python documentation"),
                    ("⚛️ **React Docs**", "https://react.dev", "Modern React documentation"),
                    ("🟢 **Node.js Docs**", "https://nodejs.org/docs", "Node.js official documentation"),
                    ("📘 **TypeScript Docs**", "https://www.typescriptlang.org/docs", "TypeScript handbook and reference"),
                    ("🎨 **CSS Reference**", "https://cssreference.io", "Visual CSS property reference")
                ]
            },
            "tools": {
                "title": "🛠️ Development Tools",
                "description": "Essential tools for modern development",
                "items": [
                    ("💻 **VS Code**", "https://code.visualstudio.com", "Popular code editor with extensions"),
                    ("🌐 **GitHub**", "https://github.com", "Version control and collaboration platform"),
                    ("🚀 **Vercel**", "https://vercel.com", "Frontend deployment platform"),
                    ("📊 **Postman**", "https://www.postman.com", "API development and testing tool"),
                    ("🎨 **Figma**", "https://www.figma.com", "Design and prototyping tool")
                ]
            },
            "opensource": {
                "title": "🌟 Open Source",
                "description": "Great projects to contribute to",
                "items": [
                    ("🎯 **First Timers Only**", "https://www.firsttimersonly.com", "Beginner-friendly open source projects"),
                    ("📚 **Awesome Lists**", "https://github.com/sindresorhus/awesome", "Curated lists of awesome resources"),
                    ("🐙 **Good First Issues**", "https://goodfirstissues.com", "Find beginner-friendly issues to work on"),
                    ("🏆 **Hacktoberfest**", "https://hacktoberfest.com", "Annual open source contribution event"),
                    ("🎮 **Open Source Games**", "https://github.com/leereilly/games", "Open source game projects")
                ]
            },
            "career": {
                "title": "💼 Career Resources",
                "description": "Resources for programming career development",
                "items": [
                    ("📝 **Resume Templates**", "https://github.com/resume/resume.github.com", "Tech resume templates and tips"),
                    ("💬 **Interview Prep**", "https://github.com/jwasham/coding-interview-university", "Comprehensive interview preparation"),
                    ("🎯 **System Design**", "https://github.com/donnemartin/system-design-primer", "System design interview preparation"),
                    ("📊 **Salary Data**", "https://levels.fyi", "Tech compensation data"),
                    ("🤝 **Networking**", "https://dev.to", "Developer community and networking")
                ]
            }
        }
        
        resource_data = resources.get(category, resources["learning"])
        
        embed = create_embed(
            resource_data["title"],
            resource_data["description"],
            discord.Color.purple()
        )
        
        for name, url, description in resource_data["items"]:
            embed.add_field(
                name=name,
                value=f"[Visit]({url})\n*{description}*",
                inline=False
            )
        
        embed.add_field(
            name="💡 Pro Tip",
            value="Bookmark these resources and make learning a daily habit! Consistency is key to mastering programming.",
            inline=False
        )
        
        embed.set_footer(text="Use /resources <category> to explore different resource categories")
        
        await interaction.response.send_message(embed=embed)
    
    def _get_next_rank_info(self, current_rank: str, current_points: int) -> Optional[dict]:
        """Get information about the next rank."""
        rank_thresholds = {
            'newbie': {'next': 'junior', 'points': 100},
            'junior': {'next': 'intermediate', 'points': 300},
            'intermediate': {'next': 'advanced', 'points': 600},
            'advanced': {'next': 'expert', 'points': 1000},
            'expert': {'next': 'master', 'points': 1500},
            'master': {'next': 'grandmaster', 'points': 2500},
        }
        
        if current_rank.lower() in rank_thresholds:
            next_info = rank_thresholds[current_rank.lower()]
            return {'rank': next_info['next'], 'points': next_info['points']}
        
        return None
    
    def _create_progress_bar(self, current: int, target: int, length: int = 10) -> str:
        """Create a visual progress bar."""
        if target == 0:
            return "█" * length
        
        filled = int((current / target) * length)
        empty = length - filled
        
        return "█" * filled + "░" * empty + f" {(current/target*100):.1f}%"

async def setup(bot):
    await bot.add_cog(EmbedCommandsCog(bot))
