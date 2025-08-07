# SGT Programming Community Discord Bot

A comprehensive Discord bot designed to manage coding challenges, leaderboards, member progression, and community engagement for the SGT Programming Community.

## 🚀 Features

### Core Functionality
- **Challenge Management**: Automated weekly coding challenge lifecycle
- **Leaderboard System**: Real-time ranking and points tracking
- **Member Management**: Role assignment and progression tracking
- **GitHub Integration**: Portfolio monitoring and submission validation
- **Community Engagement**: Automated responses and notifications

### Commands Overview
- `/leaderboard` - View current rankings
- `/challenge current` - View active challenge
- `/register` - Member registration
- `/profile` - View personal profile
- `/github link` - Connect GitHub account

## 📋 Setup Instructions

### Prerequisites
- Python 3.9 or higher
- Discord Application with Bot Token
- GitHub Personal Access Token (optional)
- PostgreSQL or SQLite database

### Installation

1. **Clone and Setup**
   ```bash
   cd dc_bot
   python -m venv venv
   venv\Scripts\activate  # On Windows
   # source venv/bin/activate  # On Linux/Mac
   pip install -r requirements.txt
   ```

2. **Environment Configuration**
   ```bash
   copy .env.example .env
   # Edit .env file with your actual tokens and IDs
   ```

3. **Database Setup**
   ```bash
   python -m alembic upgrade head
   ```

4. **Run the Bot**
   ```bash
   python main.py
   ```

## 🗂️ Project Structure

```
dc_bot/
├── main.py                 # Bot entry point
├── config/
│   ├── __init__.py
│   ├── settings.py         # Configuration management
│   └── database.py         # Database connection
├── cogs/                   # Discord.py cogs (feature modules)
│   ├── __init__.py
│   ├── challenges.py       # Challenge management
│   ├── leaderboard.py      # Ranking system
│   ├── members.py          # Member management
│   ├── github_integration.py
│   ├── moderation.py       # Auto-moderation
│   └── admin.py            # Admin commands
├── database/
│   ├── __init__.py
│   ├── models.py           # SQLAlchemy models
│   ├── repositories/       # Data access layer
│   └── migrations/         # Alembic migrations
├── services/               # Business logic
│   ├── __init__.py
│   ├── challenge_service.py
│   ├── github_service.py
│   ├── ranking_service.py
│   └── notification_service.py
├── utils/                  # Utility functions
│   ├── __init__.py
│   ├── decorators.py       # Custom decorators
│   ├── helpers.py          # Helper functions
│   └── constants.py        # Constants and enums
├── tasks/                  # Background tasks
│   ├── __init__.py
│   ├── weekly_challenge.py
│   └── daily_maintenance.py
└── tests/                  # Unit tests
    ├── __init__.py
    ├── test_challenges.py
    └── test_leaderboard.py
```

## 🔧 Configuration

### Discord Setup
1. Create a Discord Application at https://discord.com/developers/applications
2. Create a Bot and copy the token
3. Invite bot to your server with appropriate permissions
4. Get channel and role IDs from Discord (Enable Developer Mode)

### GitHub Integration
1. Create a Personal Access Token at https://github.com/settings/tokens
2. Grant necessary permissions for repository access
3. Add token to `.env` file

### Database
- SQLite: Default, no additional setup required
- PostgreSQL: Install PostgreSQL and create database

## 📊 Database Schema

### Core Tables
- **users**: Member profiles and statistics
- **challenges**: Weekly challenge data
- **submissions**: Solution tracking
- **rankings**: Historical leaderboard data
- **achievements**: Badge and reward tracking

## 🎮 Usage Examples

### For Members
```
/register github_username CSE
/challenge current
/challenge submit https://github.com/user/repo
/leaderboard me
/profile
```

### For Mentors/Admins
```
/challenge create "Binary Trees" "Implement BST operations" medium
/challenge start
/admin stats
/admin weekly
```

## 🔄 Automated Features

### Weekly Challenge Cycle
- **Monday**: Automatic challenge release and announcements
- **Wednesday/Friday**: Participation reminders
- **Sunday**: Evaluation and results announcement

### Daily Tasks
- GitHub activity monitoring
- Rank progression checks
- Database maintenance
- Performance metrics collection

## 🛡️ Security Features

- Automated spam detection
- Plagiarism prevention
- Rate limiting for commands
- Secure token management
- Input validation and sanitization

## 📈 Analytics & Reporting

- Real-time performance metrics
- Member engagement tracking
- Challenge effectiveness analysis
- Community health indicators

## 🔍 Troubleshooting

### Common Issues
1. **Bot not responding**: Check token and permissions
2. **Database errors**: Verify connection string and run migrations
3. **GitHub integration failing**: Validate GitHub token permissions
4. **Commands not registering**: Restart bot and check for syntax errors

### Logs
Bot logs are stored in `logs/` directory with rotation and different log levels.

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🙋‍♂️ Support

For support and questions:
- Create an issue in the repository
- Contact the development team
- Check the documentation wiki

## 🎯 Roadmap

- [ ] Advanced analytics dashboard
- [ ] Mobile app integration
- [ ] AI-powered code review
- [ ] Multi-server support
- [ ] Advanced gamification features
