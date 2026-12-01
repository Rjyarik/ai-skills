#!/usr/bin/env python3
"""Build a HyperFrames composition (index.html) from plan.json + words.json.

Layer stack (bottom -> top), all inside a 1080x1920 root:
  #cam  (camera: scale / shake / whip all move these together)
    plate video  ->  hero words (behind the person)  ->  fg.webm cutout  ->  body words
  overlays (photos, price, specs, checklist, pin, stamp, CTA, agent card)
  captions (word-timed)
  audio: voice + sfx + optional music

Usage: python3 build.py PROJECT_DIR [--plan plan.json]
Then:  cd PROJECT_DIR && npx hyperframes lint && npx hyperframes preview / render
"""
import argparse
import html
import json
import math
import random
import re
from pathlib import Path

W, H = 1080, 1920

STYLES = {
    # warm Mediterranean: terracotta accent, sand hero word, condensed sans
    "costa": {
        "accent": "#FF6A3D", "hero": "#FFF0D6", "text": "#FFFFFF", "ink": "#1A1410",
        "card": "#FFFFFF", "muted": "#7A6A5C",
        "display": "'Anton', sans-serif",
        "body": "'Inter', sans-serif",
        "fonts": "family=Anton&family=Inter:wght@400;600;800",
        "caption_case": "upper", "glyph": 0.52,
    },
    # premium listings: white serif hero, champagne-gold accent, sentence-case captions
    "luxe": {
        "accent": "#D4B275", "hero": "#FFFFFF", "text": "#FFFFFF", "ink": "#121212",
        "card": "#F7F3EC", "muted": "#8C8577",
        "display": "'Playfair Display', serif",
        "body": "'Inter', sans-serif",
        "fonts": "family=Playfair+Display:ital,wght@0,700;0,900;1,700&family=Inter:wght@400;600;800",
        "caption_case": "sentence", "glyph": 0.62,
    },
    # high-energy investor / new-build content: electric mint accent, heavy grotesk
    "pulse": {
        "accent": "#2EF0B0", "hero": "#2EF0B0", "text": "#FFFFFF", "ink": "#0B0F14",
        "card": "#FFFFFF", "muted": "#5B6470",
        "display": "'Archivo Black', sans-serif",
        "body": "'Inter', sans-serif",
        "fonts": "family=Archivo+Black&family=Inter:wght@400;600;800",
        "caption_case": "upper", "glyph": 0.88,
    },
}

SFX_DEFAULTS = {
    "hero_word": "whoosh", "keyword": "pop", "photo": "swipe", "photo_stack": "swipe",
    "price": "tick", "specs": "pop", "checklist": "tick", "map_pin": "thud",
    "stamp": "thud", "cta": "ding", "agent_card": "swipe",
}


def esc(s):
    return html.escape(str(s), quote=True)


def f3(x):
    return f"{x:.3f}"


class Tracks:
    """Give every timed element a track index with no overlap on that track."""

    def __init__(self):
        self.busy = {}

    def take(self, base, start, end):
        t = base
        while any(not (end <= s or start >= e) for s, e in self.busy.get(t, [])):
            t += 1
        self.busy.setdefault(t, []).append((start, end))
        return t


def fit_font(text, width, max_px, ratio):
    n = max(1, len(text))
    return int(min(max_px, width / (n * ratio)))


def case(text, mode):
    if mode == "upper":
        return text.upper()
    return text


