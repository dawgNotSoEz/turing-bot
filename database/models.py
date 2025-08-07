"""
Database models for SGT Programming Community Bot.
"""

from datetime import datetime, timezone
from typing import Optional, List
from enum import Enum

from sqlalchemy import String, Integer, Float, DateTime, Boolean, Text, ForeignKey, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func

from config.database import Base

class Department(str, Enum):
    """User department enumeration."""
    CSE = "CSE"
    ECE = "ECE" 
    BCA = "BCA"

class DifficultyLevel(str, Enum):
    """Challenge difficulty levels."""
    EASY = "easy"
    MEDIUM = "medium"
    HARD = "hard"
    EXPERT = "expert"

class SubmissionStatus(str, Enum):
    """Submission review status."""
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    NEEDS_REVISION = "needs_revision"

class RankLevel(str, Enum):
    """User rank levels."""
    NEWBIE = "newbie"
    JUNIOR = "junior"
    COFFEE_CODER = "coffee_coder"
    DEVELOPER = "developer"
    SUPERCLUB = "superclub"

class User(Base):
    """User model for community members."""
    __tablename__ = "users"
    
    # Primary key
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    
    # Discord information
    user_id: Mapped[int] = mapped_column(Integer, unique=True, nullable=False, index=True)
    username: Mapped[str] = mapped_column(String(100), nullable=False)
    display_name: Mapped[Optional[str]] = mapped_column(String(100))
    
    # Profile information
    github_username: Mapped[Optional[str]] = mapped_column(String(100), unique=True)
    department: Mapped[Department] = mapped_column(String(10), nullable=False)
    
    # Points and ranking
    current_points: Mapped[int] = mapped_column(Integer, default=0)
    total_points: Mapped[int] = mapped_column(Integer, default=0)
    current_rank: Mapped[RankLevel] = mapped_column(String(20), default=RankLevel.NEWBIE)
    best_rank: Mapped[RankLevel] = mapped_column(String(20), default=RankLevel.NEWBIE)
    
    # Activity tracking
    join_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now())
    last_active: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now())
    total_submissions: Mapped[int] = mapped_column(Integer, default=0)
    successful_submissions: Mapped[int] = mapped_column(Integer, default=0)
    
    # Status flags
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False)
    
    # Relationships
    submissions: Mapped[List["Submission"]] = relationship("Submission", back_populates="user")
    achievements: Mapped[List["Achievement"]] = relationship("Achievement", back_populates="user")
    github_links: Mapped[List["GithubLink"]] = relationship("GithubLink", back_populates="user")
    tests: Mapped[List["Test"]] = relationship("Test", back_populates="user")
    feedback_given: Mapped[List["Feedback"]] = relationship("Feedback", foreign_keys="Feedback.reviewer_id", back_populates="reviewer")
    feedback_received: Mapped[List["Feedback"]] = relationship("Feedback", foreign_keys="Feedback.user_id", back_populates="user")
    
    # Indexes
    __table_args__ = (
        Index('idx_user_points', 'current_points'),
        Index('idx_user_department', 'department'),
        Index('idx_user_rank', 'current_rank'),
        Index('idx_user_active', 'is_active'),
    )
    
    def __repr__(self):
        return f"<User(id={self.id}, username='{self.username}', department='{self.department}')>"
    
    @property
    def success_rate(self) -> float:
        """Calculate submission success rate."""
        if self.total_submissions == 0:
            return 0.0
        return (self.successful_submissions / self.total_submissions) * 100

class Challenge(Base):
    """Weekly challenge model."""
    __tablename__ = "challenges"
    
    # Primary key
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    
    # Challenge information
    week_number: Mapped[int] = mapped_column(Integer, nullable=False)
    year: Mapped[int] = mapped_column(Integer, nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    difficulty_level: Mapped[DifficultyLevel] = mapped_column(String(20), nullable=False)
    
    # Timing
    start_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    end_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now())
    
    # Points and participation
    max_points: Mapped[int] = mapped_column(Integer, nullable=False)
    total_submissions: Mapped[int] = mapped_column(Integer, default=0)
    successful_submissions: Mapped[int] = mapped_column(Integer, default=0)
    
    # Status
    is_active: Mapped[bool] = mapped_column(Boolean, default=False)
    is_completed: Mapped[bool] = mapped_column(Boolean, default=False)
    
    # Discord message tracking
    announcement_message_id: Mapped[Optional[int]] = mapped_column(Integer)
    results_message_id: Mapped[Optional[int]] = mapped_column(Integer)
    
    # Relationships
    submissions: Mapped[List["Submission"]] = relationship("Submission", back_populates="challenge")
    
    # Indexes
    __table_args__ = (
        Index('idx_challenge_week_year', 'week_number', 'year'),
        Index('idx_challenge_dates', 'start_date', 'end_date'),
        Index('idx_challenge_active', 'is_active'),
    )
    
    def __repr__(self):
        return f"<Challenge(id={self.id}, title='{self.title}', week={self.week_number}/{self.year})>"
    
    @property
    def is_ongoing(self) -> bool:
        """Check if challenge is currently ongoing."""
        now = datetime.now(timezone.utc)
        return self.start_date <= now <= self.end_date and self.is_active

