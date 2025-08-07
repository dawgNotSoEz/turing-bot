"""
Daily Maintenance Tasks
Background tasks that run daily for system maintenance.
"""

import logging
from datetime import datetime, timezone, timedelta

import discord
from config.database import get_session
from database.models import User, Challenge, Submission, Achievement, RankLevel, SubmissionStatus
from services.challenge_service import ChallengeService
from services.ranking_service import RankingService
from services.member_service import MemberService
from sqlalchemy import select, update, and_, func

logger = logging.getLogger(__name__)

async def run_daily_maintenance(bot):
    """Run daily maintenance tasks."""
    logger.info("Starting daily maintenance tasks...")
    
    try:
        # Update user activity status
        await update_user_activity_status(bot)
        
        # Clean up old data
        await cleanup_old_data(bot)
        
        # Update rankings
        await update_rankings(bot)
        
        # Check for rank progressions
        await check_rank_progressions(bot)
        
        # Check for expired challenges
        await check_expired_challenges(bot)
        
        # Send submission reminders
        await send_submission_reminders(bot)
        
        # Update achievements
        await update_achievements(bot)
        
        logger.info("Daily maintenance tasks completed successfully")
        
    except Exception as e:
        logger.error(f"Daily maintenance failed: {e}")

async def update_user_activity_status(bot):
    """Update user activity status based on Discord presence and last interaction."""
    logger.info("Updating user activity status...")
    
    async with get_session() as session:
        try:
            # Get all users who haven't been active in 30 days
            thirty_days_ago = datetime.now(timezone.utc) - timedelta(days=30)
            
            inactive_users = await session.execute(
                select(User).where(
                    and_(
                        User.last_active < thirty_days_ago,
                        User.is_active == True
                    )
                )
            )
            
            inactive_count = 0
            for user in inactive_users.scalars():
                # Check if user is still in the Discord server
                guild = bot.get_guild(bot.guild_id) if hasattr(bot, 'guild_id') else None
                
                if guild:
                    member = guild.get_member(user.user_id)
                    if not member:
                        # User left the server, mark as inactive
                        user.is_active = False
                        inactive_count += 1
                        logger.info(f"Marked user {user.username} as inactive (left server)")
            
            await session.commit()
            
            if inactive_count > 0:
                logger.info(f"Updated activity status for {inactive_count} users")
                
        except Exception as e:
            logger.error(f"Failed to update user activity status: {e}")

async def cleanup_old_data(bot):
    """Clean up old data from database."""
    logger.info("Cleaning up old data...")
    
    async with get_session() as session:
        try:
            # Clean up old pending submissions (older than 2 weeks)
            two_weeks_ago = datetime.now(timezone.utc) - timedelta(weeks=2)
            
            old_pending = await session.execute(
                select(Submission).where(
                    and_(
                        Submission.review_status == SubmissionStatus.PENDING,
                        Submission.submission_time < two_weeks_ago
                    )
                )
            )
            
            cleanup_count = 0
            for submission in old_pending.scalars():
                # Auto-reject very old pending submissions
                submission.review_status = SubmissionStatus.REJECTED
                submission.reviewer_notes = "Auto-rejected due to extended review period"
                submission.reviewed_at = datetime.now(timezone.utc)
                cleanup_count += 1
            
            await session.commit()
            
            if cleanup_count > 0:
                logger.info(f"Auto-rejected {cleanup_count} old pending submissions")
                
        except Exception as e:
            logger.error(f"Failed to cleanup old data: {e}")

async def update_rankings(bot):
    """Update user rankings and leaderboards."""
    logger.info("Updating rankings...")
    
    async with get_session() as session:
        try:
            ranking_service = RankingService()
            
            # Recalculate all user rankings
            await ranking_service.recalculate_all_rankings(session)
            
            # Update cached leaderboards (if implemented)
            # This could cache top users by rank, department, etc.
            
            logger.info("Rankings updated successfully")
            
        except Exception as e:
            logger.error(f"Failed to update rankings: {e}")

