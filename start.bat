@echo off
echo 🎬 Starting Clipster - AI Video Clipping Studio

REM Check for ffmpeg
where ffmpeg >nul 2>nul
if %errorlevel% neq 0 (
    echo ❌ ffmpeg not found. Please install ffmpeg first.
    echo    Download from: https://ffmpeg.org/download.html
    echo    Or use: winget install ffmpeg
    pause
    exit /b 1
)

where ffprobe >nul 2>nul
if %errorlevel% neq 0 (
    echo ❌ ffprobe not found. Please install ffmpeg (includes ffprobe).
    pause
    exit /b 1
)

echo ✅ ffmpeg/ffprobe found

REM Backend setup
echo 📦 Setting up backend...
cd backend

if not exist venv (
    echo Creating virtual environment...
    python -m venv venv
)

call venv\Scripts\activate
pip install -q -r requirements.txt

echo 🚀 Starting backend on http://127.0.0.1:8000
start "Clipster Backend" cmd /k "uvicorn main:app --reload --host 127.0.0.1 --port 8000"

cd ..

REM Frontend setup
echo 📦 Setting up frontend...
cd frontend

if not exist node_modules (
    echo Installing dependencies...
    npm install
)

echo 🚀 Starting frontend on http://127.0.0.1:5173
start "Clipster Frontend" cmd /k "npm run dev"

cd ..

echo.
echo ✅ Clipster is running!
echo    Frontend: http://127.0.0.1:5173
echo    Backend API: http://127.0.0.1:8000
echo    API Docs: http://127.0.0.1:8000/docs
echo.
echo Close the terminal windows to stop all services.
pause