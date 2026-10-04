#!/bin/bash
# Startup script for Pharmalyx Python Backend
set -e

SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" &> /dev/null && pwd )"
BACKEND_DIR="$SCRIPT_DIR/backend"

echo "=================================================="
echo "  Starting Pharmalyx Backend Server"
echo "=================================================="

cd "$BACKEND_DIR"

if [ -d "venv" ]; then
    echo "Activating virtual environment..."
    source venv/bin/activate
fi

if [ ! -f ".env" ]; then
    if [ -f "../.env" ]; then
        echo "Using root .env file"
    else
        echo "WARNING: .env file not found. Creating from .env.example..."
        cp .env.example .env
    fi
fi

# Run backend
python -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload
