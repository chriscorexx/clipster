#!/bin/bash
# Clipster Startup Script

set -e

echo "🎬 Starting Clipster - AI Video Clipping Studio"

# Check for ffmpeg
if ! command -v ffmpeg &> /dev/null; then
    echo "❌ ffmpeg not found. Please install ffmpeg first."
    echo "   Ubuntu/Debian: sudo apt install ffmpeg"
    echo "   macOS: brew install ffmpeg"
    echo "   Windows: choco install ffmpeg"
    exit 1
fi

if ! command -v ffprobe &> /dev/null; then
    echo "❌ ffprobe not found. Please install ffmpeg (includes ffprobe)."
    exit 1
fi

echo "✅ ffmpeg/ffprobe found"

# Backend setup
echo "📦 Setting up backend..."
cd backend

if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

source venv/bin/activate
pip install -q -r requirements.txt

echo "🚀 Starting backend on http://127.0.0.1:8000"
uvicorn main:app --reload --host 127.0.0.1 --port 8000 &
BACKEND_PID=$!

cd ..

# Frontend setup
echo "📦 Setting up frontend..."
cd frontend

if [ ! -d "node_modules" ]; then
    echo "Installing dependencies..."
    npm install
fi

echo "🚀 Starting frontend on http://127.0.0.1:5173"
npm run dev &
FRONTEND_PID=$!

cd ..

echo ""
echo "✅ Clipster is running!"
echo "   Frontend: http://127.0.0.1:5173"
echo "   Backend API: http://127.0.0.1:8000"
echo "   API Docs: http://127.0.0.1:8000/docs"
echo ""
echo "Press Ctrl+C to stop all services"

# Cleanup on exit
trap "kill $BACKEND_PID $FRONTEND_PID 2>/dev/null; echo 'Stopped.'" EXIT

wait