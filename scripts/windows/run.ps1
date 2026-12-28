# Starts DECODE on Windows for people in the same Tailscale network. Ctrl+C stops it.
#   powershell -ExecutionPolicy Bypass -File scripts\windows\run.ps1            Tailscale
#   powershell -ExecutionPolicy Bypass -File scripts\windows\run.ps1 --local    same Wi-Fi
# Keep the computer awake until the report is ready.
$ErrorActionPreference = 'Stop'
Set-Location (Join-Path $PSScriptRoot '..\..')

foreach ($needed in 'app/mirotalk/node_modules', 'app/mirotalk/app/src/config.js', 'src/analysis/.venv') {
    if (-not (Test-Path $needed)) { throw 'Run scripts\windows\setup.ps1 first.' }
}

$options = $args
if ($options -notcontains '--local') {
    $address = tailscale ip -4 | Select-Object -First 1
    if (-not $address) { throw 'Tailscale is not connected. Open the Tailscale app, sign in and try again.' }
    $options = @("--address=$address") + $options
}
node src/server/open.js @options
exit $LASTEXITCODE
