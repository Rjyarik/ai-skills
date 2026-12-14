# Free AI video upscaling with Real-ESRGAN

Turn a 480p or 720p draft (for example from an AI video model) into a sharp 1080p or 4K video on your own computer, for free. No account, no cloud, no Python: the official portable build of [Real-ESRGAN](https://github.com/xinntao/Real-ESRGAN) runs on your GPU through Vulkan (Metal on Mac).

How it works: `ffmpeg` splits the video into frames, Real-ESRGAN upscales every frame, `ffmpeg` joins them back into a video with the original audio and frame rate.

## Files

| File | What it does |
|---|---|
| `install.sh` | macOS and Linux: downloads the official release (v0.2.5.0), checks its SHA-256, installs to `~/.local/share/realesrgan`, puts `realesrgan-ncnn-vulkan` and `upscale-video` in `~/.local/bin`, runs a self-test. |
| `install-windows.ps1` | Windows: same, installs to `%LOCALAPPDATA%\realesrgan` and adds it to your PATH. |
| `upscale.sh` | macOS/Linux video upscaler (installed as `upscale-video`). |
| `upscale.ps1` | Windows video upscaler. |

The Real-ESRGAN binaries are not stored in this repo: the installers fetch them from the author's GitHub release and verify the checksum.

## Install

### macOS (Apple Silicon and Intel)

```bash
brew install ffmpeg          # if you don't have it
./install.sh
echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.zshrc && source ~/.zshrc   # only if the installer asked
```

### Windows 10/11

1. Update your graphics driver (NVIDIA, AMD or Intel), it provides Vulkan.
2. `winget install Gyan.FFmpeg`
3. In PowerShell in this folder: `powershell -ExecutionPolicy Bypass -File .\install-windows.ps1`
4. Open a new terminal.

### Linux

```bash
sudo apt install ffmpeg unzip curl libvulkan1 mesa-vulkan-drivers   # NVIDIA: the proprietary driver includes Vulkan
./install.sh
```

The self-test at the end must say `OK: GPU upscaling works`.

## Use

macOS / Linux:

```bash
upscale-video draft_480p.mp4 final_1080p.mp4 --height 1080
upscale-video draft_480p.mp4 final_4k.mp4 --height 2160
upscale-video clip.mp4 clip_fast.mp4 --model realesr-animevideov3 --scale 2
```

Windows:

```powershell
upscale.ps1 draft_480p.mp4 final_1080p.mp4 -Height 1080
upscale.ps1 draft_480p.mp4 final_4k.mp4 -Height 2160
```

Options:

| Option | Meaning |
|---|---|
| `--model` / `-Model` | `realesrgan-x4plus` (default): real footage, best detail, slowest. `realesr-animevideov3`: much faster, smoother "painted" look, fine for quick previews. `realesrgan-x4plus-anime`: drawings and illustrations. |
| `--scale` / `-Scale` | 2, 3 or 4. The x4plus models always upscale 4x. |
| `--height` / `-Height` | Final height after upscaling (1080, 1440, 2160). The width follows the aspect ratio. Without it you get the raw 4x size. |
| `--crf` / `-Crf` | H.264 quality, lower is better. Default 16 (visually lossless). |
| `--keep` / `-Keep` | Keep the temporary frames folder (for debugging). |

### Tips for AI-generated real-estate drafts

- Upscale each clip **before** editing, then edit the upscaled clips. Upscaling a finished edit also works, but titles and graphics get "AI-sharpened" too.
- 480p -> 1080p: `realesrgan-x4plus` with `--height 1080`. It gives 4x (1920 px tall for 480p), then scales down, which looks cleaner than a 2x model.
- For 4K delivery start from 720p or better if you can; from 480p, 4K will look sharp but invented.
- Real-ESRGAN works frame by frame, so fine textures (grass, water, leaves) can shimmer slightly. Try `realesr-animevideov3` on that clip, or keep it at 1080p.
- Disk space: frames are stored temporarily as high-quality JPEGs. A 1-minute 60 fps clip at 4x can take 10-20 GB while it runs.

## Troubleshooting

| Problem | Fix |
|---|---|
| **macOS: "cannot be opened because the developer cannot be verified"** | The installer already removes the quarantine flag. If it still appears: `xattr -dr com.apple.quarantine ~/.local/share/realesrgan`, or System Settings -> Privacy & Security -> Open Anyway. |
| **`command not found: upscale-video`** | `~/.local/bin` is not in PATH. Run the `export PATH=...` line above, then open a new terminal. |
| **Windows: "running scripts is disabled on this system"** | Run with `powershell -ExecutionPolicy Bypass -File ...`, or once: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`. |
| **Self-test FAILED / `vkCreateInstance failed` / `invalid gpu device`** | No working Vulkan GPU. Windows: update the GPU driver. Linux: install `libvulkan1` and `mesa-vulkan-drivers` (or the NVIDIA driver) and check with `vulkaninfo`. Virtual machines and remote desktops often have no GPU. On a machine with two GPUs pick one with `-g 1` in the script. |
| **Output is black, has green blocks, or the app crashes on big frames** | GPU memory ran out. Add a smaller tile size: edit the script and add `-t 200` (or `-t 100`) to the `realesrgan-ncnn-vulkan` line. |
| **Very slow** | Use `realesr-animevideov3 --scale 2` for previews, upscale only the clips you keep, and close other GPU-heavy apps. On Linux, `llvmpipe` in the log means it runs on the CPU (no GPU driver). |
| **`ffmpeg not found`** | Install it (`brew install ffmpeg`, `winget install Gyan.FFmpeg`, `sudo apt install ffmpeg`) and open a new terminal. |
| **Video plays at the wrong speed or out of sync** | The script reads the source frame rate; variable-frame-rate phone videos can drift. Convert first: `ffmpeg -i in.mp4 -fps_mode cfr -r 30 in_cfr.mp4`. |
| **No sound in the result** | The source has no audio track, or the codec can't be copied into MP4. Re-encode audio: change `-c:a copy` to `-c:a aac -b:a 192k`. |
| **"No space left on device"** | Frames are large. Free disk space or set `TMPDIR` (macOS/Linux) to a bigger drive before running. |
| **Checksum mismatch during install** | The download was corrupted or blocked by a proxy. Run the installer again. Do not skip the check. |

## Credits and license

Real-ESRGAN by Xintao Wang et al., BSD-3-Clause ([repo](https://github.com/xinntao/Real-ESRGAN), [paper](https://arxiv.org/abs/2107.10833)); the portable build is based on [ncnn](https://github.com/Tencent/ncnn) and [realsr-ncnn-vulkan](https://github.com/nihui/realsr-ncnn-vulkan). These scripts: ERE JOTA with Claude.
