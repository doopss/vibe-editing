# Fast Render Workflow — @realbenjaminseda

*Cuts render time from ~15–25 min → ~4–7 min on this Windows machine.*

## One-time setup (done)

| Change | Where |
|--------|-------|
| HW encode auto-detect (NVENC/QSV/AMF) | `vibe-editing/lib/_shared/fast_encode.py` |
| Intermediate-tier encodes for cut/reframe/grade | `skills/render/stages/{cut,reframe,grade}.py` |
| Jumpcut in cut stage | `skills/render/stages/cut.py` |
| Fast render script | `scripts/render_fast.py` |
| Shell env loader | `scripts/render_env.ps1` |

## Per-project workflow

### Step 1 — Load fast env (every session)

```powershell
cd C:\Users\alm24\OneDrive\Desktop\benji_content_machine
. .\scripts\render_env.ps1
```

### Step 2 — Render a project

```powershell
# Full fast path: proxy → cut → jumpcut → reframe → transcribe → captions → deliver
Render-Fast -Project "projects\2026-07-01_c0327" -Bump

# Or directly:
python scripts/render_fast.py projects/2026-07-01_c0327 --bump
```

### Step 3 — Iterate (only re-run what changed)

| You changed | Command |
|-------------|---------|
| `cuts.json` only | `Render-Fast -Project ... -From cut -Bump` |
| Captions / words only | `python .../engine.py <project> --from captions --bump` |
| Music / mix only | `python .../engine.py <project> --from mix --bump` |

## What happens automatically

1. **1080p proxy** — `10_WORK/proxy_1080.mp4` built from `00_SOURCE/*` (same timestamps, ~4× less pixels)
2. **Manifest patch** — `cut.source_video` → proxy; `cut.source_audio` → original (full-quality audio)
3. **NVENC encode** — `VIBE_ENCODER=auto` picks `h264_nvenc` on this GPU
4. **Jumpcut** — dead-air removal per `manifest.stages.cut.jumpcut`
5. **Transcribe** — Groq if `GROQ_API_KEY` in `config/keys.env`, else local `faster-whisper small`
6. **Caption cache clear** — after re-transcribe so timings match tightened cut

## Optional: faster local projects (recommended)

OneDrive sync slows large intermediate files. For batch work, keep active projects on local disk:

```powershell
mkdir C:\vibe\projects -Force
# New projects go here; or junction an existing one:
cmd /c mklink /J C:\vibe\projects\c0327 "C:\Users\alm24\OneDrive\Desktop\benji_content_machine\projects\2026-07-01_c0327"
```

## Env reference

| Variable | Default | Purpose |
|----------|---------|---------|
| `VIBE_ENCODER` | `auto` | `nvenc`, `qsv`, `amf`, `x264`, `vt` |
| `VIBE_X264_PRESET` | `veryfast` / `fast` | Software fallback preset |
| `VIBE_WHISPER_MODEL` | `small` | Local transcribe model |
| `GROQ_API_KEY` | from keys.env | Cloud transcribe (~30s vs minutes) |

## Expected timings (60s IG reel, 1080 proxy + NVENC)

| Stage | Before | After |
|-------|--------|-------|
| Cut (3 segments) | ~5 min (4K) | ~45s |
| Reframe | ~3.5 min | ~1 min |
| Captions burn | ~2.5 min | ~1.5 min |
| Mix + leadfix | ~1 min | ~45s |
| **Total** | **~15–25 min** | **~4–7 min** |
