import subprocess
from pathlib import Path
from uuid import uuid4
from typing import Optional, List, Dict, Set

CLIP_DIR = Path("clips")
CLIP_DIR.mkdir(exist_ok=True)


def _available_encoders() -> Set[str]:
    """Return the set of video/audio encoder names ffmpeg can use."""
    try:
        result = subprocess.run(
            ["ffmpeg", "-hide_banner", "-encoders"],
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
        encoders: Set[str] = set()
        for line in result.stdout.splitlines():
            parts = line.split()
            if len(parts) >= 2:
                encoders.add(parts[1].strip())
        return encoders
    except (subprocess.SubprocessError, FileNotFoundError):
        return set()


def select_video_encoder(preferred: Optional[List[str]] = None) -> str:
    """Pick the first available video encoder from a preference list."""
    available = _available_encoders()
    candidates = preferred or ["libopenh264", "h264_nvenc", "h264_vaapi", "mpeg4", "libxvid"]
    for name in candidates:
        if name in available:
            return name
    # Last-resort fallback: try anything that looks like a video encoder.
    for name in available:
        if name in {"mpeg4", "libxvid", "libopenh264", "h264_nvenc", "h264_vaapi"}:
            return name
    raise RuntimeError("No usable video encoder found in this ffmpeg build.")


def select_audio_encoder(preferred: Optional[List[str]] = None) -> str:
    available = _available_encoders()
    candidates = preferred or ["aac", "libfdk_aac", "libmp3lame", "libopus", "libvorbis"]
    for name in candidates:
        if name in available:
            return name
    raise RuntimeError("No usable audio encoder found in this ffmpeg build.")


def generate_clip(
    video_path: Path,
    start_time: float,
    end_time: float,
    aspect_ratio: str = "original",
    add_captions: bool = False,
    caption_text: Optional[str] = None,
    caption_style: str = "classic",
    brand_text: Optional[str] = None,
    brand_position: str = "bottom-right",
) -> str:

    duration = end_time - start_time
    filename = f"{uuid4()}.mp4"
    output_path = CLIP_DIR / filename

    vf_filters: List[str] = []

    if aspect_ratio == "9:16":
        vf_filters.append(
            "scale=1080:1920:force_original_aspect_ratio=1:force_divisible_by=2,"
            "pad=1080:1920:(ow-iw)/2:(oh-ih)/2:color=black,"
            "setsar=1"
        )
    elif aspect_ratio == "1:1":
        vf_filters.append(
            "scale=1080:1080:force_original_aspect_ratio=1:force_divisible_by=2,"
            "pad=1080:1080:(ow-iw)/2:(oh-ih)/2:color=black,"
            "setsar=1"
        )

    if add_captions and caption_text:
        escaped_text = caption_text.replace("'", r"\'").replace(":", r"\:")
        font = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

        if caption_style == "karaoke":
            # Center pop-up style (opus karaoke look), animates in for the clip duration.
            fade_in = f"enable='between(t,0,{min(0.6,duration)})'"
            vf_filters.append(
                f"drawtext=text='{escaped_text}':"
                f"fontsize=64:fontcolor=yellow:fontfile={font}:"
                f"x=(w-text_w)/2:y=(h-text_h)/2:"
                f"box=1:boxcolor=black@0.85:boxborderw=14:"
                f"{fade_in}"
            )
        elif caption_style == "subtitle":
            # Bottom bar with colored fill, like classic subtitle reels.
            vf_filters.append(
                f"drawtext=text='{escaped_text}':"
                f"fontsize=46:fontcolor=white:fontfile={font}:"
                f"x=(w-text_w)/2:y=h-th-140:"
                f"box=1:boxcolor=0x000000CC:boxborderw=20"
            )
        elif caption_style == "minimal":
            # Small, clean bottom text.
            vf_filters.append(
                f"drawtext=text='{escaped_text}':"
                f"fontsize=34:fontcolor=white:fontfile={font}:"
                f"x=(w-text_w)/2:y=h-th-60:"
                f"box=0"
            )
        else:
            # Classic: large bottom-center with strong outline.
            vf_filters.append(
                f"drawtext=text='{escaped_text}':"
                f"fontsize=52:fontcolor=white:fontfile={font}:"
                f"x=(w-text_w)/2:y=h-th-110:"
                f"box=1:boxcolor=black@0.75:boxborderw=12"
            )

    if brand_text:
        escaped_brand = brand_text.replace("'", r"\'").replace(":", r"\:")
        margin = "16"
        if brand_position == "top-left":
            xy = f"x={margin}:y={margin}"
        elif brand_position == "top-right":
            xy = f"x=w-tw-{margin}:y={margin}"
        elif brand_position == "bottom-left":
            xy = f"x={margin}:y=h-th-{margin}"
        else:
            xy = f"x=w-tw-{margin}:y=h-th-{margin}"
        vf_filters.append(
            f"drawtext=text='{escaped_brand}':"
            f"fontsize=32:fontcolor=white:fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf:"
            f"{xy}:box=1:boxcolor=black@0.5:boxborderw=6"
        )

    vf_string = ",".join(vf_filters) if vf_filters else "null"

    video_encoder = select_video_encoder()
    audio_encoder = select_audio_encoder()

    command: List[str] = [
        "ffmpeg",
        "-y",
        "-ss", str(start_time),
        "-i", str(video_path),
        "-t", str(duration),
        "-vf", vf_string,
        "-map", "0:v:0",
        "-map", "0:a?",
        "-c:v", video_encoder,
        "-c:a", audio_encoder,
        "-b:a", "128k",
        "-movflags", "+faststart",
    ]

    if video_encoder == "libx264":
        command.extend(["-preset", "medium", "-crf", "23"])
    else:
        command.extend(["-b:v", "2500k"])

    command.append(str(output_path))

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
        stderr = e.stderr if hasattr(e, "stderr") and e.stderr else ""
        raise RuntimeError(f"Could not generate video clip: {stderr or str(e)}")


def generate_batch_clips(
    video_path: Path,
    segments: List[Dict],
    aspect_ratio: str = "9:16",
    brand_text: Optional[str] = None,
    brand_position: str = "bottom-right",
    caption_style: str = "classic",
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
                caption_style=segment.get("caption_style", caption_style),
                brand_text=brand_text,
                brand_position=segment.get("brand_position", brand_position),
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
