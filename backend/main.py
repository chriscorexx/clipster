from pydantic import BaseModel
from typing import Optional, List, Dict
from fastapi.responses import FileResponse
from fastapi import BackgroundTasks

from services.clip_generator import generate_clip, generate_batch_clips, extract_audio
from services.video_analyzer import analyze_video
from services.auto_clipper import auto_generate_clips
from services.youtube_downloader import download_youtube, is_youtube_url, extract_video_id
from pathlib import Path
from uuid import uuid4
import json

from fastapi import FastAPI, File, HTTPException, UploadFile, Query
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="Clipster API",
    description="Backend API for the Clipster AI video clipping application",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)

ALLOWED_EXTENSIONS = {".mp4", ".mov", ".mkv", ".webm"}
CLIP_DIR = Path("clips")
CLIP_DIR.mkdir(exist_ok=True)


class ClipRequest(BaseModel):
    start_time: float
    end_time: float
    aspect_ratio: Optional[str] = "original"
    add_captions: Optional[bool] = False
    caption_text: Optional[str] = None
    caption_style: Optional[str] = "classic"
    brand_text: Optional[str] = None
    brand_position: Optional[str] = "bottom-right"


class YouTubeDownloadRequest(BaseModel):
    url: str


class BatchClipRequest(BaseModel):
    segments: List[Dict]
    aspect_ratio: Optional[str] = "9:16"
    brand_text: Optional[str] = None
    brand_position: Optional[str] = "bottom-right"
    caption_style: Optional[str] = "classic"


class AutoClipRequest(BaseModel):
    target_duration: Optional[float] = 30.0
    max_clips: Optional[int] = 10
    aspect_ratio: Optional[str] = "9:16"
    caption_style: Optional[str] = "classic"


class ClipMeta(BaseModel):
    title: Optional[str] = ""
    description: Optional[str] = ""
    hashtags: Optional[str] = ""
    platform: Optional[str] = "shorts"


@app.get("/")
def home():
    return {"message": "Welcome to Clipster API!"}


@app.get("/api/health")
def health_check():
    return {
        "status": "healthy",
        "application": "Clipster",
    }


@app.post("/api/upload")
async def upload_video(file: UploadFile = File(...)):
    extension = Path(file.filename or "").suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail="Unsupported video format.",
        )

    filename = f"{uuid4()}{extension}"
    destination = UPLOAD_DIR / filename

    try:
        with destination.open("wb") as buffer:
            while chunk := await file.read(1024 * 1024):
                buffer.write(chunk)
    except Exception:
        destination.unlink(missing_ok=True)
        raise HTTPException(
            status_code=500,
            detail="Could not save uploaded video.",
        )
    finally:
        await file.close()

    return {
        "message": "Video uploaded successfully!",
        "filename": filename,
        "original_filename": file.filename,
    }


@app.post("/api/download-youtube")
def download_from_youtube(request: YouTubeDownloadRequest):
    url = (request.url or "").strip()

    if not url:
        raise HTTPException(status_code=400, detail="YouTube URL is required.")

    if not is_youtube_url(url):
        raise HTTPException(status_code=400, detail="Not a valid YouTube URL.")

    video_id = extract_video_id(url)
    output_name = f"yt_{video_id or uuid4().hex}.mp4"

    try:
        filename = download_youtube(url, output_name=output_name)
    except RuntimeError as error:
        raise HTTPException(status_code=500, detail=str(error))
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

    return {
        "message": "YouTube video downloaded successfully!",
        "filename": filename,
        "original_filename": f"youtube_{video_id or 'video'}.mp4",
        "video_id": video_id,
    }


@app.get("/api/analyze/{filename}")
def analyze_uploaded_video(filename: str):
    safe_filename = Path(filename).name

    if safe_filename != filename:
        raise HTTPException(
            status_code=400,
            detail="Invalid filename.",
        )

    video_path = UPLOAD_DIR / safe_filename

    if not video_path.is_file():
        raise HTTPException(
            status_code=404,
            detail="Video not found.",
        )

    try:
        metadata = analyze_video(video_path)

        return {
            "message": "Video analyzed successfully!",
            "filename": safe_filename,
            "metadata": metadata,
        }

    except RuntimeError as error:
        raise HTTPException(
            status_code=500,
            detail=str(error),
        )


@app.post("/api/clips/{filename}")
def create_clip(filename: str, request: ClipRequest):

    safe_filename = Path(filename).name

    if safe_filename != filename:
        raise HTTPException(status_code=400, detail="Invalid filename.")

    video_path = UPLOAD_DIR / safe_filename

    if not video_path.is_file():
        raise HTTPException(status_code=404, detail="Video not found.")

    try:
        metadata = analyze_video(video_path)
        duration = metadata["duration"]

        if request.start_time < 0:
            raise HTTPException(status_code=400, detail="Invalid start time.")

        if request.end_time <= request.start_time:
            raise HTTPException(status_code=400, detail="End time must be after start time.")

        if request.end_time > duration:
            raise HTTPException(status_code=400, detail="End time exceeds video duration.")

        clip_filename = generate_clip(
            video_path,
            request.start_time,
            request.end_time,
            aspect_ratio=request.aspect_ratio,
            add_captions=request.add_captions,
            caption_text=request.caption_text,
            caption_style=request.caption_style,
            brand_text=request.brand_text,
            brand_position=request.brand_position,
        )

        return {
            "message": "Clip generated successfully!",
            "clip_filename": clip_filename,
            "duration": request.end_time - request.start_time,
            "download_url": f"/api/clips/download/{clip_filename}",
        }

    except RuntimeError as error:
        raise HTTPException(status_code=500, detail=str(error))


