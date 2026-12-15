#!/usr/bin/env python3
"""
VerifyMediaBatch.py
-------------------
Batch verification module for encoded media using VerifyMedia.py logic.

Purpose:
    - Automatically scans the working directory for encoded files (`encoded_*`) and matches them back to their split counterparts (`split_*`).
    - Iterates through the batch set to execute structural validation and compile pass/fail metrics.
    - Generates an aggregated summary report or a full JSON evaluation dump (`VerifyMediaBatch.json`).

Usage:
    python VerifyMediaBatch.py --StartFolder "D:\\MediaFolder" --Mode json
"""

import sys
import json
import argparse
import subprocess
from pathlib import Path

VALID_VIDEO_EXT = {".mp4", ".mkv", ".webm", ".mov", ".m4v", ".avi", ".flv"}


def main():
    parser = argparse.ArgumentParser(description="Batch verification module for encoded media.")
    parser.add_argument("--StartFolder", "-startfolder", "-StartFolder", "-STARTFOLDER", "-s", default=".")
    parser.add_argument("--enableFrameCheck", "-enableframecheck", action="store_true")
    parser.add_argument("--Mode", "-mode", default="")
    args = parser.parse_args()

    start_folder = Path(args.StartFolder).resolve()
    if not start_folder.exists() or not start_folder.is_dir():
        print(f"ERROR: StartFolder does not exist or is invalid: {start_folder}")
        sys.exit(1)

    verify_script = Path(__file__).parent / "VerifyMedia.py"
    batch_results = []

    print("VerifyMediaBatch started...")

    # Collect all encoded files (supports prefix encoded_ across standard video formats)
    encoded_files = []
    
    for f in start_folder.iterdir():
        if f.is_file() and f.name.lower().startswith("encoded_") and f.suffix.lower() in VALID_VIDEO_EXT:
            encoded_files.append(f)

    for enc in encoded_files:
        # Reconstruct original file name: encoded_abc_p00.mkv -> split_abc_p00.mkv
        # Strip "encoded_" prefix and prepend "split_"
        raw_name = enc.name[8:] # remove "encoded_"
        orig_name = f"split_{raw_name}"
        orig_file = enc.parent / orig_name


        if not orig_file.exists():
            continue

        if args.Mode.lower() == "json":
            cmd = [sys.executable, str(verify_script), "--Original", str(orig_file), "--Encoded", str(enc), "--Mode", "json"]
            if args.enableFrameCheck:
                cmd.append("--enableFrameCheck")

            res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
            try:
                obj = json.loads(res.stdout.strip())
                batch_results.append(obj)
                if obj.get("AllMatch"):
                    print(f"[PASS] {obj.get('Original')}")
                else:
                    print(f"[FAIL] {obj.get('Original')}")
            except json.JSONDecodeError:
                pass
        else:
            cmd = [sys.executable, str(verify_script), "--Original", str(orig_file), "--Encoded", str(enc)]
            if args.enableFrameCheck:
                cmd.append("--enableFrameCheck")

            res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
            match = res.stdout.strip().lower() == "true"

            batch_results.append({
                "Original": orig_file.name,
                "Encoded": enc.name,
                "Match": match
            })

            if match:
                print(f"[PASS] {orig_file.name}")
            else:
                print(f"[FAIL] {orig_file.name}")

    if args.Mode.lower() == "json":
        out_file = start_folder / "VerifyMediaBatch.json"
        with open(out_file, "w", encoding="utf-8") as f:
            json.dump(batch_results, f, indent=2)
        print(f"\nJSON written to: {out_file}")

    if args.Mode == "":
        passed = sum(1 for x in batch_results if x.get("Match"))
        failed = sum(1 for x in batch_results if not x.get("Match"))
        print("\nSummary:")
        print(f"  Passed: {passed}")
        print(f"  Failed: {failed}")

    print("\nVerifyMediaBatch completed.")


if __name__ == "__main__":
    main()
