# @realbenjaminseda — Edit Feedback Rules

*Derived from TextingTrick V2 review (July 2026). Apply to all talking-head vertical shorts unless noted.*

---

## A. Cuts & Pacing

### A1. Enforce a target shot-length band, not just an average
- **Rule:** Keep shot length within **1.5–4.5 s**. Flag any shot **>2× the video's median** shot length.
- **Check:** Compute median shot duration; no single shot exceeds ~2× median unless intentional hold (hook payoff or CTA landing).
- **Failure:** Median ~2.5–3.5 s, but opening shot ran **7.2 s** and one mid shot ~**10 s** — 3–4× rhythm break.

### A2. Vary crop size instead of relying on same-frame jump cuts
- **Rule:** Alternate between at least **two crop sizes** (wide ≈100%, punch-in **112–115%**). Never **>3 consecutive** cuts at identical framing.
- **Check:** Compare framing scale across consecutive shots; >3 identical-crop cuts = violation.
- **Failure:** All 12 cuts were identical-crop jump cuts. Zero punch-ins across 48 s.

### A3. Place punch-ins on emphasis beats
- **Rule:** Punch-in on posture/energy spikes — new section, big claim, CTA. Highest visual-delta cuts are candidates.
- **Failure:** Highest-motion cuts (14.5 s, 42.3 s) had posture pops but no scale change.

### A4. Snap simultaneous events to the same frame
- **Rule:** Cut and caption swap must land on the **exact same frame** — not ±1 frame (reads as double micro-event / stutter).
- **Check:** Diff cut timestamps vs overlay-change timestamps; pairs within 1–3 frames but not equal = violation.
- **Failure:** Caption swaps trailed cuts by 1 frame (7.16/7.19, 9.20/9.23, 11.31/11.34).

### A5. Tighten the hook window
- **Rule:** First **3 seconds** must contain at least one edit event (cut, scale change, or overlay change) beyond the opening caption.
- **Failure:** First cut arrived at **7.2 s**.

### A6. Insert cuts at prosodic-syntactic boundaries (missing-cut detection)
- **Rule:** Detect where cuts are *missing*, not only audit existing cuts. Insert where **RMS dip ≥12 dB below rolling speech level** (≥120 ms) **intersects** a **clause boundary** from POS-tagged transcript.
- **Priority:** (1) end of hook statement, (2) clause after emphasis words/numerals, (3) list-item boundaries, (4) breath points inside shots exceeding A1 band.
- **Do NOT** rely on absolute silence alone — fast delivery may have zero silences at −30 dB.
- **Failure:** "Stop texting her 24/7 // when you constantly text…" — energy dip at 1.30–1.45 s on clause boundary after hook; shot ran 0–7.2 s uncut.
- **Shared model:** Cut candidates and caption chunk boundaries (B3) must use the **same** prosodic-syntactic boundary model.

---

## B. Captions

### B1. Placement: keep captions off the face and neck
- **Rule:** Baseline at **65–75%** of frame height (9:16). Never overlap chin/jaw, including lean-forward. Face-check across full clip.
- **Check:** No intersection between text bbox (+ scrim/shadow) and face bbox expanded ~10%.
- **Failure:** Captions at ~50% height on chin/neck; scrim read as skin smudge.

### B2. Apply emphasis styling by rule, not stochastically
- **Rule:** **Bold** the head noun or main verb of each chunk. **Color all numerals** yellow (`#FFD700`). Apply to **100%** of chunks — partial reads as error.
- **Check:** Emphasis on ~20–90% of chunks = inconsistent. Target **0%** (no system) or **≥95%** (rule-driven).
- **Keep:** Numeral coloring at 100% (good). Fix keyword bolding (~70% with no pattern).

### B3. Chunk on syntax, not word count
- **Rule:** Break at phrase boundaries. Never split compound verbs, noun phrases, or determiners.
- **Disallow:** verb+particle ("set up / dates"), determiner+noun ("the / conversation"), preposition+object, mid-number ("the 3" dangling).
- **Failures:** "up dates you", "possible now most", "wrong thing and", "text below and", "together the 3", "24-7 when you".

### B4. Transcript accuracy pass before styling
- **Rule:** Semantic-plausibility check on ASR before burn. Re-score low-confidence words in common phrases.
- **Failure:** "some life answer" → almost certainly "some lame answer".

### B5. Preserve caption continuity across cuts (positive — keep)
- When a sentence spans a cut, caption **persists** across it. Do not reset per shot.

### B6. Casing and punctuation: all-or-nothing
- **Rule:** **All-lowercase, no terminal punctuation** for this brand — hold for entire video.
- **Status:** Currently a strength — enforce as hard constraint.

---

## C. Self-evaluation schema (emit per deliverable)

```json
{
  "cuts": {
    "count": 0,
    "median_shot_s": 0.0,
    "max_shot_s": 0.0,
    "shots_over_2x_median": [],
    "consecutive_identical_crop_cuts_max": 0,
    "overlay_sync_violations": [],
    "missed_cut_candidates": [{"t": 0.0, "reason": "hook_end | clause_boundary | list_item | overlong_shot"}]
  },
  "captions": {
    "face_overlap_frames_pct": 0.0,
    "emphasis_application_pct": 0.0,
    "syntax_break_violations": [],
    "asr_low_confidence_flags": [],
    "casing_convention_violations": 0
  }
}
```

### Pass thresholds
| Metric | Threshold |
|--------|-----------|
| `shots_over_2x_median` | **0** |
| `consecutive_identical_crop_cuts_max` | **≤ 3** |
| `overlay_sync_violations` | **0** |
| `face_overlap_frames_pct` | **0%** |
| `emphasis_application_pct` | **0%** or **≥ 95%** |
| `syntax_break_violations` | **0** |
