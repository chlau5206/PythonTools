"""  media_utils.py
--------------
Shared utility module providing centralized logging and safe, low-priority process execution.

Purpose:
    - Standardizes log formatting and output routing (`write_log`).
    - Executes external processes (like FFmpeg) with UTF-8 stream handling and error replacement.
    - Applies Windows process priority manipulation (`BelowNormal` / `0x00004000`) for system stability.
    - Captures and saves comprehensive FFmpeg execution outputs into the unified logs directory.
"""

import sys
import os
import ctypes
import subprocess
import threading
import json
from datetime import datetime
from pathlib import Path

# Thread lock to prevent log corruption during parallel execution
_log_lock = threading.Lock()

def write_log(log_path: Path, category: str, message: str, debug_mode: bool):
    """Writes standardized log records ([CATEGORY MM-DD_hh:mm]) to file and console safely."""
    now_str = datetime.now().strftime("%m-%d_%H:%M")
    log_entry = f"[{category} {now_str}] {message}"

    with _log_lock:
        try:
            with open(log_path, "a", encoding="utf-8", errors="replace") as f:
                f.write(log_entry + "\n")
        except Exception as e:
            print(f"[{category} {now_str}] Failed to write to log file: {e}")
        
    if debug_mode or category in ("ERROR", "WARNING"):
        print(log_entry)


def run_ffmpeg(cmd: list, log_file: Path, debug_mode: bool) -> int:
    """
    Executes an FFmpeg command with utf-8 encoding, error replacement,
    sets process priority to BelowNormal, and routes FFmpeg reports to the logs folder.
    """
    # Use the same parent directory as the application log (the 'logs' folder)
    ffmpeg_log_dir = Path.joinpath(log_file.parent , "logs")
    ffmpeg_log_dir.mkdir(parents=True, exist_ok=True)
    
    # Generate a unique timestamped report filename
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    report_path = ffmpeg_log_dir / f"ffmpeg_report_{timestamp}.log"

    # --- System Variable approach
    # # FFmpeg’s -report flag does not accept a path argument on the command line. Instead, 
    # # FFmpeg checks the system environment for a variable named FFREPORT.
    # # It was a special trick variable we were trying to pass secretly into FFmpeg's local 
    # # process memory. However, because FFmpeg's built-in reporting mechanism can be finicky 
    # # and often ignores custom paths unless launched a certain way,
    # # Insert FFmpeg's built-in -report argument so it writes directly to our target path
    # # We place it right after "ffmpeg"
    #
    # full_cmd = [cmd[0], "-report"] + cmd[1:]
    # env = os.environ.copy()
    # env["FFREPORT"] = f"file={str(report_path)}:level=32"

    cmd_str = ' '.join(str(c) for c in cmd) 
    if debug_mode:
        write_log(log_file, "INFO", f"FFmpeg command: {cmd_str}", debug_mode)
    
    try:
        # --- System Variable approach
        # process = subprocess.Popen( full_cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        #                             text=True, encoding="utf-8", errors="replace", env=env
        #                           )

        # --- Python-native logging approach
        # Python is already capturing everything FFmpeg outputs via subprocess. We can simply 
        # have Python write those outputs directly into your logs/ folder automatically!
        process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace"
        )

        # Set process priority to BelowNormal (0x00004000); low (0x00004040)
        try:
            if sys.platform == "win32":
                handle = ctypes.windll.kernel32.OpenProcess(0x0200, False, process.pid)
                if handle:
                    ctypes.windll.kernel32.SetPriorityClass(handle, 0x00004000)
                    ctypes.windll.kernel32.CloseHandle(handle)
            else:
                os.nice(5)
        except Exception:
            pass

        stdout, stderr = process.communicate()

        # --- Python-native logging: Write FFmpeg output directly to the logs folder ---
        try:
            with open(report_path, "w", encoding="utf-8", errors="replace") as rf:
                rf.write(f"=== FFmpeg Command ===\n{cmd_str}\n\n")
                rf.write(f"=== Return Code ===\n{process.returncode}\n\n")
                if stdout.strip():
                    rf.write(f"=== STDOUT ===\n{stdout}\n\n")
                if stderr.strip():
                    rf.write(f"=== STDERR (Logs) ===\n{stderr}\n")
        except Exception as log_err:
            print(f"Failed to write FFmpeg report file: {log_err}")
        # -------------------------------------------------------------------------------

        if process.returncode != 0:
            write_log(log_file, "ERROR", f"FFmpeg process failed with exit code {process.returncode}", True)
            if stderr:
                write_log(log_file, "ERROR", f"FFmpeg Error Details: {stderr.strip()}", True)
        
        return process.returncode
    except Exception as e:
        write_log(log_file, "ERROR", f"Exception occurred while running FFmpeg: {str(e)}", True)
        return -1

def unique_path(filepath: Path) -> Path:
# Usage
# original = Path("report.txt")
# target = unique_path(original)    

    if not filepath.exists():
        return filepath

    stem = filepath.stem
    suffix = filepath.suffix  # e.g. ".txt"
    counter = 1

    while True:
        new_name = f"{stem}({counter}){suffix}"
        candidate = filepath.with_name(new_name)
        if not candidate.exists():
            return candidate
        counter += 1

""" TestMediaComp_utils.py
    ----------------------
    Determine whether media files can be merged using:
        ffmpeg -c copy

    Checks:
        - Video Codec
        - Audio Codec
        - Width
        - Height
        - FPS
        - Sample Rate
        - Audio Channels

    Returns:
        Compatible (True/False)
        Detailed media profiles
"""

def ffprobe_json(file_path: str):
    cmd = [
        "ffprobe",
        "-v", "error",
        "-show_entries",
        "stream=codec_type,codec_name,width,height,r_frame_rate,sample_rate,channels",
        "-of", "json",
        file_path
    ]

    result = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        check=True
    )

    return json.loads(result.stdout)

def get_media_profile(file_path: str):
    data = ffprobe_json(file_path)
    video = next(
        (s for s in data["streams"]
         if s["codec_type"] == "video"),
        {}
    )

    audio = next(
        (s for s in data["streams"]
         if s["codec_type"] == "audio"),
        {}
    )

    return {
        "file": Path(file_path).name,

        "video_codec": video.get("codec_name"),
        "width": video.get("width"),
        "height": video.get("height"),
        "fps": video.get("r_frame_rate"),

        "audio_codec": audio.get("codec_name"),
        "sample_rate": audio.get("sample_rate"),
        "channels": audio.get("channels")
    }

def test_media_compatibility(files):

    if len(files) < 2:
        raise ValueError("At least two files required.")

    reference = get_media_profile(files[0])

    results = []

    compatible = True

    for file in files:

        current = get_media_profile(file)

        match = (
            current["video_codec"] == reference["video_codec"]
            and current["width"] == reference["width"]
            and current["height"] == reference["height"]
            and current["fps"] == reference["fps"]
            and current["audio_codec"] == reference["audio_codec"]
            and current["sample_rate"] == reference["sample_rate"]
            and current["channels"] == reference["channels"]
        )

        current["compatible"] = match

        if not match:
            compatible = False

        results.append(current)

    return {
        "compatible": compatible,
        "reference": reference,
        "results": results
    }