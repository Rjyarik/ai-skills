# Real-ESRGAN (portable ncnn-vulkan build) - installer for Windows.
#   powershell -ExecutionPolicy Bypass -File .\install-windows.ps1
# Downloads the official release, checks SHA-256, unpacks to %LOCALAPPDATA%\realesrgan
# and copies upscale.ps1 next to the binary.
$ErrorActionPreference = "Stop"
$Ver = "v0.2.5.0"; $Build = "20220424"
$Sha = "abc02804e17982a3be33675e4d471e91ea374e65b70167abc09e31acb412802d"
$Url = "https://github.com/xinntao/Real-ESRGAN/releases/download/$Ver/realesrgan-ncnn-vulkan-$Build-windows.zip"
$Dest = Join-Path $env:LOCALAPPDATA "realesrgan"
$Zip = Join-Path $env:TEMP "realesrgan.zip"

Write-Host "[1/4] Downloading $Url"
Invoke-WebRequest -Uri $Url -OutFile $Zip -UseBasicParsing
$Got = (Get-FileHash $Zip -Algorithm SHA256).Hash.ToLower()
if ($Got -ne $Sha) { throw "Checksum mismatch: $Got" }
Write-Host "      checksum OK"

Write-Host "[2/4] Unpacking to $Dest"
if (Test-Path $Dest) { Remove-Item $Dest -Recurse -Force }
Expand-Archive $Zip -DestinationPath $Dest
Remove-Item $Zip
Copy-Item (Join-Path $PSScriptRoot "upscale.ps1") $Dest -Force
$UserPath = [Environment]::GetEnvironmentVariable("Path", "User")
if ($UserPath -notlike "*$Dest*") {
  [Environment]::SetEnvironmentVariable("Path", "$UserPath;$Dest", "User")
  Write-Host "      added $Dest to your user PATH (open a new terminal)"
}

Write-Host "[3/4] Checking ffmpeg"
if (Get-Command ffmpeg -ErrorAction SilentlyContinue) { Write-Host "      ffmpeg found" }
else { Write-Host "      ffmpeg NOT found - install it: winget install Gyan.FFmpeg" }

Write-Host "[4/4] Self-test on the bundled sample image"
$Test = Join-Path $env:TEMP "realesrgan_test.png"
Push-Location $Dest
& .\realesrgan-ncnn-vulkan.exe -i input.jpg -o $Test -n realesr-animevideov3 -s 2 *> $null
Pop-Location
if (Test-Path $Test) { Write-Host "      OK: GPU upscaling works"; Remove-Item $Test }
else { Write-Host "      FAILED: no usable Vulkan GPU. Update your graphics driver (see README -> Troubleshooting)." }
Write-Host ""
Write-Host "Done. In a new terminal:  upscale.ps1 input.mp4 output.mp4 -Height 2160"
