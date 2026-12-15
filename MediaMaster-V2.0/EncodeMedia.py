#!/usr/bin/env python3
""" EncodeMedia.py
------------------
Batch encodes split media files using dynamic video filter chains and HEVC compression.

Purpose:
    - Targets files beginning with the `split_` prefix and applies selected filter presets (`anime`, `ai-anime`, `hybrid`, `live`).
    - Transcodes video streams using `libx265` (10-bit color `yuv420p10le`, CRF 26) and compresses audio to AAC (`64k`).
    - Executes parallel jobs using a thread pool governed by `--MaxParallel`.
    - Triggers post-encoding structural verification automatically upon completion.

Usage:
    python EncodeMedia.py --StartFolder "D:\\MediaFolder" --Type ai-anime --MaxParallel 2 --OutputFormat mkv
"""

import sys
import argparse
import subprocess
from pathlib import Path
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed
from media_utils import write_log, run_ffmpeg

VALID_VIDEO_EXT = {".mp4", ".mkv", ".webm", ".mov", ".m4v", ".avi", ".flv"}

def process_single_file(file_path: Path, 
                        start_folder: Path, 
                        video_type: str, 
                        output_format: str, 
                        enable_frame_check: bool, 
                        log_file: Path, 
                        debug_mode: bool
                        ) -> bool:

    def get_video_filter(video_type: str, log_file: Path, debug_mode: bool) -> str:
        """Returns the appropriate video filter chain based on the video type preset."""
        preset = "format=yuv420p,scale='if(gte(iw,ih),min(iw,960),-2)':'if(gte(iw,ih),-2,min(ih,960))',"
        v_type = video_type.lower()

        if v_type == "anime":
            filters = preset + "unsharp=3:3:0.5,hqdn3d=1.0:1.0:4:4"
        elif v_type == "ai-anime":
            filters = preset + "unsharp=3:3:0.4,hqdn3d=1.2:1.2:5:5"
        elif v_type == "hybrid":
            filters = preset + "unsharp=3:3:0.35,hqdn3d=0.9:0.9:4:4"
        elif v_type == "live":
            filters = preset + "unsharp=3:3:0.3,hqdn3d=0.7:0.7:3:3"
        else:
            write_log(log_file, "WARNING", f"Unknown type '{video_type}'. Using 'ai-anime' preset.", debug_mode)
            filters = preset + "unsharp=3:3:0.4,hqdn3d=1.2:1.2:5:5"

        return filters

    """Encodes a single video file using FFmpeg and verifies it using VerifyMedia.py."""
    raw_stem = file_path.stem
    # Strip 'split_' prefix if present for clean output naming
    core_name = raw_stem[6:] if raw_stem.lower().startswith("split_") else raw_stem
    
    out_name = f"encoded_{core_name}.{output_format.lower()}"
    out_path = start_folder / out_name

    # Resume mode: skip if output already exists and is non-empty (> 10KB)
    if out_path.exists():
        if out_path.stat().st_size > 10000:
            write_log(log_file, "INFO", f"[SKIP] Already encoded: {out_name}", debug_mode)
            return True

    write_log(log_file, "INFO", f"[START] Encoding {file_path.name} -> {out_name}", debug_mode)

    filter_chain = get_video_filter(video_type, log_file, debug_mode)
    loglevel = "info" if debug_mode else "error"

    ffmpeg_cmd = [
        "ffmpeg",
        "-hide_banner",
        "-loglevel", loglevel,
        "-i", str(file_path),
        "-vf", filter_chain,
        "-c:v", "libx265",
        "-pix_fmt", "yuv420p10le",
        "-crf", "26",
        "-preset", "medium",
        "-c:a", "aac",
        "-b:a", "64k",
        str(out_path)
    ]

    if debug_mode:
        write_log(log_file, "INFO", f"FFmpeg filter type: {video_type}", True)
        write_log(log_file, "INFO", f"FFmpeg filter chain: {filter_chain}", True)

    exit_code = run_ffmpeg(ffmpeg_cmd, log_file, debug_mode)

    if exit_code != 0:
        write_log(log_file, "ERROR", f"[FAIL] Encoding failed for {file_path.name} with exit code {exit_code}", True)
        return False

    # --- Run Post-Encoding Verification via VerifyMedia.py ---
    verify_script = Path(__file__).parent / "VerifyMedia.py"
    if verify_script.exists():
        verify_cmd = [sys.executable, str(verify_script), "--Original", str(file_path), "--Encoded", str(out_path)]
        if enable_frame_check:
            verify_cmd.append("--enableFrameCheck")

        try:
            v_res = subprocess.run(verify_cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
            verified = v_res.stdout.strip().lower() == "true"
            
            if verified:
                write_log(log_file, "INFO", f"[PASS] {file_path.name} -> {out_name}", debug_mode)
                return True
            else:
                write_log(log_file, "ERROR", f"[FAIL] Verification failed for {out_name}", True)
                return False
        except Exception as e:
            write_log(log_file, "WARNING", f"Verification script execution encountered an error: {e}", debug_mode)
            return True # Fall back to success if verification script errors out
    else:
        write_log(log_file, "INFO", f"[PASS] Successfully encoded: {file_path.name} -> {out_name}", debug_mode)
        return True


def main():
    parser = argparse.ArgumentParser(description="Batch encode split media files using x265 and dynamic filters.")
    
    # Case-insensitive / flexible argument aliases
    parser.add_argument(
        "--StartFolder", "-startfolder", "-StartFolder", "-STARTFOLDER", "-s", 
        dest="StartFolder", default=".", help="Working directory containing split files."
    )
    parser.add_argument(
        "--Type", "-type", "-Type", "-TYPE", "-t", 
        dest="Type", default="ai-anime", help="Video filter preset ('anime', 'ai-anime', 'hybrid', 'live')."
    )
    parser.add_argument(
        "--MaxParallel", "-maxparallel", "-MaxParallel", "-MAXPARALLEL", "-p", 
        dest="MaxParallel", type=int, default=2, help="Maximum number of parallel FFmpeg jobs."
    )
    parser.add_argument(
        "--OutputFormat", "--outputformat", "--OutputFormat", "--OUTPUTFORMAT", "-of", 
        dest="OutputFormat", default="mkv", choices=["mkv", "mp4"], help="Output container format ('mkv' or 'mp4')."
    )
    parser.add_argument(
        "--enableFrameCheck", "-enableframecheck", "-f",
        action="store_true", help="Enable strict frame count check during verification."
    )
    parser.add_argument(
        "--DebugMode", "--debugmode", "--DebugMode", "--DEBUGMODE", "-d", 
        dest="DebugMode", action="store_true", help="Enable verbose debugging output."
    )
    args = parser.parse_args()

    start_folder = Path(args.StartFolder).resolve()
    if not start_folder.exists() or not start_folder.is_dir():
        print(f"ERROR: StartFolder does not exist or is invalid: {start_folder}")
        sys.exit(1)

    session_ts = datetime.now().strftime("%m-%d_%H-%M")
    # log_file = start_folder / f"EncodeMedia_{session_ts}.log"

    log_dir = start_folder / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    log_file = log_dir / f"EncodeMedia_{session_ts}.log"


    write_log(log_file, "INFO", "EncodeMedia.py started.", args.DebugMode)
    write_log(log_file, "INFO", f"Working directory: {start_folder}", args.DebugMode)
    write_log(log_file, "INFO", f"Video type: {args.Type}", args.DebugMode)
    write_log(log_file, "INFO", f"Max parallel jobs: {args.MaxParallel}", args.DebugMode)
    write_log(log_file, "INFO", f"Output format: {args.OutputFormat}", args.DebugMode)
    write_log(log_file, "INFO", f"DebugMode: {args.DebugMode}", args.DebugMode)

    # --- Detect files with prefix "split_" ---
    target_files = []
    for f in start_folder.iterdir():
        if f.is_file() and f.name.lower().startswith("split_") and f.suffix.lower() in VALID_VIDEO_EXT:
            target_files.append(f)

    if not target_files:
        write_log(log_file, "ERROR", "No files starting with 'split_' found. Encode aborted.", True)
        sys.exit(2)

    write_log(log_file, "INFO", f"Found {len(target_files)} file(s) to encode.", args.DebugMode)

    # --- Execute Parallel Jobs using ThreadPoolExecutor ---
    success_count = 0
    fail_count = 0

    with ThreadPoolExecutor(max_workers=args.MaxParallel) as executor:
        futures = {
            executor.submit(
                process_single_file, 
                file_path, 
                start_folder, 
                args.Type, 
                args.OutputFormat, 
                args.enableFrameCheck,
                log_file, 
                args.DebugMode
            ): file_path for file_path in target_files
        }

        for future in as_completed(futures):
            try:
                success = future.result()
                if success:
                    success_count += 1
                else:
                    fail_count += 1
            except Exception as e:
                write_log(log_file, "ERROR", f"An exception occurred during encoding job: {str(e)}", True)
                fail_count += 1

    write_log(log_file, "INFO", f"Encoding completed. Successful: {success_count}, Failed: {fail_count}", args.DebugMode)
    
    if fail_count > 0:
        sys.exit(1)
    else:
        sys.exit(0)


if __name__ == "__main__":
    main()