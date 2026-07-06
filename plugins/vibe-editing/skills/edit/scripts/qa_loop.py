#!/usr/bin/env python3
"""qa_loop.py — THE delivery QA loop + deliverable checklist.

Runs the full deterministic gate battery (qa_gauntlet.py: editorial · prebuild · framing ·
disfluency · caption-sync · reqc) on EVERY clip in a delivery folder, layers the BRAND checks
from brand/editorial_sop.md (never open on a question · comment-CTA ending · target length),
and writes DELIVERY_CHECKLIST.md next to the clips — one section per clip with measured facts,
per-gate results, and the unchecked boxes for the three LLM audits (audit-captions /
audit-visual / audit-audio) plus the A–F manual items from references/qa_v1_delivery_checklist.md.

THE LOOP: fix whatever FAILed, re-run qa_loop.py, repeat until exit 0. A batch does not go to
the user until this exits 0 and the checklist ships WITH the clips (SKILL.md step 10).

Usage:
  qa_loop.py --deliver 20_DELIVER/v3 [--project <projects root>] [--out <checklist path>]
  qa_loop.py CLIP1.mp4 CLIP2.mp4 ...

Exit 0 = every clip's deterministic gates passed (brand checks WARN, they don't block).
Exit 1 = at least one gate FAILED on at least one clip.  Exit 2 = setup error (no clips).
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
if VIBE_SHARED not in _sys.path:
    _sys.path.insert(0, VIBE_SHARED)
# ── end bootstrap ──
import argparse, json, re, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
GAUNTLET = HERE / "qa_gauntlet.py"

QUESTION_STARTERS = {"what","why","how","when","where","who","which","have","has","do","does",
                     "did","are","is","was","were","can","could","would","should","will","am"}
CTA_RE = re.compile(r"\bcomment\s+['\"]?\w+", re.I)
GATE_LINE_RE = re.compile(r"^\s*[✓✗·]\s+(PASS|FAIL|SKIP)\s+(\S.*?)\s*$")

MANUAL_ITEMS = [
    "FRAMING: speaker (and guest) TRACKED — crop follows movement, proper headroom, eyeline ~upper third",
    "CUT TIMING: cuts land on speech beats; speaker HELD on payoff lines; cutaways motivated, not timed",
    "CAPTIONS: emphasis via caption-director; color follows the voice; no early reveal / lag / dead gaps",
    "GRADE: per-speaker grade correct direction; no clipping; natural skin tones",
    "DYNAMICS: not fully static; clean transitions; audio clean + lip-synced, ~-16 LUFS (±2)",
    "CONTENT: profanity flagged; no 'DO NOT USE' guests; hook starts at the meat; ends on the climax",
]
LLM_AUDITS = ["audit-captions (accuracy / colors / timing)",
              "audit-visual (face tracking / framing / frozen frames)",
              "audit-audio (clipping / pops / levels)"]


def ffprobe(mp4: Path) -> dict:
    try:
        p = json.loads(subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height",
             "-show_entries", "format=duration", "-of", "json", str(mp4)],
            capture_output=True, text=True, timeout=60).stdout)
        v = next((s for s in p.get("streams", []) if s.get("codec_type") == "video"), {})
        return {"duration": float(p.get("format", {}).get("duration", 0) or 0),
                "res": f"{v.get('width','?')}x{v.get('height','?')}"}
    except Exception:
        return {"duration": 0.0, "res": "?"}


def find_brand_sop():
    """brand/config.json lives at the REPO root (two levels above the plugin root); its
    `editorial_sop` key points at the brand SOP. Env override: VIBE_BRAND_DIR."""
    cands = []
    if _os.environ.get("VIBE_BRAND_DIR"):
        cands.append(Path(_os.environ["VIBE_BRAND_DIR"]))
    root = Path(VIBE_ROOT)
    cands += [root.parent.parent / "brand", root.parent / "brand", root / "brand"]
    for b in cands:
        cfg = b / "config.json"
        if cfg.is_file():
            try:
                rel = json.loads(cfg.read_text()).get("editorial_sop", "brand/editorial_sop.md")
                sop = (b.parent / rel) if not Path(rel).is_absolute() else Path(rel)
                return sop if sop.is_file() else (b / "editorial_sop.md")
            except Exception:
                return b / "editorial_sop.md"
        if (b / "editorial_sop.md").is_file():
            return b / "editorial_sop.md"
    return None


def find_project_dir(root: Path, stem: str):
    """Locate the clip's project dir under --project: a dir containing manifest.json/edl.json whose
    name (or manifest output.name) matches the clip stem."""
    if not root:
        return None
    best = None
    for mf in list(root.rglob("manifest.json"))[:400]:
        d = mf.parent
        try:
            out = json.loads(mf.read_text()).get("output", {}).get("name", "")
        except Exception:
            out = ""
        if stem.lower() in d.name.lower() or d.name.lower() in stem.lower() \
           or (out and Path(out).stem.lower() == stem.lower()):
            return d
        if best is None and stem.lower()[:12] in d.name.lower():
            best = d
    if best:
        return best
    for edl in list(root.rglob("edl.json"))[:400]:
        if stem.lower() in edl.parent.name.lower():
            return edl.parent
    return None


def load_transcript_words(proj: Path):
    """Return (path, [words]) of the newest w_norm.json/words.json under the project, else (None, None)."""
    if not proj:
        return None, None
    for pat in ("**/w_norm.json", "**/words.json"):
        cands = sorted(proj.glob(pat), key=lambda p: p.stat().st_mtime)
        if cands:
            try:
                d = json.loads(cands[-1].read_text())
                w = d.get("words", d) if isinstance(d, dict) else d
                words = [x["word"] if isinstance(x, dict) else str(x) for x in w]
                if words:
                    return cands[-1], words
            except Exception:
                continue
    return None, None


def brand_checks(words, duration, sop_path):
    """WARN-level brand-rule checks (from brand/editorial_sop.md). Never block — flag for the editor."""
    out = []
    if sop_path is None:
        return [("brand SOP", "SKIP", "no brand/editorial_sop.md found (set VIBE_BRAND_DIR)")]
    if words:
        head = [re.sub(r"[^a-z0-9'?]", "", w.lower()) for w in words[:15]]
        headtxt = " ".join(words[:15])
        if head and head[0].rstrip("?") in QUESTION_STARTERS and ("?" in headtxt or head[0].endswith("?")):
            out.append(("opener-not-question", "WARN",
                        f"opens like a literal question: \"{headtxt[:60]}…\" — rewrite as the implied claim (brand SOP)"))
        else:
            out.append(("opener-not-question", "PASS", f"opens: \"{' '.join(words[:6])}\""))
        tail = " ".join(words[-15:])
        if CTA_RE.search(tail):
            out.append(("comment-CTA ending", "PASS", f"ends: \"…{tail[-60:]}\""))
        else:
            out.append(("comment-CTA ending", "WARN",
                        f"no comment-CTA detected — verify it ends on the punchline peak (ends: \"…{tail[-50:]}\")"))
    else:
        out.append(("opener/ending brand rules", "SKIP", "no transcript found in project dir — verify by ear"))
    if duration:
        if duration > 70.5:
            out.append(("length ≤70s", "WARN", f"{duration:.1f}s — brand SOP targets 60–70s max"))
        else:
            out.append(("length ≤70s", "PASS", f"{duration:.1f}s"))
    return out


def run_gauntlet(clip: Path, proj, transcript=None):
    cmd = [sys.executable, str(GAUNTLET), "--clip", str(clip)]
    if proj:
        cmd += ["--project", str(proj)]
    if transcript:
        cmd += ["--transcript", str(transcript)]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=1800)
    except Exception as e:
        return [("gauntlet", "FAIL", f"could not run: {e}")], 1
    gates = [(m.group(2), m.group(1), "") for ln in (r.stdout + r.stderr).splitlines()
             if (m := GATE_LINE_RE.match(ln))]
    if not gates:
        tail = (r.stdout + r.stderr).strip().splitlines()[-3:]
        return [("gauntlet", "FAIL", "no gate output: " + " | ".join(tail))], 1
    return gates, r.returncode


def main():
    ap = argparse.ArgumentParser(description="Delivery QA loop + checklist (see SKILL.md step 10)")
    ap.add_argument("clips", nargs="*", help="explicit .mp4 paths (alternative to --deliver)")
    ap.add_argument("--deliver", help="delivery folder (e.g. 20_DELIVER/v3) — QCs every .mp4 in it")
    ap.add_argument("--project", help="projects root — per-clip work dirs auto-discovered by clip stem")
    ap.add_argument("--out", help="checklist path (default: <deliver>/DELIVERY_CHECKLIST.md)")
    a = ap.parse_args()

    clips = [Path(c) for c in a.clips]
    if a.deliver:
        clips += sorted(p for p in Path(a.deliver).glob("*.mp4"))
    clips = [c for c in clips if c.exists() and "CONTACT_SHEET" not in c.name.upper()]
    if not clips:
        print("no clips found — pass --deliver <dir> or clip paths", file=sys.stderr)
        return 2

    sop = find_brand_sop()
    proj_root = Path(a.project) if a.project else None
    out_path = Path(a.out) if a.out else (Path(a.deliver) if a.deliver else clips[0].parent) / "DELIVERY_CHECKLIST.md"

    any_fail = False
    n_unverified = 0
    sections = []
    for clip in clips:
        proj = find_project_dir(proj_root, clip.stem) if proj_root else None
        meta = ffprobe(clip)
        tr_path, words = load_transcript_words(proj)
        gates, rc = run_gauntlet(clip, proj, tr_path)
        brand = brand_checks(words, meta["duration"], sop)
        failed = [g for g, s, _ in gates if s == "FAIL"]
        ran = [g for g, s, _ in gates if s == "PASS"]
        if failed:
            any_fail = True
        if failed:
            verdict, tag = "🛑 FAIL", "FAIL"
        elif not ran:
            verdict, tag = "⚠ ALL GATES SKIPPED — NOTHING VERIFIED (fix setup/inputs before trusting this)", "SKIP"
            n_unverified += 1
        else:
            verdict, tag = "✅ GATES PASS", "PASS"
        print(f"{tag:4s} {clip.name}  ({meta['duration']:.1f}s {meta['res']})"
              + (f"  ✗ {', '.join(failed)}" if failed else "")
              + ("  ⚠ every gate skipped — nothing verified" if tag == "SKIP" else ""))
        for name, status, note in brand:
            if status == "WARN":
                print(f"      ⚠ brand: {name} — {note}")

        lines = [f"## {clip.name} — {verdict}", "",
                 f"- **Measured:** {meta['duration']:.1f}s · {meta['res']}"
                 + (f" · project: `{proj}`" if proj else " · project: not found (gates ran clip-only)")]
        lines.append("")
        lines.append("| Gate | Result |")
        lines.append("|---|---|")
        for name, status, note in gates:
            lines.append(f"| {name} | {status}{(' — ' + note) if note else ''} |")
        for name, status, note in brand:
            lines.append(f"| brand: {name} | {status} — {note} |")
        lines.append("")
        lines.append("**LLM audits (step 9 — run + tick before delivery):**")
        lines += [f"- [ ] {x}" for x in LLM_AUDITS]
        lines.append("")
        lines.append("**Manual eye/ear pass (A–F, from `references/qa_v1_delivery_checklist.md`):**")
        lines += [f"- [ ] {x}" for x in MANUAL_ITEMS]
        lines.append("")
        sections.append("\n".join(lines))

    batch_state = ("**FAILED — do NOT deliver**" if any_fail
                   else f"**{n_unverified} clip(s) UNVERIFIED (all gates skipped)** — fix setup/inputs"
                   if n_unverified else "all PASS")
    hdr = ["# DELIVERY CHECKLIST", "",
           f"Batch: `{a.deliver or 'explicit clips'}` · {len(clips)} clip(s) · "
           f"deterministic gates {batch_state}",
           f"Brand SOP: `{sop}`" if sop else "Brand SOP: none found",
           "", "Re-run `qa_loop.py` after every fix until the batch passes; a clip ships only with",
           "all gates PASS, the three LLM audits ticked, and the manual pass done.", "", "---", ""]
    out_path.write_text("\n".join(hdr) + "\n".join(sections))
    print(f"\nchecklist → {out_path}")
    if any_fail:
        print("🛑 BLOCK — fix FAILs and re-run qa_loop.py")
    elif n_unverified:
        print(f"⚠ {n_unverified} clip(s) had EVERY gate skip — nothing verified; fix setup/inputs before trusting this batch")
    else:
        print("✅ all deterministic gates PASS — run the LLM audits, tick the boxes, deliver")
    return 1 if any_fail else 0


if __name__ == "__main__":
    sys.exit(main())
