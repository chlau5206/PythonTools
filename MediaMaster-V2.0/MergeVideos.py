"""
MergeVideos.py
--------------

Automatically merge videos.

Strategy:

    Compatible files
        -> ffmpeg concat -c copy

    Incompatible files
        -> ffmpeg concat + re-encode

Usage:

    python MergeVideos.py

    python MergeVideos.py --folder D:\\Videos

    python MergeVideos.py --extension .mkv

"""

import argparse
import subprocess
from pathlib import Path
from media_utils import test_media_compatibility

def create_filelist(files, filelist_path):

    with open(filelist_path, "w", encoding="utf-8") as f:

        for file in files:
            f.write(f"file '{file.resolve()}'\n")


def merge_copy(filelist, output_file):

    cmd = [
        "ffmpeg",
        "-hide_banner",
        "-f", "concat",
        "-safe", "0",
        "-i", str(filelist),
        "-c", "copy",
        str(output_file)
    ]

    return subprocess.run(cmd).returncode


def merge_reencode(filelist, output_file):

    cmd = [
        "ffmpeg",
        "-hide_banner",
        "-f", "concat",
        "-safe", "0",
        "-i", str(filelist),

        "-c:v", "libx265",
        "-crf", "26",
        "-preset", "medium",

        "-c:a", "aac",
        "-b:a", "64k",

        str(output_file)
    ]

    return subprocess.run(cmd).returncode


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "-s",
        "--StartFolder",
        default=".",
        help="Source folder"
    )

    parser.add_argument(
        "-e",
        "--extension",
        default=".mkv",
        help="Video extension"
    )

    parser.add_argument(
        "-o",
        "--output",
        default=None,
        help="Output file"
    )

    args = parser.parse_args()

    folder = Path(args.folder)

    videos = sorted(
        folder.glob(f"*{args.extension}")
    )

    if len(videos) < 2:
        raise RuntimeError("Need at least two files.")

    if args.output:
        output_file = Path(args.output)
    else:
        output_file = folder / f"merged{args.extension}"

    compatibility = test_media_compatibility(
        [str(v) for v in videos]
    )

    filelist = folder / "filelist.txt"

    create_filelist(videos, filelist)

    try:

        if compatibility["compatible"]:

            print("\nCompatible files detected.")
            print("Using FFmpeg concat copy mode.\n")

            exit_code = merge_copy(
                filelist,
                output_file
            )

        else:

            print("\nCompatibility mismatch detected.")
            print("Falling back to re-encode merge.\n")

            exit_code = merge_reencode(
                filelist,
                output_file
            )

    finally:

        if filelist.exists():
            filelist.unlink()

    if exit_code == 0:
        print(f"\n[DONE] {output_file}")
    else:
        print(f"\n[FAIL] ExitCode={exit_code}")


if __name__ == "__main__":
    main()