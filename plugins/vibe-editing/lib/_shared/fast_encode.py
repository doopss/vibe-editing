#!/usr/bin/env python3
"""Brand FAST-RENDER STANDARD — single source of truth for video encoder args.

Hardware priority (auto): VideoToolbox (Mac) → NVENC → QSV → AMF → libx264.

Env overrides:
    VIBE_ENCODER=auto|nvenc|qsv|amf|vt|x264
    VIBE_FAST=0          alias for VIBE_ENCODER=x264
    VIBE_X264_PRESET=fast  libx264 preset when software fallback is used
"""
# ── vibe-editing portable path bootstrap (auto-inserted) ──
import os as _os, sys as _sys, pathlib as _pl
def _acq_root():
    r = _os.environ.get("VIBE_PIPELINE_ROOT") or _os.environ.get("CLAUDE_PLUGIN_ROOT")
    if r and _os.path.isdir(_os.path.join(r, ".claude-plugin")):
        return r
    d = _os.path.dirname(_os.path.abspath(__file__))
    while d != _os.path.dirname(d):
        if _os.path.isdir(_os.path.join(d, ".claude-plugin")):
            return d
        d = _os.path.dirname(d)
    return _os.path.dirname(_os.path.abspath(__file__))
VIBE_ROOT = _acq_root()
VIBE_SHARED = _os.path.join(VIBE_ROOT, "lib", "_shared")
VIBE_SKILLS = _os.path.join(VIBE_ROOT, "skills")
VIBE_VAULT  = _os.path.join(VIBE_ROOT, "vault")
VIBE_ASSETS = _os.environ.get("VIBE_ASSETS") or _os.path.join(VIBE_ROOT, "assets")
def _acq(p):
    parts = [x for x in str(p).strip("/").split("/") if x]
    if parts and parts[0] == "_shared":
        return _pl.Path(_os.path.join(VIBE_ROOT, "lib", *parts))
    return _pl.Path(_os.path.join(VIBE_SKILLS, *parts))
def _acqv(p):
    return _pl.Path(_os.path.join(VIBE_VAULT, *[x for x in str(p).strip("/").split("/") if x]))
if VIBE_SHARED not in _sys.path:
    _sys.path.insert(0, VIBE_SHARED)
# ── end bootstrap ──
import os
import platform
import subprocess
from functools import lru_cache

_HW_MAP = {
    "vt": "h264_videotoolbox",
    "nvenc": "h264_nvenc",
    "qsv": "h264_qsv",
    "amf": "h264_amf",
}


@lru_cache(maxsize=4)
def _available_hw(ffmpeg: str) -> tuple[str, ...]:
    try:
        out = subprocess.run([ffmpeg, "-hide_banner", "-encoders"],
                             capture_output=True, text=True, timeout=15).stdout
        found = []
        for key, codec in _HW_MAP.items():
            if codec in out:
                found.append(key)
        return tuple(found)
    except Exception:
        return ()


def _pick_hw(ffmpeg: str) -> str | None:
    force = os.environ.get("VIBE_ENCODER", "auto").lower()
    if os.environ.get("VIBE_FAST") == "0":
        force = "x264"
    if force == "x264":
        return None
    avail = _available_hw(ffmpeg)
    if force in _HW_MAP:
        return force if force in avail else None
    # Windows: QSV usually works on Intel iGPUs; NVENC needs NVIDIA driver loaded.
    order = ("qsv", "amf", "nvenc", "vt") if platform.system() == "Windows" else ("vt", "nvenc", "qsv", "amf")
    for key in order:
        if key in avail:
            return key
    return None


def _bitrate_for(width: int, height: int, tier: str) -> str:
    px = int(width) * int(height)
    if tier == "proxy":
        return "6M"
    if px >= 7_000_000:
        return "40M" if tier == "delivery" else "28M"
    if px >= 3_000_000:
        return "20M" if tier == "delivery" else "14M"
    if px >= 1_500_000:
        return "14M" if tier == "delivery" else "10M"
    return "8M" if tier == "delivery" else "5M"


@lru_cache(maxsize=64)
def probe_size(path: str, ffmpeg: str = "ffmpeg") -> tuple[int, int]:
    _b = os.path.basename(ffmpeg)
    if "ffmpeg" in _b:
        ffprobe = os.path.join(os.path.dirname(ffmpeg), _b.replace("ffmpeg", "ffprobe"))
    else:
        ffprobe = "ffprobe"
    try:
        out = subprocess.run([ffprobe, "-v", "error", "-select_streams", "v:0",
                              "-show_entries", "stream=width,height",
                              "-of", "csv=s=x:p=0", path],
                             capture_output=True, text=True, timeout=15).stdout.strip()
        w, h = out.split("x")[:2]
        return int(w), int(h)
    except Exception:
        return (1080, 1920)


def encoder_args_for(input_path: str, ffmpeg: str = "ffmpeg", *, tier="delivery",
                      crf=18, bitrate=None):
    w, h = probe_size(input_path, ffmpeg)
    return encoder_args(w, h, ffmpeg, tier=tier, crf=crf, bitrate=bitrate)


def _hw_args(hw: str, br: str, tier: str) -> list[str]:
    codec = _HW_MAP[hw]
    if hw == "vt":
        return ["-c:v", codec, "-b:v", br, "-tag:v", "avc1", "-pix_fmt", "yuv420p"]
    if hw == "nvenc":
        preset = "p4" if tier == "delivery" else "p5"
        return [
            "-c:v", codec, "-preset", preset, "-rc", "vbr",
            "-b:v", br, "-maxrate", br, "-bufsize", f"{int(float(br.rstrip('M')) * 2)}M",
            "-pix_fmt", "yuv420p",
        ]
    if hw == "qsv":
        return ["-c:v", codec, "-global_quality", "23", "-look_ahead", "0", "-pix_fmt", "yuv420p"]
    if hw == "amf":
        quality = "balanced" if tier == "delivery" else "speed"
        return ["-c:v", codec, "-quality", quality, "-rc", "vbr_peak", "-b:v", br, "-pix_fmt", "yuv420p"]
    return []


def encoder_args(width, height, ffmpeg, *, tier="delivery", crf=18, bitrate=None):
    """tier: delivery | intermediate | proxy | master"""
    hw = _pick_hw(ffmpeg)
    br = bitrate or _bitrate_for(width, height, tier)
    if hw and tier != "master":
        return _hw_args(hw, br, tier)

    if tier == "master":
        preset = "slow"
        crf = min(crf, 16)
    elif tier == "proxy":
        preset = os.environ.get("VIBE_X264_PRESET", "ultrafast")
        crf = max(crf, 22)
    elif tier == "intermediate":
        preset = os.environ.get("VIBE_X264_PRESET", "veryfast")
        crf = max(crf, 20)
    else:
        preset = os.environ.get("VIBE_X264_PRESET", "fast")
    return ["-c:v", "libx264", "-preset", preset, "-crf", str(crf), "-pix_fmt", "yuv420p"]
