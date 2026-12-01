#!/usr/bin/env python3
"""Build a HyperFrames project for a singing-cover reel.

Inputs (in the reel folder):
  prepped.mp4   graded, levelled 1080x1920 clip
  timings.json  from align.py
  reel.json     hook, tease, per-line layout, camera moments
Usage: build.py <reel-folder>   -> writes <reel-folder>/hf/index.html
"""
import html, json, shutil, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
W, H = 1080, 1920


def esc(s):
    return html.escape(s, quote=True)


def main(folder):
    folder = Path(folder)
    cfg = json.load(open(folder / "reel.json"))
    lines = json.load(open(folder / "timings.json"))["lines"]
    dur = cfg["duration"]
    out = folder / "hf"
    (out / "fonts").mkdir(parents=True, exist_ok=True)
    for f in (ROOT / "fonts").glob("*.ttf"):
        shutil.copy(f, out / "fonts" / f.name)
    src = out / "clip.mp4"
    if not src.exists():
        shutil.copy(folder / "prepped.mp4", src)

    st = cfg.get("style", {})
    accent = st.get("accent", "#FFD54A")
    layouts = cfg["layouts"]
    els, js = [], []

    # ---------- camera ----------
    cam = cfg["camera"]
    js.append(f'tl.set("#cam",{{scale:{cam["open_from"]}}},0);')
    js.append(f'tl.to("#cam",{{scale:1,duration:0.7,ease:"power2.out"}},0);')
    t, s = 0.7, 1.0
    for p in cam["punches"]:
        at = lines[p["line"]]["start"] if "line" in p else p["at"]
        if "word" in p:
            at = lines[p["line"]]["words"][p["word"]]["start"]
        drift = s + 0.05
        js.append(f'tl.to("#cam",{{scale:{drift:.3f},duration:{at-t:.3f},ease:"none"}},{t:.3f});')
        js.append(f'tl.to("#cam",{{scale:{p["scale"]},duration:0.3,ease:"power3.out"}},{at:.3f});')
        hold_to = p["hold_to"] if "hold_to" in p else at + 3
        if isinstance(hold_to, str):  # "line:N"
            hold_to = lines[int(hold_to.split(":")[1])]["start"] - 0.2
        js.append(f'tl.to("#cam",{{scale:{p["scale"]+0.04:.3f},x:{p.get("pan",0)},duration:{hold_to-at-0.3:.3f},ease:"none"}},{at+0.3:.3f});')
        js.append(f'tl.to("#cam",{{scale:{p.get("release",1.04)},x:0,duration:0.9,ease:"power2.inOut"}},{hold_to:.3f});')
        if p.get("flash"):
            fid = f"flash{len(els)}"
            els.append(f'<div id="{fid}" class="flash clip" style="background:{p["flash"]}" data-start="{at-0.05:.3f}" data-duration="0.8" data-track-index="7"></div>')
            js.append(f'tl.fromTo("#{fid}",{{opacity:0}},{{opacity:{p.get("flash_opacity",0.5)},duration:0.06}},{at:.3f}).to("#{fid}",{{opacity:0,duration:0.5,ease:"power2.out"}},{at+0.06:.3f});')
        if p.get("letterbox"):
            lid = f"lb{len(els)}"
            els.append(f'<div id="{lid}" class="clip lbwrap" data-start="{at:.3f}" data-duration="{hold_to-at+0.5:.3f}" data-track-index="8"><div class="bar top"></div><div class="bar bot"></div></div>')
            js.append(f'tl.fromTo("#{lid} .bar",{{height:0}},{{height:150,duration:0.35,ease:"power3.out"}},{at:.3f});')
            js.append(f'tl.to("#{lid} .bar",{{height:0,duration:0.4,ease:"power2.in"}},{hold_to:.3f});')
        t, s = hold_to + 0.9, p.get("release", 1.04)
    js.append(f'tl.to("#cam",{{scale:{s+0.05:.3f},duration:{max(dur-t,0.1):.3f},ease:"none"}},{t:.3f});')

    # ---------- hook: chat bubbles ----------
    hook = cfg.get("hook")
    if hook:
        b = []
        for i, m in enumerate(hook["messages"]):
            b.append(f'<div class="bub {m["from"]}" id="bub{i}">{esc(m["text"])}</div>')
            js.append(f'tl.fromTo("#bub{i}",{{opacity:0,scale:0.6,y:30}},{{opacity:1,scale:1,y:0,duration:0.35,ease:"back.out(2)"}},{m["at"]});')
        els.append(f'<div id="hook" class="clip" data-start="0" data-duration="{hook["until"]}" data-track-index="4">{"".join(b)}</div>')
        js.append(f'tl.to("#hook",{{opacity:0,y:-40,duration:0.35,ease:"power2.in"}},{hook["until"]-0.4});')

    # ---------- tease + countdown ----------
    tz = cfg.get("tease")
    if tz:
        end = lines[tz["to_line"]]["start"]
        els.append(f'<div id="tease" class="clip" data-start="{tz["from"]}" data-duration="{end-tz["from"]+0.1:.3f}" data-track-index="5">{esc(tz["text"])}</div>')
        js.append(f'tl.fromTo("#tease",{{opacity:0,y:20}},{{opacity:1,y:0,duration:0.4,ease:"power3.out"}},{tz["from"]});')
        js.append(f'tl.to("#tease",{{opacity:0,scale:1.15,duration:0.2}},{end-0.1:.3f});')
        n = tz.get("countdown", 0)
        for k in range(n):
            at = end - (n - k)
            els.append(f'<div id="cd{k}" class="cd clip" data-start="{at:.3f}" data-duration="1" data-track-index="6">{n-k}</div>')
            js.append(f'tl.fromTo("#cd{k}",{{opacity:0,scale:1.8}},{{opacity:1,scale:1,duration:0.25,ease:"power3.out"}},{at:.3f}).to("#cd{k}",{{opacity:0,duration:0.2}},{at+0.75:.3f});')

    # ---------- lyric cards ----------
    vis = [i for i, l in enumerate(layouts) if l != "hidden"]
    for n, i in enumerate(vis):
        L, lay = lines[i], layouts[i]
        start = L["start"] - 0.15
        end = (lines[vis[n + 1]]["start"] - 0.1) if n + 1 < len(vis) else dur - 0.3
        parts, cur = [], None
        for k, w in enumerate(L["words"]):
            kind = "acc" if w["accent"] else "ser"
            if kind != cur:
                parts.append((kind, [])); cur = kind
            parts[-1][1].append((k, w))
        rows = []
        for kind, ws in parts:
            spans = " ".join(f'<span class="w" id="l{i}w{k}">{esc(w["text"])}</span>' for k, w in ws)
            rows.append(f'<div class="{kind}">{spans}</div>')
            for k, w in ws:
                a = max(w["start"] - 0.08, start)
                if kind == "ser":
                    js.append(f'tl.fromTo("#l{i}w{k}",{{opacity:0,y:14,filter:"blur(6px)"}},{{opacity:1,y:0,filter:"blur(0px)",duration:0.3,ease:"power2.out"}},{a:.3f});')
                else:
                    js.append(f'tl.fromTo("#l{i}w{k}",{{opacity:0,scale:0.55,rotation:-6}},{{opacity:1,scale:1,rotation:0,duration:0.4,ease:"back.out(2.2)"}},{a:.3f});')
        els.append(f'<div id="line{i}" class="cap {lay} clip" data-start="{start:.3f}" data-duration="{end-start:.3f}" data-track-index="{2 + n % 2}">{"".join(rows)}</div>')
        js.append(f'tl.to("#line{i}",{{opacity:0,y:-16,duration:0.25,ease:"power2.in"}},{end-0.27:.3f});')

    page = f"""<!doctype html>
<html lang="en"><head><meta charset="UTF-8" />
<meta name="viewport" content="width={W}, height={H}" />
<script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
<style>
@font-face{{font-family:"Play";src:url(fonts/PlayfairDisplay.ttf);font-weight:400 900}}
@font-face{{font-family:"PlayI";src:url(fonts/PlayfairDisplay-Italic.ttf);font-weight:400 900}}
@font-face{{font-family:"Script";src:url(fonts/Yellowtail.ttf)}}
@font-face{{font-family:"Bold";src:url(fonts/Fraunces.ttf);font-weight:100 900}}
@font-face{{font-family:"UI";src:url(fonts/Inter.ttf);font-weight:100 900}}
:root{{--accent:{accent};--ink:#fff}}
*{{margin:0;padding:0;box-sizing:border-box}}
html,body{{width:{W}px;height:{H}px;overflow:hidden;background:#000}}
#root{{position:relative;width:100%;height:100%;overflow:hidden}}
#cam{{position:absolute;inset:0;transform-origin:{cam.get("origin","58% 42%")}}}
#vid{{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}}
.flash{{position:absolute;inset:0;opacity:0;mix-blend-mode:screen}}
.lbwrap{{position:absolute;inset:0;pointer-events:none}}
.bar{{position:absolute;left:0;right:0;height:0;background:#000}}
.bar.top{{top:0}} .bar.bot{{bottom:0}}
.cap{{position:absolute;top:{st.get("cap_top",270)}px;left:80px;right:80px;color:var(--ink);text-shadow:0 2px 18px rgba(0,0,0,.6)}}
.cap .w{{display:inline-block}}
.cap .ser{{font-family:"Play";font-size:66px;line-height:1.15;font-weight:500}}
.cap .acc{{font-family:"Script";font-size:104px;line-height:1.05;color:var(--accent);text-shadow:0 0 28px rgba(255,200,60,.45),0 3px 14px rgba(0,0,0,.55)}}
.cap.left{{text-align:left}} .cap.left .acc{{padding-left:70px}}
.cap.right{{text-align:right}} .cap.right .acc{{padding-right:40px}}
.cap.center,.cap.finale,.cap.hero{{text-align:center}}
.cap.hero{{top:{st.get("hero_top",300)}px}} .cap.hero .acc{{font-size:150px}}
.cap.finale .acc{{font-size:132px}}
#hook{{position:absolute;top:250px;left:70px;right:70px;display:flex;flex-direction:column;gap:22px;font-family:"UI"}}
.bub{{max-width:760px;padding:24px 34px;border-radius:44px;font-size:42px;font-weight:500;line-height:1.25;box-shadow:0 8px 30px rgba(0,0,0,.35)}}
.bub.them{{align-self:flex-start;background:rgba(38,38,44,.92);color:#fff;border-bottom-left-radius:12px;transform-origin:0% 100%}}
.bub.me{{align-self:flex-end;background:linear-gradient(135deg,#3b7bff,#7b4dff);color:#fff;border-bottom-right-radius:12px;transform-origin:100% 100%}}
#tease{{position:absolute;top:{st.get("tease_top",1300)}px;width:100%;text-align:center;font-family:"Bold";font-weight:800;font-size:60px;color:#fff;letter-spacing:-0.01em;text-shadow:0 3px 18px rgba(0,0,0,.7)}}
.cd{{position:absolute;top:{st.get("tease_top",1300)+90}px;width:100%;text-align:center;font-family:"Bold";font-weight:900;font-size:130px;color:var(--accent);text-shadow:0 4px 24px rgba(0,0,0,.6)}}
</style></head><body>
<div id="root" data-composition-id="main" data-start="0" data-duration="{dur}" data-width="{W}" data-height="{H}">
  <div id="cam"><video id="vid" class="clip" src="clip.mp4" data-start="0" data-duration="{dur}" data-track-index="0" data-has-audio="true"></video></div>
  {chr(10).join("  " + e for e in els)}
</div>
<script>
const tl=gsap.timeline({{paused:true}});
{chr(10).join(js)}
window.__timelines["main"]=tl;tl.seek(0);
</script></body></html>"""
    (out / "index.html").write_text(page, encoding="utf-8")
    name = folder.resolve().name
    proj = {
        "hyperframes.json": {"$schema": "https://hyperframes.heygen.com/schema/hyperframes.json",
                             "registry": "https://raw.githubusercontent.com/heygen-com/hyperframes/main/registry",
                             "paths": {"blocks": "compositions", "components": "compositions/components", "assets": "assets"},
                             "media": {"autoProxy": True}},
        "meta.json": {"id": name, "name": name},
        "package.json": {"name": name, "private": True, "type": "module"},
    }
    for f, data in proj.items():
        if not (out / f).exists():
            (out / f).write_text(json.dumps(data, indent=2))
    print(f"wrote {out/'index.html'}  ({len(els)} overlays, {len(js)} tweens)")


if __name__ == "__main__":
    main(sys.argv[1])
