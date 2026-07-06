# Post-mortems — the session histories behind the rules

This file preserves the dated session narratives that used to live at the top of `edit/SKILL.md`.
The RULES they produced are in SKILL.md (gates, laws, recipes) — this is the WHY, kept verbatim
for calibration and for anyone auditing where a rule came from. Read it when a rule seems
arbitrary or you're tempted to relax one; every entry below is a shipped defect.

---

## 🛑 POST-MORTEM FROM Tier1 Q&A BATCH 2026-06-14 → 2026-06-16

8 rounds of revisions on an 18-clip batch before Operator was satisfied. ALL the defects were preventable with stricter pre-/post-build audit. Root causes:

### Why the mistakes happened
1. **I treated playbook non-negotiables as advisory** — silently fell back to "simplest valid floor" (single-cam Speaker) instead of doing split-screen. The playbook EXPLICITLY listed split-screen as non-negotiable #2. **FIX:** `non_negotiables_check.py` runs as a HARD GATE. Defensive pre-justification in the delivery README ("happy to do X as a V2 pass") is the smell — if I'm writing it before the user complains, I'm cutting a corner.
2. **I configured visual params (zoom, eye) once GLOBALLY and shipped without per-clip visual verification.** Guests differ — Guest (short) needs zoom=1.15/eye=0.18; Guest (tall) hits the reframer's source-bound limit at the same settings; Guest (medium) worked at 0.95/0.10. There is NO single zoom that satisfies all guests. **FIX:** Step 9 now requires per-clip OPEN-FRAME extraction + visual face-position measurement BEFORE staging.
3. **I shipped music tracks with slow build-up intros without profiling.** øfdream 27s, øneheart 17s, Gods creation 25s, Labrinth 4s — all bled boring intro under the hook. **FIX:** STEP 7 of qa_playbook.md mandates RMS profile of every picked track; if beat-drop > 1s, `--music-ss <N>` is required. Audit gate G5 automates this.
4. **I cut segments on Whisper's word.end labels without padding for soft consonants.** "road." (-d) and "one." (-n) got mid-syllable clipped because Whisper's labels are 0.1–0.25s early on soft tails. **FIX:** G1 boundary-tail audit catches every flagged segment-end pre-build.
5. **I cut cameras mid-completion.** Cut to Speaker while Guest was still saying "yeah trying to figure out…" — the source-time jump reads as "muted guest mic." **FIX:** G2 guest-completion audit catches same-conversation cam-cuts that skip prev-speaker words.
6. **I ended clips on mid-thought, not the natural button.** Guest closed on "biggest, baddest one." instead of the punchier "So give the sickest one away." 1s later. **FIX:** G3 payoff-extension audit reads the 3s past EDL's last word for an imperative/connector-led button.
7. **I optimized one clip at a time instead of running a batch-wide audit before each rebuild.** Every revision round revealed defects I should have caught proactively. **FIX:** `qa_prebuild_audit.py` runs all 6 gates in <5s on the EDL before any 4K encode burns 5–8 min. Cheaper to fail at audit than at human review.

A clip that skips the per-clip discipline loop (see SKILL.md "THE Q&A DISCIPLINE LOOP") is a clip that ships defective. The Tier1 batch took 8 rounds because steps were skipped. Don't skip steps.

---

## 🔒 GIT DISCIPLINE — the team workflow: know where every change lives, end every session committed (2026-06-17)

> **Two layers — never conflate them:**
> - **Skill layer** = `${CLAUDE_PLUGIN_ROOT}/skills/` — the live "brain" Claude actually runs. Skills load ONLY from here. NEVER relocate it; it is not, and cannot become, the GitHub folder.
> - **Repo layer** = the GitHub copies you commit and share with the team. Project repos live in the user's `~/Documents/GitHub/` folder. (The `edit` skill is special: it lives in-place at `${CLAUDE_PLUGIN_ROOT}/skills/edit`, which is itself a git repo; the full pipeline is mirrored to a bundle repo via its `sync.sh`.)
>
> **The rule, every work session:**
> 1. **Test the change locally as a skill FIRST.** Make the skill edit → apply it to a real video → confirm it works. NEVER commit broken or untested work.
> 2. **When it works, commit it to GitHub** — at every natural stopping point and at session end. A change that exists only in the local skill (the "brain") and not in a repo is at risk and invisible to the team.
> 3. **Always be able to answer "where is this change recorded?"** — in the repo, or only as a functional skill in `${CLAUDE_PLUGIN_ROOT}/skills`? Reconcile the two before stopping (diff the live skill against its repo — *is local the same as remote?*).
> 4. **Shared, not siloed.** Skills live in GitHub so anyone can branch → improve → merge to main and everyone gets the upgrade. Innovation must not be bottlenecked by one person.
> 5. **After editing any skill, TWO repos may need updating:** the affected in-place skill repo (commit + push) **and** the pipeline bundle (run its `sync.sh`, which re-copies every skill and pushes). Don't leave one stale.
>
> Practical default: at the end of any session where a skill changed, commit + push the affected repo(s). If unsure, ASK "should I commit this to GitHub?" — once it's tested and working, the answer is yes.

---

## Session stories behind specific gates (moved from inline "Learned…" blocks)

### 4PRE-d BOTH-MIC BOUNDARY SCAN — the V10/V11 story (2026-06-11)
V10 shipped Speaker's "cool" bleeding through the mixed audio at the seg 0→1 splice — Speaker
was saying "Cool" on his lav at 2682.46, overlapping with the segment end at 2682.44. Also
shipped Speaker's "Amazing" and "Based on contract" chopped mid-sentence at the seg 1→2
boundary — set the boundary based on TOM's speech without checking what SPEAKER was doing on
his lav. Both fixed in V11 by checking both mics at every boundary.

### 7g-VERIFY SPLICE-POINT AUDIO VERIFICATION — the V8/V10 story (2026-06-11)
V8 had 5 audible pops caught by level checks. V10 had 0 pops but STILL had 2 bad audio cuts —
Speaker's "cool" and "Based on contract" chopped at boundaries. Level checks said PASS. The
problem was content bleed from the non-active mic, not level discontinuity. Added 4PRE-d to
catch this class of error at boundary-setting time.

### Opener gate origin — TheSecondArrow / Buddhism aside (session, 2026-06-11)
The #1 process failure that session: the gates existed but were run REACTIVELY — only on clips
Operator flagged — so a dead-air open (TheSecondArrow: 0.66s of silence + an "and so" before the
hook) and a rambly aside ("I've been looking into Buddhism lately, weirdly enough") shipped.
Rule extracted: run the onset + editorial-opener checks on ALL clips, every time, before showing
the user ANY clip (SKILL.md steps 7b + 7d; automated in `reqc.py` and `qa_loop.py`).
