

import subprocess
from pathlib import Path
from uuid import uuid4


CLIP_DIR = Path("clips")
CLIP_DIR.mkdir(exist_ok=True)


def generate_clip(
    video_path: Path,
    start_time: float,
    end_time: float,
) -> str:

    duration = end_time - start_time
    filename = f"{uuid4()}.mp4"
    output_path = CLIP_DIR / filename

    command = [
        "ffmpeg",
        "-y",
        "-ss", str(start_time),
        "-i", str(video_path),
        "-t", str(duration),
        "-map", "0:v:0",
        "-map", "0:a?",
        "-c:v", "mpeg4",
        "-q:v", "3",
        "-c:a", "aac",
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

    except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
        output_path.unlink(missing_ok=True)
        raise RuntimeError("Could not generate video clip.")
