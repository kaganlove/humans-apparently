#Requires -Version 5.1
<#
.SYNOPSIS
  Windows Local NVIDIA Desktop Setup, OptiX Verification & 3-Scene Benchmark Runner for Humans, Apparently.
#>
param(
    [string]$Episode = "ep001_derinkuyu",
    [ValidateSet("benchmark", "audition-stills", "animatic", "final")]
    [string]$Action = "benchmark",
    [switch]$Push
)

$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot
Set-Location $RepoRoot

Write-Host "=== Humans, Apparently — Windows NVIDIA GPU Runner ===" -ForegroundColor Cyan

# 1. Verify NVIDIA GPU & Driver
$NvidiaSmi = Get-Command nvidia-smi -ErrorAction SilentlyContinue
if (-not $NvidiaSmi -and (Test-Path "C:\Windows\System32\nvidia-smi.exe")) {
    $NvidiaSmi = "C:\Windows\System32\nvidia-smi.exe"
}
if ($NvidiaSmi) {
    & $NvidiaSmi --query-gpu=name,driver_version,memory.total --format=table
} else {
    Write-Warning "nvidia-smi not detected on PATH; Blender will still probe OptiX/CUDA devices."
}

# 2. Discover existing local Blender installation (never reinstalling if already installed)
if (-not $env:BLENDER_BIN) {
    $BlenderCmd = Get-Command blender -ErrorAction SilentlyContinue
    if ($BlenderCmd) {
        $env:BLENDER_BIN = $BlenderCmd.Source
    } else {
        $Found = Get-ChildItem -Path "C:\Program Files\Blender Foundation\Blender *\blender.exe" -ErrorAction SilentlyContinue |
                 Sort-Object FullName -Descending | Select-Object -First 1
        if ($Found) {
            $env:BLENDER_BIN = $Found.FullName
        }
    }
}
if (-not $env:BLENDER_BIN -or -not (Test-Path $env:BLENDER_BIN)) {
    throw "Blender executable not found. Set `$env:BLENDER_BIN = 'C:\Program Files\Blender Foundation\Blender 4.2\blender.exe' and re-run."
}
Write-Host "[OK] Using Blender: $env:BLENDER_BIN" -ForegroundColor Green

# 3. Create isolated Python .venv on Windows if not yet initialized
$VenvPython = Join-Path $RepoRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $VenvPython)) {
    Write-Host "[setup] Creating isolated Windows .venv..." -ForegroundColor Yellow
    if (Get-Command py -ErrorAction SilentlyContinue) {
        & py -3 -m venv .venv
    } else {
        & python -m venv .venv
    }
    & $VenvPython -m pip install --upgrade pip -q
    & $VenvPython -m pip install -r requirements.txt -q
}

# 4. Run requested action across all 3 representative scenes + V6 Paper Diorama 3D stage
if ($Action -eq "benchmark") {
    & $VenvPython scripts\benchmark_gpu.py --episode $Episode
    $V6Blend = Join-Path $RepoRoot "episodes\$Episode\scene_files\v6_paper_diorama_stage.blend"
    if (Test-Path $V6Blend) {
        Write-Host "[v6] Benchmarking V6 Paper Diorama 3D Stage on local GPU..." -ForegroundColor Cyan
        & $env:BLENDER_BIN -b $V6Blend -E CYCLES -f 38 -- --cycles-device OPTIX
    }
    & $VenvPython scripts\build_review.py --episode $Episode
} else {
    & $VenvPython scripts\render_scene.py --episode $Episode --mode $Action
    & $VenvPython scripts\build_review.py --episode $Episode
}

# 5. Optional commit & push of benchmark report and sanitized QA portal
if ($Push) {
    & $VenvPython scripts\run_qa.py --episode $Episode --stage 1
    & $VenvPython scripts\publish_qa_portal.py --episode $Episode --push
    & git add "episodes/$Episode/review/gpu_benchmark_report.json" "episodes/$Episode/review/production_benchmark.json" "review_portal/"
    & git commit -m "Record measured Windows NVIDIA GPU multi-frame & hybrid benchmark for $Episode"
    & git push origin main
}
