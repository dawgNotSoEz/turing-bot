@echo off
REM Quick start script for SGT Programming Community Discord Bot (Windows)

echo 🤖 SGT Programming Community Discord Bot
echo ========================================

REM Check if virtual environment exists
if not exist "venv" (
    echo ❌ Virtual environment not found!
    echo Please run setup.py first:
    echo    python setup.py
    pause
    exit /b 1
)

REM Check if .env file exists
if not exist ".env" (
    echo ❌ .env file not found!
    echo Please copy .env.example to .env and configure it.
    pause
    exit /b 1
)

echo 🚀 Starting bot...
echo.

REM Activate virtual environment and run bot
call venv\Scripts\activate.bat && python main.py

if %ERRORLEVEL% neq 0 (
    echo.
    echo ❌ Bot crashed or stopped unexpectedly.
    pause
)

echo.
echo 👋 Bot stopped.
pause
