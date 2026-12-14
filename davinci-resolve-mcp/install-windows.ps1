# DaVinci Resolve MCP (secure + motion tools) - installer for Windows.
# Run in PowerShell from this folder:
#   powershell -ExecutionPolicy Bypass -File .\install-windows.ps1
#   (add -Full to also install the local AI tools: Whisper, Demucs, rembg)
param([switch]$Full)
$ErrorActionPreference = "Stop"
$Dir = Split-Path -Parent $MyInvocation.MyCommand.Path
Write-Host "== DaVinci Resolve MCP: installing in $Dir =="

# 1. Python 3.10+ for the MCP server (py launcher from python.org, or python on PATH)
$Py = $null
foreach ($c in @("py -3.12", "py -3.11", "py -3.13", "py -3.10", "python")) {
  $parts = $c.Split(" ")
  try {
    & $parts[0] $parts[1..9] -c "import sys; sys.exit(0 if sys.version_info>=(3,10) else 1)" 2>$null
    if ($LASTEXITCODE -eq 0) { $Py = $parts; break }
  } catch {}
}
if (-not $Py) {
  Write-Host "ERROR: Python 3.10+ (64-bit) is required: https://www.python.org/downloads/windows/"
  Write-Host "       Tick 'Add python.exe to PATH' in the installer."
  exit 1
}
Write-Host "[1/5] Python for the MCP server: $($Py -join ' ')"
& $Py[0] $Py[1..9] -m venv "$Dir\.venv"
$VPy = "$Dir\.venv\Scripts\python.exe"
& $VPy -m pip install -q --upgrade pip
$Req = if ($Full) { "$Dir\requirements.txt" } else { "$Dir\requirements-min.txt" }
& $VPy -m pip install -q -r $Req
Write-Host "      mcp package: $(& $VPy -c 'import importlib.metadata as m; print(m.version(\"mcp\"))')"

# 2. Bridge script into Resolve's Scripts menu
$Scr = Join-Path $env:APPDATA "Blackmagic Design\DaVinci Resolve\Support\Fusion\Scripts\Utility"
New-Item -ItemType Directory -Force -Path $Scr | Out-Null
Copy-Item "$Dir\src\CursorBridge.py" "$Scr\CursorBridge.py" -Force
Write-Host "[2/5] Bridge copied: $Scr\CursorBridge.py"

# 3. Resolve needs a 64-bit Python 3 installed system-wide to run menu scripts
Write-Host "[3/5] Resolve runs CursorBridge with the Python 3 it finds on this PC (64-bit, from python.org)."

# 4. ffprobe (optional)
if (Get-Command ffprobe -ErrorAction SilentlyContinue) { Write-Host "[4/5] ffprobe found" }
else { Write-Host "[4/5] ffprobe not found (optional: winget install Gyan.FFmpeg)" }

# 5. Self-test
$Src = "$Dir\src" -replace '\\','/'
$N = & $VPy -c "import sys; sys.path.insert(0, '$Src'); import resolve_mcp_bridge as m; print(len(m.mcp._tool_manager.list_tools()))" 2>$null
Write-Host "[5/5] Self-test: MCP server loads, tools: $N"

$VPyJ = $VPy -replace '\\','\\'
$SrvJ = "$Dir\src\resolve_mcp_bridge.py" -replace '\\','\\'
Write-Host @"

== Done. Paste this into Claude Desktop (Settings -> Developer -> Edit Config) ==
If the file already has "mcpServers", add only the "davinci-resolve" block inside it.

{
  "mcpServers": {
    "davinci-resolve": {
      "command": "$VPyJ",
      "args": ["$SrvJ"]
    }
  }
}

Then: restart Claude; in DaVinci Resolve run Workspace -> Scripts -> CursorBridge.
"@
