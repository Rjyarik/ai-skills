# Upscale a video with Real-ESRGAN: frames -> AI upscale -> video with the original audio.
# Usage: upscale.ps1 INPUT OUTPUT [-Model realesrgan-x4plus] [-Scale 4] [-Height 1080] [-Crf 16] [-Keep]
#   -Model  realesrgan-x4plus (real footage, best, slow) | realesr-animevideov3 (fast) | realesrgan-x4plus-anime
#   -Scale  2, 3 or 4 (x4plus models are always 4)
#   -Height final height after upscaling, e.g. 1080 or 2160; default: no resize
param(
  [Parameter(Mandatory=$true)][string]$In,
  [Parameter(Mandatory=$true)][string]$Out,
  [string]$Model = "realesrgan-x4plus",
  [int]$Scale = 4, [int]$Height = 0, [int]$Crf = 16, [switch]$Keep
)
$ErrorActionPreference = "Stop"
if ($Model -like "realesrgan-x4plus*") { $Scale = 4 }
$Home_ = Join-Path $env:LOCALAPPDATA "realesrgan"
$Esr = Join-Path $Home_ "realesrgan-ncnn-vulkan.exe"
if (-not (Test-Path $Esr)) { throw "Real-ESRGAN not found in $Home_ - run install-windows.ps1" }
if (-not (Get-Command ffmpeg -ErrorAction SilentlyContinue)) { throw "ffmpeg not found (winget install Gyan.FFmpeg)" }

$Fps = (& ffprobe -v error -select_streams v:0 -show_entries stream=avg_frame_rate -of csv=p=0 $In).Trim()
$Work = Join-Path $env:TEMP ("upscale_" + [guid]::NewGuid().ToString("N").Substring(0,8))
New-Item -ItemType Directory -Force "$Work\in","$Work\out" | Out-Null
try {
  Write-Host "[1/3] Extracting frames ($Fps fps) to $Work"
  & ffmpeg -v error -i $In -qscale:v 1 -qmin 1 -qmax 1 -fps_mode passthrough "$Work\in\f%08d.jpg"
  $N = (Get-ChildItem "$Work\in").Count
  Write-Host "[2/3] Upscaling $N frames x$Scale with $Model (GPU)"
  & $Esr -i "$Work\in" -o "$Work\out" -n $Model -s $Scale -m (Join-Path $Home_ "models") -f jpg
  $Vf = "format=yuv420p"; if ($Height -gt 0) { $Vf = "scale=-2:${Height}:flags=lanczos,$Vf" }
  Write-Host "[3/3] Encoding $Out"
  & ffmpeg -v error -y -framerate $Fps -i "$Work\out\f%08d.jpg" -i $In -map 0:v:0 -map "1:a:0?" `
    -c:v libx264 -preset slow -crf $Crf -vf $Vf -c:a copy -movflags +faststart $Out
  Write-Host "Done: $Out"
} finally {
  if (-not $Keep) { Remove-Item $Work -Recurse -Force -ErrorAction SilentlyContinue }
}
