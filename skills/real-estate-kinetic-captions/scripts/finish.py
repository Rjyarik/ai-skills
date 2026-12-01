#!/usr/bin/env python3
"""Finish a rendered reel: loudness to -14 LUFS / -1 dBTP (Instagram, TikTok, Shorts)
and a contact sheet of stills at every beat for review.

Usage: python3 finish.py PROJECT_DIR RENDERED.mp4 [--out final.mp4] [--lufs -14]
Writes final.mp4 and review_sheet.jpg into PROJECT_DIR.
"""
import argparse
import json
import re
import subprocess
from pathlib import Path


def loudnorm(src, dst, target):
    first = subprocess.run(
        ["ffmpeg", "-hide_banner", "-i", str(src), "-af",
         f"loudnorm=I={target}:TP=-1:LRA=11:print_format=json", "-f", "null", "-"],
        capture_output=True, text=True).stderr
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", first, re.S)
    if not m:
        raise SystemExit("could not measure loudness:\n" + first[-2000:])
    s = json.loads(m.group(0))
    af = (f"loudnorm=I={target}:TP=-1:LRA=11:measured_I={s['input_i']}:"
          f"measured_TP={s['input_tp']}:measured_LRA={s['input_lra']}:"
          f"measured_thresh={s['input_thresh']}:offset={s['target_offset']}:linear=true")
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(src),
                    "-c:v", "copy", "-af", af, "-ar", "48000", "-c:a", "aac", "-b:a", "192k",
                    "-movflags", "+faststart", str(dst)], check=True)
    print(f"loudness {s['input_i']} LUFS -> {target} LUFS")


def contact_sheet(proj, video, times):
    tmp = proj / ".stills"
    tmp.mkdir(exist_ok=True)
    files = []
    for i, t in enumerate(times):
        f = tmp / f"s{i:02d}.jpg"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{t:.2f}", "-i", str(video),
                        "-frames:v", "1", "-vf", "scale=270:480", str(f)],
                       check=True)
        files.append(f)
    from PIL import Image, ImageDraw
    cols = min(5, len(files))
    rows = (len(files) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * 270, rows * 480), "black")
    for i, f in enumerate(files):
        x, y = (i % cols) * 270, (i // cols) * 480
        sheet.paste(Image.open(f), (x, y))
        d = ImageDraw.Draw(sheet)
        d.rectangle([x + 6, y + 6, x + 74, y + 30], fill="black")
        d.text((x + 12, y + 11), f"{times[i]:.1f}s", fill="white")
    sheet.save(proj / "review_sheet.jpg", quality=88)
    print("wrote", proj / "review_sheet.jpg")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project")
    ap.add_argument("rendered")
    ap.add_argument("--out", default="final.mp4")
    ap.add_argument("--lufs", type=float, default=-14)
    a = ap.parse_args()
    proj = Path(a.project)
    loudnorm(a.rendered, proj / a.out, a.lufs)

    plan = json.loads((proj / "plan.json").read_text())
    times = sorted({round((b["start"] + b["end"]) / 2, 2) for b in plan.get("beats", [])})
    if not times:
        d = plan.get("duration", 10)
        times = [d * i / 6 for i in range(1, 6)]
    contact_sheet(proj, proj / a.out, times[:15])


if __name__ == "__main__":
    main()
