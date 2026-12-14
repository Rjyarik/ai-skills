#!/usr/bin/env bash
# DaVinci Resolve MCP (secure + motion tools) - installer for macOS and Linux.
# Windows: use install-windows.ps1
set -euo pipefail
DIR="$(cd "$(dirname "$0")" && pwd)"
OS="$(uname -s)"
echo "== DaVinci Resolve MCP: installing in $DIR ($OS) =="

# 1. Python 3.10+ for the MCP server
PY=""
for c in python3.12 python3.11 python3.13 python3.10 python3 /usr/bin/python3; do
  if command -v "$c" >/dev/null 2>&1 && "$c" -c 'import sys; sys.exit(0 if sys.version_info>=(3,10) else 1)' 2>/dev/null; then
    PY="$(command -v "$c")"; break
  fi
done
if [ -z "$PY" ]; then
  echo "ERROR: Python 3.10+ is required."
  [ "$OS" = "Darwin" ] && echo "  -> https://www.python.org/downloads/macos/"
  [ "$OS" = "Linux" ]  && echo "  -> sudo apt install python3 python3-venv   (or your distro's equivalent)"
  exit 1
fi
echo "[1/5] Python for the MCP server: $PY ($("$PY" -V))"
"$PY" -m venv "$DIR/.venv"
"$DIR/.venv/bin/python" -m pip install -q --upgrade pip
REQ="$DIR/requirements-min.txt"
[ "${FULL:-0}" = "1" ] && REQ="$DIR/requirements.txt"   # FULL=1 ./install.sh -> local AI tools too
"$DIR/.venv/bin/python" -m pip install -q -r "$REQ"
echo "      mcp package: $("$DIR/.venv/bin/python" -c 'import importlib.metadata as m; print(m.version("mcp"))')"

# 2. Bridge script into Resolve's Scripts menu
case "$OS" in
  Darwin) SCR="$HOME/Library/Application Support/Blackmagic Design/DaVinci Resolve/Fusion/Scripts/Utility" ;;
  Linux)  SCR="$HOME/.local/share/DaVinciResolve/Fusion/Scripts/Utility" ;;
  *) echo "Unsupported OS: $OS (on Windows run install-windows.ps1)"; exit 1 ;;
esac
mkdir -p "$SCR"
cp "$DIR/src/CursorBridge.py" "$SCR/CursorBridge.py"
echo "[2/5] Bridge copied: $SCR/CursorBridge.py"

# 3. Python that Resolve itself uses for the Scripts menu
if [ "$OS" = "Darwin" ]; then
  if ls -d /Library/Frameworks/Python.framework/Versions/3.* >/dev/null 2>&1; then
    echo "[3/5] Python for Resolve found: $(ls -d /Library/Frameworks/Python.framework/Versions/3.* | tail -1)"
  else
    echo "[3/5] WARNING: no python.org Python in /Library/Frameworks/Python.framework."
    echo "      Resolve may not run Python scripts from the menu. Install Python 3.12 from https://www.python.org/downloads/macos/"
  fi
else
  if ls /usr/lib*/libpython3*.so* /usr/lib/*/libpython3*.so* >/dev/null 2>&1; then
    echo "[3/5] libpython3 found (Resolve can run Python scripts)"
  else
    echo "[3/5] WARNING: libpython3 not found. Install it, e.g. sudo apt install libpython3-dev"
  fi
fi

# 4. ffprobe (optional: reads clip lengths for build_timeline_fcpxml)
if command -v ffprobe >/dev/null 2>&1 || [ -x /opt/homebrew/bin/ffprobe ]; then
  echo "[4/5] ffprobe found"
else
  echo "[4/5] ffprobe not found (optional: brew install ffmpeg / sudo apt install ffmpeg)"
fi

# 5. Self-test
N="$("$DIR/.venv/bin/python" -c "import sys; sys.path.insert(0, '$DIR/src'); import resolve_mcp_bridge as m; print(len(m.mcp._tool_manager.list_tools()))" 2>/dev/null || echo "FAILED")"
echo "[5/5] Self-test: MCP server loads, tools: $N"

cat <<CFG

== Done. Paste this into Claude Desktop (Settings -> Developer -> Edit Config) ==
If the file already has "mcpServers", add only the "davinci-resolve" block inside it.

{
  "mcpServers": {
    "davinci-resolve": {
      "command": "$DIR/.venv/bin/python",
      "args": ["$DIR/src/resolve_mcp_bridge.py"],
      "env": { "PATH": "/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin" }
    }
  }
}

Then: restart Claude; in DaVinci Resolve run Workspace -> Scripts -> CursorBridge.
CFG
