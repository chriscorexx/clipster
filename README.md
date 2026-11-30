
# ✂️ Clipster

### Turn long videos into moments worth sharing.

**Clipster** is an open-source, local-first video clipping studio designed to help content creators transform long-form videos into short, shareable content.

Upload a video, analyze its metadata, select the moments you want, and generate downloadable clips — all through your own local workspace.

> 🚧 **Status: Early Development**
>
> Clipster is actively being developed. Core video upload, metadata extraction, manual clip generation, and downloading are working. AI-powered highlight detection and advanced editing capabilities are planned.

---

## ✨ Features

### Currently Available

- 🎬 **Video Upload** — Upload MP4, MOV, MKV and WEBM videos.
- 🔍 **Video Analysis** — Extract duration, resolution, codec, frame rate and file size using FFprobe.
- ✂️ **Manual Clip Generation** — Extract clips using custom start and end timestamps.
- ⚡ **FFmpeg Processing** — Generate video clips using FFmpeg.
- 📥 **MP4 Export** — Download generated clips directly through the API.
- 🖥️ **Local Processing** — Process videos locally through your own backend.

### Planned Features

- 🤖 **AI Highlight Detection** — Automatically identify interesting moments in long videos.
- 📱 **Aspect Ratio Conversion** — Export videos in 9:16, 1:1 and original formats.
- 💬 **Automatic Captions** — Generate and burn subtitles into clips.
- 📊 **Highlight Ranking** — Score potential clips based on content and engagement signals.
- 📁 **Clip Gallery** — Preview, organize and manage generated clips.
- ⚙️ **Batch Processing** — Generate multiple clips from a single video.

---

## 🛠️ Tech Stack

| Component           | Technology        |
| ------------------- | ----------------- |
| Frontend            | React, TypeScript |
| Build Tool          | Vite              |
| Backend             | Python, FastAPI   |
| Video Processing    | FFmpeg            |
| Metadata Extraction | FFprobe           |
| API Communication   | REST              |

---

## 🚀 Getting Started

### Prerequisites

Make sure you have installed:

- Python 3.10+
- Node.js 18+
- npm
- FFmpeg and FFprobe
- Git

Verify FFmpeg:

```bash
ffmpeg -version
ffprobe -version
```

### 1. Clone the repository

```bash
git clone https://github.com/chriscorexx/clipster.git

cd clipster
```

### 2. Set up the backend

```bash
cd backend

python -m venv .venv
```

Activate the virtual environment:

**Linux / macOS**

```bash
source .venv/bin/activate
```

**Windows**

```powershell
.venv\Scripts\activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Start the FastAPI server:

```bash
uvicorn main:app --reload
```

Backend:

`http://127.0.0.1:8000`

API documentation:

`http://127.0.0.1:8000/docs`

### 3. Set up the frontend

Open another terminal:

```bash
cd clipster/frontend
```

Install dependencies:

```bash
npm install
```

Start the development server:

```bash
npm run dev
```

Frontend:

`http://localhost:5173`

---

## 🔌 API Endpoints

| Method | Endpoint                         | Description                      |
| ------ | -------------------------------- | -------------------------------- |
| POST   | `/api/upload`                    | Upload a video                   |
| GET    | `/api/analyze/{filename}`        | Extract video metadata           |
| POST   | `/api/clips/{filename}`          | Generate a clip using timestamps |
| GET    | `/api/clips/download/{filename}` | Download a generated clip        |
| GET    | `/api/health`                    | Check backend health             |

Interactive API documentation is available at `/docs`.

---

## 📂 Project Structure

```text
clipster/
│
├── backend/
│   ├── main.py
│   ├── requirements.txt
│   │
│   ├── services/
│   │   ├── video_analyzer.py
│   │   └── clip_generator.py
│   │
│   ├── uploads/
│   └── clips/
│
├── frontend/
│   ├── src/
│   │   ├── assets/
│   │   ├── App.tsx
│   │   ├── App.css
│   │   ├── index.css
│   │   └── main.tsx
│   │
│   ├── package.json
│   └── vite.config.ts
│
├── .gitignore
├── start.sh
├── start.bat
└── README.md
```

---

## 🗺️ Roadmap

- [x] Initial project setup
- [x] FastAPI backend
- [x] Video upload API
- [x] FFprobe metadata extraction
- [x] FFmpeg clip generation
- [x] Clip download API
- [x] Initial React upload interface
- [x] Frontend and backend integration
- [ ] In-browser video preview
- [ ] Interactive timestamp editor
- [ ] AI-powered highlight detection
- [ ] Automatic captions
- [ ] Multiple aspect ratios
- [ ] Clip gallery and management
- [ ] Production deployment

---

## 🎯 Vision

The goal is to build a practical video repurposing platform that reduces the effort required to turn long-form content into short-form videos.

Clipster aims to combine automated highlight detection, efficient video processing and a clean editing experience in one application.

**One video. Multiple moments. More content.**

---

## 🤝 Contributing

Clipster is an open-source project, and contributions are welcome.

If you have ideas, find bugs or want to improve the project:

1. Fork the repository.
2. Create a feature branch.
3. Make your changes.
4. Submit a pull request.

---

## 👨‍💻 Author

**Chris Dsouza**

- GitHub: [@chriscorexx](https://github.com/chriscorexx)
- Project: [Clipster](https://github.com/chriscorexx/clipster)

---

\<p align="center">
&#x20; Built with ❤️ and a lot of FFmpeg.
\</p>
