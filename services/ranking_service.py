"""
Ranking Service
Business logic for leaderboard and ranking system.
"""

import logging
from datetime import datetime, timezone, timedelta
from typing import Optional, List, Dict

from sqlalchemy import select, update, and_, desc, func, or_
from sqlalchemy.ext.asyncio import AsyncSession

from database.models import User, Department, RankLevel, Achievement, Submission

logger = logging.getLogger(__name__)

class RankingService:
    """Service class for ranking and leaderboard operations."""
    
    async def get_leaderboard(
        self,
        session: AsyncSession,
        scope: str = "alltime",
        department: Optional[Department] = None,
        limit: int = 10
    ) -> List[User]:
        """Get leaderboard based on scope and filters."""
        
        conditions = [User.is_active == True]
        
        # Add department filter if specified
        if department:
            conditions.append(User.department == department)
        
        # Base query
        if scope == "alltime":
            order_by = desc(User.total_points)
        else:
            order_by = desc(User.current_points)
        
        # For weekly/monthly, we would need additional filtering
        # This is simplified - in production you'd track points by timeframe
        if scope in ["weekly", "monthly"]:
            # For now, use current points as approximation
            # In a real system, you'd have time-based point tracking
            order_by = desc(User.current_points)
        
        stmt = select(User).where(
            and_(*conditions)
        ).order_by(order_by).limit(limit)
        
        result = await session.execute(stmt)
        return result.scalars().all()
    
    async def get_user_by_discord_id(self, session: AsyncSession, user_id: int) -> Optional[User]:
        """Get user by Discord ID."""
        stmt = select(User).where(User.user_id == user_id)
        result = await session.execute(stmt)
        return result.scalar_one_or_none()
    
    async def get_user_rank_position(self, session: AsyncSession, user_id: int) -> int:
        """Get user's position in the global ranking."""
        # Get user's points
        user = await session.get(User, user_id)
        if not user:
            return 0
        
        # Count users with more points
        stmt = select(func.count(User.id)).where(
            and_(
                User.current_points > user.current_points,
                User.is_active == True
            )
        )
        
        result = await session.execute(stmt)
        higher_ranked = result.scalar() or 0
        
        return higher_ranked + 1
    
    async def get_total_users(self, session: AsyncSession, department: Optional[str] = None) -> int:
        """Get total number of active users."""
        conditions = [User.is_active == True]
        
        if department:
            conditions.append(User.department == Department(department))
        
        stmt = select(func.count(User.id)).where(and_(*conditions))
        result = await session.execute(stmt)
        return result.scalar() or 0
    
    async def get_total_points_distributed(self, session: AsyncSession) -> int:
        """Get total points distributed across all users."""
        stmt = select(func.sum(User.total_points)).where(User.is_active == True)
        result = await session.execute(stmt)
        return result.scalar() or 0
    
    async def get_rank_distribution(self, session: AsyncSession) -> Dict[str, int]:
        """Get distribution of users across rank levels."""
        rank_stats = {}
        
        for rank in RankLevel:
            stmt = select(func.count(User.id)).where(
                and_(
                    User.current_rank == rank,
                    User.is_active == True
                )
            )
            result = await session.execute(stmt)
            rank_stats[rank.value] = result.scalar() or 0
        
        return rank_stats
    
    async def get_top_performers(
        self,
        session: AsyncSession,
        category: str,
        limit: int = 5
    ) -> List[User]:
        """Get top performers in various categories."""
        
        base_conditions = [User.is_active == True]
        
        if category == "active_week":
            # Users active in the last week
            week_ago = datetime.now(timezone.utc) - timedelta(days=7)
            conditions = base_conditions + [User.last_active >= week_ago]
            order_by = desc(User.last_active)
            
        elif category == "success_rate":
            # Users with best success rate (minimum 3 submissions)
            conditions = base_conditions + [User.total_submissions >= 3]
            # Order by success rate calculation
            order_by = desc(User.successful_submissions / User.total_submissions)
            
        elif category == "submissions":
            # Users with most submissions
            conditions = base_conditions
            order_by = desc(User.total_submissions)
            
        elif category == "newest":
            # Newest members
            conditions = base_conditions
            order_by = desc(User.join_date)
            
        elif category == "rising":
            # Users who gained points recently (simplified)
            conditions = base_conditions + [User.current_points > 0]
            order_by = desc(User.current_points)
            
        else:
            # Default to points
            conditions = base_conditions
            order_by = desc(User.current_points)
        
        stmt = select(User).where(
            and_(*conditions)
        ).order_by(order_by).limit(limit)
        
        result = await session.execute(stmt)
        return result.scalars().all()
    
    async def get_recent_achievements(
        self,
        session: AsyncSession,
        user_id: int,
        limit: int = 5
    ) -> List[Achievement]:
        """Get user's recent achievements."""
        stmt = select(Achievement).where(
            Achievement.user_id == user_id
        ).order_by(desc(Achievement.earned_at)).limit(limit)
        
        result = await session.execute(stmt)
        return result.scalars().all()
    
    async def calculate_user_statistics(self, session: AsyncSession, user_id: int) -> Dict:
        """Calculate comprehensive statistics for a user."""
        user = await session.get(User, user_id)
        if not user:
            return {}
        
        # Basic stats from user record
        stats = {
            'total_points': user.total_points,
            'current_points': user.current_points,
            'total_submissions': user.total_submissions,
            'successful_submissions': user.successful_submissions,
            'success_rate': user.success_rate,
            'current_rank': user.current_rank.value,
            'best_rank': user.best_rank.value,
        }
        
        # Get rank position
        rank_position = await self.get_user_rank_position(session, user.id)
        stats['rank_position'] = rank_position
        
        # Get department ranking
        dept_users = await self.get_leaderboard(
            session, 
            scope="alltime", 
            department=user.department, 
            limit=1000
        )
        dept_position = next(
            (i + 1 for i, u in enumerate(dept_users) if u.id == user.id),
            0
        )
        stats['department_position'] = dept_position
        
        # Recent submission stats
        recent_submissions = await self._get_recent_submissions(session, user.user_id, days=30)
        stats['recent_submissions_count'] = len(recent_submissions)
        stats['recent_success_rate'] = (
            sum(1 for s in recent_submissions if s.points_awarded > 0) / len(recent_submissions) * 100
            if recent_submissions else 0
        )
        
        # Activity streak
        stats['activity_streak'] = await self._calculate_activity_streak(session, user.user_id)
        
        return stats
    
    async def _get_recent_submissions(
        self,
        session: AsyncSession,
        user_id: int,
        days: int = 30
    ) -> List[Submission]:
        """Get user's recent submissions."""
        cutoff_date = datetime.now(timezone.utc) - timedelta(days=days)
        
        stmt = select(Submission).where(
            and_(
                Submission.user_id == user_id,
                Submission.submission_time >= cutoff_date
            )
        ).order_by(desc(Submission.submission_time))
        
        result = await session.execute(stmt)
        return result.scalars().all()
    
    async def _calculate_activity_streak(self, session: AsyncSession, user_id: int) -> int:
        """Calculate user's current activity streak in days."""
        # This is a simplified version
        # In a real implementation, you'd track daily activity
        
        user = await self.get_user_by_discord_id(session, user_id)
        if not user or not user.last_active:
            return 0
        
        # Simple calculation based on last active
        days_since_active = (datetime.now(timezone.utc) - user.last_active).days
        
        if days_since_active <= 1:
            return 1  # Active recently
        else:
            return 0  # Not active
    
    async def get_leaderboard_changes(
        self,
        session: AsyncSession,
        timeframe: str = "week"
    ) -> List[Dict]:
        """Get leaderboard position changes over time."""
        # This would require historical tracking
        # For now, return empty list
        # In a real implementation, you'd store historical rankings
        return []
    
    async def predict_next_rank(self, session: AsyncSession, user_id: int) -> Dict:
        """Predict when user might reach next rank."""
        user = await session.get(User, user_id)
        if not user:
            return {}
        
        from config.settings import settings
        
        # Get next rank threshold
        next_rank, points_needed = settings.get_next_rank_threshold(user.current_points)
        
        if points_needed == 0:
            return {'message': 'Already at highest rank'}
        
        # Calculate average points per week based on recent activity
        recent_submissions = await self._get_recent_submissions(session, user.user_id, days=30)
        
        if not recent_submissions:
            return {
                'next_rank': next_rank,
                'points_needed': points_needed,
                'estimated_weeks': 'Unable to estimate - no recent activity'
            }
        
        # Simple estimation based on average points from recent submissions
        total_recent_points = sum(s.points_awarded or 0 for s in recent_submissions)
        weeks_of_data = len(recent_submissions) / 4  # Assuming 4 submissions per week average
        
        if weeks_of_data > 0:
            avg_points_per_week = total_recent_points / weeks_of_data
            if avg_points_per_week > 0:
                estimated_weeks = points_needed / avg_points_per_week
            else:
                estimated_weeks = float('inf')
        else:
            estimated_weeks = float('inf')
        
        return {
            'next_rank': next_rank,
            'points_needed': points_needed,
            'estimated_weeks': min(estimated_weeks, 52) if estimated_weeks != float('inf') else 'Unable to estimate',
            'avg_points_per_week': avg_points_per_week if 'avg_points_per_week' in locals() else 0
        }
    
    async def get_competitive_analysis(
        self,
        session: AsyncSession,
        user_id: int
    ) -> Dict:
        """Get competitive analysis for a user."""
        user = await session.get(User, user_id)
        if not user:
            return {}
        
        # Get users close in ranking
        user_rank = await self.get_user_rank_position(session, user.id)
        
        # Get users ranked just above and below
        nearby_users = await self._get_nearby_ranked_users(session, user_rank, range_size=3)
        
        # Get department competitors
        dept_competitors = await self.get_leaderboard(
            session,
            scope="alltime",
            department=user.department,
            limit=5
        )
        
        # Find position in department
        dept_position = next(
            (i + 1 for i, u in enumerate(dept_competitors) if u.id == user.id),
            0
        )
        
        return {
            'global_rank': user_rank,
            'department_rank': dept_position,
            'nearby_users': [
                {
                    'username': u.username,
                    'points': u.current_points,
                    'rank': await self.get_user_rank_position(session, u.id)
                }
                for u in nearby_users if u.id != user.id
            ],
            'department_leaders': [
                {
                    'username': u.username,
                    'points': u.current_points,
                    'rank': i + 1
                }
                for i, u in enumerate(dept_competitors[:3]) if u.id != user.id
            ]
        }
    
    async def _get_nearby_ranked_users(
        self,
        session: AsyncSession,
        target_rank: int,
        range_size: int = 3
    ) -> List[User]:
        """Get users ranked near a target rank."""
        # Calculate offset and limit
        start_rank = max(1, target_rank - range_size)
        end_rank = target_rank + range_size
        
        # Get users in this range
        stmt = select(User).where(
            User.is_active == True
        ).order_by(desc(User.current_points)).offset(start_rank - 1).limit(end_rank - start_rank + 1)
        
        result = await session.execute(stmt)
        return result.scalars().all()
