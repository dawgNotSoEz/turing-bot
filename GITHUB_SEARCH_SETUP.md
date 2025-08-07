# GitHub Search Enhancement - Setup Guide

## What This Adds

Your bot now has powerful GitHub search capabilities that can analyze **ANY** GitHub user, not just linked accounts. 

### New Commands Added:

1. **`/github-search <username>`** - Search any GitHub user and see their profile
2. **`/github-repos <username> [language] [limit]`** - List any user's repositories  
3. **`/github-stats <username>`** - Comprehensive statistics for any GitHub user
4. **`/github-compare <user1> <user2>`** - Compare two GitHub users side by side
5. **`/github-search-repos <query> [language] [limit]`** - Search repositories globally
6. **`/github-rate-limit`** - Check your current API rate limit status

## Setup Instructions

### Step 1: Get GitHub Personal Access Token (Recommended)

1. Go to **GitHub.com** → **Settings** → **Developer settings** → **Personal access tokens** → **Tokens (classic)**
2. Click **"Generate new token (classic)"**
3. Give it a name like "SGT Discord Bot"
4. Select these scopes:
   - ✅ `public_repo` - Access public repositories
   - ✅ `read:user` - Read user profile information
   - ✅ `read:org` - Read organization membership (optional)
5. Click **"Generate token"**
6. **COPY THE TOKEN** (you won't see it again!)

### Step 2: Add Token to Environment

Add this line to your `.env` file:
```env
GITHUB_TOKEN=your_personal_access_token_here
```

### Step 3: Install Required Packages

The bot already includes `aiohttp` in requirements, but make sure it's installed:
```bash
pip install aiohttp
```

### Step 4: Test the New Commands

1. Start your bot: `python main.py`
2. Try these commands in Discord:
   - `/github-search octocat` - Search GitHub's mascot account
   - `/github-repos torvalds` - See Linus Torvalds' repositories
   - `/github-stats gvanrossum` - Stats for Python's creator
   - `/github-search-repos python machine learning` - Find ML repos

## Features You Get

### 🔍 **Universal GitHub Search**
- Search ANY GitHub user without them needing to link their account
- Get complete profile information including bio, location, company
- See follower/following counts, public repositories, gists

### 📊 **Detailed Statistics** 
- Repository statistics (total repos, stars received, forks)
- Programming language analysis across all repositories
- Account age and activity timeline
- Most starred repository highlighting

### 📂 **Repository Browsing**
- List any user's public repositories
- Filter by programming language
- See stars, forks, and descriptions
- Sort by update time (most recent first)

### ⚖️ **User Comparison**
- Side-by-side comparison of two GitHub users
- Compare follower counts, repository stats, star counts
- See common programming languages
- Determine "winners" in different categories

### 🌍 **Global Repository Search**
- Search for repositories across all of GitHub
- Filter by programming language
- Sort by popularity (stars)
- Find trending projects and libraries

### 📈 **Rate Limit Monitoring**
- Check your current GitHub API usage
- Visual progress bar showing usage percentage
- See when rate limits reset
- Helps you manage API calls efficiently

## Rate Limits

| Account Type | Requests per Hour |
|--------------|-------------------|
| **No Token** | 60 requests/hour |
| **With Token** | 5,000 requests/hour |

**Recommendation:** Always use a personal access token for reliable service.

## Example Usage Scenarios

### 1. **Scout New Talent**
```
/github-search potential_member
/github-stats potential_member
```

### 2. **Find Learning Resources**
```
/github-search-repos python tutorial
/github-search-repos javascript beginner
```

### 3. **Compare Community Members**
```
/github-compare member1 member2
```

### 4. **Analyze Programming Languages**
```
/github-stats any_user
# See their top languages and repository distribution
```

### 5. **Find Inspiration**
```
/github-repos dan_abramov
/github-repos sindresorhus
```

## Security Notes

- Your GitHub token is stored in environment variables (secure)
- The bot only accesses PUBLIC information
- No private repositories or personal data is accessed
- Token permissions are read-only

## Troubleshooting

### "User Not Found" Errors
- Check username spelling
- User might have changed their username
- User account might be suspended/deleted

### Rate Limit Issues
- Check `/github-rate-limit` command
- Add a GitHub personal access token
- Wait for rate limit reset (shown in rate limit command)

### API Errors
- Check your internet connection
- Verify GitHub token is valid
- GitHub API might be temporarily down

## What's Next?

You now have a powerful GitHub analysis tool! Your community members can:
- Discover new developers and projects
- Learn from successful GitHub profiles
- Find code examples and tutorials
- Compare their progress with others
- Explore trending repositories

The bot transforms from just tracking linked accounts to being a full GitHub discovery and analysis platform! 🚀
