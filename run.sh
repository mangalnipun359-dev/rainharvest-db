#!/bin/bash
# RainHarvest DB - Linux/macOS Launcher

set -e

echo ""
echo "============================================================"
echo "RainHarvest DB - Starting Application"
echo "============================================================"
echo ""

# Check if Python 3.10+ is available
if ! command -v python3 &> /dev/null; then
    echo "ERROR: python3 not found in PATH"
    echo "Please install Python 3.10+ from https://python.org or your package manager"
    exit 1
fi

PYTHON_VERSION=$(python3 -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')
REQUIRED_VERSION="3.10"
if [ "$(printf '%s\n' "$REQUIRED_VERSION" "$PYTHON_VERSION" | sort -V | head -n1)" != "$REQUIRED_VERSION" ]; then
    echo "ERROR: Python 3.10+ required, found $PYTHON_VERSION"
    exit 1
fi

# Create virtual environment if not exists
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
source venv/bin/activate

# Upgrade pip
echo "Upgrading pip..."
pip install --upgrade pip > /dev/null 2>&1

# Install requirements
echo "Installing dependencies..."
pip install -r requirements.txt

# Initialize database
echo "Initializing database..."
python init_db.py

# Start the application
echo ""
echo "Starting RainHarvest DB on http://127.0.0.1:5000"
echo "Press Ctrl+C to stop the server"
echo ""

# Open browser (Linux/macOS)
if command -v xdg-open &> /dev/null; then
    xdg-open http://127.0.0.1:5000 > /dev/null 2>&1 &
elif command -v open &> /dev/null; then
    open http://127.0.0.1:5000 > /dev/null 2>&1 &
fi

python app.py