async def check_rank_progressions(bot):
    """Check for users eligible for rank progression."""
    logger.info("Checking rank progressions...")
    
    async with get_session() as session:
        try:
            ranking_service = RankingService()
            
            # Get all active users
            users = await session.execute(
                select(User).where(User.is_active == True)
            )
            
            promotion_count = 0
            for user in users.scalars():
                # Check if user qualifies for auto-promotion
                new_rank = await ranking_service.calculate_eligible_rank(session, user.user_id)
                
                if new_rank and new_rank != user.current_rank:
                    # Auto-promote if it's just one level up
                    current_rank_value = list(RankLevel).index(RankLevel(user.current_rank))
                    new_rank_value = list(RankLevel).index(new_rank)
                    
                    if new_rank_value == current_rank_value + 1:
                        old_rank = user.current_rank
                        user.current_rank = new_rank
                        
                        # Update best rank if needed
                        if new_rank_value > list(RankLevel).index(RankLevel(user.best_rank)):
                            user.best_rank = new_rank
                        
                        promotion_count += 1
                        
                        # Send congratulations message
                        await send_rank_promotion_message(bot, user, old_rank, new_rank)
                        
                        logger.info(f"Auto-promoted {user.username} from {old_rank} to {new_rank}")
            
            await session.commit()
            
            if promotion_count > 0:
                logger.info(f"Processed {promotion_count} rank promotions")
                
        except Exception as e:
            logger.error(f"Failed to check rank progressions: {e}")

async def check_expired_challenges(bot):
    """Check for expired challenges and auto-end them."""
    logger.info("Checking for expired challenges...")
    
    try:
        # Get the challenges cog and run auto-end
        challenges_cog = bot.get_cog('ChallengesCog')
        if challenges_cog:
            await challenges_cog.auto_end_expired_challenges()
        
    except Exception as e:
        logger.error(f"Failed to check expired challenges: {e}")

async def send_submission_reminders(bot):
    """Send reminders for pending submissions and upcoming deadlines."""
    logger.info("Checking for submission reminders...")
    
    async with get_session() as session:
        try:
            # Get current active challenge
            challenge_service = ChallengeService()
            current_challenge = await challenge_service.get_current_challenge(session)
            
            if not current_challenge:
                return
            
            # Check if we should send reminders (Wednesday and Friday)
            now = datetime.now(timezone.utc)
            weekday = now.weekday()  # Monday = 0, Sunday = 6
            
            if weekday in [2, 4]:  # Wednesday or Friday
                time_remaining = current_challenge.end_date - now
                
                if time_remaining.days <= 2:  # Less than 2 days remaining
                    await send_challenge_deadline_reminder(bot, current_challenge, time_remaining)
                elif current_challenge.total_submissions < 5:  # Low participation
                    await send_challenge_participation_reminder(bot, current_challenge)
        
        except Exception as e:
            logger.error(f"Failed to send submission reminders: {e}")

async def update_achievements(bot):
    """Check and award new achievements."""
    logger.info("Checking for new achievements...")
    
    async with get_session() as session:
        try:
            # Get all active users
            users = await session.execute(
                select(User).where(User.is_active == True)
            )
            
            achievement_count = 0
            for user in users.scalars():
                new_achievements = await check_user_achievements(session, user)
                achievement_count += len(new_achievements)
                
                # Send achievement notifications
                for achievement in new_achievements:
                    await send_achievement_notification(bot, user, achievement)
            
            if achievement_count > 0:
                logger.info(f"Awarded {achievement_count} new achievements")
        
        except Exception as e:
            logger.error(f"Failed to update achievements: {e}")

