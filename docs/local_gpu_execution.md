# Windows Local NVIDIA GPU Execution & 3-Scene Benchmark Guide

## Compatibility Verification

- **Windows Paths & Bundled Typography**: SIL-OFL `IBM Plex Sans` and `IBM Plex Mono` `.ttf` fonts are bundled directly inside `assets/fonts/` and resolved via `pathlib.Path` against `PROJECT_ROOT`, eliminating Linux-only `/usr/share/fonts` dependencies.
- **Python Virtual Environment**: [`src/__init__.py`](../src/__init__.py) automatically resolves both Windows (`.venv\Scripts\python.exe` / `.venv\Lib\site-packages`) and Linux (`.venv/bin/python`) layouts.
- **Blender 3.6 / 4.0 / 4.1 / 4.2 / 4.3+ Compatibility**: Scene builders in [`src/environments/derinkuyu.py`](../src/environments/derinkuyu.py) use pure `bpy` + `bmesh` + Python stdlib (zero C-extension ABI coupling to Blender's bundled Python) and dynamically adapt across `CYCLES` (`OPTIX` / `CUDA`), `OPTIX` / `OPENIMAGEDENOISE` denoisers, and `BLENDER_EEVEE` / `BLENDER_EEVEE_NEXT`.

---

## Exact Windows PowerShell Commands

Open **PowerShell** on your Windows NVIDIA desktop (next to your *Vector Crash* / *Math Mishaps* workspace — those projects remain untouched):

```powershell
# 1. Clone the production repository
git clone https://github.com/kaganlove/humans-apparently.git
Set-Location .\humans-apparently

# 2. (Optional) If Blender is installed in a non-standard folder, point to blender.exe:
# $env:BLENDER_BIN = "C:\Program Files\Blender Foundation\Blender 4.2\blender.exe"

# 3. Verify NVIDIA OptiX/CUDA, create isolated .venv, benchmark ALL THREE representative Derinkuyu
#    scenes (Chamber, Cutaway, Rolling Stone Door) at 1920x1080 (64 spp + OptiX Denoise),
#    compute average & worst-case full-episode render projections, and push results back:
powershell -ExecutionPolicy Bypass -File .\scripts\run_windows_gpu.ps1 -Episode ep001_derinkuyu -Action benchmark -Push
```

To push the updated QA portal directly to your permanent mobile review endpoint (`https://kaganlove.github.io/humans-apparently-qa/`):

```powershell
.\.venv\Scripts\python.exe .\scripts\publish_qa_portal.py --target-dir ..\humans-apparently-qa --push
```