class Submission(Base):
    """Challenge submission model."""
    __tablename__ = "submissions"
    
    # Primary key
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    
    # Foreign keys
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False)
    challenge_id: Mapped[int] = mapped_column(Integer, ForeignKey("challenges.id"), nullable=False)
    
    # Submission details
    github_repo_link: Mapped[str] = mapped_column(String(500), nullable=False)
    submission_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now())
    points_awarded: Mapped[int] = mapped_column(Integer, default=0)
    
    # Review information
    review_status: Mapped[SubmissionStatus] = mapped_column(String(20), default=SubmissionStatus.PENDING)
    reviewer_notes: Mapped[Optional[str]] = mapped_column(Text)
    reviewed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    reviewed_by: Mapped[Optional[int]] = mapped_column(Integer)
    
    # Technical details
    commit_hash: Mapped[Optional[str]] = mapped_column(String(40))
    programming_language: Mapped[Optional[str]] = mapped_column(String(50))
    lines_of_code: Mapped[Optional[int]] = mapped_column(Integer)
    
    # Flags
    is_late: Mapped[bool] = mapped_column(Boolean, default=False)
    is_plagiarized: Mapped[bool] = mapped_column(Boolean, default=False)
    
    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="submissions")
    challenge: Mapped["Challenge"] = relationship("Challenge", back_populates="submissions")
    
    # Indexes
    __table_args__ = (
        Index('idx_submission_user_challenge', 'user_id', 'challenge_id'),
        Index('idx_submission_status', 'review_status'),
        Index('idx_submission_time', 'submission_time'),
    )
    
    def __repr__(self):
        return f"<Submission(id={self.id}, user_id={self.user_id}, challenge_id={self.challenge_id})>"

class Achievement(Base):
    """User achievement model."""
    __tablename__ = "achievements"
    
    # Primary key
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    
    # Foreign key
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False)
    
    # Achievement details
    achievement_type: Mapped[str] = mapped_column(String(100), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    icon_emoji: Mapped[str] = mapped_column(String(50), default="🏆")
    
    # Points and rarity
    points_value: Mapped[int] = mapped_column(Integer, default=0)
    rarity: Mapped[str] = mapped_column(String(20), default="common")  # common, rare, epic, legendary
    
    # Tracking
    earned_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now())
    is_displayed: Mapped[bool] = mapped_column(Boolean, default=True)
    
    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="achievements")
    
    # Indexes
    __table_args__ = (
        Index('idx_achievement_user_type', 'user_id', 'achievement_type'),
        Index('idx_achievement_earned', 'earned_at'),
    )
    
    def __repr__(self):
        return f"<Achievement(id={self.id}, user_id={self.user_id}, title='{self.title}')>"

class GithubLink(Base):
    """GitHub account linking and activity tracking."""
    __tablename__ = "github_links"
    
    # Primary key
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    
    # Foreign key
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False)
    
    # GitHub information
    github_username: Mapped[str] = mapped_column(String(100), nullable=False)
    github_user_id: Mapped[Optional[int]] = mapped_column(Integer)
    profile_url: Mapped[str] = mapped_column(String(500), nullable=False)
    
    # Activity metrics
    total_repos: Mapped[int] = mapped_column(Integer, default=0)
    public_repos: Mapped[int] = mapped_column(Integer, default=0)
    followers: Mapped[int] = mapped_column(Integer, default=0)
    following: Mapped[int] = mapped_column(Integer, default=0)
    
    # Contribution data
    total_commits: Mapped[int] = mapped_column(Integer, default=0)
    contributions_last_year: Mapped[int] = mapped_column(Integer, default=0)
    longest_streak: Mapped[int] = mapped_column(Integer, default=0)
    current_streak: Mapped[int] = mapped_column(Integer, default=0)
    
    # Account status
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    last_updated: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now())
    
    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="github_links")
    
    # Indexes
    __table_args__ = (
        Index('idx_github_username', 'github_username'),
        Index('idx_github_user_verified', 'user_id', 'is_verified'),
    )
    
    def __repr__(self):
        return f"<GithubLink(id={self.id}, user_id={self.user_id}, username='{self.github_username}')>"