def chunk_words(words, max_words=3, max_span=1.3, gap=0.35):
    chunks, cur = [], []
    for i, w in enumerate(words):
        if cur and (len(cur) >= max_words or w["end"] - cur[0]["start"] > max_span
                    or w["start"] - cur[-1]["end"] > gap):
            chunks.append(cur)
            cur = []
        cur.append(w)
        if re.search(r"[.!?,;:]$", w["w"]):
            chunks.append(cur)
            cur = []
    if cur:
        chunks.append(cur)
    return chunks


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project")
    ap.add_argument("--plan", default="plan.json")
    a = ap.parse_args()

    proj = Path(a.project)
    plan = json.loads((proj / a.plan).read_text())
    words = []
    if (proj / "words.json").exists():
        words = json.loads((proj / "words.json").read_text())
    focus = {"face": {"x": 0.5, "y": 0.3, "h": 0.1}, "chest": {"x": 0.5, "y": 0.52}}
    if (proj / "focus.json").exists():
        focus = json.loads((proj / "focus.json").read_text())
    focus.update(plan.get("focus", {}))

    D = float(plan["duration"])
    st = dict(STYLES[plan.get("style", "costa")])
    st.update(plan.get("style_overrides", {}))
    brand = plan.get("brand", {})
    has_fg = bool(plan.get("foreground")) and (proj / plan["foreground"]).exists()
    tracks = Tracks()
    rnd = random.Random(plan.get("seed", 11))

    body = []      # html inside root
    cam_html = []  # html inside camera rig
    js = []        # gsap timeline lines
    sfx = []       # (name, at, volume)

    fx_px, fy_px = focus["face"]["x"] * W, focus["face"]["y"] * H
    chest_y = focus["chest"]["y"] * H

    # ---------- plate + cutout ----------
    cam_html.append(
        f'<video id="plate" class="clip" data-start="0" data-duration="{f3(D)}" '
        f'data-track-index="0" src="{esc(plan.get("video", "assets/clip.mp4"))}" muted playsinline></video>')
    if has_fg:
        cam_html.append(
            f'<video id="fg" class="clip" data-start="0" data-duration="{f3(D)}" '
            f'data-track-index="2" src="{esc(plan["foreground"])}" muted playsinline></video>')

    hero_windows = []
    beats = sorted(plan.get("beats", []), key=lambda b: b["start"])
    for n, b in enumerate(beats):
        t0, t1 = float(b["start"]), float(b["end"])
        dur = max(0.2, t1 - t0)
        typ = b["type"]
        eid = f"b{n}"
        if b.get("sfx", True) and typ in SFX_DEFAULTS:
            sfx.append((b.get("sfx_name", SFX_DEFAULTS[typ]), t0, b.get("sfx_volume", 0.55)))

        if typ == "hero_word":
            hero_windows.append((t0, t1))
            text = case(b["word"], "upper" if st["caption_case"] == "upper" else "none")
            size = fit_font(text, W * 0.94, 520, float(st.get("glyph", 0.7)))
            y = b.get("y", max(0.08, focus["face"]["y"] - 0.07)) * H
            outline = b.get("outline", False)
            color = b.get("color", st["hero"])
            fill = "transparent" if outline else color
            stroke = f"-webkit-text-stroke:6px {color};" if outline else ""
            letters = "".join(f'<span class="ch">{esc(c) if c != " " else "&nbsp;"}</span>'
                              for c in text)
            layer = "cam" if has_fg else "body"
            el = (f'<div id="{eid}" class="clip hero" data-start="{f3(t0)}" data-duration="{f3(dur)}" '
                  f'data-track-index="{tracks.take(1, t0, t1)}" '
                  f'style="top:{y - size * 0.55:.0f}px;font-size:{size}px;color:{fill};{stroke}">'
                  f'{letters}</div>')
            (cam_html if layer == "cam" else body).append(el)
            js.append(f'tl.fromTo("#{eid} .ch",{{yPercent:110,scaleY:1.6,opacity:0}},'
                      f'{{yPercent:0,scaleY:1,opacity:1,duration:0.42,ease:"expo.out",stagger:0.035}},{f3(t0)});')
            js.append(f'tl.to("#{eid}",{{scale:1.06,duration:{f3(dur)},ease:"none"}},{f3(t0)});')
            js.append(f'tl.to("#{eid} .ch",{{yPercent:-60,opacity:0,duration:0.22,ease:"power2.in",stagger:0.015}},'
                      f'{f3(max(t0 + 0.45, t1 - 0.25))});')
            if b.get("sub"):
                sub = esc(b["sub"])
                cam_or_body = cam_html if layer == "cam" else body
                cam_or_body.append(
                    f'<div id="{eid}s" class="clip hero-sub" data-start="{f3(t0)}" data-duration="{f3(dur)}" '
                    f'data-track-index="{tracks.take(1, t0, t1)}" style="top:{y + size * 0.42:.0f}px">{sub}</div>')
                js.append(f'tl.fromTo("#{eid}s",{{x:-260,opacity:0}},{{x:0,opacity:1,duration:0.45,ease:"power3.out"}},{f3(t0 + 0.2)});')

        elif typ == "keyword":
            text = case(b["text"], st["caption_case"] if st["caption_case"] == "upper" else "none")
            anchor = b.get("anchor", "chest")
            y = chest_y if anchor == "chest" else b.get("y", 0.6) * H
            size = fit_font(text, W * 0.8, 170, float(st.get("glyph", 0.7)))
            outline = b.get("outline", True)
            style = (f"-webkit-text-stroke:4px {st['text']};color:transparent;" if outline
                     else f"color:{st['text']};")
            el = (f'<div id="{eid}" class="clip kw" data-start="{f3(t0)}" data-duration="{f3(dur)}" '
                  f'data-track-index="{tracks.take(3, t0, t1)}" '
                  f'style="top:{y - size / 2:.0f}px;left:0;width:{W}px;font-size:{size}px;{style}">{esc(text)}</div>')
            cam_html.append(el)
            js.append(f'tl.fromTo("#{eid}",{{scale:2.2,opacity:0,filter:"blur(12px)"}},'
                      f'{{scale:1,opacity:1,filter:"blur(0px)",duration:0.28,ease:"back.out(2)"}},{f3(t0)});')
            if outline:
                js.append(f'tl.to("#{eid}",{{color:"{st["accent"]}",webkitTextStrokeColor:"{st["accent"]}",'
                          f'duration:0.08,repeat:3,yoyo:true}},{f3(t0 + 0.3)});')
            js.append(f'tl.to("#{eid}",{{opacity:0,scale:0.9,duration:0.18}},{f3(max(t0 + 0.4, t1 - 0.18))});')

        elif typ in ("photo", "photo_stack"):
            srcs = b.get("srcs") or [b["src"]]
            slot = b.get("slot", "top")
            if slot == "top":
                w, h, x, y = W * 0.8, W * 0.8 * 0.75, W * 0.1, H * 0.07
            elif slot in ("left", "right"):
                w, h = W * 0.46, W * 0.46 * 1.25
                x = W * 0.04 if slot == "left" else W * 0.5
                y = H * 0.14
            else:  # bottom
                w, h, x, y = W * 0.8, W * 0.8 * 0.75, W * 0.1, H * 0.56
            per = dur / len(srcs)
            for i, src in enumerate(srcs):
                pid = f"{eid}p{i}"
                s0 = t0 + per * i if typ == "photo_stack" else t0
                s1 = t1
                rot = rnd.uniform(-4, 4) if typ == "photo_stack" else b.get("rotate", -2)
                cap = b.get("captions", [None] * len(srcs))[i] if b.get("captions") else (
                    b.get("caption") if i == 0 else None)
                cap_html = f'<div class="pcap">{esc(cap)}</div>' if cap else ""
                body.append(
                    f'<div id="{pid}" class="clip photo" data-start="{f3(s0)}" data-duration="{f3(s1 - s0)}" '
                    f'data-track-index="{tracks.take(4, s0, s1)}" '
                    f'style="left:{x:.0f}px;top:{y:.0f}px;width:{w:.0f}px;height:{h:.0f}px;'
                    f'transform:rotate({rot:.1f}deg)"><div class="pin"><img src="{esc(src)}"></div>{cap_html}</div>')
                frm = b.get("from", "right" if i % 2 == 0 else "left")
                dx = {"right": W, "left": -W, "top": 0, "bottom": 0}[frm]
                dy = {"top": -H * 0.5, "bottom": H * 0.5}.get(frm, 0)
                js.append(f'tl.fromTo("#{pid}",{{x:{dx:.0f},y:{dy:.0f},rotation:{rot * 4:.1f}}},'
                          f'{{x:0,y:0,rotation:{rot:.1f},duration:0.45,ease:"power4.out"}},{f3(s0)});')
                js.append(f'tl.fromTo("#{pid} img",{{scale:1.12}},{{scale:1,duration:{f3(s1 - s0)},ease:"none"}},{f3(s0)});')
                js.append(f'tl.to("#{pid}",{{y:-H_OUT,opacity:0,duration:0.25,ease:"power2.in"}},{f3(max(s0 + 0.5, s1 - 0.25))});'
                          .replace("H_OUT", str(int(H * 0.15))))

        elif typ == "price":
            val = float(b["value"])
            cur = b.get("currency", "€")
            label = b.get("label", "")
            y = b.get("y", 0.12) * H
            digits = len(f"{val:,.0f}") + len(cur)
            psize = fit_font("x" * digits, W - 120, 190, float(st.get("glyph", 0.7)))
            body.append(
                f'<div id="{eid}" class="clip price" data-start="{f3(t0)}" data-duration="{f3(dur)}" '
                f'data-track-index="{tracks.take(4, t0, t1)}" style="top:{y:.0f}px">'
                f'<div class="plabel">{esc(label)}</div><div class="pval" style="font-size:{psize}px"><span id="{eid}v">0</span>'
                f'<span class="pcur">{esc(cur)}</span></div></div>')
            js.append(f'tl.fromTo("#{eid}",{{x:-W,skewX:-12}},{{x:0,skewX:0,duration:0.4,ease:"power4.out"}},{f3(t0)});'
                      .replace("-W", str(-W)))
            js.append(f'(function(){{const o={{v:{b.get("from", val * 0.6):.0f}}},el=document.getElementById("{eid}v");'
                      f'el.textContent=fmt(o.v);tl.to(o,{{v:{val:.0f},duration:{f3(min(1.2, dur * 0.6))},ease:"power3.out",'
                      f'onUpdate:()=>{{el.textContent=fmt(o.v)}}}},{f3(t0 + 0.1)});}})();')
            js.append(f'tl.to("#{eid}",{{x:{W},duration:0.25,ease:"power2.in"}},{f3(max(t0 + 0.6, t1 - 0.25))});')

        elif typ == "specs":
            items = b["items"]
            y = b.get("y", 0.70) * H
            chips = "".join(f'<div class="chip">{esc(it)}</div>' for it in items)
            body.append(
                f'<div id="{eid}" class="clip specs" data-start="{f3(t0)}" data-duration="{f3(dur)}" '
                f'data-track-index="{tracks.take(4, t0, t1)}" style="top:{y:.0f}px">{chips}</div>')
            js.append(f'tl.fromTo("#{eid} .chip",{{y:80,opacity:0,scale:0.6}},'
                      f'{{y:0,opacity:1,scale:1,duration:0.3,ease:"back.out(2.2)",stagger:{f3(min(0.25, dur / (len(items) + 2)))}}},{f3(t0)});')
            js.append(f'tl.to("#{eid} .chip",{{y:-40,opacity:0,duration:0.2,stagger:0.04}},{f3(max(t0 + 0.6, t1 - 0.25))});')

        elif typ == "checklist":
            items = b["items"]
            y = b.get("y", 0.08) * H
            rows = "".join(f'<div class="row"><span class="box"><span class="tick">✓</span></span>{esc(it)}</div>'
                           for it in items)
            title = f'<div class="ctitle">{esc(b["title"])}</div>' if b.get("title") else ""
            body.append(
                f'<div id="{eid}" class="clip check" data-start="{f3(t0)}" data-duration="{f3(dur)}" '
                f'data-track-index="{tracks.take(4, t0, t1)}" style="top:{y:.0f}px">{title}{rows}</div>')
            js.append(f'tl.fromTo("#{eid}",{{scale:0.8,opacity:0}},{{scale:1,opacity:1,duration:0.3,ease:"back.out(1.8)"}},{f3(t0)});')
            step = (dur - 0.6) / max(1, len(items))
            times = b.get("at") or [t0 + 0.25 + step * i for i in range(len(items))]
            for i, ti in enumerate(times):
                js.append(f'tl.fromTo("#{eid} .row:nth-of-type({i + 1 + (1 if title else 0)})",{{x:-60,opacity:0}},'
                          f'{{x:0,opacity:1,duration:0.22,ease:"power3.out"}},{f3(ti)});')
                js.append(f'tl.fromTo("#{eid} .row:nth-of-type({i + 1 + (1 if title else 0)}) .tick",{{scale:0}},'
                          f'{{scale:1,duration:0.25,ease:"back.out(3)"}},{f3(ti + 0.12)});')
                sfx.append(("tick", ti + 0.12, 0.45))
            js.append(f'tl.to("#{eid}",{{opacity:0,y:-60,duration:0.22}},{f3(max(t0 + 0.6, t1 - 0.22))});')

        elif typ == "map_pin":
            y = b.get("y", 0.16) * H
            body.append(
                f'<div id="{eid}" class="clip mpin" data-start="{f3(t0)}" data-duration="{f3(dur)}" '
                f'data-track-index="{tracks.take(4, t0, t1)}" style="top:{y:.0f}px">'
                f'<svg class="pinsvg" viewBox="0 0 48 64" width="96" height="128"><path d="M24 2C12 2 3 11 3 23c0 16 21 39 21 39s21-23 21-39C45 11 36 2 24 2z" '
                f'fill="{st["accent"]}"/><circle cx="24" cy="23" r="8" fill="#fff"/></svg>'
                f'<div class="mlabel">{esc(b["label"])}</div>'
                + (f'<div class="msub">{esc(b["sub"])}</div>' if b.get("sub") else "") + '</div>')
            js.append(f'tl.fromTo("#{eid} .pinsvg",{{y:-500}},{{y:0,duration:0.55,ease:"bounce.out"}},{f3(t0)});')
            js.append(f'tl.fromTo("#{eid} .mlabel, #{eid} .msub",{{opacity:0,y:30}},{{opacity:1,y:0,duration:0.3,stagger:0.08}},{f3(t0 + 0.35)});')
            js.append(f'tl.to("#{eid}",{{opacity:0,scale:0.8,duration:0.22}},{f3(max(t0 + 0.7, t1 - 0.22))});')
            if b.get("sfx", True):
                sfx[-1] = (sfx[-1][0], t0 + 0.4, sfx[-1][2])

        elif typ == "stamp":
            text = b["text"].upper()
            y = b.get("y", 0.18) * H
            body.append(
                f'<div id="{eid}" class="clip stamp" data-start="{f3(t0)}" data-duration="{f3(dur)}" '
                f'data-track-index="{tracks.take(4, t0, t1)}" style="top:{y:.0f}px">{esc(text)}</div>')
            js.append(f'tl.fromTo("#{eid}",{{scale:3,opacity:0,rotation:-24}},'
                      f'{{scale:1,opacity:1,rotation:-10,duration:0.22,ease:"power4.in"}},{f3(t0)});')
            js.append(f'tl.to("#{eid}",{{opacity:0,duration:0.2}},{f3(max(t0 + 0.5, t1 - 0.2))});')
            plan.setdefault("camera", []).append({"move": "shake", "at": t0 + 0.22, "strength": "medium",
                                                  "duration": 0.25})

        elif typ == "cta":
            y = b.get("y", 0.66) * H
            body.append(
                f'<div id="{eid}" class="clip cta" data-start="{f3(t0)}" data-duration="{f3(dur)}" '
                f'data-track-index="{tracks.take(4, t0, t1)}" style="top:{y:.0f}px">'
                f'<div class="bubble"><span class="dots"><i></i><i></i><i></i></span>'
                f'<span class="ctext">{esc(b.get("message", ""))}</span></div>'
                f'<div class="cbtn">{esc(b["text"])}</div></div>')
            js.append(f'tl.fromTo("#{eid} .bubble",{{scale:0,transformOrigin:"0% 100%"}},{{scale:1,duration:0.3,ease:"back.out(2)"}},{f3(t0)});')
            js.append(f'tl.fromTo("#{eid} .dots i",{{y:0}},{{y:-10,duration:0.15,yoyo:true,repeat:3,stagger:0.08}},{f3(t0 + 0.2)});')
            js.append(f'tl.set("#{eid} .dots",{{display:"none"}},{f3(t0 + 0.85)});')
            js.append(f'tl.fromTo("#{eid} .ctext",{{opacity:0}},{{opacity:1,duration:0.15}},{f3(t0 + 0.85)});')
            js.append(f'tl.fromTo("#{eid} .cbtn",{{y:120,opacity:0}},{{y:0,opacity:1,duration:0.35,ease:"back.out(1.6)"}},{f3(t0 + 1.0)});')
            js.append(f'tl.to("#{eid} .cbtn",{{scale:0.92,duration:0.09,yoyo:true,repeat:1}},{f3(t0 + 1.55)});')
            if not b.get("message"):
                js.append(f'tl.set("#{eid} .bubble",{{display:"none"}},0);')

        elif typ == "agent_card":
            name = b.get("name", brand.get("agent", ""))
            line2 = b.get("line2", brand.get("phone", ""))
            logo = b.get("logo", brand.get("logo"))
            y = b.get("y", 0.80) * H
            logo_html = f'<img class="alogo" src="{esc(logo)}">' if logo else ""
            body.append(
                f'<div id="{eid}" class="clip agent" data-start="{f3(t0)}" data-duration="{f3(dur)}" '
                f'data-track-index="{tracks.take(4, t0, t1)}" style="top:{y:.0f}px">{logo_html}'
                f'<div><div class="aname">{esc(name)}</div><div class="aline">{esc(line2)}</div></div></div>')
            js.append(f'tl.fromTo("#{eid}",{{x:-W}},{{x:0,duration:0.45,ease:"power4.out"}},{f3(t0)});'
                      .replace("-W", str(-W)))
            js.append(f'tl.to("#{eid}",{{x:{W},duration:0.3,ease:"power2.in"}},{f3(max(t0 + 0.6, t1 - 0.3))});')

        else:
            raise SystemExit(f"unknown beat type: {typ}")

    # ---------- captions ----------
    cap_cfg = plan.get("captions", {"mode": "karaoke"})
    if words and cap_cfg.get("mode", "karaoke") != "off":
        hide = cap_cfg.get("hide_during", ["hero_word", "cta"])
        skip = [(float(b["start"]), float(b["end"])) for b in beats if b["type"] in hide]
        cy = cap_cfg.get("y", 0.80) * H
        chunks = chunk_words(words, cap_cfg.get("max_words", 3))
        for ci, ch in enumerate(chunks):
            s0 = ch[0]["start"]
            s1 = chunks[ci + 1][0]["start"] if ci + 1 < len(chunks) else min(D, ch[-1]["end"] + 0.4)
            s1 = min(s1, ch[-1]["end"] + 0.6)
            if any(s0 < e and s1 > s for s, e in skip):
                continue
            cid = f"c{ci}"
            spans = "".join(
                f'<span class="w" id="{cid}w{j}">{esc(case(re.sub(r"[.,;:]$", "", w["w"]), st["caption_case"]))}</span> '
                for j, w in enumerate(ch))
            body.append(
                f'<div id="{cid}" class="clip cap" data-start="{f3(s0)}" data-duration="{f3(max(0.1, s1 - s0))}" '
                f'data-track-index="{tracks.take(6, s0, s1)}" style="top:{cy:.0f}px">{spans}</div>')
            js.append(f'tl.fromTo("#{cid}",{{y:40,opacity:0,scale:0.9}},{{y:0,opacity:1,scale:1,duration:0.14,ease:"back.out(2)"}},{f3(s0)});')
            if cap_cfg.get("mode", "karaoke") == "karaoke":
                for j, w in enumerate(ch):
                    js.append(f'tl.to("#{cid}w{j}",{{color:"{st["accent"]}",scale:1.12,duration:0.06}},{f3(w["start"])});')
                    js.append(f'tl.to("#{cid}w{j}",{{color:"{st["text"]}",scale:1,duration:0.08}},{f3(max(w["start"] + 0.07, w["end"]))});')

    # ---------- camera ----------
    base = float(plan.get("camera_base_scale", 1.06))
    js.append(f'tl.set("#cam",{{scale:{base}}},0);')
    scale = base
    for c in sorted(plan.get("camera", []), key=lambda c: c.get("start", c.get("at", 0))):
        mv = c["move"]
        if mv in ("push_in", "pull_out"):
            amt = c.get("amount", 1.18 if mv == "push_in" else base)
            js.append(f'tl.to("#cam",{{scale:{amt},duration:{f3(c["end"] - c["start"])},ease:"sine.inOut"}},{f3(c["start"])});')
            scale = amt
        elif mv == "punch":
            amt = scale * c.get("amount", 1.22)
            hold = c.get("hold", 0.6)
            js.append(f'tl.to("#cam",{{scale:{amt:.3f},duration:0.12,ease:"power4.out"}},{f3(c["at"])});')
            js.append(f'tl.to("#cam",{{scale:{scale:.3f},duration:0.3,ease:"power2.inOut"}},{f3(c["at"] + hold)});')
        elif mv == "shake":
            amp = {"light": 6, "medium": 14, "heavy": 28}[c.get("strength", "medium")]
            d = c.get("duration", 0.3)
            steps = max(3, int(d * 30))
            pts = []
            for k in range(steps):
                fall = 1 - k / steps
                pts.append(f'{{x:{rnd.uniform(-amp, amp) * fall:.1f},y:{rnd.uniform(-amp, amp) * fall:.1f},'
                           f'rotation:{rnd.uniform(-0.8, 0.8) * fall:.2f}}}')
            pts.append("{x:0,y:0,rotation:0}")
            js.append(f'tl.to("#jolt",{{keyframes:[{",".join(pts)}],duration:{f3(d)},ease:"none"}},{f3(c["at"])});')
        elif mv == "whip":
            d = c.get("duration", 0.28)
            dirn = -1 if c.get("direction", "left") == "left" else 1
            js.append(f'tl.fromTo("#whip",{{x:{dirn * -W * 0.35:.0f},filter:"blur(24px)"}},'
                      f'{{x:0,filter:"blur(0px)",duration:{f3(d)},ease:"expo.out",immediateRender:false}},{f3(c["at"])});')
            sfx.append(("whoosh", max(0, c["at"] - 0.1), 0.5))
        else:
            raise SystemExit(f"unknown camera move: {mv}")

    # ---------- audio ----------
    audio = [f'<audio id="voice" class="clip" data-start="0" data-duration="{f3(D)}" data-track-index="{tracks.take(20, 0, D)}" '
             f'src="{esc(plan.get("voice", "assets/voice.wav"))}" data-volume="1"></audio>']
    if plan.get("music"):
        m = plan["music"]
        audio.append(f'<audio id="music" class="clip" data-start="0" data-duration="{f3(D)}" '
                     f'data-track-index="{tracks.take(20, 0, D)}" src="{esc(m["src"])}" data-volume="{m.get("volume", 0.12)}"></audio>')
    if plan.get("sfx_enabled", True):
        for k, (name, at, vol) in enumerate(sorted(sfx + [(s["name"], s["at"], s.get("volume", 0.5))
                                                          for s in plan.get("sfx", [])], key=lambda x: x[1])):
            src = f"assets/sfx/{name}.wav"
            if not (proj / src).exists():
                continue
            at = max(0.0, min(at, D - 0.1))
            d = min(1.2, D - at)
            audio.append(f'<audio id="sfx{k}" class="clip" data-start="{f3(at)}" data-duration="{f3(d)}" '
                         f'data-track-index="{tracks.take(21, at, at + d)}" src="{src}" data-volume="{vol}"></audio>')

    js.append(f"tl.set({{}},{{}},{f3(D)});")

    # Prefer a local copy (offline / locked-down renders), else the CDN.
    gsap_src = ("assets/gsap.min.js" if (proj / "assets" / "gsap.min.js").exists()
                else "https://cdn.jsdelivr.net/npm/gsap@3/dist/gsap.min.js")

    css = CSS_TEMPLATE
    for k, v in st.items():
        css = css.replace("{{" + k + "}}", str(v))
    css = css.replace("{{fx}}", f"{fx_px:.0f}").replace("{{fy}}", f"{fy_px:.0f}")

    page = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?{st['fonts']}&display=block">
