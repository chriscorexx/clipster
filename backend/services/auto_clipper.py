import json
import subprocess
from pathlib import Path
from typing import List, Dict, Optional
import numpy as np


def detect_scenes(video_path: Path, threshold: float = 0.3) -> List[Dict]:
    command = [
        "ffmpeg",
        "-i", str(video_path),
        "-vf", f"select='gt(scene,{threshold})',showinfo",
        "-f", "null",
        "-",
    ]

    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=300,
            check=False,
        )

        scenes = []
        for line in result.stderr.split("\n"):
            if "pts_time:" in line:
                try:
                    parts = line.split("pts_time:")
                    time_str = parts[1].split(" ")[0]
                    scene_time = float(time_str)
                    scenes.append({"time": scene_time, "type": "scene_change"})
                except (IndexError, ValueError):
                    continue

        return scenes

    except subprocess.TimeoutExpired:
        raise RuntimeError("Scene detection timed out.")


def detect_audio_peaks(video_path: Path, percentile: float = 90) -> List[Dict]:
    audio_path = Path("temp_audio.wav")

    try:
        extract_cmd = [
            "ffmpeg",
            "-y",
            "-i", str(video_path),
            "-vn",
            "-acodec", "pcm_s16le",
            "-ar", "16000",
            "-ac", "1",
            str(audio_path),
        ]
        subprocess.run(extract_cmd, capture_output=True, timeout=120, check=True)

        analyze_cmd = [
            "ffmpeg",
            "-i", str(audio_path),
            "-af", "astats=metadata=1:reset=1,ametadata=print:key=lavfi.astats.Overall.RMS_level",
            "-f", "null",
            "-",
        ]

        result = subprocess.run(analyze_cmd, capture_output=True, text=True, timeout=120, check=False)

        rms_values = []
        timestamps = []

        for line in result.stderr.split("\n"):
            if "lavfi.astats.Overall.RMS_level=" in line:
                try:
                    parts = line.split("lavfi.astats.Overall.RMS_level=")
                    rms = float(parts[1].split(" ")[0])
                    rms_values.append(rms)

                    pts_idx = line.find("pts_time:")
                    if pts_idx != -1:
                        time_str = line[pts_idx + 9:].split(" ")[0]
                        timestamps.append(float(time_str))
                except (IndexError, ValueError):
                    continue

        if not rms_values:
            return []

        threshold = np.percentile(rms_values, percentile)

        peaks = []
        for i, (rms, ts) in enumerate(zip(rms_values, timestamps)):
            if rms >= threshold:
                is_peak = True
                if i > 0 and rms_values[i-1] > rms:
                    is_peak = False
                if i < len(rms_values) - 1 and rms_values[i+1] > rms:
                    is_peak = False
                if is_peak:
                    peaks.append({"time": ts, "rms": rms, "type": "audio_peak"})

        return peaks[:20]

    except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
        return []

    finally:
        audio_path.unlink(missing_ok=True)


def analyze_speech_segments(video_path: Path) -> List[Dict]:
    audio_path = Path("temp_speech.wav")

    try:
        extract_cmd = [
            "ffmpeg",
            "-y",
            "-i", str(video_path),
            "-vn",
            "-acodec", "pcm_s16le",
            "-ar", "16000",
            "-ac", "1",
            str(audio_path),
        ]
        subprocess.run(extract_cmd, capture_output=True, timeout=120, check=True)

        silencedetect_cmd = [
            "ffmpeg",
            "-i", str(audio_path),
            "-af", "silencedetect=noise=-30dB:d=0.5",
            "-f", "null",
            "-",
        ]

        result = subprocess.run(silencedetect_cmd, capture_output=True, text=True, timeout=120, check=False)

        speech_segments = []
        silence_start = None
        silence_end = None
        last_speech_end = 0.0

        for line in result.stderr.split("\n"):
            if "silence_start:" in line:
                try:
                    silence_start = float(line.split("silence_start:")[1].split(" ")[0])
                except (IndexError, ValueError):
                    pass
            elif "silence_end:" in line:
                try:
                    silence_end = float(line.split("silence_end:")[1].split(" ")[0])
                    if silence_start is not None:
                        speech_duration = silence_start - last_speech_end
                        if speech_duration > 1.0:
                            speech_segments.append({
                                "start": last_speech_end,
                                "end": silence_start,
                                "duration": speech_duration,
                                "type": "speech",
                            })
                        last_speech_end = silence_end
                        silence_start = None
                except (IndexError, ValueError):
                    pass

        duration_cmd = [
            "ffprobe",
            "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            str(video_path),
        ]
        dur_result = subprocess.run(duration_cmd, capture_output=True, text=True, timeout=30, check=True)
        total_duration = float(dur_result.stdout.strip())

        if last_speech_end < total_duration:
            speech_duration = total_duration - last_speech_end
            if speech_duration > 1.0:
                speech_segments.append({
                    "start": last_speech_end,
                    "end": total_duration,
                    "duration": speech_duration,
                    "type": "speech",
                })

        return speech_segments[:30]

    except (subprocess.CalledProcessError, subprocess.TimeoutExpired, ValueError):
        return []

    finally:
        audio_path.unlink(missing_ok=True)


