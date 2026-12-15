#!/usr/bin/env python3
""" VerifyMedia.py
------------------
Standalone module for verifying a single pair of media files using ffprobe.

Purpose:
    - Compares original and encoded media streams for structural alignment (duration, frame rate, audio duration).
    - Optimizes performance by bypassing heavy frame-counting checks (`-count_frames`) by default unless explicitly requested.
    - Provides flexible output modes, including boolean checks, detailed dictionaries, and JSON structures.

Usage:
    python VerifyMedia.py --Original "split_file.mkv" --Encoded "encoded_file.mkv" --Mode json
"""

import sys
import json
import argparse
import subprocess
from pathlib import Path
from datetime import datetime


def invoke_ffprobe(probe_args: list, mode: str) -> str:
    cmd = ["ffprobe", "-v", "error"] + probe_args
    if mode.lower() == "detail":
        print(f"[DEBUG:ffprobe:cmd] {' '.join(cmd)}")
    
    try:
        result = subprocess.run(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace"
        )
        return result.stdout.strip()
    except Exception:
        return ""


def get_video_duration(file_path: str, mode: str) -> float:
    cmd = ["-select_streams", "v:0", "-show_entries", "format=duration", "-of", "csv=p=0", file_path]
    out = invoke_ffprobe(cmd, mode)
    if mode.lower() == "detail":
        print(f"[Debug Get-VideoDuration:out:] {out}")
    try:
        return float(out)
    except ValueError:
        return 0.0


def get_frame_count(file_path: str, mode: str) -> float:
    cmd = ["-select_streams", "v:0", "-count_frames", "-show_entries", "stream=nb_read_frames", "-of", "csv=p=0", file_path]
    out = invoke_ffprobe(cmd, mode)
    if mode.lower() == "detail":
        print(f"[Debug FrameCount raw] {out}")
    try:
        return float(out)
    except ValueError:
        return 0.0


def get_fps(file_path: str, mode: str) -> float:
    cmd = ["-select_streams", "v:0", "-show_entries", "stream=r_frame_rate", "-of", "csv=p=0", file_path]
    out = invoke_ffprobe(cmd, mode)
    if mode.lower() == "detail":
        print(f"[Debug FPS raw] {out}")
    
    if "/" in out:
        parts = out.split("/")
        try:
            return float(parts[0]) / float(parts[1])
        except (ValueError, ZeroDivisionError):
            return 0.0
    try:
        return float(out)
    except ValueError:
        return 0.0


def get_audio_duration(file_path: str, mode: str) -> float:

    # 1. Try stream-specific audio duration
    cmd = ["-select_streams", "a:0", "-show_entries", "stream=duration", "-of", "csv=p=0", file_path]
    out = invoke_ffprobe(cmd, mode)
    try:
        val = float(out)
        if val > 0:
            return val
    except ValueError:
        pass

    # 2. Fallback: Try general format duration if audio stream tag is missing
    cmd_format = ["-show_entries", "format=duration", "-of", "csv=p=0", file_path]
    out_format = invoke_ffprobe(cmd_format, mode)
    try:
        val_format = float(out_format)
        if val_format > 0:
            return val_format
    except ValueError:
        pass

    return 0.0


def test_media(orig: str, enc: str, enable_frame_check: bool, mode: str) -> dict:
    d1 = get_video_duration(orig, mode)
    d2 = get_video_duration(enc, mode)

    if mode.lower() == "detail":
        print(f"[Debug: d1]  {d1}")
        print(f"[Debug: d2]  {d2}")

    f1, f2 = 0.0, 0.0
    if enable_frame_check:
        if mode.lower() == "detail":
            print("FrameCount Enabled (-count_frames running...)")
        f1 = get_frame_count(orig, mode)
        f2 = get_frame_count(enc, mode)
        frame_match = (f1 == f2)
    else:
        frame_match = True
        if mode.lower() == "detail":
            print("FrameCount disabled (skipped for performance)")
    fps1 = get_fps(orig, mode)
    fps2 = get_fps(enc, mode)

    a1 = get_audio_duration(orig, mode)
    a2 = get_audio_duration(enc, mode)

    duration_match = abs(d1 - d2) < 0.03
    fps_match = abs(fps1 - fps2) < 0.01
    audio_match = abs(a1 - a2) < 0.03

    all_match = duration_match and frame_match and fps_match and audio_match

    detail = {
        "VerifiedAt": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "OriginalDuration": d1,
        "EncodedDuration": d2,
        "DurationMatch": duration_match,
        "OriginalFrames": f1,
        "EncodedFrames": f2,
        "FrameMatch": frame_match,
        "OriginalFPS": fps1,
        "EncodedFPS": fps2,
        "FPSMatch": fps_match,
        "OriginalAudio": a1,
        "EncodedAudio": a2,
        "AudioMatch": audio_match
    }

    result = {
        "Original": orig,
        "EncodedFile": enc,
        "AllMatch": all_match,
        "Detail": detail
    }

    return result


def main():
    parser = argparse.ArgumentParser(description="Verify media file pair structure.")
    parser.add_argument("--Original", "-original", "-Original", "-ORIGINAL", "-o", default="")
    parser.add_argument("--Encoded", "-encoded", "-Encoded", "-ENCODED", "-e", default="")
    parser.add_argument("--enableFrameCheck", "-enableframecheck", action="store_true")
    parser.add_argument("--Mode", "-mode", default="")
    args = parser.parse_args()

    result = test_media(args.Original, args.Encoded, args.enableFrameCheck, args.Mode)

    mode_lower = args.Mode.lower()
    if mode_lower == "":
        print(str(result["AllMatch"]).lower())
    elif mode_lower == "detail":
        print(result)
    elif mode_lower == "json":
        print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()