@app.post("/api/clips/batch/{filename}")
def create_batch_clips(filename: str, request: BatchClipRequest):

    safe_filename = Path(filename).name

    if safe_filename != filename:
        raise HTTPException(status_code=400, detail="Invalid filename.")

    video_path = UPLOAD_DIR / safe_filename

    if not video_path.is_file():
        raise HTTPException(status_code=404, detail="Video not found.")

    try:
        results = generate_batch_clips(
            video_path,
            request.segments,
            aspect_ratio=request.aspect_ratio,
            brand_text=request.brand_text,
            brand_position=request.brand_position,
            caption_style=request.caption_style,
        )

        success_count = sum(1 for r in results if r["success"])

        return {
            "message": f"Batch generation complete: {success_count}/{len(results)} clips created",
            "results": results,
        }

    except RuntimeError as error:
        raise HTTPException(status_code=500, detail=str(error))


@app.post("/api/auto-clip/{filename}")
def auto_clip_video(filename: str, request: AutoClipRequest, background_tasks: BackgroundTasks):

    safe_filename = Path(filename).name

    if safe_filename != filename:
        raise HTTPException(status_code=400, detail="Invalid filename.")

    video_path = UPLOAD_DIR / safe_filename

    if not video_path.is_file():
        raise HTTPException(status_code=404, detail="Video not found.")

    try:
        results = auto_generate_clips(
            video_path,
            target_duration=request.target_duration,
            max_clips=request.max_clips,
            aspect_ratio=request.aspect_ratio,
            caption_style=request.caption_style,
        )

        success_count = sum(1 for r in results if r["success"])

        return {
            "message": f"Auto-clipping complete: {success_count}/{len(results)} clips generated",
            "results": results,
        }

    except RuntimeError as error:
        raise HTTPException(status_code=500, detail=str(error))


@app.get("/api/uploads/{filename}")
def serve_uploaded_video(filename: str):
    safe_filename = Path(filename).name

    if safe_filename != filename:
        raise HTTPException(status_code=400, detail="Invalid filename.")

    video_path = UPLOAD_DIR / safe_filename

    if not video_path.is_file():
        raise HTTPException(status_code=404, detail="Video not found.")

    return FileResponse(
        path=video_path,
        media_type="video/mp4",
        filename=safe_filename,
    )


@app.get("/api/clips/download/{clip_filename}")
def download_clip(clip_filename: str):

    safe_filename = Path(clip_filename).name

    if safe_filename != clip_filename:
        raise HTTPException(status_code=400, detail="Invalid filename.")

    clip_path = CLIP_DIR / safe_filename

    if not clip_path.is_file():
        raise HTTPException(status_code=404, detail="Clip not found.")

    return FileResponse(
        path=clip_path,
        media_type="video/mp4",
        filename=safe_filename,
    )


@app.get("/api/clips/list")
def list_clips():
    clips = []
    for clip_path in CLIP_DIR.glob("*.mp4"):
        stat = clip_path.stat()
        clips.append({
            "filename": clip_path.name,
            "size": stat.st_size,
            "created": stat.st_ctime,
            "download_url": f"/api/clips/download/{clip_path.name}",
        })

    clips.sort(key=lambda x: x["created"], reverse=True)

    return {
        "clips": clips,
        "count": len(clips),
    }


@app.delete("/api/clips/{clip_filename}")
def delete_clip(clip_filename: str):

    safe_filename = Path(clip_filename).name

    if safe_filename != clip_filename:
        raise HTTPException(status_code=400, detail="Invalid filename.")

    clip_path = CLIP_DIR / safe_filename

    if not clip_path.is_file():
        raise HTTPException(status_code=404, detail="Clip not found.")

    try:
        clip_path.unlink()
        meta_path = CLIP_DIR / f"{safe_filename}.meta.json"
        meta_path.unlink(missing_ok=True)
        return {"message": f"Clip {clip_filename} deleted successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


def _meta_path(clip_filename: str) -> Path:
    return CLIP_DIR / f"{clip_filename}.meta.json"


@app.get("/api/clips/{clip_filename}/meta")
def get_clip_meta(clip_filename: str):
    safe_filename = Path(clip_filename).name
    if safe_filename != clip_filename:
        raise HTTPException(status_code=400, detail="Invalid filename.")
    meta_file = _meta_path(safe_filename)
    if not meta_file.is_file():
        return {"title": "", "description": "", "hashtags": "", "platform": "shorts"}
    try:
        return json.loads(meta_file.read_text())
    except (json.JSONDecodeError, OSError):
        return {"title": "", "description": "", "hashtags": "", "platform": "shorts"}


@app.post("/api/clips/{clip_filename}/meta")
def save_clip_meta(clip_filename: str, meta: ClipMeta):
    safe_filename = Path(clip_filename).name
    if safe_filename != clip_filename:
        raise HTTPException(status_code=400, detail="Invalid filename.")
    clip_path = CLIP_DIR / safe_filename
    if not clip_path.is_file():
        raise HTTPException(status_code=404, detail="Clip not found.")
    try:
        _meta_path(safe_filename).write_text(json.dumps(meta.model_dump(), indent=2))
        return {"message": "Clip metadata saved.", "meta": meta.model_dump()}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))