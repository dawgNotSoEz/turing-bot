#!/usr/bin/env python3
"""
Database Fix Script
Migrates existing GitHub usernames from users table to github_links table
"""

import asyncio
import logging
from config.database import get_session, init_database
from database.models import User, GithubLink
from services.github_service import GitHubService
from sqlalchemy import select

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def migrate_github_data():
    """Migrate GitHub data from users table to github_links table."""
    
    # Initialize database
    await init_database()
    
    github_service = GitHubService()
    
    async with get_session() as session:
        # Get all users with GitHub usernames
        result = await session.execute(
            select(User).where(User.github_username.is_not(None))
        )
        users_with_github = result.scalars().all()
        
        logger.info(f"Found {len(users_with_github)} users with GitHub usernames")
        
        for user in users_with_github:
            logger.info(f"Processing user: {user.username} -> {user.github_username}")
            
            # Check if github_link already exists
            existing_link = await github_service.get_github_link_by_discord_id(
                session, user.user_id
            )
            
            if not existing_link:
                # Fetch GitHub profile data
                github_data = await github_service.fetch_github_profile(user.github_username)
                
                if github_data:
                    # Create GitHub link entry
                    try:
                        github_link = await github_service.link_github_account(
                            session, user.user_id, github_data
                        )
                        logger.info(f"Created GitHub link for {user.username}")
                    except Exception as e:
                        logger.error(f"Failed to create GitHub link for {user.username}: {e}")
                else:
                    logger.warning(f"Could not fetch GitHub data for {user.github_username}")
            else:
                logger.info(f"GitHub link already exists for {user.username}")

async def verify_database():
    """Verify database integrity after migration."""
    
    async with get_session() as session:
        # Count users with GitHub usernames
        users_result = await session.execute(
            select(User).where(User.github_username.is_not(None))
        )
        users_count = len(users_result.scalars().all())
        
        # Count GitHub links
        links_result = await session.execute(select(GithubLink))
        links_count = len(links_result.scalars().all())
        
        logger.info(f"Database verification:")
        logger.info(f"  Users with GitHub usernames: {users_count}")
        logger.info(f"  GitHub links: {links_count}")
        
        if users_count == links_count:
            logger.info("✅ Database is consistent!")
        else:
            logger.warning("⚠️  Database inconsistency detected!")

async def main():
    """Main function."""
    logger.info("🔧 Starting database fix...")
    
    try:
        await migrate_github_data()
        await verify_database()
        logger.info("✅ Database fix completed successfully!")
    except Exception as e:
        logger.error(f"❌ Database fix failed: {e}")
        raise

if __name__ == "__main__":
    asyncio.run(main())
