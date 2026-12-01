#!/usr/bin/env python3
"""Align a lyrics file to whisper.cpp word timestamps.

lyrics.txt: one sung line per row. Wrap the accent phrase in *stars*.
Usage: align.py lyrics.txt words.json -o timings.json
"""
import argparse, difflib, json, re


def norm(w):
    return re.sub(r"[^a-z0-9]", "", w.lower())


def parse_lyrics(path):
    lines = []
    for raw in open(path, encoding="utf-8"):
        raw = raw.strip()
        if not raw:
            continue
        words, accent = [], False
        for tok in re.findall(r"\*|[^\s*]+", raw):
            if tok == "*":
                accent = not accent
                continue
            words.append({"text": tok, "accent": accent})
        lines.append({"text": raw.replace("*", ""), "words": words})
    return lines


def whisper_words(path):
    out = []
    for s in json.load(open(path))["transcription"]:
        parts = [p for p in re.split(r"[\s,.;!?]+", s["text"]) if norm(p)]
        a, b = s["offsets"]["from"] / 1000, s["offsets"]["to"] / 1000
        for k, p in enumerate(parts):  # glued tokens ("tere,Khwabaan") share the span
            out.append({"t": p, "start": a + (b - a) * k / len(parts), "end": a + (b - a) * (k + 1) / len(parts)})
    return out


def snap_to_onsets(lines, wav, window=0.7):
    """Whisper's word times wander by ~0.5 s on singing. Each sung line starts after a
    breath, so snap every line start to the nearest vocal onset (energy rising out of a dip)."""
    import subprocess
    import numpy as np
    sr = 16000
    x = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", wav, "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"],
                                     capture_output=True).stdout, np.float32)
    hop = sr // 100  # 10 ms
    env = np.array([np.sqrt(np.mean(x[i:i + 2 * hop] ** 2)) for i in range(0, len(x) - 2 * hop, hop)])
    db = 20 * np.log10(env + 1e-6)
    db = np.convolve(db, np.ones(5) / 5, mode="same")
    # breath gaps: >= 0.2 s below -22 dB and >= 9 dB under the following phrase
    onsets, i = [], 0
    while i < len(db):
        if db[i] < -22:
            j = i
            while j < len(db) and db[j] < -22:
                j += 1
            if j - i >= 20 and j < len(db) - 15 and db[j:j + 15].max() - db[i:j].min() >= 9:
                onsets.append((j / 100.0, float(db[i:j].min())))
            i = j
        else:
            i += 1
    if not onsets:
        return
    for n, l in enumerate(lines):
        w0 = l["words"][0]
        near = [(t, d) for t, d in onsets if abs(t - w0["start"]) <= window]
        prev_last = lines[n - 1]["words"][-1]["start"] if n else 0
        near = [(t, d) for t, d in near if t > prev_last]
        if near:
            t = min(near, key=lambda c: c[1])[0]  # deepest breath wins
            w0["start"] = t
            l["snapped"] = True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("lyrics"); ap.add_argument("words"); ap.add_argument("-o", default="timings.json")
    ap.add_argument("--audio", help="vocal wav; snaps line starts to real onsets")
    a = ap.parse_args()
    lines, ww = parse_lyrics(a.lyrics), whisper_words(a.words)
    flat = [w for l in lines for w in l["words"]]
    sm = difflib.SequenceMatcher(None, [norm(w["text"]) for w in flat], [norm(w["t"]) for w in ww], autojunk=False)
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal" or (tag == "replace" and i2 - i1 == j2 - j1):
            for k in range(i2 - i1):
                flat[i1 + k]["start"], flat[i1 + k]["end"] = ww[j1 + k]["start"], ww[j1 + k]["end"]
                sim = difflib.SequenceMatcher(None, norm(flat[i1 + k]["text"]), norm(ww[j1 + k]["t"])).ratio()
                flat[i1 + k]["matched"] = sim >= 0.6
        elif tag == "replace" and j2 > j1:  # spread unequal runs over the matched span
            s, e = ww[j1]["start"], ww[j2 - 1]["end"]
            n = i2 - i1
            for k in range(n):
                flat[i1 + k]["start"] = s + (e - s) * k / n
                flat[i1 + k]["end"] = s + (e - s) * (k + 1) / n
    # interpolate anything still missing
    known = [i for i, w in enumerate(flat) if "start" in w]
    for i, w in enumerate(flat):
        if "start" not in w:
            prev = max([k for k in known if k < i], default=None)
            nxt = min([k for k in known if k > i], default=None)
            s = flat[prev]["end"] if prev is not None else 0.0
            e = flat[nxt]["start"] if nxt is not None else s + 0.5
            w["start"], w["end"] = s, max(e, s + 0.2)
    if a.audio:
        snap_to_onsets(lines, a.audio)
    for l in lines:
        l["start"], l["end"] = l["words"][0]["start"], l["words"][-1]["end"]
        l["match"] = round(sum(1 for w in l["words"] if w.get("matched")) / len(l["words"]), 2)
    json.dump({"lines": lines}, open(a.o, "w"), indent=1, ensure_ascii=False)
    for i, l in enumerate(lines):
        print(f"{i:2d} {l['start']:6.2f}-{l['end']:6.2f}  {l['text']}")


if __name__ == "__main__":
    main()
