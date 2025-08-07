"""
Weekly Challenge Monitoring
Background tasks for managing the weekly challenge lifecycle.
"""

import logging
from datetime import datetime, timezone, timedelta

import discord
from config.database import get_session
from database.models import Challenge, Submission, User, DifficultyLevel, SubmissionStatus
from services.challenge_service import ChallengeService
from config.settings import settings
from sqlalchemy import select, and_, func

logger = logging.getLogger(__name__)

async def monitor_challenge_status(bot):
    """Monitor and manage weekly challenge status."""
    logger.info("Monitoring weekly challenge status...")
    
    try:
        # Check if current challenge should end
        await check_challenge_end_time(bot)
        
        # Send reminders if needed
        await send_challenge_reminders(bot)
        
        # Check for new challenge creation
        await check_new_challenge_needed(bot)
        
        # Update challenge statistics
        await update_challenge_statistics(bot)
        
    except Exception as e:
        logger.error(f"Challenge monitoring failed: {e}")

async def check_challenge_end_time(bot):
    """Check if current challenge should end."""
    logger.info("Checking challenge end time...")
    
    async with get_session() as session:
        try:
            challenge_service = ChallengeService()
            
            # Get current active challenge
            current_challenge = await challenge_service.get_current_challenge(session)
            
            if not current_challenge:
                logger.info("No active challenge found")
                return
            
            now = datetime.now(timezone.utc)
            
            # Check if challenge has expired
            if now > current_challenge.end_date:
                logger.info(f"Challenge '{current_challenge.title}' has expired, auto-ending...")
                
                # Get challenges cog to handle the ending
                challenges_cog = bot.get_cog('ChallengesCog')
                if challenges_cog:
                    await challenges_cog.auto_end_expired_challenges()
                else:
                    # Fallback: end challenge directly
                    await challenge_service.end_challenge(session, current_challenge.id)
                    logger.info(f"Auto-ended challenge: {current_challenge.title}")
            
            # Check if it's close to deadline (24 hours)
            elif (current_challenge.end_date - now).total_seconds() <= 86400:
                await send_final_reminder(bot, current_challenge)
                
        except Exception as e:
            logger.error(f"Failed to check challenge end time: {e}")

async def send_challenge_reminders(bot):
    """Send challenge participation reminders."""
    logger.info("Checking for reminder schedules...")
    
    async with get_session() as session:
        try:
            challenge_service = ChallengeService()
            current_challenge = await challenge_service.get_current_challenge(session)
            
            if not current_challenge:
                return
            
            now = datetime.now(timezone.utc)
            weekday = now.weekday()  # Monday = 0, Sunday = 6
            
            # Send reminders on Wednesday (2) and Friday (4)
            if weekday in [2, 4]:
                time_remaining = current_challenge.end_date - now
                
                # Only send if there's more than 12 hours left
                if time_remaining.total_seconds() > 43200:
                    if weekday == 2:  # Wednesday - mid-week reminder
                        await send_midweek_reminder(bot, current_challenge, time_remaining)
                    elif weekday == 4:  # Friday - weekend reminder
                        await send_weekend_reminder(bot, current_challenge, time_remaining)
                        
        except Exception as e:
            logger.error(f"Failed to send challenge reminders: {e}")

async def check_new_challenge_needed(bot):
    """Check if a new challenge should be created."""
    logger.info("Checking if new challenge needed...")
    
    async with get_session() as session:
        try:
            now = datetime.now(timezone.utc)
            
            # Check if it's Monday and no active challenge exists
            if now.weekday() == 0:  # Monday
                challenge_service = ChallengeService()
                current_challenge = await challenge_service.get_current_challenge(session)
                
                if not current_challenge:
                    # Check if there's a challenge for this week
                    week_number = now.isocalendar()[1]
                    year = now.year
                    
                    week_challenges = await challenge_service.get_challenges_by_week(
                        session, week_number, year
                    )
                    
                    if not week_challenges:
                        logger.info(f"No challenge found for week {week_number}/{year}")
                        # Could automatically create a challenge or notify admins
                        await notify_admins_new_challenge_needed(bot, week_number, year)
                    else:
                        # Start the most recent challenge for this week
                        latest_challenge = max(week_challenges, key=lambda c: c.created_at)
                        if not latest_challenge.is_active:
                            await challenge_service.start_challenge(session, latest_challenge.id)
                            
                            # Post announcement
                            challenges_cog = bot.get_cog('ChallengesCog')
                            if challenges_cog:
                                await challenges_cog._post_challenge_announcement(latest_challenge)
                            
                            logger.info(f"Started challenge for week {week_number}/{year}: {latest_challenge.title}")
                            
        except Exception as e:
            logger.error(f"Failed to check for new challenge: {e}")

async def update_challenge_statistics(bot):
    """Update challenge statistics and metrics."""
    logger.info("Updating challenge statistics...")
    
    async with get_session() as session:
        try:
            challenge_service = ChallengeService()
            current_challenge = await challenge_service.get_current_challenge(session)
            
            if not current_challenge:
                return
            
            # Update submission count
            submission_count = await session.execute(
                select(func.count(Submission.id)).where(
                    Submission.challenge_id == current_challenge.id
                )
            )
            total_submissions = submission_count.scalar() or 0
            
            # Update successful submissions count
            successful_count = await session.execute(
                select(func.count(Submission.id)).where(
                    and_(
                        Submission.challenge_id == current_challenge.id,
                        Submission.review_status == SubmissionStatus.APPROVED
                    )
                )
            )
            successful_submissions = successful_count.scalar() or 0
            
            # Update challenge record
            if (current_challenge.total_submissions != total_submissions or 
                current_challenge.successful_submissions != successful_submissions):
                
                current_challenge.total_submissions = total_submissions
                current_challenge.successful_submissions = successful_submissions
                await session.commit()
                
                logger.info(f"Updated stats for '{current_challenge.title}': "
                          f"{total_submissions} total, {successful_submissions} successful")
                          
        except Exception as e:
            logger.error(f"Failed to update challenge statistics: {e}")

