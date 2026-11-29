# Clipster - AI Video Clipping Studio

Transform long-form videos into viral Shorts, Reels, and TikToks with AI-powered highlight detection.

## Features

- **🎬 Video Upload & Analysis** - Drag & drop upload with instant metadata extraction
- **✂️ Manual Clip Creator** - Precision timeline scrubber with frame-accurate selection
- **🤖 AI Auto-Clipping** - Automatic highlight detection using scene changes, audio peaks, and speech segments
- **📱 Aspect Ratio Conversion** - 9:16 (Shorts/Reels), 1:1 (Square), or Original
- **💬 Burned-in Captions** - Optional caption overlay for silent viewing
- **📊 Viral Scoring** - AI ranks clips by engagement potential
- **📁 Clip Gallery** - Preview, download, and manage generated clips
- **💰 Revenue-Focused** - Built for content creators monetizing short-form video

## Quick Start

### Prerequisites

- **Python 3.10+**
- **Node.js 18+**
- **FFmpeg** (includes ffprobe)

```bash
# Ubuntu/Debian
sudo apt install ffmpeg

# macOS
brew install ffmpeg

# Windows
winget install ffmpeg
# or choco install ffmpeg
```

### Automated Startup (Linux/macOS)

```bash
chmod +x start.sh
./start.sh
```

### Automated Startup (Windows)

```cmd
start.bat
```

### Manual Startup

**Terminal 1 - Backend:**
```bash
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

**Terminal 2 - Frontend:**
```bash
cd frontend
npm install
npm run dev
```

### Access Points

- **Frontend:** http://127.0.0.1:5173
- **Backend API:** http://127.0.0.1:8000
- **API Docs:** http://127.0.0.1:8000/docs

## Workflow

1. **Upload** - Drop your long-form video (podcast, tutorial, interview, etc.)
2. **Analyze** - Clipster extracts metadata and prepares the timeline
3. **Create Clips** - Two modes:
   - **Manual:** Scrub timeline, set in/out points, choose aspect ratio
   - **Auto:** AI detects highlights and generates 10+ optimized clips
4. **Export** - Download MP4s ready for YouTube Shorts, Instagram Reels, TikTok

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/upload` | Upload video file |
| GET | `/api/analyze/{filename}` | Get video metadata |
| POST | `/api/clips/{filename}` | Create single clip |
| POST | `/api/clips/batch/{filename}` | Create multiple clips |
| POST | `/api/auto-clip/{filename}` | AI auto-generate clips |
| GET | `/api/clips/download/{filename}` | Download clip |
| GET | `/api/clips/list` | List all clips |
| DELETE | `/api/clips/{filename}` | Delete clip |

## Tech Stack

- **Backend:** FastAPI, FFmpeg/FFprobe, Python 3.10+
- **Frontend:** React 19, TypeScript, Vite, CSS Modules
- **Video Processing:** FFmpeg (hardware-accelerated when available)

## Revenue Optimization Tips

- **Hook in 3s** - First 3 seconds determine retention
- **9:16 Aspect** - Native format for Shorts/Reels/TikTok
- **Captions On** - 85% of social video watched muted
- **15-30s Sweet Spot** - Optimal for algorithm distribution
- **Batch Produce** - 1 long video → 10+ monetizable clips
- **Consistency** - Post 1-3x daily for compound growth

## Project Structure

```
clipster/
├── backend/
│   ├── main.py              # FastAPI application
│   ├── requirements.txt     # Python dependencies
│   ├── services/
│   │   ├── video_analyzer.py    # FFprobe metadata extraction
│   │   ├── clip_generator.py    # FFmpeg clip creation
│   │   └── auto_clipper.py      # AI highlight detection
│   └── uploads/             # Uploaded videos (gitignored)
├── frontend/
│   ├── src/
│   │   ├── App.tsx          # Main application
│   │   ├── App.css          # Styles
│   │   └── main.tsx         # Entry point
│   ├── package.json
│   └── vite.config.ts
├── start.sh                 # Linux/macOS startup
├── start.bat                # Windows startup
└── clips/                   # Generated clips (gitignored)
```

## Environment Variables

Create `.env` in backend for customization:

```env
# Optional: Custom directories
UPLOAD_DIR=./uploads
CLIP_DIR=./clips

# Optional: FFmpeg hardware acceleration
FFMPEG_HW_ACCEL=cuda  # or vaapi, qsv, videotoolbox
```

## License

MIT - Built for creators, by creators.