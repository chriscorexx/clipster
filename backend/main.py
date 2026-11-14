
from pydantic import BaseModel
from fastapi.responses import FileResponse

from services.clip_generator import generate_clip
from services.video_analyzer import analyze_video
from pathlib import Path
from uuid import uuid4

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="Clipster API",
    description="Backend API for the Clipster AI video clipping application",
    version="0.1.0",
)

# Allow requests from our React frontend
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
        )

        return {
            "message": "Clip generated successfully!",
            "clip_filename": clip_filename,
            "duration": request.end_time - request.start_time,
            "download_url": f"/api/clips/download/{clip_filename}",
        }

    except RuntimeError as error:
        raise HTTPException(status_code=500, detail=str(error))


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
