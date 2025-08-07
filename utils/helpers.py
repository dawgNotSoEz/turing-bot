"""
Helper functions and utilities for SGT Community Bot.
"""

import re
import logging
from datetime import datetime, timezone
from typing import Optional, Dict, Any
from urllib.parse import urlparse

import discord

logger = logging.getLogger(__name__)

def create_embed(
    title: str,
    description: str,
    color: discord.Color = discord.Color.blue(),
    **kwargs
) -> discord.Embed:
    """Create a standardized embed with consistent styling."""
    embed = discord.Embed(
        title=title,
        description=description,
        color=color,
        timestamp=datetime.now(timezone.utc)
    )
    
    # Add any additional fields from kwargs
    for key, value in kwargs.items():
        if hasattr(embed, f'set_{key}'):
            getattr(embed, f'set_{key}')(value)
    
    return embed

def format_rank_emoji(position: int) -> str:
    """Get emoji for rank position."""
    emoji_map = {
        1: "🥇",
        2: "🥈", 
        3: "🥉",
        4: "🏅",
        5: "🏅"
    }
    
    if position <= 5:
        return emoji_map.get(position, "🏅")
    elif position <= 10:
        return "🔟"
    else:
        return f"**#{position}**"

def format_department_emoji(department: str) -> str:
    """Get emoji for department."""
    department_emojis = {
        "CSE": "💻",
        "ECE": "⚡",
        "BCA": "🎓"
    }
    return department_emojis.get(department.upper(), "📚")

def format_difficulty_emoji(difficulty: str) -> str:
    """Get emoji for difficulty level."""
    difficulty_emojis = {
        "easy": "🟢",
        "medium": "🟡",
        "hard": "🔴",
        "expert": "🟣"
    }
    return difficulty_emojis.get(difficulty.lower(), "⚪")

def parse_github_url(url: str) -> Optional[Dict[str, str]]:
    """Parse GitHub repository URL and extract owner/repo."""
    try:
        parsed = urlparse(url)
        
        if parsed.netloc not in ['github.com', 'www.github.com']:
            return None
        
        # Remove leading/trailing slashes and split path
        path_parts = parsed.path.strip('/').split('/')
        
        if len(path_parts) >= 2:
            owner = path_parts[0]
            repo = path_parts[1]
            
            # Basic validation
            if owner and repo and all(c.isalnum() or c in '-_.' for c in owner + repo):
                return {
                    'owner': owner,
                    'repo': repo,
                    'full_name': f"{owner}/{repo}",
                    'url': url
                }
    
    except Exception as e:
        logger.warning(f"Failed to parse GitHub URL {url}: {e}")
    
    return None

def validate_github_username(username: str) -> bool:
    """Validate GitHub username format."""
    if not username:
        return False
    
    # GitHub username rules:
    # - 1-39 characters
    # - Alphanumeric and hyphens only
    # - Cannot start or end with hyphen
    # - Cannot have consecutive hyphens
    
    if len(username) < 1 or len(username) > 39:
        return False
    
    if username.startswith('-') or username.endswith('-'):
        return False
    
    if '--' in username:
        return False
    
    return re.match(r'^[a-zA-Z0-9-]+$', username) is not None

def format_time_delta(delta_seconds: int) -> str:
    """Format time delta into human readable string."""
    if delta_seconds < 60:
        return f"{delta_seconds}s"
    elif delta_seconds < 3600:
        minutes = delta_seconds // 60
        seconds = delta_seconds % 60
        return f"{minutes}m {seconds}s"
    elif delta_seconds < 86400:
        hours = delta_seconds // 3600
        minutes = (delta_seconds % 3600) // 60
        return f"{hours}h {minutes}m"
    else:
        days = delta_seconds // 86400
        hours = (delta_seconds % 86400) // 3600
        return f"{days}d {hours}h"

def format_points(points: int) -> str:
    """Format points with appropriate suffix."""
    if points >= 1000000:
        return f"{points/1000000:.1f}M"
    elif points >= 1000:
        return f"{points/1000:.1f}K"
    else:
        return str(points)

def truncate_text(text: str, max_length: int = 100, suffix: str = "...") -> str:
    """Truncate text to maximum length with suffix."""
    if len(text) <= max_length:
        return text
    
    return text[:max_length - len(suffix)] + suffix

def setup_logging():
    """Setup logging configuration for the bot."""
    # Create logs directory if it doesn't exist
    import os
    os.makedirs("logs", exist_ok=True)
    
    # Configure logging
    log_format = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    
    # File handler
    file_handler = logging.FileHandler(
        filename="logs/bot.log",
        encoding="utf-8",
        mode="a"
    )
    file_handler.setFormatter(logging.Formatter(log_format))
    
    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(logging.Formatter(log_format))
    
    # Configure root logger
    logging.basicConfig(
        level=logging.INFO,
        handlers=[file_handler, console_handler],
        format=log_format
    )
    
    # Set discord.py logging level
    discord_logger = logging.getLogger('discord')
    discord_logger.setLevel(logging.WARNING)
    
    # Set SQLAlchemy logging level
    sql_logger = logging.getLogger('sqlalchemy.engine')
    sql_logger.setLevel(logging.WARNING)

