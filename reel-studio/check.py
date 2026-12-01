#!/usr/bin/env python3
"""Job 5 - check the work the way a viewer watches it (10 frames a second).

Six defect checks (from Duncan Rogoff's editing loop, adapted to covers):
  1. an animation that plays twice
  2. a graphic that flashes on screen too briefly to read
  3. text that arrives late, or leaves before it can be read
  4. a graphic covering the face
  5. a lyric line the vocal doesn't support (wrong words / doubled line)
  6. audio drifting out of sync with the picture
plus delivery checks: loudness, true peak, duration, size, black/frozen frames.

Usage: check.py <reel-folder> [video]   (default video: final.mp4)
Writes <reel-folder>/verify/report.md and frames for every flag.
"""
import json, re, subprocess, sys
from pathlib import Path

import cv2
import numpy as np


def sh(*a):
    return subprocess.run(a, capture_output=True, text=True)


def audio(f, sr=8000):
    out = subprocess.run(["ffmpeg", "-v", "error", "-i", str(f), "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"], capture_output=True).stdout
    return np.frombuffer(out, np.float32)


def main(folder, video=None):
    F = Path(folder)
    vid = F / (video or "final.mp4")
    cfg = json.load(open(F / "reel.json"))
    lines = json.load(open(F / "timings.json"))["lines"]
    page = (F / "hf" / "index.html").read_text()
    st = cfg.get("style", {})
    vdir = F / "verify"; vdir.mkdir(exist_ok=True)
    flags, notes = [], []

    # 1. animation twice: entrances (opacity:0 -> 1) per element
    ent = re.findall(r'tl\.fromTo\("([^"]+)",\{opacity:0', page)
    for sel in sorted(set(ent)):
        if ent.count(sel) > 1:
            flags.append(f"[1 twice] {sel} has {ent.count(sel)} entrance animations")

    # 2. flashes: timed overlays shorter than 0.6 s (the .flash class is intentional)
    for m in re.finditer(r'<div id="([^"]+)" class="([^"]*)"[^>]*data-start="([\d.]+)" data-duration="([\d.]+)"', page):
        i, cls, s, d = m.group(1), m.group(2), float(m.group(3)), float(m.group(4))
        if d < 0.6 and "flash" not in cls:
            flags.append(f"[2 flash] #{i} is only on screen {d:.2f}s at {s:.2f}s")

    # 3. late / short text
    layouts = cfg["layouts"]
    cards, zoned = {}, []
    for m in re.finditer(r'<div id="([a-z]+)(\d*)" class="([^"]*)"([^>]*)>', page):
        attrs = dict(re.findall(r'(data-[a-z-]+)="([^"]*)"', m.group(4)))
        if "data-start" not in attrs or "data-duration" not in attrs:
            continue
        s0 = float(attrs["data-start"]); e0 = s0 + float(attrs["data-duration"])
        if m.group(1) == "line":
            cards[int(m.group(2))] = (m.group(3).replace("cap ", "").replace(" clip", ""), s0, e0)
        if "data-zone" in attrs:
            z0, z1 = (int(v) for v in attrs["data-zone"].split("-"))
            zx = tuple(int(v) for v in attrs["data-zonex"].split("-")) if "data-zonex" in attrs else (0, 1080)
            zoned.append((s0, e0, z0, z1, m.group(1) + m.group(2), zx))
    for i, (lay, s, e) in cards.items():
        L = lines[i]
        if s > L["start"] + 0.05:
            flags.append(f"[3 late] line {i} '{L['text']}' appears {s - L['start']:.2f}s after it is sung")
        need = max(1.2, 0.3 * len(L["words"]))
        if e - s < need:
            flags.append(f"[3 short] line {i} '{L['text']}' is up {e - s:.2f}s, needs {need:.1f}s")
        lastw = L["words"][-1]
        if lastw["start"] + 0.35 > e:
            flags.append(f"[3 short] line {i}: last word '{lastw['text']}' gets {e - lastw['start']:.2f}s before the card leaves")

    # 5. lyric support
    for i, L in enumerate(lines):
        if layouts[i] != "hidden" and L.get("match", 1) < 0.5:
            flags.append(f"[5 lyric] line {i} '{L['text']}' only {int(L['match']*100)}% matched the vocal - check words/timing")

    # 4. face vs text, at 10 fps
    def cap_bottom(lay, i):
        top = st.get("hero_top", 300) if lay == "hero" else st.get("cap_top", 270)
        rows = 0
        kinds = []
        for w in lines[i]["words"]:
            k = w["accent"]
            if not kinds or kinds[-1] != k:
                kinds.append(k)
        for k in kinds:
            if not k:
                rows += 76
            else:
                rows += {"hero": 158, "finale": 139}.get(lay, 110)
        return top + rows
    named = {z[4] for z in zoned}
    zones = list(zoned) + [(s, e, 0, cap_bottom(lay, i), f"line {i}", (0, 1080)) for i, (lay, s, e) in cards.items() if f"line{i}" not in named]
    hk = cfg.get("hook") if cfg.get("template", "signature") == "signature" else None
    if hk:
        zones.append((0, hk["until"], 250, 250 + 130 * len(hk["messages"]), "hook", (0, 1080)))
    tz = cfg.get("tease") if cfg.get("template", "signature") == "signature" else None
    if tz:
        tend = lines[tz["to_line"]]["start"]
        zones.append((tz["from"], tend, st.get("tease_top", 1300), st.get("tease_top", 1300) + 250, "tease", (0, 1080)))
    det = cv2.FaceDetectorYN.create(str(Path(__file__).resolve().parent / "models" / "yunet.onnx"), "", (540, 960), 0.6)
    cap = cv2.VideoCapture(str(vid))
    fps = cap.get(cv2.CAP_PROP_FPS) or 30
    step = max(1, round(fps / 10))
    n, seen, hits, last_flag = 0, 0, 0, -9
    while True:
        ok = cap.grab()
        if not ok:
            break
        if n % step == 0:
            ok, fr = cap.retrieve()
            t = n / fps
            small = cv2.resize(fr, (540, 960))
            _, res = det.detect(small)
            faces = [tuple(int(v) for v in r[:4]) for r in (res if res is not None else [])]
            if faces:
                seen += 1
                x, y, w, h = max(faces, key=lambda f: f[2] * f[3])
                fy0, fy1 = y * 2, (y + h) * 2
                fx0, fx1 = x * 2, (x + w) * 2
                for s, e, z0, z1, name, (zx0, zx1) in zones:
                    if s <= t <= e and z0 < fy1 - 0.15 * (fy1 - fy0) and z1 > fy0 + 0.25 * (fy1 - fy0) and zx0 < fx1 - 0.2 * (fx1 - fx0) and zx1 > fx0 + 0.2 * (fx1 - fx0):
                        if t - last_flag > 1.0:
                            flags.append(f"[4 face] {name} overlaps the face at {t:.1f}s (face x {fx0}-{fx1} y {fy0}-{fy1}, text x {zx0}-{zx1} y {z0}-{z1})")
                            cv2.imwrite(str(vdir / f"face_{t:.1f}.jpg"), cv2.resize(fr, (540, 960)))
                        hits += 1; last_flag = t
            n += 1
        else:
            n += 1
    notes.append(f"face found in {seen} of {n // step} sampled frames (10 fps)")

    # 6. sync: compare against the prepped clip in windows
    a, b = audio(vid), audio(F / "prepped.mp4")
    sr, worst = 8000, 0.0
    for t0 in np.linspace(2, max(3, len(b) / sr - 6), 5):
        i0 = int(t0 * sr); seg = b[i0:i0 + 3 * sr]
        best, bv = 0, -1
        for lag in range(-800, 801, 8):
            j = i0 + lag
            if j < 0 or j + len(seg) > len(a):
                continue
            v = np.dot(a[j:j + len(seg)], seg) / (np.linalg.norm(a[j:j + len(seg)]) * np.linalg.norm(seg) + 1e-9)
            if v > bv:
                bv, best = v, lag
        worst = max(worst, abs(best) / sr * 1000)
    if worst > 40:
        flags.append(f"[6 sync] audio drifts up to {worst:.0f} ms from the picture")
    notes.append(f"sync: worst offset {worst:.0f} ms")

    # delivery
    r = sh("ffmpeg", "-i", str(vid), "-af", "ebur128=peak=true", "-f", "null", "-")
    I = re.findall(r"I:\s+(-?[\d.]+) LUFS", r.stderr)
    P = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", r.stderr)
    if I:
        notes.append(f"loudness {I[-1]} LUFS, true peak {P[-1] if P else '?'} dBTP")
        if abs(float(I[-1]) + 14) > 1.5:
            flags.append(f"[audio] loudness {I[-1]} LUFS, target -14")
        if P and float(P[-1]) > -1.0:
            flags.append(f"[audio] true peak {P[-1]} dBTP, keep at or below -1")
    pr = sh("ffprobe", "-v", "error", "-show_entries", "format=duration:stream=width,height", "-of", "json", str(vid))
    meta = json.loads(pr.stdout)
    dur = float(meta["format"]["duration"])
    if abs(dur - cfg["duration"]) > 0.1:
        flags.append(f"[delivery] duration {dur:.2f}s, expected {cfg['duration']}s")
    wh = [(s.get("width"), s.get("height")) for s in meta["streams"] if s.get("width")]
    notes.append(f"{wh[0][0]}x{wh[0][1]}, {dur:.2f}s")
    bd = sh("ffmpeg", "-i", str(vid), "-vf", "blackdetect=d=0.3:pix_th=0.06,freezedetect=n=0.002:d=1.5", "-an", "-f", "null", "-")
    for m in re.findall(r"black_start:([\d.]+)", bd.stderr):
        flags.append(f"[delivery] black frames from {float(m):.2f}s")
    for m in re.findall(r"freeze_start: ([\d.]+)", bd.stderr):
        flags.append(f"[delivery] frozen picture from {float(m):.2f}s")

    rep = ["# Check report", "", f"Video: {vid.name}", ""] + [f"- {x}" for x in notes] + ["", f"## Flags ({len(flags)})", ""]
    rep += [f"- {x}" for x in flags] or ["- none"]
    (vdir / "report.md").write_text("\n".join(rep) + "\n")
    print("\n".join(rep))
    return len(flags)


if __name__ == "__main__":
    sys.exit(1 if main(*sys.argv[1:]) else 0)
