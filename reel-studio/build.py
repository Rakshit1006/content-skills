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


DAISY = ('<svg class="daisy" viewBox="-50 -50 100 100" width="0.95em" height="0.95em" style="vertical-align:-0.12em;margin-left:0.2em">'
         + "".join(f'<ellipse cx="0" cy="-26" rx="10" ry="22" fill="#fff" transform="rotate({a})"/>' for a in range(0, 360, 30))
         + '<circle r="15" fill="#FFC928"/></svg>')

TEMPLATES = {
    "signature": "Chat-bubble hook, tease + countdown, word-by-word serif + yellow script, punch-ins with flash and letterbox. For his big-moment reels.",
    "minimal": "One small feeling line, small centred lyric line at a time, slow push-in only. For reverb-location / 2 AM moment reels.",
    "lofi": "Camcorder look in a 4:3 box (use grade 'camcorder'), stacked lyrics: small serif over big condensed caps. Faceless / nostalgic reels.",
    "talk-sing": "Casual lowercase captions for a spoken intro, then minimal lyrics. For 'so i wanted to try...' reels.",
    "duet": "Plain white subtitles, lower third, whole line at once. For collabs and candid duets.",
}


def quiet_card(tpl, i, n, L, start, end, els, js):
    """Lyric card for every template except signature."""
    ser = [(k, w) for k, w in enumerate(L["words"]) if not w["accent"]]
    acc = [(k, w) for k, w in enumerate(L["words"]) if w["accent"]]
    if tpl == "lofi":
        top = esc(" ".join(w["text"] for _, w in ser)) if ser else ""
        big = esc(" ".join(w["text"] for _, w in acc).upper()) if acc else esc(" ".join(w["text"] for _, w in ser).upper())
        if not acc:
            top = ""
        body = (f'<div class="lo-top">{top}</div>' if top else "") + f'<div class="lo-big" id="l{i}big">{big}</div>'
        zone = "600-860"
        els.append(f'<div id="line{i}" class="cap lofi clip" data-zone="{zone}" data-start="{start:.3f}" data-duration="{end-start:.3f}" data-track-index="{2 + n % 2}">{body}</div>')
        js.append(f'tl.fromTo("#line{i}",{{opacity:0}},{{opacity:1,duration:0.35}},{start:.3f});')
        if acc:
            a = max(acc[0][1]["start"] - 0.08, start)
            js.append(f'tl.fromTo("#l{i}big",{{opacity:0,x:-18}},{{opacity:1,x:0,duration:0.35,ease:"power2.out"}},{a:.3f});')
    else:
        cls = {"minimal": "min", "talk-sing": "min", "duet": "sub"}[tpl]
        spans = " ".join(f'<span class="{"a" if w["accent"] and cls == "min" else "n"}">{esc(w["text"])}</span>' for w in L["words"])
        zone = "1240-1380" if cls == "sub" else "300-420"
        els.append(f'<div id="line{i}" class="cap {cls} clip" data-zone="{zone}" data-start="{start:.3f}" data-duration="{end-start:.3f}" data-track-index="{2 + n % 2}">{spans}</div>')
        js.append(f'tl.fromTo("#line{i}",{{opacity:0,y:8}},{{opacity:1,y:0,duration:0.4,ease:"power1.out"}},{start:.3f});')
    js.append(f'tl.to("#line{i}",{{opacity:0,duration:0.3}},{end-0.3:.3f});')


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
    if cfg.get("cutout"):
        shutil.copy(folder / cfg["cutout"], out / "subject.webm")

    st = cfg.get("style", {})
    tpl = cfg.get("template", "signature")
    if tpl not in TEMPLATES:
        sys.exit(f"unknown template {tpl}; pick one of {', '.join(TEMPLATES)}")
    accent = st.get("accent", {"lofi": "#F6A27E"}.get(tpl, "#FFD54A"))
    layouts = cfg["layouts"]
    els, js = [], []

    # ---------- camera ----------
    cam = cfg.get("camera", {"open_from": 1.06, "punches": []})
    if tpl != "signature":  # quieter templates: punches without flash / letterbox
        cam = dict(cam, punches=[{k: v for k, v in p.items() if k not in ("flash", "letterbox")} for p in cam.get("punches", [])])
    js.append(f'tl.set("#cam",{{scale:{cam.get("open_from", 1.06)}}},0);')
    js.append(f'tl.to("#cam",{{scale:1,duration:0.7,ease:"power2.out"}},0);')
    t, s = 0.7, 1.0
    for p in cam.get("punches", []):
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

    # ---------- mood line (minimal / lofi / talk-sing / duet hook) ----------
    mood = cfg.get("mood")
    if mood:
        top = {"lofi": 470}.get(tpl, st.get("mood_top", 300))
        els.append(f'<div id="mood" class="mood clip" style="top:{top}px" data-zone="{top}-{top+80}" data-start="0" data-duration="{mood["until"]}" data-track-index="4">{esc(mood["text"])}</div>')
        js.append(f'tl.fromTo("#mood",{{opacity:0}},{{opacity:1,duration:0.5,ease:"power1.out"}},0.1);')
        js.append(f'tl.to("#mood",{{opacity:0,duration:0.5}},{mood["until"]-0.5:.3f});')

    # ---------- spoken intro captions (talk-sing) ----------
    talk = cfg.get("talk")
    if talk:
        chunks = talk.get("chunks")
        if not chunks:  # auto: whisper words before talk.until, 3-4 words a card
            ws = []
            wj = folder / "words.json"
            if wj.exists():
                for sgm in json.load(open(wj))["transcription"]:
                    a = sgm["offsets"]["from"] / 1000
                    if a < talk["until"] and sgm["text"].strip():
                        ws.append((a, sgm["text"].strip().lower()))
            chunks = [{"at": ws[k][0], "text": " ".join(w for _, w in ws[k:k + 4])} for k in range(0, len(ws), 4)]
        for n_, c in enumerate(chunks):
            end_ = chunks[n_ + 1]["at"] if n_ + 1 < len(chunks) else talk["until"]
            els.append(f'<div id="talk{n_}" class="talk clip" data-zone="1180-1340" data-start="{c["at"]:.3f}" data-duration="{end_-c["at"]:.3f}" data-track-index="{4 + n_ % 2}">{esc(c["text"].lower())}</div>')
            js.append(f'tl.fromTo("#talk{n_}",{{opacity:0,y:10}},{{opacity:1,y:0,duration:0.15}},{c["at"]:.3f});')

    # ---------- hook: chat bubbles ----------
    hook = cfg.get("hook") if tpl == "signature" else None
    if hook:
        b = []
        for i, m in enumerate(hook["messages"]):
            b.append(f'<div class="bub {m["from"]}" id="bub{i}">{esc(m["text"])}</div>')
            js.append(f'tl.fromTo("#bub{i}",{{opacity:0,scale:0.6,y:30}},{{opacity:1,scale:1,y:0,duration:0.35,ease:"back.out(2)"}},{m["at"]});')
        els.append(f'<div id="hook" class="clip" data-start="0" data-duration="{hook["until"]}" data-track-index="4">{"".join(b)}</div>')
        js.append(f'tl.to("#hook",{{opacity:0,y:-40,duration:0.35,ease:"power2.in"}},{hook["until"]-0.4});')

    # ---------- tease + countdown ----------
    tz = cfg.get("tease") if tpl == "signature" else None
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
        end = (lines[i + 1]["start"] - 0.1) if i + 1 < len(lines) else dur - 0.3
        if i + 1 < len(lines) and layouts[i + 1] == "hidden":
            # next line is covered by an fx: hold this card until the fx actually appears
            nxt = lines[i + 1]["words"]
            end = max(end, min((nxt[1]["start"] if len(nxt) > 1 else nxt[0]["start"] + 0.6) - 0.15, end + 1.0))
        if tpl != "signature":
            quiet_card(tpl, i, n, L, start, end, els, js)
            continue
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

    # ---------- fx: extra text moments that act out the lyric ----------
    def when(v):
        """A time: seconds, or "L:W" = line L, word W (sung onset)."""
        if isinstance(v, str) and ":" in v:
            li, wi = (int(x) for x in v.split(":"))
            return lines[li]["words"][wi]["start"]
        return float(v)

    behind = []
    for k, fx in enumerate(cfg.get("fx", [])):
        fid, at, until = f"fx{k}", when(fx["at"]), when(fx["until"])
        trk = 9 + k % 3
        typ = fx["type"]
        if typ == "behind":
            # giant word between the video and the cut-out subject: the head covers part of it
            size = fx.get("size", 260)
            font = {"cond": "'Cond';font-weight:700", "bold": "'Bold';font-weight:900", "script": "'Script'", "serif": "'PlayI'"}[fx.get("font", "cond")]
            pos = f'left:{fx["left"]}px' if "left" in fx else "left:0;right:0;text-align:center"
            behind.append(f'<div id="{fid}" class="behind clip" style="top:{fx["top"]}px;{pos};font-family:{font};font-size:{size}px;color:{fx.get("color", "var(--accent)")}" data-start="{at:.3f}" data-duration="{until-at:.3f}" data-track-index="{trk}">{esc(fx["text"])}</div>')
            anim = fx.get("anim", "rise")
            if anim == "rise":   # rises up from behind the head
                js.append(f'tl.fromTo("#{fid}",{{opacity:0,y:120}},{{opacity:1,y:0,duration:0.55,ease:"power3.out"}},{at:.3f});')
            elif anim == "slam":
                js.append(f'tl.fromTo("#{fid}",{{opacity:0,scale:1.6}},{{opacity:1,scale:1,duration:0.3,ease:"power4.out"}},{at:.3f});')
            else:                # letters fan in
                js.append(f'tl.fromTo("#{fid}",{{opacity:0,scaleX:1.45}},{{opacity:1,scaleX:1,duration:0.7,ease:"power3.out"}},{at:.3f});')
            if until < dur - 0.05:
                js.append(f'tl.to("#{fid}",{{opacity:0,y:-40,duration:0.35,ease:"power2.in"}},{until-0.35:.3f});')
            continue
        if typ == "title":
            rows = []
            for r, ln in enumerate(fx["lines"]):
                icon = DAISY if ln.get("icon") == "daisy" else ""
                rows.append(f'<div class="ttl {ln.get("font", "bold")}" id="{fid}r{r}" style="font-size:{ln.get("size", 72)}px;color:{ln.get("color", "#fff")}">{esc(ln["text"])}{icon}</div>')
                a = when(ln["at"])
                js.append(f'tl.fromTo("#{fid}r{r}",{{opacity:0,y:24,scale:0.92}},{{opacity:1,y:0,scale:1,duration:0.45,ease:"back.out(1.8)"}},{a:.3f});')
                if ln.get("icon") == "daisy":
                    js.append(f'tl.fromTo("#{fid}r{r} .daisy",{{rotation:-90,scale:0}},{{rotation:0,scale:1,duration:0.7,ease:"back.out(2)"}},{a+0.15:.3f});')
                    js.append(f'tl.to("#{fid}r{r} .daisy",{{rotation:40,duration:{until-a-0.4:.3f},ease:"none"}},{a+0.85:.3f});')
            top = fx.get("top", 260)
            els.append(f'<div id="{fid}" class="fxtitle clip" style="top:{top}px" data-zone="{top}-{top+90*len(rows)}" data-start="{at:.3f}" data-duration="{until-at:.3f}" data-track-index="{trk}">{"".join(rows)}</div>')
            js.append(f'tl.to("#{fid}",{{opacity:0,y:-30,duration:0.35,ease:"power2.in"}},{until-0.35:.3f});')
        elif typ == "bubble":
            top = fx.get("top", 1150)
            side = fx.get("from", "me")
            rec = f'<div class="receipt" id="{fid}rc">{esc(fx["receipt"])}</div>' if fx.get("receipt") else ""
            els.append(f'<div id="{fid}" class="fxbub {side} clip" style="top:{top}px" data-zone="{top}-{top+170}" data-start="{at:.3f}" data-duration="{until-at:.3f}" data-track-index="{trk}"><div class="bub {side}">{esc(fx["text"])}</div>{rec}</div>')
            js.append(f'tl.fromTo("#{fid} .bub",{{opacity:0,scale:0.5,y:30}},{{opacity:1,scale:1,y:0,duration:0.35,ease:"back.out(2)"}},{at:.3f});')
            if rec:
                ra = when(fx.get("receipt_at", at + 0.6))
                js.append(f'tl.fromTo("#{fid}rc",{{opacity:0}},{{opacity:1,duration:0.25}},{ra:.3f});')
            js.append(f'tl.to("#{fid}",{{opacity:0,duration:0.3}},{until-0.3:.3f});')
        elif typ == "typing":
            top = fx.get("top", 1150)
            els.append(f'<div id="{fid}" class="fxbub them clip" style="top:{top}px" data-zone="{top}-{top+130}" data-start="{at:.3f}" data-duration="{until-at:.3f}" data-track-index="{trk}"><div class="bub them typing"><i></i><i></i><i></i></div></div>')
            js.append(f'tl.fromTo("#{fid} .bub",{{opacity:0,scale:0.5}},{{opacity:1,scale:1,duration:0.3,ease:"back.out(2)"}},{at:.3f});')
            t0 = at + 0.3
            while t0 < until - 0.5:  # bounce the three dots in turn
                for d in range(3):
                    js.append(f'tl.to("#{fid} i:nth-child({d+1})",{{y:-14,opacity:1,duration:0.18,yoyo:true,repeat:1,ease:"sine.inOut"}},{t0 + d*0.15:.3f});')
                t0 += 0.9
            js.append(f'tl.to("#{fid}",{{opacity:0,duration:0.3}},{until-0.3:.3f});')
        elif typ == "stack":
            rows = []
            for r, it in enumerate(fx["items"]):
                a = when(it["at"])
                rows.append(f'<div class="stk" id="{fid}s{r}" style="font-size:{fx.get("size", 90) + r*fx.get("grow", 30)}px">{esc(it["text"])}</div>')
                js.append(f'tl.fromTo("#{fid}s{r}",{{opacity:0,scale:0.4,rotation:{-6 if r % 2 else 6}}},{{opacity:1,scale:1,rotation:0,duration:0.4,ease:"back.out(2.4)"}},{a-0.05:.3f});')
            top = fx.get("top", 240)
            if until < dur - 0.05:
                js.append(f'tl.to("#{fid}",{{opacity:0,duration:0.3}},{until-0.3:.3f});')
            els.append(f'<div id="{fid}" class="fxstack clip" style="top:{top}px;text-align:{fx.get("align", "center")}" data-zone="{top}-{top+fx.get("height", 420)}" data-zonex="{ {"left": "60-720", "right": "360-1020"}.get(fx.get("align"), "60-1020") }" data-start="{at-0.1:.3f}" data-duration="{until-at+0.1:.3f}" data-track-index="{trk}">{"".join(rows)}</div>')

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
#vid,#sub{{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}}
.behind{{position:absolute;line-height:0.9;letter-spacing:0.02em;white-space:nowrap;text-shadow:0 6px 30px rgba(0,0,0,.25)}}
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
@font-face{{font-family:"Cond";src:url(fonts/Oswald.ttf);font-weight:200 700}}
.cap .ser{{font-size:{st.get("ser_size", 66)}px}} .cap .acc{{font-size:{st.get("acc_size", 104)}px}}
#scrim{{position:absolute;left:0;right:0;top:0;height:{st.get("scrim_height", 760)}px;background:linear-gradient(rgba(0,0,0,{st.get("top_scrim", 0)}),rgba(0,0,0,0));pointer-events:none}}
.fxtitle{{position:absolute;left:70px;right:70px;text-align:center}}
.ttl{{line-height:1.15;text-shadow:0 3px 18px rgba(0,0,0,.6)}}
.ttl.bold{{font-family:"Bold";font-weight:800;letter-spacing:-0.01em}} .ttl.script{{font-family:"Script"}} .ttl.serif{{font-family:"PlayI"}} .ttl.ui{{font-family:"UI";font-weight:600}}
.fxbub{{position:absolute;left:70px;right:70px;display:flex;flex-direction:column;font-family:"UI"}}
.fxbub.me{{align-items:flex-end}} .fxbub.them{{align-items:flex-start}}
.receipt{{font-family:"UI";font-size:28px;color:rgba(255,255,255,.85);margin-top:10px;margin-right:12px;text-shadow:0 1px 6px rgba(0,0,0,.7)}}
.typing{{display:flex;gap:14px;padding:30px 36px}} .typing i{{display:block;width:20px;height:20px;border-radius:50%;background:#cfcfd4;opacity:.55}}
.fxstack{{position:absolute;left:60px;right:60px;text-align:center;font-family:"Script";color:var(--accent);line-height:1.0;text-shadow:0 0 28px rgba(255,200,60,.45),0 3px 14px rgba(0,0,0,.6)}}
.mood{{position:absolute;left:90px;right:90px;text-align:center;font-family:"PlayI";font-size:44px;color:{st.get("mood_color", "#FFE08A")};text-shadow:0 2px 14px rgba(0,0,0,.7)}}
.cap.min{{top:{st.get("cap_top",300)}px;text-align:center;font-family:"Play";font-size:48px;line-height:1.3;color:rgba(255,255,255,.92)}}
.cap.min .a{{font-family:"PlayI";color:var(--accent)}}
.cap.sub{{top:1250px;left:70px;right:250px;text-align:left;font-family:"UI";font-weight:600;font-size:46px;line-height:1.3;text-shadow:0 2px 10px rgba(0,0,0,.85)}}
.talk{{position:absolute;top:1200px;left:90px;right:250px;text-align:center;font-family:"UI";font-weight:600;font-size:56px;line-height:1.2;color:#fff;text-shadow:0 2px 12px rgba(0,0,0,.85)}}
.cap.lofi{{top:600px;left:80px;right:300px;text-align:left}}
.lo-top{{font-family:"Script";font-size:56px;color:#fff;margin-left:6px;text-shadow:0 2px 10px rgba(0,0,0,.6)}}
.lo-big{{font-family:"Cond";font-weight:600;font-size:96px;line-height:1;letter-spacing:.02em;color:var(--accent);text-shadow:0 3px 14px rgba(0,0,0,.55)}}
#box{{position:absolute;inset:0;overflow:hidden}}
{"#box{top:555px;height:810px;bottom:auto} #cam{transform-origin:50% 50%}" if tpl == "lofi" else ""}
</style></head><body>
<div id="root" data-composition-id="main" data-start="0" data-duration="{dur}" data-width="{W}" data-height="{H}">
  <div id="box"><div id="cam"><video id="vid" class="clip" src="clip.mp4" data-start="0" data-duration="{dur}" data-track-index="0" data-has-audio="true"></video>
  {"".join(behind)}
  {'<video id="sub" class="clip" src="subject.webm" muted data-start="0" data-duration="' + str(dur) + '" data-track-index="1"></video>' if cfg.get("cutout") else ""}</div></div>
  {'<div id="scrim"></div>' if st.get("top_scrim") else ''}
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