class Test(Base):
    """Rank progression test model."""
    __tablename__ = "tests"
    
    # Primary key
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    
    # Foreign key
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False)
    
    # Test details
    test_type: Mapped[str] = mapped_column(String(50), nullable=False)  # rank_progression, skill_assessment
    target_rank: Mapped[RankLevel] = mapped_column(String(20), nullable=False)
    difficulty_level: Mapped[DifficultyLevel] = mapped_column(String(20), nullable=False)
    
    # Test content
    questions: Mapped[str] = mapped_column(Text, nullable=False)  # JSON format
    correct_answers: Mapped[str] = mapped_column(Text, nullable=False)  # JSON format
    user_answers: Mapped[Optional[str]] = mapped_column(Text)  # JSON format
    
    # Scoring
    total_questions: Mapped[int] = mapped_column(Integer, nullable=False)
    correct_count: Mapped[int] = mapped_column(Integer, default=0)
    score_percentage: Mapped[float] = mapped_column(Float, default=0.0)
    passing_score: Mapped[float] = mapped_column(Float, default=70.0)
    
    # Timing
    scheduled_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    time_limit_minutes: Mapped[int] = mapped_column(Integer, default=60)
    
    # Status
    is_passed: Mapped[bool] = mapped_column(Boolean, default=False)
    is_completed: Mapped[bool] = mapped_column(Boolean, default=False)
    attempt_number: Mapped[int] = mapped_column(Integer, default=1)
    
    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="tests")
    
    # Indexes
    __table_args__ = (
        Index('idx_test_user_type', 'user_id', 'test_type'),
        Index('idx_test_target_rank', 'target_rank'),
        Index('idx_test_completed', 'is_completed'),
    )
    
    def __repr__(self):
        return f"<Test(id={self.id}, user_id={self.user_id}, target_rank='{self.target_rank}')>"

class Event(Base):
    """Community events and activities."""
    __tablename__ = "events"
    
    # Primary key
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    
    # Event details
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    event_type: Mapped[str] = mapped_column(String(50), nullable=False)  # workshop, competition, meetup
    
    # Timing
    start_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    end_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now())
    
    # Participation
    max_participants: Mapped[Optional[int]] = mapped_column(Integer)
    current_participants: Mapped[int] = mapped_column(Integer, default=0)
    
    # Location/Platform
    location: Mapped[Optional[str]] = mapped_column(String(500))
    meeting_link: Mapped[Optional[str]] = mapped_column(String(500))
    
    # Status
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    is_completed: Mapped[bool] = mapped_column(Boolean, default=False)
    requires_registration: Mapped[bool] = mapped_column(Boolean, default=True)
    
    # Discord integration
    announcement_message_id: Mapped[Optional[int]] = mapped_column(Integer)
    
    def __repr__(self):
        return f"<Event(id={self.id}, title='{self.title}', type='{self.event_type}')>"

class Feedback(Base):
    """Mentor feedback and reviews."""
    __tablename__ = "feedback"
    
    # Primary key
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    
    # Foreign keys
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False)
    reviewer_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False)
    submission_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("submissions.id"))
    
    # Feedback content
    feedback_type: Mapped[str] = mapped_column(String(50), nullable=False)  # code_review, general, improvement
    content: Mapped[str] = mapped_column(Text, nullable=False)
    rating: Mapped[Optional[int]] = mapped_column(Integer)  # 1-5 scale
    
    # Tracking
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now())
    is_public: Mapped[bool] = mapped_column(Boolean, default=False)
    is_helpful: Mapped[Optional[bool]] = mapped_column(Boolean)
    
    # Relationships
    user: Mapped["User"] = relationship("User", foreign_keys=[user_id], back_populates="feedback_received")
    reviewer: Mapped["User"] = relationship("User", foreign_keys=[reviewer_id], back_populates="feedback_given")
    
    # Indexes
    __table_args__ = (
        Index('idx_feedback_user_reviewer', 'user_id', 'reviewer_id'),
        Index('idx_feedback_type', 'feedback_type'),
        Index('idx_feedback_created', 'created_at'),
    )
    
    def __repr__(self):
        return f"<Feedback(id={self.id}, user_id={self.user_id}, reviewer_id={self.reviewer_id})>"

class Infraction(Base):
    """User infractions and warnings system."""
    __tablename__ = "infractions"
    
    # Primary key
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    
    # Foreign keys
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False)
    moderator_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False)
    
    # Infraction details
    infraction_type: Mapped[str] = mapped_column(String(50), nullable=False)  # warning, mute, ban, kick
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    severity: Mapped[str] = mapped_column(String(20), default="low")  # low, medium, high, critical
    
    # Actions taken
    action_taken: Mapped[str] = mapped_column(String(100), nullable=False)
    duration: Mapped[Optional[int]] = mapped_column(Integer)  # Duration in minutes for temporary actions
    
    # Status tracking
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    is_resolved: Mapped[bool] = mapped_column(Boolean, default=False)
    resolved_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    resolved_by: Mapped[Optional[int]] = mapped_column(Integer)
    
    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now())
    expires_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    
    # Discord message/channel context
    message_id: Mapped[Optional[int]] = mapped_column(Integer)
    channel_id: Mapped[Optional[int]] = mapped_column(Integer)
    
    # Relationships
    user: Mapped["User"] = relationship("User", foreign_keys=[user_id])
    moderator: Mapped["User"] = relationship("User", foreign_keys=[moderator_id])
    
    # Indexes
    __table_args__ = (
        Index('idx_infraction_user', 'user_id'),
        Index('idx_infraction_type', 'infraction_type'),
        Index('idx_infraction_active', 'is_active'),
        Index('idx_infraction_created', 'created_at'),
    )
    
    def __repr__(self):
        return f"<Infraction(id={self.id}, user_id={self.user_id}, type='{self.infraction_type}')>"
