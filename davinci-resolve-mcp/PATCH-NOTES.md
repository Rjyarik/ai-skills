# Security patch (2026-12-12)

Changes to upstream hiteshK03/davinci-resolve-mcp (commit f812df7):

1. CursorBridge.py
   - Removed `Access-Control-Allow-Origin: *`; OPTIONS (CORS preflight) now returns 403.
   - Any request with an `Origin` header (i.e. from a web page) -> 403.
   - `Host` must be 127.0.0.1:9876 or localhost:9876 (DNS-rebinding guard) -> else 403.
   - Shared secret: every request must carry `X-Bridge-Token`. A new random 256-bit token
     is generated on each bridge start and written to ~/.resolve_mcp_bridge/token (dir 0700, file 0600).
   - Hot-reload shutdown of a previous bridge instance uses the old token.
2. resolve_mcp_bridge.py: sends `X-Bridge-Token` (re-read from the file on every call).
3. requirements: `mcp` pinned to <2 (mcp 2.x removed FastMCP and breaks the server).
   requirements-min.txt installs only `mcp` (AI features need the full requirements.txt).

Tested outside Resolve: no token / wrong token -> 401; Origin, preflight, foreign Host -> 403;
valid token -> 200; MCP client calls and bridge hot-reload work; all 162 tools register.

# Motion tools (2026-12-12)

Resolve's scripting API cannot set clip speed, keyframes or transitions. Added workarounds:

| MCP tool | How it works |
|---|---|
| `build_timeline_fcpxml` | Writes an FCPXML 1.10 timeline (constant speed or smooth speed ramps via `timeMap`, Cross Dissolves, optional scale/rotation keyframes) and imports it via the bridge. Uses `ffprobe` (if installed) to read media length and warns when a ramp needs more media than the file has. |
| `set_retime_quality` | Bridge route `/clips/retime-quality`: `SetProperty("RetimeProcess")` + `("MotionEstimation")` on every clip of a track (Optical Flow, Enhanced Better by default; Speed Warp is Studio only). |
| `animate_clip_transform` | Bridge route `/clip/fusion/animate-transform`: adds/opens the clip's Fusion comp, inserts a Transform before MediaOut and keys Size / Center / Angle live through the Fusion API, then reads the values back. |
| `write_fusion_transform_comp` | Fallback: writes a `.comp` file (MediaIn -> keyframed Transform -> MediaOut) and imports it with the existing `/clip/fusion/import`. |

Code: `src/motion_tools.py` (pure Python, unit-tested), new routes in `src/CursorBridge.py`, tools in `src/resolve_mcp_bridge.py`.
## Verified in DaVinci Resolve 21.0.4 Free (macOS), 2026-12-12, with a burned-in source-frame test clip
- Constant speed and smooth speed ramps via FCPXML timeMap: source frames match the computed curve (<=1 frame).
  Resolve reads the timeMap as local-time -> source map from local 0 and treats `start` as LOCAL time, so the
  generator adds a lead-in segment to land exactly on source_in.
- Cross Dissolve imports as a Resolve Cross Dissolve.
- RetimeProcess = Optical Flow / MotionEstimation = Enhanced Better set and read back (transitions are skipped).
- Keyframes: live Fusion-API edits are stored but NOT rendered; export comp -> insert Transform -> import renders.
  Comp frames are source frames incl. transition handles; the tool maps timeline seconds accordingly.
- Bridge auto-reconnects when Resolve's script handle goes stale (seen after a few minutes).
