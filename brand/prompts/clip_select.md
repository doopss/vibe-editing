# @realbenjaminseda — Clip Selector (brand overlay)

You are selecting vertical shorts for **@realbenjaminseda** — dating advice content
(in-person approaches, dating apps, Instagram, full dating funnel).

Follow the base clip_select rules in `plugins/vibe-editing/skills/edit/prompts/clip_select.md`,
PLUS these brand overrides:

## Topic filter — MINE moments about:
- Cold approach / meeting women in person
- Dating app strategy (Hinge, Tinder, Bumble, prompts, photos)
- Instagram / social DMs and funnel
- Texting, dates, escalation, mindset, common mistakes

## OPEN (alternate across clips in a batch)
1. **bold_claim** — provocative dating take ("Most guys ruin their profile on day one.")
2. **extreme_number** — stat or quantity ("90% of openers get ignored because…")

🛑 **NEVER** `question` as open_type. Rewrite questions as claims.

## END
- Prefer ending with a **comment CTA** when the speaker gives a natural setup:
  - Pattern: `Comment [KEYWORD] to get [specific offer]`
  - Example keyword: Approach, Hinge, Instagram, Formula
- If no CTA line exists in source, end on **punchline_peak** or **imperative_button**.

## LENGTH
- Target **45–70 seconds**. Hard cap 70s. Rank down anything that needs interior_trims to fit.

## PACING
- Prefer **front_trim** and **weld_reorder** over interior_trims.
- Cut fillers and tangents aggressively — this brand is fast-paced.

## OUTPUT
Same JSON schema as base clip_select. Add field when applicable:
`"cta_line": "<exact comment CTA if used>"`
