"""Astral Age Sprint entrypoint.

Copies the pre-rendered keyframes sheet (keyframes.jpg, made from
video.mp4 with the exact commands in RULES.txt) to the make.fun output
directory as entry.png and prints its path.

The video itself is generated on the builder's machine by
generate_video.py (numpy + PIL frame rendering, numpy synth score,
ffmpeg mux); the sandbox that runs this file has no video tools, so the
sheet is shipped in the repository and only copied here.

Standard library only.
"""

import os
import shutil
import sys

MAX_BYTES = 1_048_576


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    src = os.path.join(here, "keyframes.jpg")
    if not os.path.isfile(src):
        print("keyframes.jpg missing next to main.py", file=sys.stderr)
        raise SystemExit(1)
    if os.path.getsize(src) > MAX_BYTES:
        print("keyframes.jpg is over the 1 MiB gate cap", file=sys.stderr)
        raise SystemExit(1)
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, "entry.png")
    shutil.copyfile(src, out)
    print(out)


if __name__ == "__main__":
    main()
