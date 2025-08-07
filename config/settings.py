"""
Settings and configuration management for SGT Community Bot.
"""

import os
from typing import Dict, List, Optional
from dataclasses import dataclass
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

@dataclass
class BotSettings:
    """Bot configuration settings."""
    
    # Discord Configuration
    DISCORD_TOKEN: str = os.getenv("DISCORD_TOKEN", "")
    DISCORD_GUILD_ID: Optional[int] = None
    BOT_PREFIX: str = os.getenv("BOT_PREFIX", "!")
    
    # Database Configuration
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///sgt_community_bot.db")
    
    # GitHub Integration
    GITHUB_TOKEN: str = os.getenv("GITHUB_TOKEN", "")
    
    # Bot Behavior
    DEBUG_MODE: bool = os.getenv("DEBUG_MODE", "False").lower() == "true"
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
    
    # Channel IDs
    WEEKLY_CHALLENGE_CHANNEL_ID: Optional[int] = None
    LEADERBOARD_CHANNEL_ID: Optional[int] = None
    ANNOUNCEMENTS_CHANNEL_ID: Optional[int] = None
    GENERAL_CHANNEL_ID: Optional[int] = None
    
    # Role IDs
    MENTOR_ROLE_ID: Optional[int] = None
    LEAD_ROLE_ID: Optional[int] = None
    CSE_ROLE_ID: Optional[int] = None
    ECE_ROLE_ID: Optional[int] = None
    BCA_ROLE_ID: Optional[int] = None
    
    # Rank Role IDs
    NEWBIE_ROLE_ID: Optional[int] = None
    JUNIOR_ROLE_ID: Optional[int] = None
    COFFEE_CODER_ROLE_ID: Optional[int] = None
    DEVELOPER_ROLE_ID: Optional[int] = None
    SUPERCLUB_ROLE_ID: Optional[int] = None
    
    # Points Configuration
    CHALLENGE_BASE_POINTS: int = 100
    DIFFICULTY_MULTIPLIERS: Dict[str, float] = None
    RANK_THRESHOLDS: Dict[str, int] = None
    
    # Redis Configuration
    REDIS_URL: str = os.getenv("REDIS_URL", "redis://localhost:6379/0")
    
    # Timezone
    TIMEZONE: str = os.getenv("TIMEZONE", "Asia/Kolkata")
    
    # Notification Settings
    ENABLE_WEEKLY_REMINDERS: bool = os.getenv("ENABLE_WEEKLY_REMINDERS", "True").lower() == "true"
    ENABLE_DAILY_QUOTES: bool = os.getenv("ENABLE_DAILY_QUOTES", "True").lower() == "true"
    ENABLE_GITHUB_MONITORING: bool = os.getenv("ENABLE_GITHUB_MONITORING", "True").lower() == "true"
    
    # Security
    JWT_SECRET_KEY: str = os.getenv("JWT_SECRET_KEY", "")
    ENCRYPTION_KEY: str = os.getenv("ENCRYPTION_KEY", "")
    
    def __post_init__(self):
        """Initialize complex configurations after object creation."""
        # Parse guild ID
        guild_id = os.getenv("DISCORD_GUILD_ID")
        if guild_id:
            self.DISCORD_GUILD_ID = int(guild_id)
        
        # Parse channel IDs
        self._parse_channel_ids()
        
        # Parse role IDs
        self._parse_role_ids()
        
        # Initialize difficulty multipliers
        if self.DIFFICULTY_MULTIPLIERS is None:
            self.DIFFICULTY_MULTIPLIERS = {
                "easy": 1.0,
                "medium": 1.5,
                "hard": 2.0,
                "expert": 2.5
            }
        
        # Initialize rank thresholds
        if self.RANK_THRESHOLDS is None:
            self.RANK_THRESHOLDS = {
                "junior": 500,
                "coffee_coder": 1500,
                "developer": 3000,
                "superclub": 6000
            }
    
    def _parse_channel_ids(self):
        """Parse channel IDs from environment variables."""
        channel_mappings = {
            "WEEKLY_CHALLENGE_CHANNEL_ID": "WEEKLY_CHALLENGE_CHANNEL_ID",
            "LEADERBOARD_CHANNEL_ID": "LEADERBOARD_CHANNEL_ID", 
            "ANNOUNCEMENTS_CHANNEL_ID": "ANNOUNCEMENTS_CHANNEL_ID",
            "GENERAL_CHANNEL_ID": "GENERAL_CHANNEL_ID"
        }
        
        for attr_name, env_name in channel_mappings.items():
            channel_id = os.getenv(env_name)
            if channel_id:
                setattr(self, attr_name, int(channel_id))
    
    def _parse_role_ids(self):
        """Parse role IDs from environment variables."""
        role_mappings = {
            "MENTOR_ROLE_ID": "MENTOR_ROLE_ID",
            "LEAD_ROLE_ID": "LEAD_ROLE_ID",
            "CSE_ROLE_ID": "CSE_ROLE_ID",
            "ECE_ROLE_ID": "ECE_ROLE_ID",
            "BCA_ROLE_ID": "BCA_ROLE_ID",
            "NEWBIE_ROLE_ID": "NEWBIE_ROLE_ID",
            "JUNIOR_ROLE_ID": "JUNIOR_ROLE_ID",
            "COFFEE_CODER_ROLE_ID": "COFFEE_CODER_ROLE_ID",
            "DEVELOPER_ROLE_ID": "DEVELOPER_ROLE_ID",
            "SUPERCLUB_ROLE_ID": "SUPERCLUB_ROLE_ID"
        }
        
        for attr_name, env_name in role_mappings.items():
            role_id = os.getenv(env_name)
            if role_id:
                setattr(self, attr_name, int(role_id))
    
    @property
    def department_roles(self) -> Dict[str, Optional[int]]:
        """Get department role mappings."""
        return {
            "CSE": self.CSE_ROLE_ID,
            "ECE": self.ECE_ROLE_ID,
            "BCA": self.BCA_ROLE_ID
        }
    
    @property
    def rank_roles(self) -> Dict[str, Optional[int]]:
        """Get rank role mappings."""
        return {
            "newbie": self.NEWBIE_ROLE_ID,
            "junior": self.JUNIOR_ROLE_ID,
            "coffee_coder": self.COFFEE_CODER_ROLE_ID,
            "developer": self.DEVELOPER_ROLE_ID,
            "superclub": self.SUPERCLUB_ROLE_ID
        }
    
    @property
    def staff_roles(self) -> List[Optional[int]]:
        """Get staff role IDs."""
        return [self.MENTOR_ROLE_ID, self.LEAD_ROLE_ID]
    
    def validate_required_settings(self) -> List[str]:
        """Validate required settings and return list of missing ones."""
        missing = []
        
        if not self.DISCORD_TOKEN:
            missing.append("DISCORD_TOKEN")
        
        if not self.DATABASE_URL:
            missing.append("DATABASE_URL")
        
        return missing
    
    def get_points_for_difficulty(self, difficulty: str) -> int:
        """Calculate points for a given difficulty level."""
        multiplier = self.DIFFICULTY_MULTIPLIERS.get(difficulty.lower(), 1.0)
        return int(self.CHALLENGE_BASE_POINTS * multiplier)
    
    def get_next_rank_threshold(self, current_points: int) -> tuple[str, int]:
        """Get the next rank and points needed to reach it."""
        for rank, threshold in sorted(self.RANK_THRESHOLDS.items(), key=lambda x: x[1]):
            if current_points < threshold:
                return rank, threshold - current_points
        
        # If they've surpassed all thresholds
        return "superclub", 0

# Create global settings instance
settings = BotSettings()

# Validate settings on import
missing_settings = settings.validate_required_settings()
if missing_settings:
    print(f"Warning: Missing required settings: {', '.join(missing_settings)}")
    print("Please check your .env file and ensure all required values are set.")