def get_user_mention(user_id: int) -> str:
    """Get Discord user mention string."""
    return f"<@{user_id}>"

def get_channel_mention(channel_id: int) -> str:
    """Get Discord channel mention string."""
    return f"<#{channel_id}>"

def get_role_mention(role_id: int) -> str:
    """Get Discord role mention string."""
    return f"<@&{role_id}>"

def create_progress_bar(current: int, total: int, length: int = 10) -> str:
    """Create a visual progress bar."""
    if total <= 0:
        return "█" * length
    
    progress = min(current / total, 1.0)
    filled = int(progress * length)
    empty = length - filled
    
    return "█" * filled + "░" * empty

def sanitize_input(text: str) -> str:
    """Sanitize user input to prevent injection attacks."""
    if not text:
        return ""
    
    # Remove or escape potentially dangerous characters
    dangerous_chars = ['<', '>', '"', "'", '&', '\n', '\r', '\t']
    
    for char in dangerous_chars:
        text = text.replace(char, '')
    
    return text.strip()

def is_valid_url(url: str) -> bool:
    """Check if a string is a valid URL."""
    try:
        parsed = urlparse(url)
        return bool(parsed.netloc) and bool(parsed.scheme)
    except Exception:
        return False

def extract_code_language(filename: str) -> Optional[str]:
    """Extract programming language from filename extension."""
    extensions = {
        '.py': 'python',
        '.js': 'javascript',
        '.ts': 'typescript',
        '.java': 'java',
        '.cpp': 'cpp',
        '.c': 'c',
        '.cs': 'csharp',
        '.go': 'go',
        '.rs': 'rust',
        '.php': 'php',
        '.rb': 'ruby',
        '.swift': 'swift',
        '.kt': 'kotlin',
        '.scala': 'scala',
        '.html': 'html',
        '.css': 'css',
        '.sql': 'sql',
        '.sh': 'bash',
        '.ps1': 'powershell',
        '.r': 'r',
        '.m': 'matlab',
        '.dart': 'dart'
    }
    
    # Get file extension
    ext = '.' + filename.split('.')[-1].lower() if '.' in filename else ''
    return extensions.get(ext)

def calculate_score_percentage(correct: int, total: int) -> float:
    """Calculate percentage score."""
    if total <= 0:
        return 0.0
    return (correct / total) * 100

def generate_random_id(length: int = 8) -> str:
    """Generate a random alphanumeric ID."""
    import random
    import string
    
    characters = string.ascii_letters + string.digits
    return ''.join(random.choices(characters, k=length))

def format_leaderboard_position(position: int) -> str:
    """Format leaderboard position with appropriate suffix."""
    if 10 <= position % 100 <= 20:
        suffix = "th"
    else:
        suffix = {1: "st", 2: "nd", 3: "rd"}.get(position % 10, "th")
    
    return f"{position}{suffix}"

def chunk_list(lst: list, chunk_size: int) -> list:
    """Split a list into chunks of specified size."""
    return [lst[i:i + chunk_size] for i in range(0, len(lst), chunk_size)]

def get_ordinal_number(number: int) -> str:
    """Convert number to ordinal (1st, 2nd, 3rd, etc.)."""
    if 10 <= number % 100 <= 20:
        suffix = "th"
    else:
        suffix = {1: "st", 2: "nd", 3: "rd"}.get(number % 10, "th")
    
    return f"{number}{suffix}"

def calculate_week_number(date: datetime) -> int:
    """Calculate ISO week number for a given date."""
    return date.isocalendar()[1]

def is_weekend(date: datetime) -> bool:
    """Check if a date falls on weekend (Saturday or Sunday)."""
    return date.weekday() >= 5  # 5 = Saturday, 6 = Sunday

def get_season_emoji() -> str:
    """Get emoji based on current season."""
    month = datetime.now().month
    
    if month in [12, 1, 2]:
        return "❄️"  # Winter
    elif month in [3, 4, 5]:
        return "🌸"  # Spring
    elif month in [6, 7, 8]:
        return "☀️"  # Summer
    else:
        return "🍂"  # Autumn

class EmbedPaginator:
    """Utility class for paginating embeds."""
    
    def __init__(self, embeds: list, timeout: int = 180):
        self.embeds = embeds
        self.timeout = timeout
        self.current_page = 0
    
    def get_current_embed(self) -> discord.Embed:
        """Get the current page embed."""
        embed = self.embeds[self.current_page]
        embed.set_footer(text=f"Page {self.current_page + 1}/{len(self.embeds)}")
        return embed
    
    def next_page(self) -> bool:
        """Go to next page. Returns True if successful."""
        if self.current_page < len(self.embeds) - 1:
            self.current_page += 1
            return True
        return False
    
    def previous_page(self) -> bool:
        """Go to previous page. Returns True if successful."""
        if self.current_page > 0:
            self.current_page -= 1
            return True
        return False
    
    def first_page(self) -> bool:
        """Go to first page. Returns True if changed."""
        if self.current_page != 0:
            self.current_page = 0
            return True
        return False
    
    def last_page(self) -> bool:
        """Go to last page. Returns True if changed."""
        last_page = len(self.embeds) - 1
        if self.current_page != last_page:
            self.current_page = last_page
            return True
        return False
