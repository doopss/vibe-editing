# @realbenjaminseda — Edit Style Report

*Derived from analysis of 20 finished Instagram reels in `downloads/` (July 2026). Raw metrics: `brand/reference_analysis.json`.*

---

## Executive summary

Benji's published reels **do not feel like one continuous take**. Even single-angle talking-head clips are cut **every ~0.7 seconds** on average — jump cuts on the same background, plus caption phrase changes. Scene-only detection misses this; the brand's signature pacing is **micro jump-cut density**, not B-roll frequency.

The test clip (C0327) failed pacing because the pipeline used **one welded segment with no jumpcut pass**. To match the reference library, every deliverable needs **content trimming + dead-air jumpcut** (and multi-span cuts when the source has flubs or tangents).

---

## Reference library metrics (n=20)

| Metric | Mean | Median | Notes |
|--------|------|--------|-------|
| Finished duration | 48.4 s | 43.0 s | Range 17–139 s; most land 40–62 s |
| Edit events / video | 43.4 | 37.5 | Jump cuts + scene changes (deduped) |
| Edit events / minute | 55.6 | 54.0 | Target band: **40–80** for talking-head |
| Median gap between edits | 0.76 s | **0.67 s** | ~1 new visual beat per second |
| Audible silence (post-edit) | ~0 s | 0 s | Pauses already removed in finished work |

### By content type

**Talking-head advice** (TEXT, APPROACH tips, PROFILE, HINGE)
- Usually **one camera angle**; scene cuts often 0–15 (B-roll inserts when used).
- Still **26–80 edit events** per clip from jump cuts on the same frame.
- Examples: TEXT reels at 76 events/min; APPROACH tips at 40–84 events/min.

**Story / field narrative** ("Don't be like the 99%", "If a girl is looking at you", "The reason she broke up")
- **Higher B-roll mix** (5–35 scene cuts) layered on top of jump-cut density.
- Longer allowed when the arc needs it (e.g. 139 s montage).
- Median gap still ~0.7–0.8 s between beats.

---

## What creates the "Benji pace"

1. **Dead-air jumpcut** — Every pause between phrases compressed to ≤0.15 s.
2. **Shot-length band** — Individual shots **1.5–4.5 s**; nothing >2× median unless hook/CTA hold (`feedback_rules.md` A1).
3. **Alternating crop sizes** — Wide + **112–115% punch-in** every 2–3 cuts; never >3 identical-framing cuts in a row (A2, A3).
4. **Prosodic cuts** — Insert cuts at RMS-dip ∩ clause boundaries, especially in first 3 s (A5, A6).
5. **Caption-driven rhythm** — Phrase chunks swap on the **same frame** as the cut (A4).
6. **Interior content trims** — Fillers, false starts, redundant sentences removed inside the keep-span.

---

## Pipeline requirements (per clip)

Apply in order after clip selection:

```
1. Content cut     → hand-picked keep-spans at sentence/clause boundaries
2. Jumpcut (RAW)   → jumpcut.py --max-pause 0.15 (see noise floor below)
3. Loudnorm        → voice chain after jumpcut, never before
4. Re-transcribe   → word timings must match the tightened clip
5. Captions + mix  → SPICE preset, music under voice
```

### Jumpcut settings for Benji

| Parameter | Value | Why |
|-----------|-------|-----|
| `--max-pause` | **0.12–0.15 s** | Matches ~0.67 s median edit gap in reference library |
| `--noise` | **mean_volume − 8 dB** | His finished reels average **−16 to −18 dB** mean → floor ≈ **−24 to −26 dB** |
| Run on | **RAW content-cut output** | loudnorm before jumpcut hides room tone and skips pauses |

Measure first on each source: `ffmpeg -af volumedetect` on the content-cut file, then set floor 7–10 dB below mean.

### Content-cut rules

