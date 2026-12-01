#!/usr/bin/env python3
"""Normalize a raw vertical speaker clip for the reel pipeline.

Outputs into <project>/assets/:
  clip.mp4   1080x1920, 30 fps, H.264, no audio (the picture plate)
  voice.wav  48 kHz mono speech track
and prints the clip duration.

Usage: python3 prep.py RAW_VIDEO PROJECT_DIR [--fps 30] [--trim-start S] [--trim-end S]
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path


def run(cmd):
    print("+", " ".join(cmd), file=sys.stderr)
    subprocess.run(cmd, check=True)


def probe_duration(path):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "json", str(path)],
        check=True, capture_output=True, text=True).stdout
    return float(json.loads(out)["format"]["duration"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("raw")
    ap.add_argument("project")
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--trim-start", type=float, default=0.0)
    ap.add_argument("--trim-end", type=float, default=None,
                    help="absolute end time in the raw clip (seconds)")
    a = ap.parse_args()

    assets = Path(a.project) / "assets"
    assets.mkdir(parents=True, exist_ok=True)

    trim = ["-ss", f"{a.trim_start:.3f}"]
    if a.trim_end is not None:
        trim += ["-to", f"{a.trim_end:.3f}"]

    # Scale to cover 1080x1920 and center-crop, so landscape or odd sizes still fill the frame.
    vf = ("scale=1080:1920:force_original_aspect_ratio=increase,"
          "crop=1080:1920,setsar=1,fps=%d" % a.fps)
    run(["ffmpeg", "-y", *trim, "-i", a.raw, "-vf", vf, "-an",
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "17",
         "-pix_fmt", "yuv420p", "-movflags", "+faststart",
         str(assets / "clip.mp4")])
    run(["ffmpeg", "-y", *trim, "-i", a.raw, "-vn", "-ac", "1", "-ar", "48000",
         str(assets / "voice.wav")])

    dur = probe_duration(assets / "clip.mp4")
    meta = {"width": 1080, "height": 1920, "fps": a.fps, "duration": round(dur, 3)}
    (Path(a.project) / "clip.json").write_text(json.dumps(meta, indent=2))
    print(json.dumps(meta))


if __name__ == "__main__":
    main()
