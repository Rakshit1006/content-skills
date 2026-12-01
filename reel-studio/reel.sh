#!/usr/bin/env bash
# Reel Studio - one job at a time, with gates.
#   reel.sh prep  <folder> <raw-clip> <start-s> <end-s>   Job 2: cut, grade, level audio, sync lyrics
#   reel.sh plan  <folder>                               Job 3: beat map -> plan.md (STOP: get approval)
#   reel.sh draft <folder>                               Job 4: fast draft (draft quality, 15 fps)
#   reel.sh final <folder>                               Job 4: full render, only after the draft is approved
#   reel.sh cutout <folder>                              optional: cut the subject out for text behind them
#   reel.sh check <folder> [video]                       Job 5: 10 fps defect check -> verify/report.md
# Job 1 (hooks) lives in rules/hooks.md; Job 6 (notes -> rules) in rules/*.md + notes.md.
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
cmd=$1; DIR=$(cd "$2" && pwd); cd "$DIR"; mkdir -p cut
grade() { python3 -c "import json;print(json.load(open('reel.json')).get('grade','warm-film'))" 2>/dev/null || echo warm-film; }
build() { python3 "$HERE/build.py" . >/dev/null; (cd hf && rm -f clip.mp4 && cp ../prepped.mp4 clip.mp4); }
case $cmd in
  prep)
    RAW=$3; SS=$4; TO=$5
    VF=$(python3 "$HERE/grade.py" chain "$(grade)")
    ffmpeg -v error -ss "$SS" -to "$TO" -i "$RAW" -vf "$VF" \
      -af "highpass=f=70,acompressor=threshold=0.1:ratio=2.5:attack=10:release=150:makeup=1.5,loudnorm=I=-14:TP=-1.5:LRA=11" -ar 48000 \
      -c:v libx264 -preset veryfast -crf 16 -pix_fmt yuv420p -c:a aac -b:a 192k -y prepped.mp4
    HOLD=$(python3 -c "import json;print(json.load(open('reel.json')).get('hold_end',0))" 2>/dev/null || echo 0)
    if [ "$HOLD" != "0" ]; then  # freeze the last frame so the final text can land
      ffmpeg -v error -i prepped.mp4 -vf "tpad=stop_mode=clone:stop_duration=$HOLD" -af "apad=pad_dur=$HOLD" \
        -c:v libx264 -preset veryfast -crf 16 -pix_fmt yuv420p -c:a aac -b:a 192k -y prepped_hold.mp4 && mv prepped_hold.mp4 prepped.mp4
    fi
    ffmpeg -v error -i prepped.mp4 -ac 1 -ar 16000 -y voice16k.wav
    PROMPT=$(tr -d '*' < lyrics.txt | paste -sd ',' | sed 's/,/, /g')
    whisper-cli -m ~/.cache/whisper/ggml-small.bin -f voice16k.wav -l en -t "$(nproc)" -ml 1 -sow -ojf -of words --prompt "$PROMPT" -np >/dev/null 2>&1
    FWPY=${FWPY:-$HOME/.claude/skills/video-edit/.venv/bin/python}   # any Python with faster-whisper
    if [ -x "$FWPY" ] && "$FWPY" "$HERE/fw_words.py" voice16k.wav lyrics.txt -o words_fw.json >/dev/null 2>&1; then
      python3 "$HERE/align.py" lyrics.txt words.json -o timings.json --audio voice16k.wav --words2 words_fw.json
    else
      python3 "$HERE/align.py" lyrics.txt words.json -o timings.json --audio voice16k.wav
    fi ;;
  cutout) # Text behind the subject. ~13 min per 35 s on 2 CPU cores; run once after prep.
    hyperframes remove-background prepped.mp4 -o cut/subject.webm --device auto --quality balanced ;;
  plan)  python3 "$HERE/plan.py" . ;;
  draft) build; (cd hf && hyperframes render --quality draft --fps 15 --page-motion-blur off -o ../draft.mp4 > ../render.log 2>&1)
         ffmpeg -v error -i draft.mp4 -i prepped.mp4 -map 0:v -map 1:a -c:v copy -c:a aac -shortest -y draft_av.mp4 && mv draft_av.mp4 draft.mp4
         echo "draft: $DIR/draft.mp4" ;;
  final) build; (cd hf && hyperframes render --quality looks --page-motion-blur off -o ../render.mp4 > ../render.log 2>&1)
         ffmpeg -v error -i render.mp4 -i prepped.mp4 -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -shortest -movflags +faststart -y final.mp4
         python3 "$HERE/check.py" . final.mp4 || true
         echo "final: $DIR/final.mp4" ;;
  check) python3 "$HERE/check.py" . "${3:-final.mp4}" ;;
  *) echo "unknown job: $cmd"; exit 2 ;;
esac
