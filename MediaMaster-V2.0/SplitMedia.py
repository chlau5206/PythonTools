#!/usr/bin/env python3
""" SplitMedia.py
-----------------
Batch splits media files starting with 'merged_' into smaller segments.

Purpose:
    - Supports automated fixed-length segmentation (default: 3000 seconds) or custom timestamp-based splitting via an external text file.
    - Leverages lossless stream copying (`-c copy`) for high-speed segmentation.
    - Generates output segments conforming to the `split_<basename>_p00.mkv` naming convention.

Usage:
    python SplitMedia.py --StartFolder "D:\\MediaFolder" --SegmentLength 3000
    python SplitMedia.py --StartFolder "D:\\MediaFolder" --TimestampFile "timestamps.txt"
"""

import sys
import argparse
from pathlib import Path
from datetime import datetime
from media_utils import write_log, run_ffmpeg

VALID_VIDEO_EXT = {".mp4", ".mkv", ".webm", ".mov", ".m4v", ".avi", ".flv"}

def main():
    parser = argparse.ArgumentParser(description="Batch split media files into smaller segments.")
    parser.add_argument(
        "--StartFolder", "-startfolder", "-StartFolder", "-STARTFOLDER", "-s", 
        dest="StartFolder", default=".", help="Working directory containing the media files."
    )
    parser.add_argument(
        "--Original", "-original", "-Original", "-ORIGINAL", "-o", 
        dest="Original", default="", help="Specific file to split (optional). Auto-detects 'merged_*' if omitted."
    )
    parser.add_argument(
        "--SegmentLength", "-segmentlength", "-SegmentLength", "-SEGMENTLENGTH", "-l", 
        dest="SegmentLength", type=int, default=3300, help="Segment duration in seconds (default: 3300)."
    )
    parser.add_argument(
        "--TimestampFile", "-timestampfile", "-TimestampFile", "-TIMESTAMPFILE", "-t", 
        dest="TimestampFile", default="", help="Optional text file containing timestamps for splitting."
    )
    parser.add_argument(
        "--DebugMode", "-debugmode", "-DebugMode", "-DEBUGMODE", "-d", 
        dest="DebugMode", action="store_true", help="Enable verbose debugging output."
    )
    args = parser.parse_args()

    start_folder = Path(args.StartFolder).resolve()
    if not start_folder.exists() or not start_folder.is_dir():
        print(f"ERROR: StartFolder does not exist or is invalid: {start_folder}")
        sys.exit(1)

    session_ts = datetime.now().strftime("%m-%d_%H-%M")
    log_dir = start_folder / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    log_file = log_dir / f"SplitMedia_{session_ts}.log"

    write_log(log_file, "INFO", "SplitMedia.py started.", args.DebugMode)
    write_log(log_file, "INFO", f"Working directory: {start_folder}", args.DebugMode)
    write_log(log_file, "INFO", f"SegmentLength: {args.SegmentLength}", args.DebugMode)
    write_log(log_file, "INFO", f"TimestampFile: {args.TimestampFile}", args.DebugMode)
    write_log(log_file, "INFO", f"DebugMode: {args.DebugMode}", args.DebugMode)

    target_files = []
    if args.Original:
        candidate = start_folder / args.Original
        if candidate.exists() and candidate.suffix.lower() in VALID_VIDEO_EXT:
            target_files.append(candidate)
        else:
            for f in start_folder.iterdir():
                if f.is_file() and f.name.lower() == args.Original.lower() and f.suffix.lower() in VALID_VIDEO_EXT:
                    target_files.append(f)
                    break
    else:
        for f in start_folder.iterdir():
            if f.is_file() and f.name.lower().startswith("merged_") and f.suffix.lower() in VALID_VIDEO_EXT:
                target_files.append(f)

    if not target_files:
        write_log(log_file, "ERROR", f"No valid target video files found (matching 'merged_*' or specified '{args.Original}'). Split aborted.", True)
        sys.exit(2)

    write_log(log_file, "INFO", f"Found {len(target_files)} file(s) to split.", args.DebugMode)

    timestamps = []
    if args.TimestampFile:
        timestamp_path = start_folder / args.TimestampFile
        if not timestamp_path.exists():
            write_log(log_file, "ERROR", f"Timestamp file not found: {timestamp_path}", True)
            sys.exit(3)

        with open(timestamp_path, "r", encoding="utf-8") as tf:
            timestamps = [line.strip() for line in tf if line.strip()]

        if len(timestamps) < 2:
            write_log(log_file, "ERROR", "Timestamp file must contain at least 2 timestamps.", True)
            sys.exit(4)

    for target_file in target_files:
        write_log(log_file, "INFO", f"Processing target file: {target_file.name}", args.DebugMode)

        raw_stem = target_file.stem
        core_name = raw_stem[7:] if raw_stem.lower().startswith("merged_") else raw_stem

        if args.TimestampFile:
            write_log(log_file, "INFO", f"Using timestamp-based segmentation for '{core_name}'. Segments: {len(timestamps) - 1}", args.DebugMode)
            file_failed = False
            for i in range(len(timestamps) - 1):
                start = timestamps[i]
                next_t = timestamps[i + 1]

                out_name = f"split_{core_name}_p{i:02d}.mkv"
                out_path = start_folder / out_name

                if out_path.exists():
                    write_log(log_file, "INFO", f"Segment already exists, skipping: {out_name}", args.DebugMode)
                    continue

                ffmpeg_cmd = [
                    "ffmpeg", "-hide_banner", "-loglevel", "info",
                    "-i", str(target_file), "-ss", start, "-to", next_t,
                    "-c", "copy", str(out_path)
                ]

                exit_code = run_ffmpeg(ffmpeg_cmd, log_file, args.DebugMode)
                if exit_code != 0:
                    file_failed = True
                    break
                else:
                    write_log(log_file, "INFO", f"Successfully created segment: {out_name}", args.DebugMode)

            if file_failed:
                continue
            
            write_log(log_file, "INFO", f"Timestamp-based splitting completed for '{core_name}'.", args.DebugMode)
            continue

        write_log(log_file, "INFO", f"Using fixed-length segmentation for '{core_name}'. Segment length: {args.SegmentLength} seconds", args.DebugMode)
        output_pattern = start_folder / f"split_{core_name}_p%02d.mkv"

        ffmpeg_cmd = [
            "ffmpeg", "-hide_banner", "-loglevel", "info",
            "-i", str(target_file), "-c", "copy", "-f", "segment",
            "-segment_time", str(args.SegmentLength), "-reset_timestamps", "1",
            str(output_pattern)
        ]

        exit_code = run_ffmpeg(ffmpeg_cmd, log_file, args.DebugMode)
        if exit_code == 0:
            write_log(log_file, "INFO", f"Fixed-length splitting completed successfully for base name: {core_name}", args.DebugMode)

    write_log(log_file, "INFO", "SplitMedia.py completed batch execution.", args.DebugMode)
    sys.exit(0)

if __name__ == "__main__":
    main()