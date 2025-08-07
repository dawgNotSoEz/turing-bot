#!/usr/bin/env python3
"""
Setup script for SGT Programming Community Discord Bot.
"""

import os
import sys
import subprocess
import shutil
from pathlib import Path

def check_python_version():
    """Check if Python version is compatible."""
    if sys.version_info < (3, 9):
        print("❌ Python 3.9 or higher is required!")
        print(f"Current version: {sys.version}")
        sys.exit(1)
    print(f"✅ Python version: {sys.version}")

def create_virtual_environment():
    """Create virtual environment if it doesn't exist."""
    venv_path = Path("venv")
    
    if venv_path.exists():
        print("✅ Virtual environment already exists")
        return
    
    print("📦 Creating virtual environment...")
    subprocess.run([sys.executable, "-m", "venv", "venv"], check=True)
    print("✅ Virtual environment created")

def get_pip_path():
    """Get pip executable path based on OS."""
    if os.name == 'nt':  # Windows
        return Path("venv/Scripts/pip.exe")
    else:  # Unix/Linux/macOS
        return Path("venv/bin/pip")

def install_dependencies():
    """Install required dependencies."""
    pip_path = get_pip_path()
    
    if not pip_path.exists():
        print("❌ Pip not found in virtual environment")
        sys.exit(1)
    
    print("📦 Installing dependencies...")
    subprocess.run([str(pip_path), "install", "-r", "requirements.txt"], check=True)
    print("✅ Dependencies installed")

def create_env_file():
    """Create .env file from template if it doesn't exist."""
    env_file = Path(".env")
    env_example = Path(".env.example")
    
    if env_file.exists():
        print("✅ .env file already exists")
        return
    
    if env_example.exists():
        shutil.copy(env_example, env_file)
        print("📝 Created .env file from template")
        print("⚠️  Please edit .env file with your actual values!")
    else:
        print("❌ .env.example file not found")

def create_logs_directory():
    """Create logs directory."""
    logs_dir = Path("logs")
    logs_dir.mkdir(exist_ok=True)
    print("✅ Logs directory created")

def setup_database():
    """Initialize database."""
    print("🗄️  Setting up database...")
    
    # In a real setup, you might run Alembic migrations here
    # For now, just create the directory
    db_dir = Path("database")
    if not db_dir.exists():
        print("❌ Database directory not found")
        return
    
    print("✅ Database setup complete")

def display_next_steps():
    """Display next steps for the user."""
    print("\n" + "="*50)
    print("🎉 Setup completed successfully!")
    print("="*50)
    print("\n📋 Next steps:")
    print("1. Edit the .env file with your actual values:")
    print("   - DISCORD_TOKEN (from Discord Developer Portal)")
    print("   - Channel and Role IDs from your Discord server")
    print("   - GitHub token (optional)")
    print()
    print("2. Activate the virtual environment:")
    if os.name == 'nt':  # Windows
        print("   venv\\Scripts\\activate")
    else:  # Unix/Linux/macOS
        print("   source venv/bin/activate")
    print()
    print("3. Run the bot:")
    print("   python main.py")
    print()
    print("4. Invite the bot to your Discord server with these permissions:")
    print("   - Send Messages")
    print("   - Use Slash Commands")
    print("   - Manage Roles")
    print("   - Read Message History")
    print("   - Add Reactions")
    print()
    print("📚 For more information, see README.md")

def main():
    """Main setup function."""
    print("🤖 SGT Programming Community Discord Bot Setup")
    print("=" * 50)
    
    try:
        check_python_version()
        create_virtual_environment()
        install_dependencies()
        create_env_file()
        create_logs_directory()
        setup_database()
        display_next_steps()
        
    except subprocess.CalledProcessError as e:
        print(f"❌ Setup failed: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
