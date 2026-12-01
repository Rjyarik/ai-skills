#!/usr/bin/env python3
"""Cut the speaker out of the plate so a giant word can sit BEHIND them.

Writes <project>/assets/fg.webm  (VP9 with alpha: the person only, background transparent)
and   <project>/assets/matte_check.jpg (a mid-clip frame of the cutout on magenta, to eyeball).

Engine: rembg with the u2net_human_seg model (downloads once, ~170 MB, runs on CPU).
The mask is computed at reduced size, smoothed over time to stop edge flicker,
then upscaled and feathered.

Usage: python3 cutout.py PROJECT_DIR [--work-height 640] [--smooth 0.6] [--feather 3]
       python3 cutout.py PROJECT_DIR --matte path/to/matte.mp4   # use your own B/W matte instead
Needs: pip install "rembg[cpu]" opencv-python numpy
"""
import argparse
import subprocess
from pathlib import Path

import cv2
import numpy as np


def open_writer(path, w, h, fps):
    cmd = ["ffmpeg", "-y", "-loglevel", "error",
           "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{w}x{h}", "-r", str(fps), "-i", "-",
           "-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p", "-b:v", "0", "-crf", "28",
           "-row-mt", "1", "-deadline", "good", "-cpu-used", "4", "-auto-alt-ref", "0",
           str(path)]
    return subprocess.Popen(cmd, stdin=subprocess.PIPE)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project")
    ap.add_argument("--work-height", type=int, default=640)
    ap.add_argument("--smooth", type=float, default=0.6,
                    help="temporal smoothing 0..0.9 (higher = steadier edges, more lag)")
    ap.add_argument("--feather", type=int, default=3, help="edge blur in px at full size")
    ap.add_argument("--matte", default=None, help="optional ready matte video (white = person)")
    a = ap.parse_args()

    proj = Path(a.project)
    src = cv2.VideoCapture(str(proj / "assets" / "clip.mp4"))
    fps = src.get(cv2.CAP_PROP_FPS) or 30
    W = int(src.get(cv2.CAP_PROP_FRAME_WIDTH))
    H = int(src.get(cv2.CAP_PROP_FRAME_HEIGHT))
    total = int(src.get(cv2.CAP_PROP_FRAME_COUNT))

    matte_cap, session, remove = None, None, None
    if a.matte:
        matte_cap = cv2.VideoCapture(a.matte)
    else:
        from rembg import new_session, remove  # noqa: F811
        session = new_session("u2net_human_seg")

    out_path = proj / "assets" / "fg.webm"
    writer = open_writer(out_path, W, H, round(fps))
    wh = a.work_height
    ww = int(round(W * wh / H))
    prev = None
    check_at = total // 2
    k = a.feather * 2 + 1

    for i in range(total):
        ok, frame = src.read()
        if not ok:
            break
        if matte_cap is not None:
            okm, m = matte_cap.read()
            mask = cv2.cvtColor(m, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255 if okm else prev
            mask = cv2.resize(mask, (ww, wh))
        else:
            small = cv2.cvtColor(cv2.resize(frame, (ww, wh)), cv2.COLOR_BGR2RGB)
            m = remove(small, session=session, only_mask=True, post_process_mask=True)
            mask = np.asarray(m, dtype=np.float32) / 255
        if prev is not None and a.smooth > 0:
            mask = a.smooth * prev + (1 - a.smooth) * mask
        prev = mask
        full = cv2.resize(mask, (W, H), interpolation=cv2.INTER_LINEAR)
        if a.feather > 0:
            full = cv2.GaussianBlur(full, (k, k), 0)
        alpha = np.clip(full * 255, 0, 255).astype(np.uint8)
        rgba = cv2.cvtColor(frame, cv2.COLOR_BGR2RGBA)
        rgba[:, :, 3] = alpha
        writer.stdin.write(rgba.tobytes())
        if i == check_at:
            bg = np.zeros_like(frame)
            bg[:] = (255, 0, 255)
            af = (alpha.astype(np.float32) / 255)[..., None]
            comp = (frame * af + bg * (1 - af)).astype(np.uint8)
            cv2.imwrite(str(proj / "assets" / "matte_check.jpg"), comp)
        if i % 30 == 0:
            print(f"cutout {i}/{total}", flush=True)

    writer.stdin.close()
    writer.wait()
    print(f"wrote {out_path}")


if __name__ == "__main__":
    main()
