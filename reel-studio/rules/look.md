# Look - grade, captions, motion

## Colour grade (every reel - note from Rakshit, 2026-12-01: "do some color grading as well to make the videos look more professional")
- Always grade. Never ship the phone's flat look. Preset is chosen in reel.json `"grade"`.
- Default for lamp-lit bedroom / night: `warm-film`. Night outdoor: `moody-night`.
  Daylight: `clean-bright`. Stronger cinematic: `teal-orange`.
- The face must stay the brightest, clearest thing in frame. If a preset darkens the face,
  lift the midtones (curve point 0.5 -> 0.54-0.56), never just raise saturation.
- Use vibrance, not saturation (protects skin). Light denoise before sharpening on night footage.
- Before a new setting/location, run `grade.py compare` and pick by looking at the face.

## Captions
- Three fonts, three jobs: Playfair serif (the sung line, word by word), Yellowtail script
  in yellow #FFD54A (the key phrase, pops per word), Fraunces bold (hook/tease/countdown).
- Text lives in empty space (the dark TV area in his room): top 270-620 px. Never on the face.
  Stay out of the top 200 px and the bottom 420 px (Instagram UI).
- Alternate left / right line by line; the payoff line is centred and bigger.
- A caption appears with its first sung word (0.15 s early), never late.

## Motion
- Frame 1 zoom-out (1.12 -> 1.0) so something moves immediately.
- Slow push-in between moments; never a static stretch over ~8 s.
- Punch-ins only on the 1-2 biggest vocal moments, each with a flash; letterbox for the hero line.
- Covers are about the voice: restraint beats constant animation (viewers complain when
  "every single graphic" animates).
