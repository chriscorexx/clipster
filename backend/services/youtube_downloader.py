import os
import re
import subprocess
import uuid
from pathlib import Path

UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)

YOUTUBE_REGEX = re.compile(
    r"(?:https?://)?(?:www\.)?(?:youtube\.com/(?:watch\?v=|shorts/|embed/|v/|live/)|youtu\.be/)([A-Za-z0-9_-]{6,})"
)


def is_youtube_url(url: str) -> bool:
    return bool(YOUTUBE_REGEX.search(url.strip()))


def extract_video_id(url: str) -> str | None:
    match = YOUTUBE_REGEX.search(url.strip())
    return match.group(1) if match else None


def download_youtube(url: str, output_name: str | None = None) -> str:
    """Download a YouTube video to the uploads directory and return the filename."""
    if not is_youtube_url(url):
        raise ValueError("Not a valid YouTube URL.")

    if output_name is None:
        output_name = f"yt_{uuid.uuid4().hex}.mp4"

    output_path = UPLOAD_DIR / output_name

    ydl_opts = [
        "yt-dlp",
        "--no-warnings",
        "--no-call-home",
        "--no-check-certificates",
        "-f", "bv*[ext=mp4]+ba[ext=m4a]/b[ext=mp4]/bv*+ba/b",
        "--merge-output-format", "mp4",
        "-o", str(output_path),
        url,
    ]

    try:
        result = subprocess.run(
            ydl_opts,
            capture_output=True,
            text=True,
            timeout=600,
            check=False,
        )
    except subprocess.TimeoutExpired:
        output_path.unlink(missing_ok=True)
        raise RuntimeError("YouTube download timed out.")

    if result.returncode != 0 or not output_path.is_file():
        output_path.unlink(missing_ok=True)
        stderr = result.stderr or ""
        msg = stderr.strip().splitlines()[-1] if stderr.strip() else "Unknown error"
        raise RuntimeError(f"YouTube download failed: {msg}")

    return output_path.name