- **Shot band:** 1.5–4.5 s per shot; flag any shot >2× median (see `brand/feedback_rules.md` A1).
- **Hook window:** At least one cut/scale/overlay change in the **first 3 s** (A5).
- **Missing-cut detection:** Insert cuts where RMS dip (≥12 dB below rolling level, ≥120 ms) meets clause boundary — do not rely on silence alone (A6).
- **Punch-ins:** Alternate wide vs 112–115% crop; max 3 consecutive identical crops (A2, A3).
- Cut at **sentence/clause boundaries only** — never mid-phrase.
- Remove: fillers, false starts, redundant words/sentences.
- Split keep-spans at **>2 s internal pauses** (sentence boundary).

### Length targets

| Target | Value |
|--------|-------|
| Ideal | **~60 s** |
| Acceptable | 45–70 s if arc is complete |
| Hard cap | **70 s** |
| Shorter | Fine when the payoff lands early (reference median ~43 s) |

---

## Anti-patterns (TextingTrick V2 failures)

| Problem | Symptom | Fix |
|---------|---------|-----|
| Single segment in `cuts.json` | Feels like one long take | Multi-span cut + jumpcut |
| 7.2 s opening shot | Retention drop at hook | Cut at ~1.35 s after hook clause (A5, A6) |
| All identical-crop jump cuts | Flat, monotonous 48 s | Alternate wide / punch-in (A2) |
| Caption at 50% height | Text on chin/neck | Move to 65–75% (B1) |
| Caption swap ±1 frame from cut | Visual stutter | Snap to same frame (A4) |
| Stochastic keyword bold | ~70% chunks, no pattern | Bold head noun/verb every chunk (B2) |
| Syntax-blind chunking | "set up / dates" splits | Chunk on clause boundaries (B3) |
| 96 kHz AAC delivery | Silent on IG/some players | Force 48 kHz in mix/leadfix |

---

## QA checklist before delivery

**Cuts (see `brand/feedback_rules.md` Section A)**
- [ ] Median shot **1.5–4.5 s**; no shot >2× median (except intentional hook/CTA hold)
- [ ] First edit event within **3 s** of start
- [ ] ≤3 consecutive identical-crop cuts; punch-ins on emphasis beats
- [ ] Cut/caption swaps on **same frame** (0 overlay sync violations)
- [ ] No missed cuts at hook-end / clause boundaries (A6)

**Captions (Section B)**
- [ ] Captions at **65–75%** height; 0% face overlap frames
- [ ] Emphasis on **≥95%** of chunks (head noun/verb bold + all numerals yellow)
- [ ] Zero syntax-break chunks; all-lowercase, no terminal punctuation
- [ ] ASR plausibility pass complete

**General**
- [ ] Duration **45–70 s**; hook = bold claim/stat; ends on CTA or punchline
- [ ] Audio **48 kHz** AAC; re-transcribed word JSON matches final clip
- [ ] Emit self-eval JSON (feedback_rules.md Section C)

---

## Reference videos by pacing tier

**Highest density** (>70 events/min): short APPROACH tips (~20 s), TEXT advice (~61 s).

**Mid density** (40–65 events/min): most APPROACH/PROFILE reels, story clips "looking at you" / "broke up".

**Lower density** (28–40 events/min): one TEXT reel at 62 s — still far above "single take"; investigate if source was already tight.

**Outlier**: "Don't be like the 99%" at 139 s — montage/story format; pacing rules still apply per segment, total length exception allowed.

---

## Files to load for each edit

| Doc | Purpose |
|-----|---------|
| `brand/feedback_rules.md` | V2 feedback rules + self-eval schema |
| `brand/edit_style.md` | Pacing targets + QA |
| `brand/editorial_sop.md` | Hook, CTA, filler, length |
| `brand/prompts/caption_rules.md` | Caption placement, chunking, emphasis |
| `brand/prompts/clip_select.md` | Clip selection + trim policy |
| Kit `CLIP_CUTTING_PLAYBOOK.md` | Seam rules, jumpcut, verify gates |
