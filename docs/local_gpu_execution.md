# Local NVIDIA Desktop Execution & GPU Benchmark Path

## Why Split Cloud Orchestration vs. Local GPU Rendering?

Antigravity remote cloud workspaces execute in an isolated `2 vCPU / 7.8 GiB RAM` Linux VM without a hardware GPU (`~90.8s/frame` on CPU Cycles -> `~193 hours` for a 5-minute 30 FPS documentary). Your local desktop already has an **NVIDIA GPU** and **Blender** configured for *Vector Crash* and *Math Mishaps*.

Rather than introducing cloud render farms or heavy worker daemons, `humans-apparently` uses the exact same **Git-synchronized local execution pattern**:

1. **Cloud Antigravity Session** handles editorial QA, historical fact-checking, ElevenLabs voice synthesis/caching, storyboard generation, `.blend` scene authoring, and review-portal packaging.
2. **Local NVIDIA Desktop** pulls the repo, reuses your existing local Blender + OptiX/CUDA drivers (zero modification to *Vector Crash* or *Math Mishaps*), runs deterministic rendering/benchmarking, and pushes lightweight JSON telemetry / portal updates back to GitHub.

---

## One-Command Local Desktop GPU Benchmark

Once this repository is pushed to your GitHub account, run on your local desktop:

```bash
git clone https://github.com/<YOUR_GITHUB_OWNER>/humans-apparently.git
cd humans-apparently

# Auto-detects local Blender + NVIDIA OptiX/CUDA, benchmarks Derinkuyu Still 01 at 1920x1080 (64 samples + OptiX denoiser),
# computes projected full-episode render time, rebuilds review_portal/, and pushes telemetry back:
python3 scripts/sync_local_gpu.py --action benchmark --push
```

*(On Windows PowerShell, use `python scripts\sync_local_gpu.py --action benchmark --push`. If Blender is not on `PATH`, set `BLENDER_BIN="C:\Program Files\Blender Foundation\Blender 4.2\blender.exe"` or `/snap/bin/blender`.)*

## What `benchmark_gpu.py` Measures & Records

Saved to [`episodes/ep001_derinkuyu/review/gpu_benchmark_report.json`](../episodes/ep001_derinkuyu/review/gpu_benchmark_report.json) and surfaced automatically on the mobile QA portal:

- Exact GPU model, VRAM, and NVIDIA driver version (`nvidia-smi`).
- Verified Blender Cycles compute backends (`OPTIX`, `CUDA`) and hardware denoisers (`OPTIX`, `OPENIMAGEDENOISE`).
- Measured single-frame render time (`sec/frame`) on **Still 01 (`build_audition_still_01_chamber`, `1920×1080`, `64` final samples)** and **Animatic (`960×540` Eevee)**.
- Projected Episode 001 render duration across `~9,450` total frames (`~7,650` active 3D frames + `~1,800` static archival card/sectional hold frames).
