

import json
import subprocess
from pathlib import Path


def analyze_video(video_path: Path) -> dict:
    if not video_path.exists():
        raise FileNotFoundError("Video file not found.")

    command = [
        "ffprobe",
        "-v", "error",
        "-show_entries",
        "format=duration,size:stream=codec_type,codec_name,width,height,r_frame_rate",
        "-of", "json",
        str(video_path),
    ]

    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=30,
            check=True,
        )

        data = json.loads(result.stdout)

        return {
            "duration": float(data["format"]["duration"]),
            "size": int(data["format"]["size"]),
            "streams": data.get("streams", []),
        }

    except subprocess.TimeoutExpired:
        raise RuntimeError("Video analysis timed out.")

    except subprocess.CalledProcessError:
        raise RuntimeError("FFprobe could not analyze this video.")

    except (KeyError, ValueError, json.JSONDecodeError):
        raise RuntimeError("Could not parse video metadata.")