async def check_user_achievements(session, user: User) -> list:
    """Check what achievements a user has earned."""
    new_achievements = []
    
    try:
        # Get existing achievements for this user
        existing = await session.execute(
            select(Achievement.achievement_type).where(Achievement.user_id == user.id)
        )
        existing_types = set(existing.scalars())
        
        # Check for submission-based achievements
        if user.total_submissions >= 1 and "first_submission" not in existing_types:
            achievement = Achievement(
                user_id=user.id,
                achievement_type="first_submission",
                title="First Steps",
                description="Submitted your first challenge solution!",
                icon_emoji="👶",
                points_value=10,
                rarity="common"
            )
            session.add(achievement)
            new_achievements.append(achievement)
        
        if user.total_submissions >= 5 and "regular_contributor" not in existing_types:
            achievement = Achievement(
                user_id=user.id,
                achievement_type="regular_contributor",
                title="Regular Contributor",
                description="Submitted 5 challenge solutions!",
                icon_emoji="📝",
                points_value=25,
                rarity="rare"
            )
            session.add(achievement)
            new_achievements.append(achievement)
        
        if user.successful_submissions >= 3 and "skilled_coder" not in existing_types:
            achievement = Achievement(
                user_id=user.id,
                achievement_type="skilled_coder",
                title="Skilled Coder",
                description="Had 3 successful submissions approved!",
                icon_emoji="💻",
                points_value=50,
                rarity="epic"
            )
            session.add(achievement)
            new_achievements.append(achievement)
        
        # Check for points-based achievements
        if user.total_points >= 100 and "century_club" not in existing_types:
            achievement = Achievement(
                user_id=user.id,
                achievement_type="century_club",
                title="Century Club",
                description="Earned 100 total points!",
                icon_emoji="💯",
                points_value=20,
                rarity="rare"
            )
            session.add(achievement)
            new_achievements.append(achievement)
        
        # Check for rank-based achievements
        if user.current_rank != RankLevel.NEWBIE and "rank_climber" not in existing_types:
            achievement = Achievement(
                user_id=user.id,
                achievement_type="rank_climber",
                title="Rank Climber",
                description="Advanced beyond Newbie rank!",
                icon_emoji="🎯",
                points_value=30,
                rarity="rare"
            )
            session.add(achievement)
            new_achievements.append(achievement)
        
        await session.commit()
        
    except Exception as e:
        logger.error(f"Failed to check achievements for user {user.id}: {e}")
    
    return new_achievements

async def send_rank_promotion_message(bot, user: User, old_rank: str, new_rank: str):
    """Send a congratulations message for rank promotion."""
    try:
        # Get the user from Discord
        discord_user = bot.get_user(user.user_id)
        if not discord_user:
            return
        
        # Send DM
        embed = discord.Embed(
            title="🎉 Rank Promotion!",
            description=f"Congratulations! You've been promoted from **{old_rank.title()}** to **{new_rank.title()}**!",
            color=discord.Color.gold()
        )
        
        embed.add_field(
            name="Keep it up!",
            value="Continue participating in challenges and activities to climb even higher!",
            inline=False
        )
        
        await discord_user.send(embed=embed)
        
    except Exception as e:
        logger.error(f"Failed to send rank promotion message to {user.user_id}: {e}")

async def send_achievement_notification(bot, user: User, achievement: Achievement):
    """Send notification for new achievement."""
    try:
        discord_user = bot.get_user(user.user_id)
        if not discord_user:
            return
        
        embed = discord.Embed(
            title=f"{achievement.icon_emoji} Achievement Unlocked!",
            description=f"**{achievement.title}**\n{achievement.description}",
            color=discord.Color.gold()
        )
        
        embed.add_field(
            name="Reward",
            value=f"+{achievement.points_value} points",
            inline=True
        )
        
        embed.add_field(
            name="Rarity",
            value=achievement.rarity.title(),
            inline=True
        )
        
        await discord_user.send(embed=embed)
        
    except Exception as e:
        logger.error(f"Failed to send achievement notification to {user.user_id}: {e}")

async def send_challenge_deadline_reminder(bot, challenge: Challenge, time_remaining: timedelta):
    """Send deadline reminder for current challenge."""
    try:
        # This could post to a general channel or DM users who haven't submitted
        pass  # Implementation depends on bot configuration
        
    except Exception as e:
        logger.error(f"Failed to send challenge deadline reminder: {e}")

async def send_challenge_participation_reminder(bot, challenge: Challenge):
    """Send participation reminder for low-participation challenges."""
    try:
        # This could post to encourage more participation
        pass  # Implementation depends on bot configuration
        
    except Exception as e:
        logger.error(f"Failed to send challenge participation reminder: {e}")