<style>{css}</style></head>
<body>
<div id="root" data-composition-id="reel" data-start="0" data-duration="{f3(D)}" data-width="{W}" data-height="{H}">
  <div id="cam"><div id="jolt"><div id="whip">
    {chr(10).join('    ' + h for h in cam_html)}
  </div></div></div>
{chr(10).join('  ' + h for h in body)}
{chr(10).join('  ' + h for h in audio)}
</div>
<script src="{gsap_src}"></script>
<script>
const fmtr = new Intl.NumberFormat("{plan.get('locale', 'es-ES')}", {{maximumFractionDigits:0}});
const fmt = v => fmtr.format(Math.round(v));
const tl = gsap.timeline({{paused:true}});
{chr(10).join(js)}
window.__timelines = window.__timelines || {{}};
window.__timelines["reel"] = tl;
</script>
</body></html>
"""
    (proj / "index.html").write_text(page)
    n_caps = sum(1 for h in body if 'class="clip cap"' in h)
    print(f"wrote {proj / 'index.html'}  beats={len(beats)} captions={n_caps} "
          f"audio_clips={len(audio)} cutout={'yes' if has_fg else 'no'}")


CSS_TEMPLATE = """
*{margin:0;padding:0;box-sizing:border-box}
html,body{width:1080px;height:1920px;overflow:hidden;background:#000}
#root{position:relative;width:1080px;height:1920px;overflow:hidden;font-family:{{body}}}
#cam{position:absolute;inset:0;transform-origin:{{fx}}px {{fy}}px}
#jolt,#whip{position:absolute;inset:0}
#plate,#fg{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}
#plate{z-index:0}
.hero{position:absolute;left:0;width:1080px;text-align:center;font-family:{{display}};line-height:0.9;
  z-index:1;white-space:nowrap;letter-spacing:-0.01em;text-shadow:0 10px 40px rgba(0,0,0,.18)}
.hero .ch{display:inline-block}
.hero-sub{position:absolute;left:0;width:1080px;text-align:center;z-index:1;font-family:{{body}};font-weight:600;
  font-size:54px;letter-spacing:.32em;text-transform:uppercase;color:{{text}}}
#fg{z-index:2}
.kw{position:absolute;text-align:center;z-index:3;font-family:{{display}};line-height:1;white-space:nowrap}
.photo{position:absolute;z-index:10;background:#fff;padding:14px 14px 0;border-radius:22px;
  box-shadow:0 30px 60px rgba(0,0,0,.35)}
.photo .pin{width:100%;height:calc(100% - 14px);overflow:hidden;border-radius:12px}
.photo img{width:100%;height:100%;object-fit:cover;display:block}
.photo .pcap{position:absolute;left:28px;bottom:-26px;background:{{accent}};color:{{ink}};font-weight:800;
  font-size:38px;padding:10px 22px;border-radius:999px}
.price{position:absolute;left:60px;z-index:11;color:{{text}}}
.plabel{font-weight:600;font-size:40px;letter-spacing:.18em;text-transform:uppercase;opacity:.9}
.pval{font-family:{{display}};font-size:190px;line-height:1;color:{{accent}};text-shadow:0 8px 30px rgba(0,0,0,.35)}
.pcur{font-size:.65em;margin-left:12px}
.specs{position:absolute;left:0;width:1080px;display:flex;justify-content:center;gap:22px;z-index:11;flex-wrap:wrap;padding:0 40px}
.chip{background:{{card}};color:{{ink}};font-weight:800;font-size:50px;padding:18px 34px;border-radius:999px;
  box-shadow:0 14px 30px rgba(0,0,0,.25)}
.check{position:absolute;left:90px;width:900px;z-index:11;background:{{card}};color:{{ink}};border-radius:34px;
  padding:40px 46px;box-shadow:0 30px 60px rgba(0,0,0,.35)}
.ctitle{font-family:{{display}};font-size:64px;margin-bottom:18px}
.row{display:flex;align-items:center;gap:26px;font-size:52px;font-weight:600;padding:12px 0}
.box{width:62px;height:62px;border-radius:16px;border:5px solid {{accent}};display:flex;align-items:center;
  justify-content:center;flex:none}
.tick{display:inline-block;color:{{accent}};font-size:46px;font-weight:800}
.mpin{position:absolute;left:0;width:1080px;text-align:center;z-index:11;color:{{text}}}
.pinsvg{filter:drop-shadow(0 10px 18px rgba(0,0,0,.4))}
.mlabel{font-family:{{display}};font-size:96px;line-height:1;text-shadow:0 6px 24px rgba(0,0,0,.5)}
.msub{font-size:44px;font-weight:600;opacity:.9;margin-top:10px}
.stamp{position:absolute;left:0;right:0;margin:auto;width:fit-content;z-index:12;font-family:{{display}};
  font-size:150px;color:{{accent}};border:12px solid {{accent}};border-radius:24px;padding:10px 40px;
  background:rgba(0,0,0,.08)}
.cta{position:absolute;left:70px;width:940px;z-index:12}
.bubble{display:inline-flex;align-items:center;background:{{card}};color:{{ink}};font-size:46px;font-weight:600;
  padding:26px 36px;border-radius:40px 40px 40px 8px;box-shadow:0 18px 40px rgba(0,0,0,.3);max-width:860px}
.dots{display:inline-flex;gap:10px}.dots i{width:16px;height:16px;border-radius:50%;background:{{muted}};display:block}
.ctext{opacity:0}
.cbtn{margin-top:26px;display:inline-block;background:{{accent}};color:{{ink}};font-weight:800;font-size:58px;
  padding:28px 56px;border-radius:999px;box-shadow:0 18px 40px rgba(0,0,0,.35)}
.agent{position:absolute;left:60px;z-index:12;display:flex;align-items:center;gap:26px;background:{{card}};
  color:{{ink}};padding:22px 40px 22px 22px;border-radius:999px;box-shadow:0 18px 40px rgba(0,0,0,.3)}
.alogo{width:96px;height:96px;border-radius:50%;object-fit:cover}
.aname{font-weight:800;font-size:46px}.aline{font-size:36px;color:{{muted}}}
.cap{position:absolute;left:40px;width:1000px;text-align:center;z-index:20;font-family:{{display}};font-size:96px;
  line-height:1.05;color:{{text}};text-shadow:0 0 2px #000,0 6px 22px rgba(0,0,0,.65)}
.cap .w{display:inline-block;margin:0 .1em}
"""

if __name__ == "__main__":
    main()
