<#
.SYNOPSIS
    One-time Windows setup for Humans, Apparently YouTube Queue Publisher & Task Scheduler.
    1. Copies `client_secret.json` READ-ONLY from `ChaosEngine` (NEVER copies `youtube_token.json` or `chaos_engine.db`).
    2. Registers the isolated `HumansApparently_DailyYouTubeQueueSync` Windows Scheduled Task
       (02:30AM, 12:30PM, 02:20PM, 09:05PM daily triggers — never overwrites `VectorCrash_DailyYouTubeQueueSync`).
#>
$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $PSScriptRoot
$ChaosClientSecret = "C:\Users\Kagan Love\Documents\Projects\ChaosEngine\client_secret.json"
$LocalClientSecret = Join-Path $ProjectRoot "client_secret.json"

if (-not (Test-Path $LocalClientSecret)) {
    if (Test-Path $ChaosClientSecret) {
        Copy-Item -Path $ChaosClientSecret -Destination $LocalClientSecret -Force
        Write-Host "[OK] Copied client_secret.json READ-ONLY from ChaosEngine (ChaosEngine DB & token untouched)." -ForegroundColor Green
    } else {
        Write-Warning "client_secret.json not found at $ChaosClientSecret. Place Google Cloud Desktop client_secret.json at $LocalClientSecret."
    }
}

$PythonExe = Join-Path $ProjectRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $PythonExe)) {
    throw "Python venv executable not found at $PythonExe. Create .venv and install requirements.txt first."
}

$action = New-ScheduledTaskAction `
    -Execute $PythonExe `
    -Argument "tools\publish_and_sync_queue.py --run" `
    -WorkingDirectory $ProjectRoot

$t1 = New-ScheduledTaskTrigger -Daily -At "02:30AM"
$t2 = New-ScheduledTaskTrigger -Daily -At "12:30PM"
$t3 = New-ScheduledTaskTrigger -Daily -At "02:20PM"
$t4 = New-ScheduledTaskTrigger -Daily -At "09:05PM"
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries

Register-ScheduledTask `
    -TaskName "HumansApparently_DailyYouTubeQueueSync" `
    -Action $action `
    -Trigger @($t1, $t2, $t3, $t4) `
    -Settings $settings `
    -Force

Write-Host "[OK] Registered isolated scheduled task: HumansApparently_DailyYouTubeQueueSync" -ForegroundColor Cyan
Write-Host "Next step: run `"$PythonExe tools\publish_and_sync_queue.py --auth-and-run`" and select the 'Humans, Apparently' (@HumansApparently) channel." -ForegroundColor Yellow
