#!/usr/bin/env python3
"""Fast render orchestrator for @realbenjaminseda projects.

Steps (automatic):
  1. Ensure 1080p proxy exists (from 4K source)
  2. Run render engine from chosen stage (NVENC / HW encode)
  3. Re-transcribe cut output → words_cut.json (Groq if key present)
  4. Re-run from captions if cut/reframe ran

Usage:
  python scripts/render_fast.py projects/2026-07-01_c0327 --bump
  python scripts/render_fast.py projects/2026-07-01_c0327 --from captions --bump
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
PLUGIN = Path(os.environ.get("VIBE_PLUGIN_ROOT", REPO_ROOT / "plugins" / "vibe-editing"))
PY = PLUGIN / ".venv" / "Scripts" / "python.exe"
MAKE_PROXY = PLUGIN / "skills" / "edit" / "scripts" / "make_proxy.py"
ENGINE = PLUGIN / "skills" / "render" / "engine.py"
TRANSCRIBE = PLUGIN / "skills" / "caption-clips" / "scripts" / "transcribe_lv3.py"


def load_keys() -> None:
    for keys_file in (
        PLUGIN / "config" / "keys.env",
        Path.home() / ".vibe" / "keys.env",
    ):
        if not keys_file.is_file():
            continue
        for line in keys_file.read_text(encoding="utf-8", errors="replace").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                k, v = k.strip(), v.strip().strip('"').strip("'")
                if k and "PASTE" not in v and not os.environ.get(k):
                    os.environ[k] = v


def find_source(project: Path) -> Path | None:
    src = project / "00_SOURCE"
    if not src.is_dir():
        return None
    for pat in ("*.MP4", "*.mp4", "*.MOV", "*.mov"):
        hits = sorted(src.glob(pat))
        if hits:
            return hits[0]
    return None


def probe_duration(path: Path) -> float:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
        capture_output=True, text=True, check=True,
    ).stdout.strip()
    return float(out)


def ensure_proxy(project: Path) -> Path:
    work = project / "10_WORK"
    proxy = work / "proxy_1080.mp4"
    if proxy.exists() and proxy.stat().st_size > 1_000_000:
        print(f"[proxy] HIT {proxy.name} ({proxy.stat().st_size // 1_000_000} MB)", flush=True)
        return proxy
    source = find_source(project)
    if not source:
        raise SystemExit(f"No source in {project / '00_SOURCE'}")
    print(f"[proxy] Building 1080p proxy from {source.name}...", flush=True)
    subprocess.run([str(PY), str(MAKE_PROXY), str(source), "--out", str(proxy)], check=True)
    return proxy


def patch_manifest_proxy(project: Path) -> None:
    manifest_path = project / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    cut = manifest.setdefault("stages", {}).setdefault("cut", {})
    source = find_source(project)
    cut["source_video"] = "10_WORK/proxy_1080.mp4"
    cut["source_audio"] = "10_WORK/proxy_1080.mp4"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print("[manifest] cut.source_video -> 10_WORK/proxy_1080.mp4", flush=True)


def latest_cut_mp4(project: Path) -> Path:
    cut_dir = project / "10_WORK" / "stages" / "cut"
    skip = {"precut_v2.mp4", "precut_v2_tight.mp4", "manual_cut_v2.mp4"}
    candidates = [
        p for p in cut_dir.glob("*.mp4")
        if p.name not in skip and "_tight" not in p.name and "_segments" not in p.name
    ]
    if not candidates:
        raise SystemExit("No cut output found — run with --from cut")
    return max(candidates, key=lambda p: p.stat().st_mtime)


def transcribe_cut(project: Path, cut_mp4: Path) -> None:
    words_out = project / "10_WORK" / "words_cut.json"
    dur = probe_duration(cut_mp4)
    tmp = project / "10_WORK" / "_transcribe_tmp.json"
    load_keys()

    backend = "Groq" if os.environ.get("GROQ_API_KEY") else "local whisper"
    print(f"[transcribe] {backend} on {cut_mp4.name} ({dur:.1f}s)...", flush=True)
    subprocess.run(
        [str(PY), str(TRANSCRIBE), str(cut_mp4),
         "--start", "0", "--end", f"{dur:.3f}", "--out", str(tmp)],
        check=True,
    )
    data = json.loads(tmp.read_text(encoding="utf-8"))
    words = data.get("words", data if isinstance(data, list) else [])
    text = " ".join(w["word"] for w in words)
    words_out.write_text(json.dumps({
        "source": str(cut_mp4),
        "start": 0.0,
        "end": round(dur, 3),
        "duration": round(dur, 3),
        "language": "en",
        "text": text,
        "words": words,
    }, indent=2), encoding="utf-8")
    tmp.unlink(missing_ok=True)

    cache = project / "10_WORK" / "caption_gen_cache"
    if cache.exists():
        shutil.rmtree(cache, ignore_errors=True)
    print(f"[transcribe] {len(words)} words -> {words_out.name}", flush=True)


def fast_env() -> dict[str, str]:
    env = dict(os.environ)
    env.setdefault("VIBE_ENCODER", "qsv")
    env.setdefault("PYTHONIOENCODING", "utf-8")
    env.setdefault("VIBE_WHISPER_MODEL", "small")
    return env


def run_engine(project: Path, from_stage: str, bump: bool) -> int:
    cmd = [str(PY), str(ENGINE), str(project), "--from", from_stage]
    if bump:
        cmd.append("--bump")
    print(f"[render] {' '.join(cmd)}", flush=True)
    return subprocess.run(cmd, env=fast_env()).returncode


def main() -> int:
    ap = argparse.ArgumentParser(description="Fast render with proxy + HW encode")
    ap.add_argument("project", type=Path)
    ap.add_argument("--from", dest="from_stage", default="cut",
                    help="Stage to start from (cut|reframe|captions|mix)")
    ap.add_argument("--skip-proxy", action="store_true")
    ap.add_argument("--skip-transcribe", action="store_true")
    ap.add_argument("--bump", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    project = a.project.resolve()
    if not (project / "manifest.json").exists():
        raise SystemExit(f"No manifest.json in {project}")

    if not a.skip_proxy:
        ensure_proxy(project)
        patch_manifest_proxy(project)

    if a.dry_run:
        return run_engine(project, a.from_stage, a.bump)

    needs_transcribe = a.from_stage in ("cut", "reframe") and not a.skip_transcribe

    # First pass: cut through grade (or from requested stage). No bump yet if we'll caption-pass.
    r = run_engine(project, a.from_stage, bump=a.bump and not needs_transcribe)
    if r != 0:
        return r

    if needs_transcribe:
        cut_mp4 = latest_cut_mp4(project)
        transcribe_cut(project, cut_mp4)
        return run_engine(project, "captions", bump=a.bump)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
