#!/usr/bin/env python3
"""Job 3 - the plan. Writes plan.md: a beat map of every sung line and what is
on screen while it plays. Show it to the artist before any render: a plan is
cheap to change, a render is not.

Usage: plan.py <reel-folder>
"""
import json, sys
from pathlib import Path


def main(folder):
    F = Path(folder)
    cfg = json.load(open(F / "reel.json"))
    lines = json.load(open(F / "timings.json"))["lines"]
    lay = cfg["layouts"]
    rows = []
    hk, tz = cfg.get("hook"), cfg.get("tease")
    if hk:
        msgs = " / ".join(m["text"] for m in hk["messages"])
        rows.append(("0.0", "-", f"HOOK ({hk.get('type', 'chat')}): {msgs}", f"zoom-out {cfg['camera']['open_from']}->1.0", "bubbles pop in"))
    if tz:
        rows.append((f"{tz['from']:.1f}", "-", f"TEASE: {tz['text']}", "", f"countdown {tz.get('countdown', 0)} -> line {tz['to_line']}"))
    punch = {}
    for p in cfg["camera"]["punches"]:
        fx = ["punch-in x%.2f" % p["scale"]]
        if p.get("letterbox"):
            fx.append("letterbox")
        if p.get("flash"):
            fx.append(f"flash {p['flash']}")
        punch[p["line"]] = (p, ", ".join(fx))
    for i, L in enumerate(lines):
        acc = " ".join(w["text"] for w in L["words"] if w["accent"])
        ser = " ".join(w["text"] for w in L["words"] if not w["accent"])
        if lay[i] == "hidden":
            text = "(covered by hook)"
        else:
            text = f"{lay[i]}: serif \"{ser}\"" + (f" + script \"{acc}\"" if acc else "")
        cam, fx = "", ""
        if i in punch:
            p, fx = punch[i]
            w = p.get("word")
            cam = f"at '{L['words'][w]['text']}'" if w is not None else "on line start"
        rows.append((f"{L['start']:.1f}", L["text"], text, cam, fx))
    rows.append((f"{cfg['duration']:.1f}", "-", "END", "", ""))
    out = [f"# Beat map - {F.name}", "", f"Grade: **{cfg.get('grade', 'warm-film')}**, length {cfg['duration']}s", "",
           "| t (s) | sung | on screen | camera | fx |", "|---|---|---|---|---|"]
    out += [f"| {a} | {b} | {c} | {d} | {e} |" for a, b, c, d, e in rows]
    (F / "plan.md").write_text("\n".join(out) + "\n")
    print("\n".join(out))


if __name__ == "__main__":
    main(sys.argv[1])
