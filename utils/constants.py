"""
Constants and enumerations for SGT Community Bot.
"""

from enum import Enum

class Colors:
    """Discord embed colors."""
    PRIMARY = 0x3498db
    SUCCESS = 0x2ecc71
    WARNING = 0xf39c12
    ERROR = 0xe74c3c
    INFO = 0x9b59b6

class Emojis:
    """Unicode emojis used in the bot."""
    TROPHY = "🏆"
    STAR = "⭐"
    FIRE = "🔥"
    ROCKET = "🚀"
    TADA = "🎉"
    THUMBS_UP = "👍"
    THUMBS_DOWN = "👎"
    WARNING = "⚠️"
    ERROR = "❌"
    SUCCESS = "✅"
    LOADING = "⏳"
    ARROW_RIGHT = "➡️"
    ARROW_LEFT = "⬅️"
    MEDAL_GOLD = "🥇"
    MEDAL_SILVER = "🥈"
    MEDAL_BRONZE = "🥉"

class Limits:
    """Various limits and constraints."""
    MAX_EMBED_DESCRIPTION = 4096
    MAX_EMBED_FIELD_VALUE = 1024
    MAX_EMBED_FIELDS = 25
    MAX_USERNAME_LENGTH = 32
    MAX_GITHUB_USERNAME_LENGTH = 39
    MIN_GITHUB_USERNAME_LENGTH = 1
    
    # Challenge limits
    MAX_CHALLENGE_TITLE_LENGTH = 200
    MAX_CHALLENGE_DESCRIPTION_LENGTH = 2000
    
    # Points and ranking
    MAX_POINTS_PER_CHALLENGE = 1000
    MIN_POINTS_FOR_PARTICIPATION = 10

class Messages:
    """Standard message templates."""
    
    # Success messages
    REGISTRATION_SUCCESS = "🎉 Welcome to the SGT Programming Community!"
    SUBMISSION_SUCCESS = "✅ Your submission has been received!"
    CHALLENGE_CREATED = "🎯 New challenge created successfully!"
    
    # Error messages
    NOT_REGISTERED = "❌ You need to register first. Use `/register` to get started!"
    PERMISSION_DENIED = "❌ You don't have permission to use this command."
    INVALID_INPUT = "❌ Invalid input provided. Please check your command."
    RATE_LIMITED = "⏰ You're doing that too quickly. Please wait a moment."
    
    # Info messages
    NO_ACTIVE_CHALLENGE = "📋 There's no active challenge right now. Check back soon!"
    CHALLENGE_ENDED = "⏰ This challenge has ended. Results will be announced soon!"
    MAINTENANCE_MODE = "🔧 The bot is currently under maintenance. Please try again later."

class Patterns:
    """Regular expression patterns."""
    GITHUB_URL = r"https?://github\.com/([a-zA-Z0-9_-]+)/([a-zA-Z0-9_.-]+)"
    GITHUB_USERNAME = r"^[a-zA-Z0-9_-]{1,39}$"
    EMAIL = r"[^@]+@[^@]+\.[^@]+"
    
class Time:
    """Time-related constants."""
    SECONDS_IN_MINUTE = 60
    SECONDS_IN_HOUR = 3600
    SECONDS_IN_DAY = 86400
    SECONDS_IN_WEEK = 604800
    
    # Challenge timing
    CHALLENGE_DURATION_DAYS = 7
    REMINDER_DAYS = [3, 1]  # Wednesday and Friday of challenge week
    
    # Cache durations
    CACHE_USER_STATS = 300  # 5 minutes
    CACHE_LEADERBOARD = 600  # 10 minutes
    CACHE_GITHUB_DATA = 3600  # 1 hour

class URLs:
    """External URLs and endpoints."""
    GITHUB_API = "https://api.github.com"
    GITHUB_USER_API = "https://api.github.com/users/{username}"
    GITHUB_REPOS_API = "https://api.github.com/users/{username}/repos"
    
class DatabaseTables:
    """Database table names."""
    USERS = "users"
    CHALLENGES = "challenges"
    SUBMISSIONS = "submissions"
    ACHIEVEMENTS = "achievements"
    GITHUB_LINKS = "github_links"
    TESTS = "tests"
    EVENTS = "events"
    FEEDBACK = "feedback"

class AchievementTypes:
    """Types of achievements users can earn."""
    FIRST_SUBMISSION = "first_submission"
    STREAK_MILESTONE = "streak_milestone"
    POINTS_MILESTONE = "points_milestone"
    RANK_PROMOTION = "rank_promotion"
    COLLABORATION = "collaboration"
    MENTOR_HELPER = "mentor_helper"
    GITHUB_ACTIVITY = "github_activity"
    CHALLENGE_WINNER = "challenge_winner"
    COMMUNITY_CONTRIBUTOR = "community_contributor"

class EventTypes:
    """Types of community events."""
    WORKSHOP = "workshop"
    COMPETITION = "competition"
    MEETUP = "meetup"
    WEBINAR = "webinar"
    HACKATHON = "hackathon"
    CODE_REVIEW = "code_review"

class NotificationTypes:
    """Types of notifications."""
    CHALLENGE_REMINDER = "challenge_reminder"
    RANK_PROMOTION = "rank_promotion"
    ACHIEVEMENT_EARNED = "achievement_earned"
    SUBMISSION_REVIEWED = "submission_reviewed"
    EVENT_ANNOUNCEMENT = "event_announcement"
    WEEKLY_SUMMARY = "weekly_summary"

class PointsConfig:
    """Points configuration."""
    BASE_CHALLENGE_POINTS = 100
    BONUS_EARLY_SUBMISSION = 10
    BONUS_PERFECT_SOLUTION = 50
    BONUS_HELPING_OTHERS = 25
    PENALTY_LATE_SUBMISSION = -20
    
    # Rank thresholds
    RANK_THRESHOLDS = {
        "junior": 500,
        "coffee_coder": 1500,
        "developer": 3000,
        "superclub": 6000
    }

class RankConfig:
    """Rank configuration."""
    RANK_NAMES = {
        "newbie": "Newbie",
        "junior": "Junior Member",
        "coffee_coder": "Coffee Coder",
        "developer": "Developer",
        "superclub": "Superclub"
    }
    
    RANK_DESCRIPTIONS = {
        "newbie": "New to the community",
        "junior": "Basic programming skills",
        "coffee_coder": "Intermediate developer",
        "developer": "Advanced programmer",
        "superclub": "Elite community member"
    }
    
    RANK_COLORS = {
        "newbie": 0x95a5a6,      # Gray
        "junior": 0x3498db,      # Blue
        "coffee_coder": 0x9b59b6, # Purple
        "developer": 0xf39c12,   # Orange
        "superclub": 0xe74c3c    # Red
    }

class ChallengeConfig:
    """Challenge configuration."""
    DIFFICULTY_MULTIPLIERS = {
        "easy": 1.0,
        "medium": 1.5,
        "hard": 2.0,
        "expert": 2.5
    }
    
    DIFFICULTY_COLORS = {
        "easy": 0x2ecc71,    # Green
        "medium": 0xf39c12,  # Orange
        "hard": 0xe74c3c,    # Red
        "expert": 0x9b59b6   # Purple
    }

class LogLevels:
    """Logging levels."""
    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"
