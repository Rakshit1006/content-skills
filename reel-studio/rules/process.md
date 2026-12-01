# Process - six jobs, one at a time (after Duncan Rogoff's loop)

1. **Hook** - pick a shape from hooks.md, write it, fact-check every claim.
2. **Cut** - `reel.sh prep`: trim fumbles / dead air at both ends, keep the best take,
   grade, level audio to -14 LUFS, sync lyrics to the vocal.
3. **Plan** - `reel.sh plan` -> plan.md beat map (every line: what's on screen, camera, fx).
   **STOP. Show the plan, get approval.** Changing a plan is cheap; changing a render is not.
4. **Build** - `reel.sh draft` (draft quality, 15 fps, no motion blur) for review;
   `reel.sh final` only after the draft is approved. One render at a time.
5. **Check** - `reel.sh check`: 10 fps scan for the six defects (animation twice, flash
   graphic, late/short text, text on face, unsupported lyric, sync drift) + loudness,
   peak, duration, black/frozen frames. Look at every flagged frame. Fix and re-check
   before showing anything.
6. **Learn** - every note becomes a rule. Find the rule that should have prevented it and
   **rewrite** that rule (don't stack a second one). Log the note verbatim in notes.md.
