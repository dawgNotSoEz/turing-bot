"""
Member Service
Business logic for member management and registration.
"""

import logging
from datetime import datetime, timezone
from typing import Optional, List

from sqlalchemy import select, update, and_, desc, func
from sqlalchemy.ext.asyncio import AsyncSession

from database.models import User, Department, RankLevel, Achievement
from config.settings import settings

logger = logging.getLogger(__name__)

class MemberService:
    """Service class for member-related operations."""
    
    async def create_user(
        self,
        session: AsyncSession,
        user_id: int,
        username: str,
        display_name: Optional[str],
        github_username: str,
        department: Department
    ) -> User:
        """Create a new user."""
        
        user = User(
            user_id=user_id,
            username=username,
            display_name=display_name,
            github_username=github_username,
            department=department,
            current_rank=RankLevel.NEWBIE,
            best_rank=RankLevel.NEWBIE
        )
        
        session.add(user)
        await session.commit()
        await session.refresh(user)
        
        logger.info(f"Created user: {username} ({user_id})")
        return user
    
    async def get_user_by_discord_id(self, session: AsyncSession, user_id: int) -> Optional[User]:
        """Get user by Discord ID."""
        stmt = select(User).where(User.user_id == user_id)
        result = await session.execute(stmt)
        return result.scalar_one_or_none()
    
    async def get_user_by_id(self, session: AsyncSession, id: int) -> Optional[User]:
        """Get user by database ID."""
        stmt = select(User).where(User.id == id)
        result = await session.execute(stmt)
        return result.scalar_one_or_none()
    
    async def get_user_by_github(self, session: AsyncSession, github_username: str) -> Optional[User]:
        """Get user by GitHub username."""
        stmt = select(User).where(User.github_username == github_username)
        result = await session.execute(stmt)
        return result.scalar_one_or_none()
    
    async def update_user(self, session: AsyncSession, user_id: int, **kwargs) -> Optional[User]:
        """Update user information."""
        stmt = (
            update(User)
            .where(User.id == user_id)
            .values(**kwargs)
        )
        
        result = await session.execute(stmt)
        await session.commit()
        
        if result.rowcount > 0:
            # Return updated user
            updated_user = await self.get_user_by_id(session, user_id)
            return updated_user
        
        return None
    
    async def verify_user(self, session: AsyncSession, user_id: int) -> bool:
        """Mark user as verified."""
        stmt = (
            update(User)
            .where(User.id == user_id)
            .values(is_verified=True)
        )
        
        result = await session.execute(stmt)
        await session.commit()
        
        return result.rowcount > 0
    
    async def unverify_user(self, session: AsyncSession, user_id: int) -> bool:
        """Mark user as unverified."""
        stmt = (
            update(User)
            .where(User.id == user_id)
            .values(is_verified=False)
        )
        
        result = await session.execute(stmt)
        await session.commit()
        
        return result.rowcount > 0
    
    async def add_points(self, session: AsyncSession, user_id: int, points: int) -> bool:
        """Add points to user."""
        stmt = (
            update(User)
            .where(User.id == user_id)
            .values(
                current_points=User.current_points + points,
                total_points=User.total_points + points
            )
        )
        
        result = await session.execute(stmt)
        await session.commit()
        
        # Check for rank progression
        if result.rowcount > 0:
            user = await self.get_user_by_id(session, user_id)
            if user:
                await self._check_rank_progression(session, user)
        
        return result.rowcount > 0
    
    async def remove_points(self, session: AsyncSession, user_id: int, points: int) -> bool:
        """Remove points from user."""
        stmt = (
            update(User)
            .where(User.id == user_id)
            .values(
                current_points=func.greatest(User.current_points - points, 0)
            )
        )
        
        result = await session.execute(stmt)
        await session.commit()
        
        return result.rowcount > 0
    
    async def set_rank(self, session: AsyncSession, user_id: int, rank: RankLevel) -> bool:
        """Set user rank."""
        # Get current user to check if this is a new best rank
        user = await self.get_user_by_id(session, user_id)
        if not user:
            return False
        
        update_values = {'current_rank': rank}
        
        # Update best rank if this is higher
        rank_order = {
            RankLevel.NEWBIE: 1,
            RankLevel.JUNIOR: 2,
            RankLevel.COFFEE_CODER: 3,
            RankLevel.DEVELOPER: 4,
            RankLevel.SUPERCLUB: 5
        }
        
        if rank_order[rank] > rank_order[user.best_rank]:
            update_values['best_rank'] = rank
        
        stmt = (
            update(User)
            .where(User.id == user_id)
            .values(**update_values)
        )
        
        result = await session.execute(stmt)
        await session.commit()
        
        return result.rowcount > 0
    
    async def deactivate_user(self, session: AsyncSession, user_id: int) -> bool:
        """Deactivate user account."""
        stmt = (
            update(User)
            .where(User.id == user_id)
            .values(is_active=False)
        )
        
        result = await session.execute(stmt)
        await session.commit()
        
        return result.rowcount > 0
    
    async def reactivate_user(self, session: AsyncSession, user_id: int) -> bool:
        """Reactivate user account."""
        stmt = (
            update(User)
            .where(User.id == user_id)
            .values(is_active=True, last_active=datetime.now(timezone.utc))
        )
        
        result = await session.execute(stmt)
        await session.commit()
        
        return result.rowcount > 0
    
    async def update_last_active(self, session: AsyncSession, user_id: int) -> bool:
        """Update user's last active timestamp."""
        stmt = (
            update(User)
            .where(User.user_id == user_id)
            .values(last_active=datetime.now(timezone.utc))
        )
        
        result = await session.execute(stmt)
        await session.commit()
        
        return result.rowcount > 0
    
    async def get_user_rank_position(self, session: AsyncSession, user_id: int) -> int:
        """Get user's position in the global ranking."""
        # Get user's points
        user = await self.get_user_by_id(session, user_id)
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
    
    async def get_recent_activity(self, session: AsyncSession, user_id: int, limit: int = 5) -> List[str]:
        """Get recent activity for a user."""
        # This is a placeholder - in a real implementation, you'd track activities
        # For now, return some basic info
        user = await self.get_user_by_id(session, user_id)
        if not user:
            return []
        
        activities = []
        
        # Add last active info
        if user.last_active:
            activities.append(f"Last active: {user.last_active.strftime('%Y-%m-%d %H:%M')}")
        
        # Add registration info
        activities.append(f"Member since: {user.join_date.strftime('%Y-%m-%d')}")
        
        return activities[:limit]
    
    async def _check_rank_progression(self, session: AsyncSession, user: User) -> bool:
        """Check if user qualifies for rank progression."""
        current_points = user.current_points
        current_rank = user.current_rank
        
        # Determine next rank based on points
        new_rank = None
        
        if current_rank == RankLevel.NEWBIE and current_points >= settings.RANK_THRESHOLDS['junior']:
            new_rank = RankLevel.JUNIOR
        elif current_rank == RankLevel.JUNIOR and current_points >= settings.RANK_THRESHOLDS['coffee_coder']:
            new_rank = RankLevel.COFFEE_CODER
        elif current_rank == RankLevel.COFFEE_CODER and current_points >= settings.RANK_THRESHOLDS['developer']:
            new_rank = RankLevel.DEVELOPER
        elif current_rank == RankLevel.DEVELOPER and current_points >= settings.RANK_THRESHOLDS['superclub']:
            new_rank = RankLevel.SUPERCLUB
        
        if new_rank:
            await self.set_rank(session, user.id, new_rank)
            logger.info(f"User {user.username} promoted to {new_rank.value}")
            return True
        
        return False
    
    async def get_users_by_department(
        self, 
        session: AsyncSession, 
        department: Department,
        limit: Optional[int] = None
    ) -> List[User]:
        """Get users filtered by department."""
        stmt = select(User).where(
            and_(
                User.department == department,
                User.is_active == True
            )
        ).order_by(desc(User.current_points))
        
        if limit:
            stmt = stmt.limit(limit)
        
        result = await session.execute(stmt)
        return result.scalars().all()
    
    async def get_users_by_rank(
        self, 
        session: AsyncSession, 
        rank: RankLevel,
        limit: Optional[int] = None
    ) -> List[User]:
        """Get users filtered by rank."""
        stmt = select(User).where(
            and_(
                User.current_rank == rank,
                User.is_active == True
            )
        ).order_by(desc(User.current_points))
        
        if limit:
            stmt = stmt.limit(limit)
        
        result = await session.execute(stmt)
        return result.scalars().all()
    
    async def search_users(
        self, 
        session: AsyncSession, 
        query: str,
        limit: int = 10
    ) -> List[User]:
        """Search users by username or GitHub username."""
        search_term = f"%{query}%"
        
        stmt = select(User).where(
            and_(
                User.is_active == True,
                (User.username.ilike(search_term) | User.github_username.ilike(search_term))
            )
        ).limit(limit)
        
        result = await session.execute(stmt)
        return result.scalars().all()
    
    async def get_member_statistics(self, session: AsyncSession) -> dict:
        """Get overall member statistics."""
        # Total members
        total_stmt = select(func.count(User.id)).where(User.is_active == True)
        total_result = await session.execute(total_stmt)
        total_members = total_result.scalar() or 0
        
        # Verified members
        verified_stmt = select(func.count(User.id)).where(
            and_(User.is_active == True, User.is_verified == True)
        )
        verified_result = await session.execute(verified_stmt)
        verified_members = verified_result.scalar() or 0
        
        # Department distribution
        dept_stats = {}
        for dept in Department:
            dept_stmt = select(func.count(User.id)).where(
                and_(User.department == dept, User.is_active == True)
            )
            dept_result = await session.execute(dept_stmt)
            dept_stats[dept.value] = dept_result.scalar() or 0
        
        # Rank distribution
        rank_stats = {}
        for rank in RankLevel:
            rank_stmt = select(func.count(User.id)).where(
                and_(User.current_rank == rank, User.is_active == True)
            )
            rank_result = await session.execute(rank_stmt)
            rank_stats[rank.value] = rank_result.scalar() or 0
        
        return {
            'total_members': total_members,
            'verified_members': verified_members,
            'verification_rate': (verified_members / total_members * 100) if total_members > 0 else 0,
            'department_distribution': dept_stats,
            'rank_distribution': rank_stats
        }