def score_segments(
    video_path: Path,
    scenes: List[Dict],
    audio_peaks: List[Dict],
    speech_segments: List[Dict],
    target_duration: float = 30.0,
    max_clips: int = 10,
) -> List[Dict]:

    duration = get_video_duration(video_path)

    segment_scores = []

    for speech in speech_segments:
        score = 0.0
        seg_start = speech["start"]
        seg_end = speech["end"]
        seg_duration = speech["duration"]

        scene_bonus = sum(1 for s in scenes if seg_start <= s["time"] <= seg_end) * 10
        audio_bonus = sum(1 for a in audio_peaks if seg_start <= a["time"] <= seg_end) * 5

        duration_score = max(0, 100 - abs(seg_duration - target_duration) * 2)

        score = duration_score + scene_bonus + audio_bonus

        if seg_duration < 5:
            score *= 0.3
        elif seg_duration > 60:
            score *= 0.5

        segment_scores.append({
            "start_time": seg_start,
            "end_time": seg_end,
            "duration": seg_duration,
            "score": score,
            "type": "speech",
        })

    for scene in scenes:
        if scene["time"] + target_duration <= duration:
            score = 50
            scene_bonus = sum(1 for s in scenes if scene["time"] <= s["time"] <= scene["time"] + target_duration) * 10
            audio_bonus = sum(1 for a in audio_peaks if scene["time"] <= a["time"] <= scene["time"] + target_duration) * 5
            score += scene_bonus + audio_bonus

            segment_scores.append({
                "start_time": scene["time"],
                "end_time": min(scene["time"] + target_duration, duration),
                "duration": min(target_duration, duration - scene["time"]),
                "score": score,
                "type": "scene",
            })

    segment_scores.sort(key=lambda x: x["score"], reverse=True)

    filtered = []
    for seg in segment_scores:
        overlap = False
        for existing in filtered:
            if not (seg["end_time"] <= existing["start_time"] or seg["start_time"] >= existing["end_time"]):
                overlap = True
                break
        if not overlap:
            filtered.append(seg)
        if len(filtered) >= max_clips:
            break

    return filtered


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


def auto_generate_clips(
    video_path: Path,
    target_duration: float = 30.0,
    max_clips: int = 10,
    aspect_ratio: str = "9:16",
    caption_style: str = "classic",
) -> List[Dict]:

    scenes = detect_scenes(video_path)
    audio_peaks = detect_audio_peaks(video_path)
    speech_segments = analyze_speech_segments(video_path)

    scored_segments = score_segments(
        video_path,
        scenes,
        audio_peaks,
        speech_segments,
        target_duration,
        max_clips,
    )

    from services.clip_generator import generate_batch_clips

    segments_for_generation = [
        {
            "start_time": s["start_time"],
            "end_time": s["end_time"],
            "add_captions": False,
            "caption_style": caption_style,
        }
        for s in scored_segments
    ]

    results = generate_batch_clips(
        video_path,
        segments_for_generation,
        aspect_ratio=aspect_ratio,
        caption_style=caption_style,
    )

    for i, result in enumerate(results):
        if result["success"] and i < len(scored_segments):
            result["viral_score"] = scored_segments[i]["score"]
            result["segment_type"] = scored_segments[i]["type"]

    return results