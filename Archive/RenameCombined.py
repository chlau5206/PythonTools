#!/usr/bin/env python3
"""
Combined Rename Tool (Python Version, Updated)   9/24/2026
----------------------------------------------

Purpose:
    A flexible batch renaming utility that supports:
    - Regex rename (highest priority)
    - Remove suffix
    - Add suffix
    - Change extension
    - Prefix rename (lowest priority)
    - Recursive processing
    - Quiet mode
    - Timestamped log file inside StartFolder
    - Summary
    - Safety checks

Usage Examples:
    python RenameCombined.py --prefix S01_
    python RenameCombined.py --remove-suffix _small
    python RenameCombined.py --add-suffix _final
    python RenameCombined.py --new-ext .mkv
    python RenameCombined.py --pattern "IMG_(\\d{4})(\\d{2})(\\d{2})" --replacement "\\1-\\2-\\3_IMG"
    
Update:
9/24/2026   Set logfile location to SfartFolder and name Logfilename with datetime.    
"""

import os
import re
import argparse
from datetime import datetime

parser = argparse.ArgumentParser()
parser.add_argument("--start", default=".")
parser.add_argument("--prefix", default="")
parser.add_argument("--remove-suffix", default="")
parser.add_argument("--add-suffix", default="")
parser.add_argument("--new-ext", default="")
parser.add_argument("--pattern", default="")
parser.add_argument("--replacement", default="")
parser.add_argument("--quiet", action="store_true")
parser.add_argument("--log", default="")
args = parser.parse_args()

# --- Logging Setup ---
if args.log:
    log_path = args.log
else:
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_path = os.path.join(args.start, f"Rename_{timestamp}.log")

log = open(log_path, "w", encoding="utf-8")

renamed = skipped = invalid = collision = 0
invalid_chars = set('<>:"/\\|?*')

for root, dirs, files in os.walk(args.start):
    for old_name in files:
        new_name = old_name

        # 1. Regex rename
        if args.pattern:
            try:
                new_name = re.sub(args.pattern, args.replacement, new_name)
            except:
                skipped += 1
                continue

        base, ext = os.path.splitext(new_name)

        # 2. Remove suffix
        if args.remove_suffix and base.endswith(args.remove_suffix):
            base = base[:-len(args.remove_suffix)]
            new_name = base + ext

        # 3. Add suffix
        if args.add_suffix:
            new_name = base + args.add_suffix + ext

        base, ext = os.path.splitext(new_name)

        # 4. Change extension
        if args.new_ext:
            if args.new_ext.startswith("."):
                new_name = base + args.new_ext
            else:
                new_name = base + "." + args.new_ext

        # 5. Prefix
        if args.prefix:
            new_name = args.prefix + new_name

        if new_name == old_name:
            skipped += 1
            continue

        if any(c in invalid_chars for c in new_name):
            invalid += 1
            continue

        old_path = os.path.join(root, old_name)
        new_path = os.path.join(root, new_name)

        if os.path.exists(new_path):
            collision += 1
            continue

        os.rename(old_path, new_path)
        renamed += 1

        msg = f"Renamed: {old_name} → {new_name}"
        log.write(msg + "\n")
        if not args.quiet:
            print(msg)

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
