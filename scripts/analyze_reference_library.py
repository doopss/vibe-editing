#!/usr/bin/env python3
"""Deep pacing analysis: scene cuts + visual jump cuts + audio silence profile."""
from __future__ import annotations

import json
import re
import statistics
import subprocess
import sys
from pathlib import Path

try:
    import cv2
    import numpy as np
except ImportError:
    print("opencv required", file=sys.stderr)
    raise

DOWNLOADS = Path(__file__).resolve().parent.parent / "downloads"
SCENE_THRESH = 0.28
JUMP_SAMPLE_FPS = 3  # samples/sec for frame-diff jump detection
JUMP_DIFF_THRESH = 12.0  # mean abs diff on 64x36 gray; tune empirically


def run(cmd: list[str]) -> str:
    p = subprocess.run(cmd, capture_output=True)
    err = (p.stderr or b"").decode("utf-8", errors="replace")
    out = (p.stdout or b"").decode("utf-8", errors="replace")
    return err + out


def ffprobe(path: Path) -> dict:
    raw = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-select_streams", "v:0", "-show_entries", "stream=width,height,r_frame_rate",
         "-of", "json", str(path)],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    ).stdout
    data = json.loads(raw)
    stream = (data.get("streams") or [{}])[0]
    fmt = data.get("format") or {}
    dur = float(fmt.get("duration") or 0)
    return {
        "duration": dur,
        "width": int(stream.get("width") or 0),
        "height": int(stream.get("height") or 0),
    }


def scene_cuts(path: Path, thresh: float = SCENE_THRESH) -> list[float]:
    text = run([
        "ffmpeg", "-hide_banner", "-loglevel", "info", "-i", str(path),
        "-vf", f"select='gt(scene,{thresh})',showinfo", "-an", "-f", "null", "-",
    ])
    pts = sorted({float(m.group(1)) for m in re.finditer(r"pts_time:([\d.]+)", text) if float(m.group(1)) > 0.15})
    return pts


def visual_jumps(path: Path, sample_fps: float = JUMP_SAMPLE_FPS, thresh: float = JUMP_DIFF_THRESH) -> list[float]:
    cap = cv2.VideoCapture(str(path))
    if not cap.isOpened():
        return []
    fps = cap.get(cv2.CAP_PROP_FPS) or 30
    step = max(1, int(round(fps / sample_fps)))
    prev = None
    times = []
    idx = 0
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        if idx % step == 0:
            t = idx / fps
            small = cv2.resize(frame, (64, 36))
            gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY).astype(np.float32)
            if prev is not None:
                diff = float(np.mean(np.abs(gray - prev)))
                if diff >= thresh and (not times or t - times[-1] > 0.25):
                    times.append(round(t, 3))
            prev = gray
        idx += 1
    cap.release()
    return times


def audio_profile(path: Path) -> dict:
    text = run([
        "ffmpeg", "-hide_banner", "-nostats", "-i", str(path),
        "-af", "silencedetect=noise=-35dB:d=0.25", "-f", "null", "-",
    ])
    durs = [float(x) for x in re.findall(r"silence_duration:\s*([\d.]+)", text)]
    short = [d for d in durs if d < 0.6]
    long = [d for d in durs if d >= 0.6]
    vol = run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-af", "volumedetect", "-f", "null", "-"])
    mean_v = re.search(r"mean_volume:\s*(-?\d+\.?\d*)", vol)
    return {
        "silence_segments": len(durs),
        "silence_total_s": round(sum(durs), 2),
        "short_pause_count": len(short),
        "long_pause_count": len(long),
        "mean_volume_db": float(mean_v.group(1)) if mean_v else None,
    }


def find_mp4(folder: Path) -> Path | None:
    for ext in ("*.mp4", "*.MP4"):
        hits = list(folder.glob(ext))
        if hits:
            return hits[0]
    return None


def slug(folder_name: str) -> str:
    for kw in ("TEXT", "APPROACH", "HINGE", "PROFILE", "broke up", "99%", "looking at"):
        if kw.lower() in folder_name.lower():
            return kw
    return folder_name[-20:]


def main() -> int:
    rows = []
    for meta_path in sorted(DOWNLOADS.glob("*/metadata.json")):
        folder = meta_path.parent
        mp4 = find_mp4(folder)
        if not mp4:
            continue
        meta = json.loads(meta_path.read_text(encoding="utf-8", errors="replace"))
        probe = ffprobe(mp4)
        dur = probe["duration"]
        if dur <= 0:
            continue
        scenes = scene_cuts(mp4)
        jumps = visual_jumps(mp4)
        audio = audio_profile(mp4)
        # Combine scene + jump for "edit events" (dedupe within 0.4s)
        events = sorted(set(scenes + jumps))
        merged = []
        for t in events:
            if not merged or t - merged[-1] > 0.4:
                merged.append(t)
        rows.append({
            "slug": slug(folder.name),
            "duration_s": round(dur, 1),
            "scene_cuts": len(scenes),
            "visual_jumps": len(jumps),
            "edit_events": len(merged),
            "events_per_min": round(len(merged) / dur * 60, 1),
            "median_gap_s": round(statistics.median([
                merged[i + 1] - merged[i] for i in range(len(merged) - 1)
            ]), 2) if len(merged) > 1 else round(dur, 2),
            **audio,
            "title": (meta.get("title") or "")[:70],
        })

    # Split cohorts
    multi = [r for r in rows if r["edit_events"] >= 8]
    single = [r for r in rows if r["edit_events"] < 3]

    def agg(key, subset):
        if not subset:
            return None
        vals = [r[key] for r in subset]
        return {"mean": round(statistics.mean(vals), 2), "median": round(statistics.median(vals), 2)}

    summary = {
        "video_count": len(rows),
        "all_videos": {
            "duration_s": agg("duration_s", rows),
            "edit_events": agg("edit_events", rows),
            "events_per_min": agg("events_per_min", rows),
        },
        "multi_cut_cohort": {
            "count": len(multi),
            "description": "8+ visual edit events (B-roll / heavy jump-cut style)",
            "duration_s": agg("duration_s", multi),
            "edit_events": agg("edit_events", multi),
            "events_per_min": agg("events_per_min", multi),
            "median_gap_s": agg("median_gap_s", multi),
        },
        "minimal_cut_cohort": {
            "count": len(single),
            "description": "<3 visual edit events (mostly single-angle talking head)",
            "duration_s": agg("duration_s", single),
            "edit_events": agg("edit_events", single),
            "events_per_min": agg("events_per_min", single),
        },
        "videos": rows,
    }

    out = DOWNLOADS.parent / "brand" / "reference_analysis.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
