# DECODE setup for Windows. Run once, and again after a pull that changes packages:
#   powershell -ExecutionPolicy Bypass -File scripts\windows\setup.ps1
$ErrorActionPreference = 'Stop'
Set-Location (Join-Path $PSScriptRoot '..\..')

function Step($text) { Write-Host "`n== $text" }

# Windows PowerShell does not stop when a program fails, so every program is checked here.
function Assert-Success($what) {
    if ($LASTEXITCODE -ne 0) { throw "$what failed (exit code $LASTEXITCODE)." }
}

function Install-Missing($command, $package) {
    if (Get-Command $command -ErrorAction SilentlyContinue) { return }
    winget install --id $package --exact --accept-source-agreements --accept-package-agreements
    Assert-Success "Installing $package"
    # This window still has the PATH from before the installation.
    $env:Path = [Environment]::GetEnvironmentVariable('Path', 'Machine') + ';' +
        [Environment]::GetEnvironmentVariable('Path', 'User')
    if (-not (Get-Command $command -ErrorAction SilentlyContinue)) {
        throw "$package is installed. Open a new PowerShell window and run this script again."
    }
}

Step 'Programs'
Install-Missing 'node' 'OpenJS.NodeJS.LTS'
Install-Missing 'uv' 'astral-sh.uv'
Install-Missing 'tailscale' 'Tailscale.Tailscale'
$nodeVersion = node --version
if ([int]($nodeVersion.TrimStart('v').Split('.')[0]) -lt 24) {
    throw "Node.js 24 or newer is needed; this is $nodeVersion."
}

Step 'Meeting server'
Push-Location app/mirotalk
try {
    # npm.cmd: the default execution policy blocks npm.ps1.
    npm.cmd ci --no-audit --no-fund
    Assert-Success 'npm ci'
} finally {
    Pop-Location
}
if (-not (Test-Path app/mirotalk/app/src/config.js)) {
    Copy-Item app/mirotalk/app/src/config.template.js app/mirotalk/app/src/config.js
}

Step 'Analysis environment'
uv sync --locked --project src/analysis --python 3.12
Assert-Success 'uv sync'

Step 'Gaze model (1.2 GB the first time)'
$models = 'src/analysis/models'
$pilot = 'experiments/dec-115/models/kkrausse' # older installations keep the same files here
if (-not (Test-Path "$pilot/gaze-nc/xattn.fp32.onnx.data")) {
    uvx --from huggingface_hub hf download kkrausse/gaze-nc model.json kv.fp32.onnx xattn.fp32.onnx xattn.fp32.onnx.data LICENSE.md --local-dir "$models/gaze-nc"
    Assert-Success 'Model download'
}
if (-not (Test-Path "$pilot/face_landmarker.task") -and -not (Test-Path "$models/face_landmarker.task")) {
    New-Item -ItemType Directory -Force $models | Out-Null
    # Under another name until it is complete: a broken download must not look like the model.
    curl.exe -fL -o "$models/face_landmarker.part" https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task
    Assert-Success 'Face model download'
    Move-Item "$models/face_landmarker.part" "$models/face_landmarker.task"
}

Write-Host "`nReady. Sign in to Tailscale, then start with:"
Write-Host '  powershell -ExecutionPolicy Bypass -File scripts\windows\run.ps1'
