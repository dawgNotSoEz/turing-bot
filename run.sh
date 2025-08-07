#!/bin/bash
# Quick start script for SGT Programming Community Discord Bot (Unix/Linux/macOS)

echo "🤖 SGT Programming Community Discord Bot"
echo "========================================"

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "❌ Virtual environment not found!"
    echo "Please run setup.py first:"
    echo "   python setup.py"
    exit 1
fi

# Check if .env file exists
if [ ! -f ".env" ]; then
    echo "❌ .env file not found!"
    echo "Please copy .env.example to .env and configure it."
    exit 1
fi

echo "🚀 Starting bot..."
echo ""

# Activate virtual environment and run bot
source venv/bin/activate && python main.py

if [ $? -ne 0 ]; then
    echo ""
    echo "❌ Bot crashed or stopped unexpectedly."
fi

echo ""
echo "👋 Bot stopped."
