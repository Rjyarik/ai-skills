#!/usr/bin/env bash
# Real-ESRGAN (portable ncnn-vulkan build) - installer for macOS and Linux.
# Downloads the official release from github.com/xinntao/Real-ESRGAN, checks SHA-256,
# unpacks it to ~/.local/share/realesrgan and links the binary into ~/.local/bin.
# Windows: use install-windows.ps1
set -euo pipefail
VER="v0.2.5.0"; BUILD="20220424"
DEST="${REALESRGAN_HOME:-$HOME/.local/share/realesrgan}"
BIN_DIR="$HOME/.local/bin"
case "$(uname -s)" in
  Darwin) OS=macos;  SHA=e0ad05580abfeb25f8d8fb55aaf7bedf552c375b5b4d9bd3c8d59764d2cc333a ;;
  Linux)  OS=ubuntu; SHA=e5aa6eb131234b87c0c51f82b89390f5e3e642b7b70f2b9bbe95b6a285a40c96 ;;
  *) echo "Unsupported OS (on Windows run install-windows.ps1)"; exit 1 ;;
esac
URL="https://github.com/xinntao/Real-ESRGAN/releases/download/$VER/realesrgan-ncnn-vulkan-$BUILD-$OS.zip"
TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT

echo "[1/4] Downloading $URL"
curl -fL --progress-bar -o "$TMP/r.zip" "$URL"
GOT="$( (command -v sha256sum >/dev/null && sha256sum "$TMP/r.zip" || shasum -a 256 "$TMP/r.zip") | cut -d' ' -f1)"
[ "$GOT" = "$SHA" ] || { echo "ERROR: checksum mismatch ($GOT)"; exit 1; }
echo "      checksum OK"

echo "[2/4] Unpacking to $DEST"
rm -rf "$DEST"; mkdir -p "$DEST" "$BIN_DIR"
unzip -q "$TMP/r.zip" -d "$DEST"
chmod +x "$DEST/realesrgan-ncnn-vulkan"
[ "$OS" = macos ] && xattr -dr com.apple.quarantine "$DEST" 2>/dev/null || true
ln -sf "$DEST/realesrgan-ncnn-vulkan" "$BIN_DIR/realesrgan-ncnn-vulkan"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
[ -f "$SCRIPT_DIR/upscale.sh" ] && { cp "$SCRIPT_DIR/upscale.sh" "$BIN_DIR/upscale-video"; chmod +x "$BIN_DIR/upscale-video"; }

echo "[3/4] Checking ffmpeg"
if command -v ffmpeg >/dev/null && command -v ffprobe >/dev/null; then echo "      ffmpeg found"
else
  echo "      ffmpeg NOT found - needed for video:"
  [ "$OS" = macos ] && echo "      brew install ffmpeg" || echo "      sudo apt install ffmpeg   (or your distro's package)"
fi

echo "[4/4] Self-test on the bundled sample image"
if (cd "$DEST" && ./realesrgan-ncnn-vulkan -i input.jpg -o "$TMP/test.png" -n realesr-animevideov3 -s 2 >/dev/null 2>&1) && [ -s "$TMP/test.png" ]; then
  echo "      OK: GPU upscaling works"
else
  echo "      FAILED: no usable Vulkan GPU found. See README -> Troubleshooting."
fi
case ":$PATH:" in *":$BIN_DIR:"*) ;; *) echo; echo "Add $BIN_DIR to PATH:  echo 'export PATH=\"\$HOME/.local/bin:\$PATH\"' >> ~/.zshrc  (or ~/.bashrc)";; esac
echo; echo "Done. Try:  upscale-video input.mp4 output.mp4 --height 2160"