async def send_midweek_reminder(bot, challenge: Challenge, time_remaining: timedelta):
    """Send mid-week reminder about ongoing challenge."""
    if not settings.WEEKLY_CHALLENGE_CHANNEL_ID:
        return
    
    channel = bot.get_channel(settings.WEEKLY_CHALLENGE_CHANNEL_ID)
    if not channel:
        return
    
    try:
        days = time_remaining.days
        hours, remainder = divmod(time_remaining.seconds, 3600)
        
        embed = discord.Embed(
            title="⏰ Mid-Week Challenge Reminder",
            description=f"Don't forget about this week's challenge: **{challenge.title}**",
            color=discord.Color.blue()
        )
        
        embed.add_field(
            name="⌛ Time Remaining",
            value=f"**{days}** days, **{hours}** hours",
            inline=True
        )
        
        embed.add_field(
            name="📊 Current Stats",
            value=(
                f"**Difficulty:** {challenge.difficulty_level.title()}\n"
                f"**Submissions:** {challenge.total_submissions}\n"
                f"**Max Points:** {challenge.max_points}"
            ),
            inline=True
        )
        
        embed.add_field(
            name="🎯 How to Participate",
            value="Use `/challenge submit <github_link>` with your solution!",
            inline=False
        )
        
        embed.set_footer(text="Need help? Use /challenge current for details!")
        
        await channel.send(embed=embed)
        logger.info("Sent mid-week challenge reminder")
        
    except Exception as e:
        logger.error(f"Failed to send mid-week reminder: {e}")

async def send_weekend_reminder(bot, challenge: Challenge, time_remaining: timedelta):
    """Send weekend reminder about ongoing challenge."""
    if not settings.WEEKLY_CHALLENGE_CHANNEL_ID:
        return
    
    channel = bot.get_channel(settings.WEEKLY_CHALLENGE_CHANNEL_ID)
    if not channel:
        return
    
    try:
        days = time_remaining.days
        hours, remainder = divmod(time_remaining.seconds, 3600)
        
        embed = discord.Embed(
            title="🔔 Weekend Challenge Reminder",
            description=f"Weekend is perfect for coding! Work on: **{challenge.title}**",
            color=discord.Color.orange()
        )
        
        embed.add_field(
            name="⏰ Deadline Approaching",
            value=f"Only **{days}** days, **{hours}** hours left!",
            inline=True
        )
        
        embed.add_field(
            name="🏆 Potential Rewards",
            value=f"Up to **{challenge.max_points}** points awaiting!",
            inline=True
        )
        
        embed.add_field(
            name="💡 Weekend Coding Tips",
            value=(
                "• Break the problem into smaller parts\n"
                "• Test your solution thoroughly\n"
                "• Write clean, commented code\n"
                "• Don't wait until the last minute!"
            ),
            inline=False
        )
        
        embed.set_footer(text="You've got this! 💪")
        
        await channel.send(embed=embed)
        logger.info("Sent weekend challenge reminder")
        
    except Exception as e:
        logger.error(f"Failed to send weekend reminder: {e}")

async def send_final_reminder(bot, challenge: Challenge):
    """Send final 24-hour reminder."""
    if not settings.WEEKLY_CHALLENGE_CHANNEL_ID:
        return
    
    channel = bot.get_channel(settings.WEEKLY_CHALLENGE_CHANNEL_ID)
    if not channel:
        return
    
    try:
        time_remaining = challenge.end_date - datetime.now(timezone.utc)
        hours = int(time_remaining.total_seconds() // 3600)
        
        embed = discord.Embed(
            title="🚨 FINAL REMINDER - Challenge Ending Soon!",
            description=f"**{challenge.title}** ends in approximately **{hours} hours**!",
            color=discord.Color.red()
        )
        
        embed.add_field(
            name="⏳ Last Chance",
            value="This is your final opportunity to submit your solution!",
            inline=True
        )
        
        embed.add_field(
            name="📝 Submit Now",
            value="Use `/challenge submit <github_link>`",
            inline=True
        )
        
        embed.add_field(
            name="⚡ Quick Tips",
            value=(
                "• Submit even if not perfect\n"
                "• Partial solutions get partial points\n"
                "• Better to submit than miss out!"
            ),
            inline=False
        )
        
        embed.set_footer(text=f"Deadline: {challenge.end_date.strftime('%Y-%m-%d %H:%M UTC')}")
        
        await channel.send("@everyone", embed=embed)
        logger.info("Sent final 24-hour reminder")
        
    except Exception as e:
        logger.error(f"Failed to send final reminder: {e}")

async def notify_admins_new_challenge_needed(bot, week_number: int, year: int):
    """Notify administrators that a new challenge is needed."""
    try:
        # This would send a message to admin channel or DM key people
        # For now, just log
        logger.warning(f"New challenge needed for week {week_number}/{year}")
        
        # Could implement:
        # - Send message to admin channel
        # - DM lead mentors
        # - Create a task/reminder
        
    except Exception as e:
        logger.error(f"Failed to notify admins about new challenge needed: {e}")

async def auto_create_challenge_template(bot, week_number: int, year: int):
    """Auto-create a basic challenge template for admins to fill out."""
    try:
        # This could create a basic challenge structure
        # that admins can then customize and activate
        logger.info(f"Could auto-create template for week {week_number}/{year}")
        
    except Exception as e:
        logger.error(f"Failed to auto-create challenge template: {e}")
