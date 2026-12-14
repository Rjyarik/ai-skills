#!/usr/bin/env bash
# Upscale a video with Real-ESRGAN: frames -> AI upscale -> video with the original audio.
# Usage: upscale-video INPUT OUTPUT [--model realesrgan-x4plus] [--scale 4] [--height 1080] [--crf 16] [--keep]
#   --model  realesrgan-x4plus (real footage, best, slow) | realesr-animevideov3 (fast, smooth/animated look)
#            | realesrgan-x4plus-anime (drawings)
#   --scale  2, 3 or 4 (x4plus models are always 4)
#   --height final height after upscaling, e.g. 1080 or 2160 (keeps aspect ratio); default: no resize
set -euo pipefail
[ $# -ge 2 ] || { sed -n '3,9p' "$0"; exit 1; }
IN="$1"; OUT="$2"; shift 2
MODEL=realesrgan-x4plus; SCALE=4; HEIGHT=""; CRF=16; KEEP=0
while [ $# -gt 0 ]; do case "$1" in
  --model) MODEL="$2"; shift 2;; --scale) SCALE="$2"; shift 2;;
  --height) HEIGHT="$2"; shift 2;; --crf) CRF="$2"; shift 2;; --keep) KEEP=1; shift;;
  *) echo "Unknown option $1"; exit 1;; esac; done
case "$MODEL" in realesrgan-x4plus*) SCALE=4;; esac

ESR="$(command -v realesrgan-ncnn-vulkan || echo "$HOME/.local/share/realesrgan/realesrgan-ncnn-vulkan")"
[ -x "$ESR" ] || { echo "realesrgan-ncnn-vulkan not found: run install.sh"; exit 1; }
MODELS="$(dirname "$(readlink -f "$ESR" 2>/dev/null || python3 -c 'import os,sys;print(os.path.realpath(sys.argv[1]))' "$ESR")")/models"
command -v ffmpeg >/dev/null || { echo "ffmpeg not found"; exit 1; }

FPS="$(ffprobe -v error -select_streams v:0 -show_entries stream=avg_frame_rate -of csv=p=0 "$IN")"
WORK="$(mktemp -d "${TMPDIR:-/tmp}/upscale.XXXXXX")"
[ $KEEP = 1 ] || trap 'rm -rf "$WORK"' EXIT
mkdir -p "$WORK/in" "$WORK/out"
echo "[1/3] Extracting frames ($FPS fps) to $WORK"
ffmpeg -v error -i "$IN" -qscale:v 1 -qmin 1 -qmax 1 -fps_mode passthrough "$WORK/in/f%08d.jpg"
N=$(ls "$WORK/in" | wc -l | tr -d ' ')
echo "[2/3] Upscaling $N frames x$SCALE with $MODEL (GPU)"
"$ESR" -i "$WORK/in" -o "$WORK/out" -n "$MODEL" -s "$SCALE" -m "$MODELS" -f jpg
VF="format=yuv420p"; [ -n "$HEIGHT" ] && VF="scale=-2:$HEIGHT:flags=lanczos,$VF"
echo "[3/3] Encoding $OUT"
ffmpeg -v error -y -framerate "$FPS" -i "$WORK/out/f%08d.jpg" -i "$IN" -map 0:v:0 -map 1:a:0? \
  -c:v libx264 -preset slow -crf "$CRF" -vf "$VF" -c:a copy -movflags +faststart "$OUT"
echo "Done: $OUT ($(ffprobe -v error -select_streams v:0 -show_entries stream=width,height -of csv=s=x:p=0 "$OUT"))"
