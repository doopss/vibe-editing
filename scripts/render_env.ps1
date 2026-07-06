# Fast render defaults — source before each render session:
#   . .\scripts\render_env.ps1

$env:VIBE_ENCODER = "qsv"            # Intel Quick Sync on this machine (NVENC needs NVIDIA driver)
$env:PYTHONIOENCODING = "utf-8"
$env:VIBE_WHISPER_MODEL = "small"   # local fallback; Groq used when GROQ_API_KEY is set

$repo = Split-Path $PSScriptRoot -Parent
$plugin = if ($env:VIBE_PLUGIN_ROOT) { $env:VIBE_PLUGIN_ROOT } else { Join-Path $repo "plugins\vibe-editing" }
$keys = Join-Path $plugin "config\keys.env"
if (Test-Path $keys) {
    Get-Content $keys | ForEach-Object {
        if ($_ -match '^\s*([A-Z_][A-Z0-9_]*)\s*=\s*(.+)\s*$' -and $_ -notmatch '^\s*#') {
            $k = $Matches[1]; $v = $Matches[2].Trim().Trim('"').Trim("'")
            if ($v -notmatch 'PASTE') { Set-Item -Path "env:$k" -Value $v }
        }
    }
}

function Render-Fast {
    param(
        [Parameter(Mandatory)][string]$Project,
        [string]$From = "cut",
        [switch]$Bump,
        [switch]$SkipProxy
    )
    $py = Join-Path $plugin ".venv\Scripts\python.exe"
    $script = Join-Path (Split-Path $PSScriptRoot -Parent) "scripts\render_fast.py"
    $args = @($script, $Project, "--from", $From)
    if ($Bump) { $args += "--bump" }
    if ($SkipProxy) { $args += "--skip-proxy" }
    & $py @args
}

Write-Host "VIBE_ENCODER=$env:VIBE_ENCODER  GROQ=$([bool]$env:GROQ_API_KEY)" -ForegroundColor Cyan
