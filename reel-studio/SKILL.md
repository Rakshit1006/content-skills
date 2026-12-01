---
name: reel-studio
description: Edit Rakshit's (@raxitsings) singing-cover reels from a raw clip plus lyrics - colour grade, synced 3-font lyric captions, hook, tease/countdown, zooms, 10 fps quality check. Use when he sends cover footage to edit.
---

# Reel Studio

Turns one raw vertical cover clip + a lyrics file into a finished 1080x1920 Instagram reel.
Built on ffmpeg, whisper.cpp and HyperFrames. Works one job at a time, with gates
(after Duncan Rogoff's six-job editing loop). Read `rules/process.md`, `rules/look.md`
and `rules/hooks.md` before every edit; `notes.md` holds every correction Rakshit has made.

## Setup (once per machine)
`bash setup.sh`, then `ln -sfn "$PWD" ~/.claude/skills/reel-studio`.

## Inputs per reel (a folder per reel)
- the raw clip (attached by Rakshit)
- `lyrics.txt` - one sung line per row, exactly as he wants it on screen. Words for the
  yellow script go in `*stars*`. He supplies the lyrics; never write song lyrics yourself.
- `reel.json` - copy `examples/kalli-kalli/reel.json` and edit: hook, tease, per-line
  `layouts` (`hidden|left|right|hero|finale|center`), `camera.punches`, `grade`, `template`.

## Templates - Rakshit picks one per reel
Always offer the choice: suggest the best fit for the footage in one line, show
`examples/template_options.png` if he hasn't seen it, and let him pick.

| `template` | Use for | Extra reel.json keys | Suggested `grade` |
|---|---|---|---|
| `signature` | His big-moment reels: chat hook, tease + countdown, word-by-word serif + yellow script, punch-ins with flash/letterbox | `hook`, `tease` | warm-film |
| `minimal` | Reverb-location / "2 AM" moment reels: one small feeling line, small centred lyrics, slow push-in | `mood: {text, until}` | moody-night / warm-film |
| `lofi` | Faceless or nostalgic: 4:3 camcorder box, small script line over big condensed caps | `mood` (sits above the box) | camcorder |
| `talk-sing` | Spoken intro then the song: lowercase captions of what he says, then minimal lyrics | `talk: {until}` (auto from words.json) or `talk.chunks` | warm-film |
| `duet` | Collabs / candid duets: plain white subtitles, lower third | - | clean-bright / warm-film |

## The six jobs
1. **Hook** - pick a shape from `rules/hooks.md`; write 2-3 options in his voice.
   Fact-check every claim on screen (song credit, artist) with a web search or ask him.
2. **Cut** - find where singing starts/ends (silencedetect / energy), then
   `reel.sh prep <folder> <raw> <start> <end>`: trims, grades (`grade` preset), levels
   to -14 LUFS, transcribes with the lyrics as prompt, aligns, snaps lines to breaths.
   Read `timings.json`: every visible line needs `match` >= 0.5.
3. **Plan** - `reel.sh plan <folder>` -> `plan.md`. **Show it and wait for approval.**
4. **Build** - `reel.sh draft <folder>` (fast, 15 fps) for review; after approval
   `reel.sh final <folder>` (renders, restores the -14 LUFS mix, runs the checker).
   One render at a time.
5. **Check** - `verify/report.md` must have 0 flags. Also look at frames yourself at the
   hook, each punch-in and the last line. Fix, re-render, re-check before sending.
6. **Learn** - for every note: log his exact words in `notes.md`, then rewrite the rule in
   `rules/*.md` that should have prevented it (rewrite, don't stack). Commit and push.

## Grade presets
`grade.py compare <raw> <t1,t2> -o grid.png` shows all presets on his footage.
`warm-film` (lamp-lit room, default), `teal-orange`, `moody-night`, `clean-bright`.
The face must stay the brightest, clearest thing in frame.

## Text behind him
`reel.sh cutout <folder>` (once, slow on CPU), then in reel.json: `"cutout": "cut/subject.webm"` and fx of
type `behind`: `{"type":"behind","text":"HOLD ON","at":"3:0","until":17.3,"top":420,"size":215,"font":"cond","anim":"slam|rise|stretch"}`.
Place with the head top (y) during the word: `top = head_top - 0.57*size`. Leave ~100 px margins: punch-ins zoom the word too.

## Gotchas
- Sync: two transcribers (whisper.cpp + faster-whisper via fw_words.py) are cross-checked; each line starts at the
  strongest vocal onset between the previous line's last word (+0.3 s) and its own second word. First words are
  what both transcribers get wrong.
- `remove-background` on Linux CPU: if onnxruntime-node fails with a 404, install it with
  `ONNXRUNTIME_NODE_INSTALL_CUDA=skip npm install onnxruntime-node@1.21.1 --prefix ~/.cache/hyperframes/optional/onnxruntime-node@1.21.1`.
- Inline styles in build.py: font names in single quotes, or the style attribute breaks.
- Whisper prompt lines must be joined with ", " (no spaces glues tokens).
- HyperFrames re-levels audio on render; `reel.sh final` remuxes the prepped audio back.
- iPhone .mov can be HEVC, variable frame rate, rotated: prep normalises to 30 fps 1080x1920.
- Lint warnings `nested_structure_needs_subcomposition` are expected (Studio editing only).
