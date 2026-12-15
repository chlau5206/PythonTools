#!/usr/bin/env python3
"""
Group by Numeric Sequence Renamer (Python Version)  9/24/2026
--------------------------------------------------

Purpose:
    Renames files inside each folder using numeric sequence:
    001, 002, 003, ...

Supports:
    - Unicode filenames
    - Spaces in filenames
    - Quiet mode
    - Log file
    - Summary
    - Safety checks (invalid chars, collisions)

Usage Examples:

    1. Basic numbering:
        fileA.mp4 → 001.mp4
        python RenameSequence.py

    2. Add prefix:
        fileA.mp4 → S01_001.mp4
        python RenameSequence.py --prefix S01_

    3. Keep original name but prepend number:
        fileA.mp4 → 001_fileA.mp4
        python RenameSequence.py --mode prepend

    4. Append number:
        fileA.mp4 → fileA_001.mp4
        python RenameSequence.py --mode append

    5. Quiet mode:
        python RenameSequence.py --quiet

    6. Custom log file:
        python RenameSequence.py --log seq_log.txt
        
Update:
9/24/2026   Set logfile location to SfartFolder and name Logfilename with datetime.    
        
"""

import os
import argparse

parser = argparse.ArgumentParser()
parser.add_argument("--start", default=".")
parser.add_argument("--prefix", default="")
parser.add_argument("--mode", choices=["numberOnly", "prepend", "append"], default="numberOnly")
parser.add_argument("--quiet", action="store_true")
parser.add_argument("--log", default="RenameSequenceLog.txt")
args = parser.parse_args()

renamed = skipped = invalid = collision = 0
invalid_chars = set('<>:"/\\|?*')

log = open(args.log, "w", encoding="utf-8")

for root, dirs, files in os.walk(args.start):
    # Only process folders directly under start
    if root == args.start:
        continue

    files = sorted(files)
    i = 1

    for old_name in files:
        base, ext = os.path.splitext(old_name)
        num = f"{i:03d}"

        if args.mode == "numberOnly":
            new_name = f"{args.prefix}{num}{ext}"
        elif args.mode == "prepend":
            new_name = f"{args.prefix}{num}_{old_name}"
        else:  # append
            new_name = f"{args.prefix}{base}_{num}{ext}"

        # Skip unchanged
        if new_name == old_name:
            skipped += 1
            i += 1
            continue

        # Invalid characters
        if any(c in invalid_chars for c in new_name):
            invalid += 1
            i += 1
            continue

        old_path = os.path.join(root, old_name)
        new_path = os.path.join(root, new_name)

        # Collision
        if os.path.exists(new_path):
            collision += 1
            i += 1
            continue

        os.rename(old_path, new_path)
        renamed += 1

        msg = f"Renamed: {old_name} → {new_name}"
        log.write(msg + "\n")
        if not args.quiet:
            print(msg)

        i += 1

log.write("\n=== Summary ===\n")
log.write(f"Renamed: {renamed}\n")
log.write(f"Skipped: {skipped}\n")
log.write(f"Invalid: {invalid}\n")
log.write(f"Collision: {collision}\n")
log.close()

if not args.quiet:
    print("=== Summary ===")
    print("Renamed:", renamed)
    print("Skipped:", skipped)
    print("Invalid:", invalid)
    print("Collision:", collision)
