#!/usr/bin/env python3
"""Find where the speaker's face sits so camera moves zoom on the face
and body-anchored words land on the chest.

Writes <project>/focus.json:
  {"face": {"x": 0.51, "y": 0.31, "h": 0.12},   # normalized center + face height
   "chest": {"x": 0.51, "y": 0.52},
   "method": "haar" | "silhouette" | "default", "samples": 42}

Methods, in order:
  1. OpenCV Haar cascade (bundled with opencv-python 4.x, no download)
  2. Head from the cutout silhouette (assets/fg.webm, run cutout.py first)
  3. A sensible default for a presenter in 9:16
Usage: python3 track_face.py PROJECT_DIR [--every 5]
"""
import argparse
import json
import subprocess
from pathlib import Path

import cv2
import numpy as np


def haar(clip, every):
    data = getattr(cv2, "data", None)
    if data is None or not hasattr(data, "haarcascades"):
        return None
    path = Path(data.haarcascades) / "haarcascade_frontalface_default.xml"
    if not path.exists():
        return None
    cascade = cv2.CascadeClassifier(str(path))
    if cascade.empty():
        return None
    cap = cv2.VideoCapture(str(clip))
    pts, i = [], 0
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        if i % every == 0:
            H, W = frame.shape[:2]
            gray = cv2.cvtColor(cv2.resize(frame, (W // 2, H // 2)), cv2.COLOR_BGR2GRAY)
            faces = cascade.detectMultiScale(gray, 1.1, 5, minSize=(40, 40))
            if len(faces):
                x, y, w, h = max(faces, key=lambda f: f[2] * f[3])
                pts.append(((x + w / 2) * 2 / W, (y + h / 2) * 2 / H, h * 2 / H))
        i += 1
    cap.release()
    return pts or None


def silhouette(fg, every):
    if not fg.exists():
        return None
    W, H = 1080, 1920
    cmd = ["ffmpeg", "-loglevel", "error", "-c:v", "libvpx-vp9", "-i", str(fg),
           "-vf", f"alphaextract,select=not(mod(n\\,{every})),scale=270:480",
           "-vsync", "0", "-f", "rawvideo", "-pix_fmt", "gray", "-"]
    raw = subprocess.run(cmd, capture_output=True).stdout
    n = len(raw) // (270 * 480)
    pts = []
    for k in range(n):
        a = np.frombuffer(raw[k * 270 * 480:(k + 1) * 270 * 480], np.uint8).reshape(480, 270) > 128
        rows = np.where(a.sum(1) > 6)[0]
        if not len(rows):
            continue
        top = rows[0]
        band = a[top:top + int(480 * 0.08)]
        cols = np.where(band.any(0))[0]
        if not len(cols):
            continue
        pts.append(((cols[0] + cols[-1]) / 2 / 270, (top + 480 * 0.055) / 480, 0.09))
    return pts or None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project")
    ap.add_argument("--every", type=int, default=5, help="sample every Nth frame")
    a = ap.parse_args()
    proj = Path(a.project)

    method, pts = "haar", haar(proj / "assets" / "clip.mp4", a.every)
    if not pts:
        method, pts = "silhouette", silhouette(proj / "assets" / "fg.webm", a.every)
    if pts:
        arr = np.array(pts)
        fx, fy, fh = (float(v) for v in np.median(arr, axis=0))
    else:
        method, fx, fy, fh = "default", 0.5, 0.30, 0.10
    chest_y = min(0.85, fy + 2.2 * fh)  # chest ~2.2 face-heights below the face center
    out = {"face": {"x": round(fx, 3), "y": round(fy, 3), "h": round(fh, 3)},
           "chest": {"x": round(fx, 3), "y": round(chest_y, 3)},
           "method": method, "samples": len(pts or [])}
    (proj / "focus.json").write_text(json.dumps(out, indent=2))
    print(json.dumps(out))


if __name__ == "__main__":
    main()
