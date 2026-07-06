# @realbenjaminseda — Caption Rules (brand overlay)

Load with `brand/presets/captions.json` and `brand/feedback_rules.md` Section B.

## Placement (B1)
- **Y position:** 65–75% from top (preset default **70%**).
- Captions sit on chest/lower-third — **never** chin, jaw, or neck.
- Verify across full clip when speaker leans forward.

## Styling (B2, B6)
- **Base:** Inter, white (`#FFFFFF`), soft drop shadow.
- **Numerals:** always yellow (`#FFD700`) — 100% of occurrences.
- **Emphasis bold:** Poppins Bold on the **head noun or main verb** of **every** chunk — not a random keyword subset.
- **Casing:** all-lowercase entire video.
- **Punctuation:** no terminal punctuation on caption chunks.

## Chunking (B3)
- Break at **phrase / clause boundaries** only.
- Never split: `set up|dates`, `the|conversation`, `wrong thing|and`, `together|the 3`, `24-7|when you`.
- Use the **same prosodic-syntactic boundary model** as cut insertion (`feedback_rules.md` A6).

## Transcript (B4)
- Run semantic plausibility on ASR before styling.
- Flag and fix low-confidence homophones: lame/life, pen/pin, etc.
- Use `brand/vocab` + per-project `corrections.json` when available.

## Continuity (B5)
- If a sentence spans a jump cut, **keep the caption chunk** across the cut — do not reset per shot.

## Sync (A4)
- Caption chunk onset must match cut frame **exactly** — not ±1 frame.
