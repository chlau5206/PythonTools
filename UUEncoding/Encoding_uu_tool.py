# uu_tool    Oct 09. 2026
...
 purpose: convert binary to ASCII or wisevers. 
 Usage: 
	python uu_tool --encode input.exe output.txt
	python uu_tool --decode input.txt output.exe
 Notes:
 	Large files (images, videos, big PDFs)
	Anything over ~1–2 MB becomes huge. File size: + 40%
 	Better to store those in .assets/ folders
...

import argparse
import binascii
from pathlib import Path


def uuencode_file(input_path: Path, output_path: Path):
    """Encode a binary file into ASCII text using uuencode."""
    data = input_path.read_bytes()
    encoded = binascii.b2a_uu(data).decode("ascii")

    output_path.write_text(
        f"begin 644 {input_path.name}\n{encoded}end\n",
        encoding="ascii"
    )
    print(f"UUENCODED: {input_path} -> {output_path}")


def uudecode_file(input_path: Path, output_path: Path):
    """Decode a uuencoded ASCII file back into the original binary."""
    text = input_path.read_text(encoding="ascii")

    lines = text.splitlines()
    encoded_lines = []
    in_block = False

    for line in lines:
        if line.startswith("begin "):
            in_block = True
            continue
        if line == "end":
            break
        if in_block:
            encoded_lines.append(line)

    decoded = b""
    for line in encoded_lines:
        decoded += binascii.a2b_uu(line)

    output_path.write_bytes(decoded)
    print(f"UUDECODED: {input_path} -> {output_path}")


def main():
    parser = argparse.ArgumentParser(
        description="UUEncode / UUDecode utility for Obsidian & Markdown archival."
    )

    parser.add_argument(
        "--encode",
        action="store_true",
        help="Encode a binary file into ASCII text."
    )
    parser.add_argument(
        "--decode",
        action="store_true",
        help="Decode an ASCII uuencoded file back into binary."
    )
    parser.add_argument("input", help="Input file path")
    parser.add_argument("output", help="Output file path")

    args = parser.parse_args()

    input_path = Path(args.input)
    output_path = Path(args.output)

    if args.encode:
        uuencode_file(input_path, output_path)
    elif args.decode:
        uudecode_file(input_path, output_path)
    else:
        print("ERROR: You must specify either --encode or --decode")


if __name__ == "__main__":
    main()
