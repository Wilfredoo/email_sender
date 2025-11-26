#!/bin/bash
# Personal GMass Startup Script

echo "🚀 Starting Personal GMass Web Interface..."
echo ""

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "❌ Virtual environment not found. Please run 'python3 -m venv venv' first."
    exit 1
fi

# Activate virtual environment and start the web app
source venv/bin/activate
python web_app.py