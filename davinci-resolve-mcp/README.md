# DaVinci Resolve MCP: secure bridge + motion tools

Let Claude (or any MCP client) drive DaVinci Resolve, including the **free** version: timelines, clips, markers, color, Fusion, rendering, and local AI (transcription, voice isolation, background removal).

This folder is a patched copy of [hiteshK03/davinci-resolve-mcp](https://github.com/hiteshK03/davinci-resolve-mcp) (MIT, upstream commit `f812df7`). The original README is kept as [UPSTREAM-README.md](UPSTREAM-README.md).

## What the patch adds

**1. Security.** The upstream bridge answered anyone on `localhost:9876`, including any web page you had open (it sent `Access-Control-Allow-Origin: *`). A malicious site could edit or delete your projects. Now:

- every request must carry a secret `X-Bridge-Token`; a new random 256-bit token is written to `~/.resolve_mcp_bridge/token` (folder 0700, file 0600) each time the bridge starts, and the MCP server re-reads it on every call;
- requests from browsers (any `Origin` header, CORS preflight) get 403;
- the `Host` header must be `127.0.0.1:9876` or `localhost:9876` (DNS-rebinding guard);
- `mcp` is pinned to `<2` (mcp 2.x removed FastMCP and breaks the server).

**2. Motion tools.** Resolve's scripting API cannot set clip speed, keyframes or transitions. Four new tools work around that:

| Tool | What it does |
|---|---|
| `build_timeline_fcpxml` | Builds a timeline as FCPXML 1.10 and imports it: constant speed or smooth speed ramps, Cross Dissolves, optional scale/rotation keyframes. Uses `ffprobe` to warn when a ramp needs more media than the file has. |
| `set_retime_quality` | Sets Retime Process (Optical Flow) and Motion Estimation (Enhanced Better) on every clip of a track. Speed Warp is Studio-only. |
| `animate_clip_transform` | Adds a Transform node to the clip's Fusion comp and keys Size / Center / Angle. |
| `write_fusion_transform_comp` | Fallback: writes a `.comp` file (MediaIn -> keyed Transform -> MediaOut) and imports it. This one renders reliably. |

Verified in DaVinci Resolve 21.0.4 Free on macOS (2026-12-12): speed ramps land within 1 frame of the computed curve, dissolves import as Resolve Cross Dissolves, retime settings read back, keyframes render through the comp import. Details: [PATCH-NOTES.md](PATCH-NOTES.md). Full diff against upstream: [patches/security-and-motion-tools.patch](patches/security-and-motion-tools.patch).

## Files

| File | Role |
|---|---|
| `src/CursorBridge.py` | Runs **inside** Resolve (Workspace -> Scripts). Opens the local HTTP API on 127.0.0.1:9876. |
| `src/resolve_mcp_bridge.py` | The MCP server Claude starts. Talks to the bridge (166 tools). |
| `src/motion_tools.py` | FCPXML and Fusion comp generators used by the motion tools (pure Python). |
| `requirements-min.txt` | Just `mcp` (enough for everything except the local AI tools). |
| `requirements.txt` | Adds faster-whisper, Demucs, rembg for local AI tools (large download). |
| `install.sh` | Installer for macOS and Linux. |
| `install-windows.ps1` | Installer for Windows. |
| `examples/mcp.json` | Minimal client config example. |

## How it fits together

```
Claude Desktop / Claude Code
      | MCP (stdio)
      v
resolve_mcp_bridge.py  -- HTTP 127.0.0.1:9876 + X-Bridge-Token -->  CursorBridge.py (inside Resolve)  -->  Resolve API
```

## Install

You need DaVinci Resolve 18+ (Free or Studio), Python 3.10+ and Claude Desktop (or another MCP client). `ffmpeg`/`ffprobe` is optional but recommended.

Download this folder (or `git clone https://github.com/Rjyarik/ai-skills` and `cd ai-skills/davinci-resolve-mcp`), then follow your platform.

### macOS

1. Install Python 3.12 from [python.org](https://www.python.org/downloads/macos/). Resolve runs menu scripts only with the python.org build, Homebrew Python is not enough for that part.
2. Optional: `brew install ffmpeg`.
3. Run `./install.sh` (add `FULL=1` in front for the local AI tools).
4. Copy the JSON block it prints into Claude Desktop: **Settings -> Developer -> Edit Config**. If the file already has `"mcpServers"`, add only the `"davinci-resolve"` block inside it.
5. Restart Claude Desktop.

Bridge location: `~/Library/Application Support/Blackmagic Design/DaVinci Resolve/Fusion/Scripts/Utility/CursorBridge.py`

### Windows

1. Install 64-bit Python 3.12 from [python.org](https://www.python.org/downloads/windows/) and tick **Add python.exe to PATH**.
2. Optional: `winget install Gyan.FFmpeg`.
3. In PowerShell in this folder: `powershell -ExecutionPolicy Bypass -File .\install-windows.ps1` (add `-Full` for the local AI tools).
4. Paste the printed JSON into Claude Desktop (**Settings -> Developer -> Edit Config**) and restart Claude.

Bridge location: `%APPDATA%\Blackmagic Design\DaVinci Resolve\Support\Fusion\Scripts\Utility\CursorBridge.py`

Manual config, if you prefer (note the doubled backslashes):

```json
{
  "mcpServers": {
    "davinci-resolve": {
      "command": "C:\\path\\to\\davinci-resolve-mcp\\.venv\\Scripts\\python.exe",
      "args": ["C:\\path\\to\\davinci-resolve-mcp\\src\\resolve_mcp_bridge.py"]
    }
  }
}
```

Cursor or Claude Code inside WSL with Resolve on Windows: use `"command": "cmd.exe", "args": ["/c", "C:\\...\\python.exe", "C:\\...\\resolve_mcp_bridge.py"]` so the server runs on the Windows side, where the token file is.

### Linux

1. `sudo apt install python3 python3-venv libpython3-dev ffmpeg` (or your distro's packages).
2. `./install.sh` (or `FULL=1 ./install.sh`).
3. Add the printed JSON to your MCP client's config and restart it.

Bridge location: `~/.local/share/DaVinciResolve/Fusion/Scripts/Utility/CursorBridge.py`

### Every session

1. Open DaVinci Resolve and a project.
2. **Workspace -> Scripts -> CursorBridge**. Open **Workspace -> Console** to see `Bridge is running (read + write)`.
3. Ask Claude, for example: "What's on my timeline?", "Add a red marker at 5 seconds", "Build a timeline from these clips with a speed ramp from 100% to 30% and back", "Render to MP4".

Run CursorBridge again after restarting Resolve, and whenever Claude reports a lost connection. A new token is created each time; the MCP server picks it up automatically.

## Troubleshooting

| Symptom | Cause and fix |
|---|---|
| **CursorBridge is not in Workspace -> Scripts** | File is in the wrong folder (check the path for your OS above, including `Utility`), or Resolve was open when you copied it: restart Resolve. |
| **Clicking CursorBridge does nothing; Console says Python not found** | Resolve can't find Python 3. macOS: install the python.org build (not Homebrew). Windows: install 64-bit Python from python.org with PATH ticked, then restart Resolve. Linux: install `libpython3`. |
| **"Cannot reach the CursorBridge inside DaVinci Resolve"** | The bridge isn't running. Open Resolve and run Workspace -> Scripts -> CursorBridge. |
| **"Lost connection to Resolve: re-run Workspace > Scripts > CursorBridge"** | Resolve's script handle went stale (happens after a while or after switching projects). Run CursorBridge again. |
| **HTTP 401 "missing or wrong X-Bridge-Token"** | The server read an old token, or runs as a different user / OS (WSL vs Windows). Re-run CursorBridge; make sure the MCP server and Resolve run as the same user on the same OS and `~/.resolve_mcp_bridge/token` exists. |
| **HTTP 403 Forbidden** | Something sent the request from a browser or with a different host name. Only `127.0.0.1:9876` / `localhost:9876` from a local program is allowed. This is the security patch working. |
| **"Port 9876 already in use"** | An old bridge from a crashed session holds the port. Quit Resolve fully, reopen it, run CursorBridge. Check nothing else uses 9876 (`lsof -i :9876` on macOS/Linux, `netstat -ano | findstr 9876` on Windows). |
| **404 / "The CursorBridge may be outdated"** | The `CursorBridge.py` inside Resolve is older than the MCP server. Copy the new one again (re-run the installer) and restart Resolve. |
| **Claude shows no davinci-resolve tools** | Config JSON is invalid (missing comma, single backslashes on Windows) or paths are wrong. Check the logs in Claude Desktop (Settings -> Developer) and `logs/bridge_mcp.log` here. Restart Claude after every config change. |
| **`ImportError: cannot import name 'FastMCP'`** | `mcp` 2.x got installed. Run `.venv/bin/pip install "mcp<2"` (Windows: `.venv\Scripts\pip`). |
| **Speed ramp warns "needs more media than the file has"** | The ramp is slower than the source allows. Shorten the slow part, start earlier in the clip, or use a longer clip. |
| **Keyframes visible in Fusion but not in the render** | Live Fusion API edits are stored but not rendered by Resolve. Use `write_fusion_transform_comp` (comp import), which renders. |
| **Smart Reframe / Stabilize / Speed Warp fail** | Studio-only features; they do not work in Resolve Free. |
| **Local AI tools fail or are very slow** | Install the full requirements (`FULL=1 ./install.sh` or `-Full`). Models download on first use (needs internet, several GB). Runs on CPU, so long clips take time. |

## Credits and license

Original project: [hiteshK03/davinci-resolve-mcp](https://github.com/hiteshK03/davinci-resolve-mcp) by Hitesh Kandala, MIT (see [LICENSE](LICENSE)). Security patch, motion tools and installers: ERE JOTA with Claude, same license.
