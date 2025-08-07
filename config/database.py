"""
Database configuration and connection management.
"""

import logging
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy import text

from config.settings import settings

logger = logging.getLogger(__name__)

class Base(DeclarativeBase):
    """Base class for all database models."""
    pass

# Create async engine
def create_engine():
    """Create database engine with appropriate settings."""
    database_url = settings.DATABASE_URL
    
    # Convert sqlite URL to async version
    if database_url.startswith("sqlite://"):
        database_url = database_url.replace("sqlite://", "sqlite+aiosqlite://")
    elif database_url.startswith("postgresql://"):
        database_url = database_url.replace("postgresql://", "postgresql+asyncpg://")
    
    engine = create_async_engine(
        database_url,
        echo=settings.DEBUG_MODE,
        future=True,
        pool_pre_ping=True,
        pool_recycle=3600,  # Recycle connections every hour
    )
    
    return engine

# Global engine and session factory
engine = create_engine()
AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False
)

async def init_database():
    """Initialize database and create all tables."""
    logger.info("Initializing database...")
    
    try:
        # Import all models to ensure they're registered
        from database.models import (
            User, Challenge, Submission, Achievement, 
            GithubLink, Test, Event, Feedback
        )
        
        async with engine.begin() as conn:
            # Create all tables
            await conn.run_sync(Base.metadata.create_all)
            
        logger.info("Database initialized successfully")
        
    except Exception as e:
        logger.error(f"Failed to initialize database: {e}")
        raise

async def get_database_session() -> AsyncSession:
    """Get a database session."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
        except Exception as e:
            await session.rollback()
            logger.error(f"Database session error: {e}")
            raise
        finally:
            await session.close()

async def check_database_connection():
    """Check if database connection is working."""
    try:
        async with AsyncSessionLocal() as session:
            # Simple query to test connection
            result = await session.execute(text("SELECT 1"))
            return result.scalar() == 1
    except Exception as e:
        logger.error(f"Database connection check failed: {e}")
        return False

async def close_database():
    """Close database connections."""
    logger.info("Closing database connections...")
    await engine.dispose()

# Context manager for database sessions
class DatabaseSession:
    """Context manager for database sessions."""
    
    def __init__(self):
        self.session = None
    
    async def __aenter__(self) -> AsyncSession:
        self.session = AsyncSessionLocal()
        return self.session
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if exc_type:
            await self.session.rollback()
        else:
            await self.session.commit()
        await self.session.close()

# Convenience function for getting a session
def get_session():
    """Get a database session context manager."""
    return DatabaseSession()
