#!/usr/bin/env python3
"""Colour-grade presets for cover reels (ffmpeg filter chains).

Every preset: light denoise for night phone footage -> filmic tone curve ->
split-toning -> vibrance (protects skin better than saturation) -> skin
protection -> fine sharpening -> grain -> vignette.

Usage:
  grade.py list
  grade.py chain <preset>                       print the -vf chain
  grade.py compare <video> <t1,t2> -o grid.png  before/after grid of every preset
"""
import subprocess, sys

BASE = "scale=1080:1920:flags=lanczos,fps=30"
PRESETS = {
    # Cosy bedroom / lamp-lit: warm highlights, slightly cool shadows, soft matte blacks
    "warm-film": [
        "hqdn3d=1.5:1.5:4:4",
        "curves=master='0/0.03 0.25/0.27 0.5/0.56 0.8/0.84 1/0.97'",
        "colorbalance=rs=-0.03:gs=0.0:bs=0.04:rm=0.02:gm=0.0:bm=-0.02:rh=0.05:gh=0.02:bh=-0.04",
        "vibrance=intensity=0.18",
        "selectivecolor=reds='0 0.02 0.04 0':yellows='0 0 0.03 0'",
        "unsharp=5:5:0.45:5:5:0",
        "noise=alls=5:allf=t",
        "vignette=PI/4.5",
    ],
    # Cinematic teal-orange: stronger split, deeper contrast, skin pushed warm
    "teal-orange": [
        "hqdn3d=1.5:1.5:4:4",
        "curves=master='0/0.02 0.25/0.25 0.5/0.54 0.8/0.86 1/0.97'",
        "colorbalance=rs=-0.08:gs=-0.01:bs=0.08:rm=0.0:bm=-0.02:rh=0.07:gh=0.02:bh=-0.07",
        "vibrance=intensity=0.22",
        "selectivecolor=reds='0 0.03 0.06 0':yellows='0 0.02 0.04 0':cyans='0.05 0 -0.04 0'",
        "unsharp=5:5:0.5:5:5:0",
        "noise=alls=6:allf=t",
        "vignette=PI/4",
    ],
    # Moody night: darker, matte, cooler mids, low saturation, faces kept warm
    "moody-night": [
        "hqdn3d=2:2:5:5",
        "curves=master='0/0.05 0.3/0.29 0.6/0.61 1/0.92'",
        "colorbalance=rs=-0.04:bs=0.06:rm=-0.02:bm=0.03:rh=0.03:bh=-0.02",
        "eq=saturation=0.85",
        "selectivecolor=reds='0 0.03 0.05 0'",
        "unsharp=5:5:0.4:5:5:0",
        "noise=alls=8:allf=t",
        "vignette=PI/3.6",
    ],
    # Camcorder / lo-fi: lifted blacks, faded colour, warm cast, soft focus, heavy grain, slight colour fringing
    "camcorder": [
        "hqdn3d=2:2:5:5",
        "curves=master='0/0.09 0.3/0.33 0.7/0.72 1/0.9'",
        "colorbalance=rs=0.04:bs=-0.02:rm=0.04:gm=0.01:bm=-0.04:rh=0.03:bh=-0.03",
        "eq=saturation=0.78:contrast=0.96",
        "rgbashift=rh=3:bh=-3",
        "gblur=sigma=0.8",
        "noise=alls=18:allf=t",
        "vignette=PI/4",
    ],
    # Clean bright: daylight / outdoor covers, neutral and crisp
    "clean-bright": [
        "hqdn3d=1:1:3:3",
        "curves=master='0/0.01 0.25/0.26 0.5/0.54 0.8/0.84 1/1'",
        "colortemperature=temperature=6200:mix=0.5",
        "vibrance=intensity=0.15",
        "unsharp=5:5:0.6:5:5:0",
        "vignette=PI/6",
    ],
}


def chain(name):
    return ",".join([BASE] + PRESETS[name])


def compare(video, times, out):
    tiles = []
    for t in times:
        row = []
        for name in ["original"] + list(PRESETS):
            png = f"/tmp/grade_{name}_{t}.png"
            vf = BASE if name == "original" else chain(name)
            vf += f",scale=360:-1,drawtext=text='{name}':x=12:y=12:fontsize=26:fontcolor=white:box=1:boxcolor=black@0.5:boxborderw=6"
            subprocess.run(["ffmpeg", "-v", "error", "-ss", str(t), "-i", video, "-frames:v", "1", "-vf", vf, "-y", png], check=True)
            row.append(png)
        tiles.append(row)
    inputs, filt = [], []
    for r, row in enumerate(tiles):
        for p in row:
            inputs += ["-i", p]
    n = len(tiles[0])
    for r in range(len(tiles)):
        ids = "".join(f"[{r*n+i}:v]" for i in range(n))
        filt.append(f"{ids}hstack={n}[r{r}]")
    filt.append("".join(f"[r{r}]" for r in range(len(tiles))) + f"vstack={len(tiles)}")
    subprocess.run(["ffmpeg", "-v", "error", *inputs, "-filter_complex", ";".join(filt), "-y", out], check=True)
    print(out)


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "list":
        print("\n".join(PRESETS))
    elif cmd == "chain":
        print(chain(sys.argv[2]))
    elif cmd == "compare":
        out = sys.argv[sys.argv.index("-o") + 1] if "-o" in sys.argv else "grade_compare.png"
        compare(sys.argv[2], [float(x) for x in sys.argv[3].split(",")], out)
