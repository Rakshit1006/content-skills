#!/usr/bin/env python3
"""Second transcriber for cross-checking sync: faster-whisper word timestamps.

Run with a Python that has faster-whisper (video-edit's venv works):
  ~/.claude/skills/video-edit/.venv/bin/python fw_words.py voice16k.wav lyrics.txt -o words_fw.json
Writes {"words": [{"t": "...", "start": s, "end": e}, ...]}.
"""
import argparse, json
from faster_whisper import WhisperModel

ap = argparse.ArgumentParser()
ap.add_argument("wav"); ap.add_argument("lyrics"); ap.add_argument("-o", default="words_fw.json")
ap.add_argument("--model", default="small"); ap.add_argument("--lang", default=None)
a = ap.parse_args()
prompt = ", ".join(l.strip().replace("*", "") for l in open(a.lyrics, encoding="utf-8") if l.strip())
m = WhisperModel(a.model, device="cpu", compute_type="int8")
segs, _ = m.transcribe(a.wav, word_timestamps=True, initial_prompt=prompt, language=a.lang, vad_filter=False)
words = [{"t": w.word.strip(), "start": round(w.start, 3), "end": round(w.end, 3)} for s in segs for w in s.words]
json.dump({"words": words}, open(a.o, "w"), ensure_ascii=False)
print(f"{len(words)} words -> {a.o}")
