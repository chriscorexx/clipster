import subprocess
from pathlib import Path
from uuid import uuid4
from typing import Optional, List, Dict
import json

CLIP_DIR = Path("clips")
CLIP_DIR.mkdir(exist_ok=True)


def generate_clip(
    video_path: Path,
    start_time: float,
    end_time: float,
    aspect_ratio: str = "original",
    add_captions: bool = False,
    caption_text: Optional[str] = None,
) -> str:

    duration = end_time - start_time
    filename = f"{uuid4()}.mp4"
    output_path = CLIP_DIR / filename

    vf_filters = []

    if aspect_ratio == "9:16":
        vf_filters.append(
            "scale='if(gt(iw,ih),-2,1080)':'if(gt(iw,ih),1920,-2)',"
            "pad=1080:1920:(ow-iw)/2:(oh-ih)/2:color=black,"
            "setsar=1"
        )
    elif aspect_ratio == "1:1":
        vf_filters.append(
            "scale='if(gt(iw,ih),-2,1080)':'if(gt(iw,ih),1080,-2)',"
            "pad=1080:1080:(ow-iw)/2:(oh-ih)/2:color=black,"
            "setsar=1"
        )

    if add_captions and caption_text:
        escaped_text = caption_text.replace("'", r"\'").replace(":", r"\:")
        vf_filters.append(
            f"drawtext=text='{escaped_text}':"
            f"fontsize=48:fontcolor=white:fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf:"
            f"x=(w-text_w)/2:y=h-th-100:box=1:boxcolor=black@0.7:boxborderw=10"
        )

    vf_string = ",".join(vf_filters) if vf_filters else "null"

    command = [
        "ffmpeg",
        "-y",
        "-ss", str(start_time),
        "-i", str(video_path),
        "-t", str(duration),
        "-vf", vf_string,
        "-map", "0:v:0",
        "-map", "0:a?",
        "-c:v", "libx264",
        "-preset", "medium",
        "-crf", "23",
        "-c:a", "aac",
        "-b:a", "128k",
        "-movflags", "+faststart",
        str(output_path),
    ]

    try:
        subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=300,
            check=True,
        )

        return filename

    except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as e:
        output_path.unlink(missing_ok=True)
        raise RuntimeError(f"Could not generate video clip: {e.stderr if hasattr(e, 'stderr') else str(e)}")


def generate_batch_clips(
    video_path: Path,
    segments: List[Dict],
    aspect_ratio: str = "9:16",
) -> List[Dict]:

    results = []
    for segment in segments:
        try:
            clip_filename = generate_clip(
                video_path,
                segment["start_time"],
                segment["end_time"],
                aspect_ratio=aspect_ratio,
                add_captions=segment.get("add_captions", False),
                caption_text=segment.get("caption_text"),
            )
            results.append({
                "success": True,
                "clip_filename": clip_filename,
                "start_time": segment["start_time"],
                "end_time": segment["end_time"],
                "duration": segment["end_time"] - segment["start_time"],
                "download_url": f"/api/clips/download/{clip_filename}",
            })
        except RuntimeError as e:
            results.append({
                "success": False,
                "start_time": segment["start_time"],
                "end_time": segment["end_time"],
                "error": str(e),
            })

    return results


def extract_audio(video_path: Path, output_path: Optional[Path] = None) -> Path:
    if output_path is None:
        output_path = CLIP_DIR / f"{uuid4()}.wav"

    command = [
        "ffmpeg",
        "-y",
        "-i", str(video_path),
        "-vn",
        "-acodec", "pcm_s16le",
        "-ar", "16000",
        "-ac", "1",
        str(output_path),
    ]

    try:
        subprocess.run(command, capture_output=True, text=True, timeout=120, check=True)
        return output_path
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
        output_path.unlink(missing_ok=True)
        raise RuntimeError("Could not extract audio from video.")


def get_video_duration(video_path: Path) -> float:
    command = [
        "ffprobe",
        "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        str(video_path),
    ]
    try:
        result = subprocess.run(command, capture_output=True, text=True, timeout=30, check=True)
        return float(result.stdout.strip())
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired, ValueError):
        raise RuntimeError("Could not get video duration.")