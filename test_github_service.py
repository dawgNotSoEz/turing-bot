#!/usr/bin/env python3
"""
GitHub Service Test Script
Test the enhanced GitHub service functionality.
"""

import asyncio
import sys
import os

# Add project root to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from services.enhanced_github_service import EnhancedGitHubService

async def test_github_service():
    """Test the GitHub service with various operations."""
    print("🧪 Testing Enhanced GitHub Service\n")
    
    # Initialize service (works without token but with limited rate limits)
    github_service = EnhancedGitHubService()
    
    print("1️⃣ Testing user search...")
    user = await github_service.search_user("octocat")
    if user:
        print(f"   ✅ Found user: {user.login}")
        print(f"   📊 Public repos: {user.public_repos}")
        print(f"   👥 Followers: {user.followers}")
    else:
        print("   ❌ User search failed")
    
    print("\n2️⃣ Testing repository listing...")
    repos = await github_service.get_user_repositories("octocat", per_page=5)
    if repos:
        print(f"   ✅ Found {len(repos)} repositories")
        for repo in repos[:3]:
            print(f"   📂 {repo.name} - ⭐ {repo.stars} stars")
    else:
        print("   ❌ Repository listing failed")
    
    print("\n3️⃣ Testing language analysis...")
    languages = await github_service.get_user_languages("octocat")
    if languages:
        print(f"   ✅ Found {len(languages)} languages")
        for lang, count in list(languages.items())[:3]:
            print(f"   💻 {lang}: {count} repos")
    else:
        print("   ❌ Language analysis failed")
    
    print("\n4️⃣ Testing comprehensive stats...")
    stats = await github_service.get_user_stats("octocat")
    if stats:
        print(f"   ✅ Stats generated successfully")
        print(f"   📈 Total stars received: {stats['repository_stats']['total_stars_received']}")
        print(f"   📂 Original repos: {stats['repository_stats']['original_repos']}")
    else:
        print("   ❌ Stats generation failed")
    
    print("\n5️⃣ Testing rate limit check...")
    rate_limit = await github_service.get_rate_limit_status()
    if rate_limit:
        print(f"   ✅ Rate limit info retrieved")
        print(f"   🔢 Limit: {rate_limit['limit']}/hour")
        print(f"   📊 Used: {rate_limit['used']}")
        print(f"   ⏳ Remaining: {rate_limit['remaining']}")
    else:
        print("   ❌ Rate limit check failed")
    
    print("\n6️⃣ Testing repository search...")
    search_repos = await github_service.search_repositories("discord bot python", limit=3)
    if search_repos:
        print(f"   ✅ Found {len(search_repos)} repositories")
        for repo in search_repos:
            print(f"   🔍 {repo.full_name} - ⭐ {repo.stars} stars")
    else:
        print("   ❌ Repository search failed")
    
    print("\n🎉 GitHub service test completed!")
    
    # Check if GitHub token is configured
    token = os.getenv("GITHUB_TOKEN")
    if token:
        print(f"✅ GitHub token configured (length: {len(token)} chars)")
    else:
        print("⚠️  No GitHub token configured - using anonymous requests (60/hour limit)")
        print("   Add GITHUB_TOKEN to your .env file for higher rate limits (5000/hour)")

if __name__ == "__main__":
    asyncio.run(test_github_service())
