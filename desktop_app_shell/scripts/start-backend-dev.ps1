$ErrorActionPreference = "Stop"
$env:PYTHONIOENCODING = "utf-8"

$workspace = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot "..\..")).Path
$hostName = "127.0.0.1"
$port = "8765"
$healthUrl = "http://$hostName`:$port/api/health"
$python = $env:AI_MUSIC_WORKFLOW_PYTHON
if ([string]::IsNullOrWhiteSpace($python)) {
    $python = "python"
}

function Test-BackendHealth {
    try {
        Invoke-RestMethod -Uri $healthUrl -TimeoutSec 2 | Out-Null
        return $true
    } catch {
        return $false
    }
}

Set-Location -LiteralPath $workspace
$env:PYTHONPATH = if ([string]::IsNullOrWhiteSpace($env:PYTHONPATH)) { $workspace } else { "$workspace;$env:PYTHONPATH" }

if (Test-BackendHealth) {
    Write-Host "AI Music Workflow backend already running at $healthUrl"
    while ($true) {
        Start-Sleep -Seconds 60
    }
}

Write-Host "Starting AI Music Workflow backend at http://$hostName`:$port"
& $python -m ai_music_workflow --workspace $workspace serve-app --host $hostName --port $port --no-open
