"""
Challenge Service
Business logic for challenge management.
"""

import logging
from datetime import datetime, timezone, timedelta
from typing import Optional, List

from sqlalchemy import select, update, and_, desc, func
from sqlalchemy.ext.asyncio import AsyncSession

from database.models import Challenge, Submission, User, DifficultyLevel, SubmissionStatus
from utils.helpers import parse_github_url

logger = logging.getLogger(__name__)

class ChallengeService:
    """Service class for challenge-related operations."""
    
    async def create_challenge(
        self,
        session: AsyncSession,
        week_number: int,
        year: int,
        title: str,
        description: str,
        difficulty_level: DifficultyLevel,
        start_date: datetime,
        end_date: datetime,
        max_points: int
    ) -> Challenge:
        """Create a new challenge."""
        
        challenge = Challenge(
            week_number=week_number,
            year=year,
            title=title,
            description=description,
            difficulty_level=difficulty_level,
            start_date=start_date,
            end_date=end_date,
            max_points=max_points
        )
        
        session.add(challenge)
        await session.commit()
        await session.refresh(challenge)
        
        logger.info(f"Created challenge: {title} (Week {week_number}/{year})")
        return challenge
    
    async def get_current_challenge(self, session: AsyncSession) -> Optional[Challenge]:
        """Get the currently active challenge."""
        now = datetime.now(timezone.utc)
        
        stmt = select(Challenge).where(
            and_(
                Challenge.is_active == True,
                Challenge.start_date <= now,
                Challenge.end_date >= now
            )
        )
        
        result = await session.execute(stmt)
        return result.scalar_one_or_none()
    
    async def get_latest_challenge(self, session: AsyncSession) -> Optional[Challenge]:
        """Get the most recently created challenge."""
        stmt = select(Challenge).order_by(desc(Challenge.created_at)).limit(1)
        
        result = await session.execute(stmt)
        return result.scalar_one_or_none()
    
    async def get_challenge_by_id(self, session: AsyncSession, challenge_id: int) -> Optional[Challenge]:
        """Get challenge by ID."""
        stmt = select(Challenge).where(Challenge.id == challenge_id)
        
        result = await session.execute(stmt)
        return result.scalar_one_or_none()
    
    async def get_challenges_by_week(
        self, 
        session: AsyncSession, 
        week_number: int, 
        year: int
    ) -> List[Challenge]:
        """Get challenges for a specific week."""
        stmt = select(Challenge).where(
            and_(
                Challenge.week_number == week_number,
                Challenge.year == year
            )
        ).order_by(Challenge.created_at)
        
        result = await session.execute(stmt)
        return result.scalars().all()
    
    async def start_challenge(self, session: AsyncSession, challenge_id: int) -> bool:
        """Start a challenge (set as active)."""
        # First, deactivate any currently active challenges
        await session.execute(
            update(Challenge)
            .where(Challenge.is_active == True)
            .values(is_active=False)
        )
        
        # Activate the specified challenge
        stmt = (
            update(Challenge)
            .where(Challenge.id == challenge_id)
            .values(is_active=True)
        )
        
        result = await session.execute(stmt)
        await session.commit()
        
        return result.rowcount > 0
    
    async def end_challenge(self, session: AsyncSession, challenge_id: int) -> bool:
        """End a challenge (set as inactive and completed)."""
        stmt = (
            update(Challenge)
            .where(Challenge.id == challenge_id)
            .values(is_active=False, is_completed=True)
        )
        
        result = await session.execute(stmt)
        await session.commit()
        
        return result.rowcount > 0
    
    async def update_announcement_message(
        self, 
        session: AsyncSession, 
        challenge_id: int, 
        message_id: int
    ) -> bool:
        """Update challenge announcement message ID."""
        stmt = (
            update(Challenge)
            .where(Challenge.id == challenge_id)
            .values(announcement_message_id=message_id)
        )
        
        result = await session.execute(stmt)
        await session.commit()
        
        return result.rowcount > 0
    
    async def create_submission(
        self,
        session: AsyncSession,
        user_id: int,
        challenge_id: int,
        github_repo_link: str
    ) -> Submission:
        """Create a new submission."""
        
        # Parse GitHub URL for additional info
        github_info = parse_github_url(github_repo_link)
        
        # Check if submission is late
        challenge = await self.get_challenge_by_id(session, challenge_id)
        is_late = datetime.now(timezone.utc) > challenge.end_date if challenge else False
        
        submission = Submission(
            user_id=user_id,
            challenge_id=challenge_id,
            github_repo_link=github_repo_link,
            is_late=is_late,
            review_status=SubmissionStatus.PENDING
        )
        
        session.add(submission)
        
        # Update challenge submission count
        if challenge:
            challenge.total_submissions += 1
        
        # Update user submission count
        user_stmt = (
            update(User)
            .where(User.user_id == user_id)
            .values(
                total_submissions=User.total_submissions + 1,
                last_active=datetime.now(timezone.utc)
            )
        )
        await session.execute(user_stmt)
        
        await session.commit()
        await session.refresh(submission)
        
        logger.info(f"Submission created: User {user_id}, Challenge {challenge_id}")
        return submission
    
    async def get_user_submission(
        self, 
        session: AsyncSession, 
        user_id: int, 
        challenge_id: int
    ) -> Optional[Submission]:
        """Get user's submission for a specific challenge."""
        stmt = select(Submission).where(
            and_(
                Submission.user_id == user_id,
                Submission.challenge_id == challenge_id
            )
        )
        
        result = await session.execute(stmt)
        return result.scalar_one_or_none()
    
    async def get_submissions_for_challenge(
        self, 
        session: AsyncSession, 
        challenge_id: int,
        status: Optional[SubmissionStatus] = None
    ) -> List[Submission]:
        """Get all submissions for a challenge."""
        conditions = [Submission.challenge_id == challenge_id]
        
        if status:
            conditions.append(Submission.review_status == status)
        
        stmt = select(Submission).where(and_(*conditions)).order_by(Submission.submission_time)
        
        result = await session.execute(stmt)
        return result.scalars().all()
    
    async def get_user_submissions(
        self, 
        session: AsyncSession, 
        user_id: int,
        limit: Optional[int] = None
    ) -> List[Submission]:
        """Get all submissions by a user."""
        stmt = select(Submission).where(
            Submission.user_id == user_id
        ).order_by(desc(Submission.submission_time))
        
        if limit:
            stmt = stmt.limit(limit)
        
        result = await session.execute(stmt)
        return result.scalars().all()
    
    async def update_submission_status(
        self,
        session: AsyncSession,
        submission_id: int,
        status: SubmissionStatus,
        points_awarded: Optional[int] = None,
        reviewer_notes: Optional[str] = None,
        reviewed_by: Optional[int] = None
    ) -> bool:
        """Update submission review status and details."""
        
        update_values = {
            'review_status': status,
            'reviewed_at': datetime.now(timezone.utc)
        }
        
        if points_awarded is not None:
            update_values['points_awarded'] = points_awarded
        
        if reviewer_notes:
            update_values['reviewer_notes'] = reviewer_notes
        
        if reviewed_by:
            update_values['reviewed_by'] = reviewed_by
        
        stmt = (
            update(Submission)
            .where(Submission.id == submission_id)
            .values(**update_values)
        )
        
        result = await session.execute(stmt)
        
        # If submission is approved, update user points
        if status == SubmissionStatus.APPROVED and points_awarded:
            # Get submission details
            submission_stmt = select(Submission).where(Submission.id == submission_id)
            submission_result = await session.execute(submission_stmt)
            submission = submission_result.scalar_one_or_none()
            
            if submission:
                # Update user points
                user_stmt = (
                    update(User)
                    .where(User.user_id == submission.user_id)
                    .values(
                        current_points=User.current_points + points_awarded,
                        total_points=User.total_points + points_awarded,
                        successful_submissions=User.successful_submissions + 1
                    )
                )
                await session.execute(user_stmt)
                
                # Update challenge successful submissions count
                challenge_stmt = (
                    update(Challenge)
                    .where(Challenge.id == submission.challenge_id)
                    .values(successful_submissions=Challenge.successful_submissions + 1)
                )
                await session.execute(challenge_stmt)
        
        await session.commit()
        return result.rowcount > 0
    
    async def get_challenge_stats(self, session: AsyncSession, challenge_id: int) -> dict:
        """Get statistics for a challenge."""
        # Total submissions
        total_stmt = select(func.count(Submission.id)).where(
            Submission.challenge_id == challenge_id
        )
        total_result = await session.execute(total_stmt)
        total_submissions = total_result.scalar() or 0
        
        # Approved submissions
        approved_stmt = select(func.count(Submission.id)).where(
            and_(
                Submission.challenge_id == challenge_id,
                Submission.review_status == SubmissionStatus.APPROVED
            )
        )
        approved_result = await session.execute(approved_stmt)
        approved_submissions = approved_result.scalar() or 0
        
        # Pending submissions
        pending_stmt = select(func.count(Submission.id)).where(
            and_(
                Submission.challenge_id == challenge_id,
                Submission.review_status == SubmissionStatus.PENDING
            )
        )
        pending_result = await session.execute(pending_stmt)
        pending_submissions = pending_result.scalar() or 0
        
        # Average score
        avg_stmt = select(func.avg(Submission.points_awarded)).where(
            and_(
                Submission.challenge_id == challenge_id,
                Submission.review_status == SubmissionStatus.APPROVED
            )
        )
        avg_result = await session.execute(avg_stmt)
        avg_score = avg_result.scalar() or 0
        
        return {
            'total_submissions': total_submissions,
            'approved_submissions': approved_submissions,
            'pending_submissions': pending_submissions,
            'rejected_submissions': total_submissions - approved_submissions - pending_submissions,
            'approval_rate': (approved_submissions / total_submissions * 100) if total_submissions > 0 else 0,
            'average_score': float(avg_score) if avg_score else 0
        }
    
    async def get_weekly_challenges(
        self, 
        session: AsyncSession, 
        weeks_back: int = 4
    ) -> List[Challenge]:
        """Get challenges from the last N weeks."""
        start_date = datetime.now(timezone.utc) - timedelta(weeks=weeks_back)
        
        stmt = select(Challenge).where(
            Challenge.created_at >= start_date
        ).order_by(desc(Challenge.week_number), desc(Challenge.year))
        
        result = await session.execute(stmt)
        return result.scalars().all()
    
    async def check_plagiarism(
        self, 
        session: AsyncSession, 
        submission_id: int
    ) -> dict:
        """Basic plagiarism check for a submission."""
        # This is a placeholder for more sophisticated plagiarism detection
        # In a real implementation, you might:
        # 1. Compare code similarity with other submissions
        # 2. Check against known solutions online
        # 3. Use external plagiarism detection APIs
        
        # For now, just return a basic check
        submission = await session.get(Submission, submission_id)
        if not submission:
            return {'is_suspicious': False, 'confidence': 0, 'reason': 'Submission not found'}
        
        # Simple checks
        suspicious_indicators = []
        
        # Check submission timing (very quick submissions might be suspicious)
        challenge = await session.get(Challenge, submission.challenge_id)
        if challenge:
            time_diff = submission.submission_time - challenge.start_date
            if time_diff.total_seconds() < 300:  # Less than 5 minutes
                suspicious_indicators.append('Very quick submission')
        
        # Check for multiple submissions from same repository
        similar_submissions = await session.execute(
            select(Submission).where(
                and_(
                    Submission.github_repo_link == submission.github_repo_link,
                    Submission.challenge_id == submission.challenge_id,
                    Submission.id != submission.id
                )
            )
        )
        
        if similar_submissions.scalars().first():
            suspicious_indicators.append('Duplicate repository link')
        
        is_suspicious = len(suspicious_indicators) > 0
        confidence = min(len(suspicious_indicators) * 0.3, 1.0)
        
        return {
            'is_suspicious': is_suspicious,
            'confidence': confidence,
            'indicators': suspicious_indicators,
            'recommendation': 'manual_review' if is_suspicious else 'auto_approve'
        }
