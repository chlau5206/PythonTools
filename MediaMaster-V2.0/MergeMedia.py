#!/usr/bin/env python3
""" MergeMedia.py
-----------------
Batch merges video, audio, and subtitle streams into unified .mkv containers.

Purpose:
    - Scans the target directory for unmerged media components (video, audio, subtitles) grouped by base name.
    - Excludes pipeline-specific output files (`merged_`, log files, etc.) from processing.
    - Automatically muxes streams using stream copy (`-c copy`) for rapid, lossless packaging into `.mkv`.

Usage:
    python MergeMedia.py --StartFolder "D:\\MediaFolder" --DebugMode
"""

import sys
import argparse
from pathlib import Path
from datetime import datetime
from media_utils import write_log, run_ffmpeg

VALID_VIDEO_EXT = {".mp4", ".mkv", ".webm", ".mov", ".m4v", ".avi", ".flv"}
VALID_AUDIO_EXT = {".m4a", ".aac", ".mp3", ".opus", ".wav", ".flac"}
VALID_SUB_EXT   = {".srt", ".ass", ".vtt"}

def main():
    parser = argparse.ArgumentParser(description="Batch merge media files into .mkv format.")
    parser.add_argument(
        "--StartFolder", "-startfolder", "-StartFolder", "-STARTFOLDER", "-s", 
        dest="StartFolder", default=".", help="Working directory containing media files"
    )
    parser.add_argument(
        "--DebugMode", "-debugmode", "-DebugMode", "-DEBUGMODE", "-d", 
        dest="DebugMode", action="store_true", help="Enable verbose debugging output"
    )
    args = parser.parse_args()

    start_folder = Path(args.StartFolder).resolve()
    if not start_folder.exists() or not start_folder.is_dir():
        print(f"ERROR: StartFolder does not exist or is invalid: {start_folder}")
        sys.exit(1)

    session_ts = datetime.now().strftime("%m-%d_%H-%M")

    log_dir = start_folder / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    log_file = log_dir / f"MergeMedia_{session_ts}.log"

    write_log(log_file, "INFO", "MergeMedia.py started.", args.DebugMode)
    write_log(log_file, "INFO", f"Working directory: {start_folder}", args.DebugMode)
    write_log(log_file, "INFO", f"DebugMode: {args.DebugMode}", args.DebugMode)

    file_groups = {}
    for item in start_folder.iterdir():
        if item.is_file():
            if item.name.startswith("merged_") or item.name.startswith("MergeMedia_") or item.name.startswith("SplitMedia_"):
                continue
            base_name = item.stem
            file_groups.setdefault(base_name, []).append(item)

    if not file_groups:
        write_log(log_file, "WARNING", "No files found in StartFolder to process.", args.DebugMode)
        sys.exit(0)

    for base_name, files in file_groups.items():
        video_file = next((f for f in files if f.suffix.lower() in VALID_VIDEO_EXT), None)
        audio_file = next((f for f in files if f.suffix.lower() in VALID_AUDIO_EXT), None)
        sub_file   = next((f for f in files if f.suffix.lower() in VALID_SUB_EXT), None)

        if not video_file:
            continue

        has_audio = audio_file is not None
        has_sub   = sub_file is not None

        if not has_audio and not has_sub:
            write_log(log_file, "WARNING", f"Base name '{base_name}' has a video file but no matching audio or subtitle files. Skipping.", args.DebugMode)
            continue

        output_file_name = f"merged_{base_name}.mkv"
        output_path = start_folder / output_file_name

        if output_path.exists():
            write_log(log_file, "INFO", f"Output file already exists, skipping: {output_file_name}", args.DebugMode)
            continue

        write_log(log_file, "INFO", f"Processing base name: {base_name}", args.DebugMode)
        write_log(log_file, "INFO", f"  Video: {video_file.name}", args.DebugMode)
        if has_audio: write_log(log_file, "INFO", f"  Audio: {audio_file.name}", args.DebugMode)
        if has_sub:   write_log(log_file, "INFO", f"  Subtitle: {sub_file.name}", args.DebugMode)
        write_log(log_file, "INFO", f"  Output: {output_file_name}", args.DebugMode)

        loglevel = "info" if args.DebugMode else "error"

        cmd = ["ffmpeg", "-hide_banner", "-loglevel", loglevel, 
                    "-i", str(video_file)]


        if has_audio: cmd.extend(["-i", str(audio_file)])
        if has_sub:   cmd.extend(["-i", str(sub_file)])

        cmd.extend(["-map", "0:v:0"])
        if has_audio: cmd.extend(["-map", "1:a:0"])
        if has_sub:
            sub_input_idx = 2 if has_audio else 1
            cmd.extend(["-map", f"{sub_input_idx}:s:0"])

        cmd.extend(["-c:v", "copy"])
        if has_audio: cmd.extend(["-c:a", "copy"])
        if has_sub:   cmd.extend(["-c:s", "copy"])

        cmd.append(str(output_path))

        exit_code = run_ffmpeg(cmd, log_file, args.DebugMode)
        if exit_code == 0:
            write_log(log_file, "INFO", f"Successfully merged: {output_file_name}", args.DebugMode)

    write_log(log_file, "INFO", "MergeMedia.py completed execution.", args.DebugMode)

if __name__ == "__main__":
    main()