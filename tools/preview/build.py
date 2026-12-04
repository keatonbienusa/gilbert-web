#!/usr/bin/env python3
"""Build preview sites from clients/<slug>/site.json.

Every site shares the reference design's structure, motion and scroll effects (clients/rene-home-cleaning,
clients/legacy-steamers) and gets its own fonts, palette, faded background, hero frame and content from site.json.
Images are embedded as data URIs, so each index.html is one self-contained file.

  python3 tools/preview/build.py                       # rebuild every client that has a site.json
  python3 tools/preview/build.py ro-and-co-cleaning    # rebuild one

Image references inside any string in site.json:
  {{img:src/photos/p2.jpg|1000}}  a photo in the client folder, resized to 1000px wide (JPEG)
  {{png:src/logo.png}}            a PNG in the client folder, embedded as-is (logos)
  {{bg:bedroom-skylights.jpg}}    a CC0 background from tools/preview/backgrounds (see CREDITS.md)
See tools/preview/README.md for the whole workflow.
"""
import base64, io, json, re, sys
from pathlib import Path
from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent / "clients"
BACKGROUNDS = HERE / "backgrounds"


def uri(path, w, q=74):
    im = Image.open(path).convert("RGB")
    if im.width > w:
        im = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
    b = io.BytesIO()
    im.save(b, "JPEG", quality=q, optimize=True, progressive=True)
    return "data:image/jpeg;base64," + base64.b64encode(b.getvalue()).decode()


def png_uri(path):
    return "data:image/png;base64," + base64.b64encode(Path(path).read_bytes()).decode()


TOKEN = re.compile(r"\{\{(img|png|bg):([^|}]+)(?:\|(\d+))?\}\}")


def resolve(value, base, cache):
    """Replace image references in every string of the config with data URIs."""
    if isinstance(value, str):
        def sub(m):
            kind, path, w = m.group(1), m.group(2), m.group(3)
            key = m.group(0)
            if key not in cache:
                if kind == "img":
                    cache[key] = uri(base / path, int(w or 900))
                elif kind == "png":
                    cache[key] = png_uri(base / path)
                else:
                    cache[key] = uri(BACKGROUNDS / path, int(w or 1024), 70)
            return cache[key]
        return TOKEN.sub(sub, value)
    if isinstance(value, list):
        return [resolve(v, base, cache) for v in value]
    if isinstance(value, dict):
        return {k: resolve(v, base, cache) for k, v in value.items()}
    return value


ICO = {
 "home": '<path d="M3 11l9-7 9 7v9a1 1 0 0 1-1 1h-5v-6H9v6H4a1 1 0 0 1-1-1z"/>',
 "spark": '<path d="M12 3l2.2 5.8L20 11l-5.8 2.2L12 19l-2.2-5.8L4 11l5.8-2.2z"/>',
 "box": '<path d="M3 7l9-4 9 4v10l-9 4-9-4z"/><path d="M3 7l9 4 9-4M12 11v10"/>',
 "key": '<circle cx="8" cy="15" r="4"/><path d="M11 12l9-9M17 6l3 3"/>',
 "office": '<rect x="4" y="3" width="16" height="18" rx="1"/><path d="M8 7h2M14 7h2M8 11h2M14 11h2M8 15h2M14 15h2M11 21v-3h2v3"/>',
 "hammer": '<path d="M14 6l4 4M3 21l9-9M12 4l6 6-3 3-6-6z"/>',
 "sign": '<path d="M5 21V4M5 5h13l-2 4 2 4H5"/>',
 "cal": '<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M3 10h18M8 3v4M16 3v4M8 14h3"/>',
 "sun": '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/>',
 "chat": '<path d="M4 5h16v11H9l-5 4z"/><path d="M8 9h8M8 12h5"/>',
 "drop": '<path d="M12 3s6 6.5 6 11a6 6 0 0 1-12 0c0-4.5 6-11 6-11z"/>',
 "brush": '<path d="M14 4l6 6-7 7-6-6z"/><path d="M7 11l-3 3a3 3 0 0 0 4 4l3-3"/>',
 "ladder": '<path d="M7 3l-2 18M17 3l2 18M6.5 8h11M6 13h12M5.5 18h13"/>',
 "grid": '<rect x="3" y="3" width="18" height="18" rx="1.5"/><path d="M9 3v18M15 3v18M3 9h18M3 15h18"/>',
 "users": '<circle cx="9" cy="8" r="3.2"/><path d="M3 20c0-3.3 2.7-6 6-6s6 2.7 6 6"/><circle cx="17" cy="9" r="2.5"/><path d="M15.5 14.2A5 5 0 0 1 21 19"/>',
 "smile": '<circle cx="12" cy="12" r="9"/><path d="M8.5 14.5a4.5 4.5 0 0 0 7 0M9 9.5h.01M15 9.5h.01"/>',
 "apt": '<rect x="5" y="3" width="14" height="18" rx="1"/><path d="M9 7h1M14 7h1M9 11h1M14 11h1M9 15h1M14 15h1"/>',
 "check": '<path d="M5 12l5 5 9-10"/>',
 "truck": '<path d="M2 6h11v10H2zM13 9h4l4 4v3h-8"/><circle cx="6" cy="18" r="2"/><circle cx="17" cy="18" r="2"/>',
 "trash": '<path d="M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13M10 11v6M14 11v6"/>',
 "wave": '<path d="M2 9c2.5 0 2.5-2 5-2s2.5 2 5 2 2.5-2 5-2 2.5 2 5 2M2 15c2.5 0 2.5-2 5-2s2.5 2 5 2 2.5-2 5-2 2.5 2 5 2"/>',
 "wrench": '<path d="M14.5 4a5 5 0 0 0-5.6 6.6L3 16.5V21h4.5l5.9-5.9A5 5 0 0 0 20 9.5l-3 3-3.5-1-1-3.5 3-3z"/>',
 "sofa": '<path d="M5 11V8a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2v3"/><path d="M3 12a2 2 0 0 1 4 0v2h10v-2a2 2 0 0 1 4 0v5H3zM5 17v2M19 17v2"/>',
 "camera": '<path d="M3 8h4l2-3h6l2 3h4v11H3z"/><circle cx="12" cy="13" r="3.5"/>',
 "clip": '<rect x="5" y="4" width="14" height="17" rx="2"/><path d="M9 4V3h6v1M9 10l2 2 4-4M9 16h6"/>',
 "shield": '<path d="M12 3l8 3v6c0 4.5-3.4 8.2-8 9-4.6-.8-8-4.5-8-9V6z"/><path d="M8.5 12l2.5 2.5 4.5-5"/>',
 "store": '<path d="M3 9l2-5h14l2 5M3 9h18v2a3 3 0 0 1-6 0 3 3 0 0 1-6 0 3 3 0 0 1-6 0zM5 13v8h14v-8M10 21v-5h4v5"/>',
}

FRAMES = {
 # hero picture treatments: each site gets a different one
 "frame": """.frame{position:absolute;left:4%;top:12%;width:92%;height:58%;border-radius:18px;overflow:hidden;box-shadow:0 40px 80px -30px rgba(10,20,40,.5);outline:1.5px solid var(--acc2);outline-offset:10px;will-change:transform}
.frame img{width:100%;height:116%;object-fit:cover;object-position:center 30%;display:block;will-change:transform}
.g1{right:0;top:0;width:46%}.g2{left:0;top:60%;width:50%}.g3{right:2%;bottom:0;width:52%}
@media (max-width:640px){.frame{height:52%;top:16%}.g1{width:60%}.g2{display:none}.g3{width:72%}}""",
 "circle": """.frame{position:absolute;left:10%;top:3%;width:80%;aspect-ratio:1;border-radius:50%;overflow:hidden;box-shadow:0 40px 80px -30px rgba(10,40,25,.45);border:8px solid rgba(255,255,255,.9);will-change:transform}
.frame img{width:100%;height:116%;object-fit:cover;display:block;will-change:transform}
.ring{position:absolute;left:4%;top:-2%;width:92%;aspect-ratio:1;border-radius:50%;border:1.5px dashed var(--acc);opacity:.35;will-change:transform}
.g1{left:0;top:8%;width:48%}.g2{right:0;top:46%;width:46%}.g3{left:6%;bottom:0;width:58%}
@media (max-width:640px){.g1{width:58%}.g2{display:none}.g3{width:76%;left:0}}""",
 "polaroids": """.pol{position:absolute;background:#fff;padding:10px 10px 38px;border-radius:4px;box-shadow:0 30px 60px -24px rgba(60,30,25,.4);will-change:transform}
.pol img{display:block;width:100%;aspect-ratio:4/5;object-fit:cover}
.pol.p1{left:8%;top:2%;width:44%;rotate:-6deg}.pol.p2{right:4%;top:10%;width:42%;rotate:5deg}.pol.p3{left:30%;top:40%;width:40%;rotate:-1.5deg}
.pin{position:absolute;top:-7px;left:50%;width:14px;height:14px;border-radius:50%;background:var(--acc);box-shadow:0 2px 4px rgba(0,0,0,.25);translate:-50% 0}
.g1{left:0;bottom:4%;width:48%}.g3{right:0;bottom:0;width:52%}
@media (max-width:640px){.g1{width:46%;bottom:0}.g3{width:52%;bottom:auto;top:72%}}""",
 "offset": """.slab{position:absolute;right:4%;top:6%;width:62%;height:84%;background:var(--acc);border-radius:6px;opacity:.9;will-change:transform}
.frame{position:absolute;left:14%;top:0;width:62%;height:86%;border-radius:6px;overflow:hidden;box-shadow:0 40px 80px -30px rgba(20,28,34,.5);will-change:transform}
.frame img{width:100%;height:116%;object-fit:cover;display:block;will-change:transform}
.g1{left:0;top:6%;width:50%}.g2{right:0;top:40%;width:46%}.g3{left:2%;bottom:0;width:58%}
@media (max-width:640px){.frame{left:18%;width:70%}.slab{width:66%}.g1{width:58%}.g2{display:none}.g3{width:74%;left:0}}""",
 # stage markup: <div class="sun"></div> then the .frame
 "arch": """.sun{position:absolute;left:50%;top:-2%;width:78%;aspect-ratio:1;border-radius:50%;translate:-50% 0;background:radial-gradient(circle at 50% 60%,var(--acc2),var(--acc) 70%);opacity:.32;filter:blur(2px);will-change:transform}
.frame{position:absolute;left:14%;top:6%;width:72%;height:80%;border-radius:999px 999px var(--r) var(--r);overflow:hidden;box-shadow:0 40px 80px -30px rgba(60,30,10,.5);border:6px solid rgba(255,255,255,.92);will-change:transform}
.frame img{width:100%;height:116%;object-fit:cover;display:block;will-change:transform}
.g1{left:0;top:10%;width:46%}.g2{right:0;top:46%;width:44%}.g3{left:4%;bottom:0;width:58%}
@media (max-width:640px){.frame{left:16%;width:68%;height:74%}.g1{width:56%}.g2{display:none}.g3{width:76%;left:0}}""",
 # stage markup: <div class="blob"></div> then the .frame
 "wave": """.blob{position:absolute;left:6%;top:4%;width:88%;height:84%;background:linear-gradient(140deg,var(--acc2),var(--acc));border-radius:58% 42% 46% 54%/48% 56% 44% 52%;opacity:.28;animation:morph 14s ease-in-out infinite alternate;will-change:transform}
.frame{position:absolute;left:10%;top:9%;width:80%;height:70%;border-radius:44% 56% 52% 48%/52% 44% 56% 48%;overflow:hidden;box-shadow:0 40px 80px -30px rgba(0,60,70,.5);will-change:transform}
.frame img{width:100%;height:116%;object-fit:cover;display:block;will-change:transform}
@keyframes morph{to{border-radius:42% 58% 54% 46%/56% 44% 52% 48%}}
.g1{right:0;top:0;width:46%}.g2{left:0;top:56%;width:46%}.g3{right:2%;bottom:0;width:54%}
@media (max-width:640px){.frame{height:62%;top:14%}.g1{width:58%}.g2{display:none}.g3{width:74%}}""",
 # stage markup: <div class="stripe"></div> then the .frame (optionally with <span class="tag">)
 "tilt": """.stripe{position:absolute;left:-6%;top:30%;width:112%;height:30%;background:repeating-linear-gradient(-45deg,var(--acc) 0 22px,transparent 22px 44px);opacity:.14;rotate:-8deg;will-change:transform}
.frame{position:absolute;left:12%;top:7%;width:74%;height:74%;border-radius:var(--r);overflow:hidden;rotate:3deg;border:10px solid #fff;box-shadow:0 40px 80px -30px rgba(10,20,40,.55);will-change:transform}
.frame img{width:100%;height:116%;object-fit:cover;display:block;will-change:transform}
.tag{position:absolute;right:12px;top:12px;background:var(--acc);color:#fff;font:700 12px/1 var(--tagfont,inherit);letter-spacing:.12em;text-transform:uppercase;padding:8px 10px;border-radius:4px}
.g1{left:0;top:2%;width:46%}.g2{right:0;top:50%;width:44%}.g3{left:2%;bottom:0;width:58%}
@media (max-width:640px){.tag{display:none}.frame{left:14%;width:72%;height:68%}.g1{width:56%}.g2{display:none}.g3{width:76%;left:0}}""",
}

TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>@@TITLE@@</title>
<meta name="description" content="@@DESC@@">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?@@FONTS@@&display=swap" rel="stylesheet">
<style>
/* @@NOTES@@ */
:root{@@VARS@@;--r:@@RADIUS@@;--edge:calc(max(0px,(100vw - 1200px)/2) + max(5vw,20px));color-scheme:light}
html[data-tone=dark]{@@DARK@@}
*{box-sizing:border-box;min-width:0}
html{scroll-behavior:smooth;scroll-padding-top:84px}
body{margin:0;background:var(--bg);color:var(--ink);font:17px/1.6 @@BODYFONT@@,system-ui,sans-serif;overflow-x:clip;transition:background-color .7s ease,color .7s ease;-webkit-font-smoothing:antialiased}
h1,h2,h3{font-family:@@HEADFONT@@;font-weight:@@HEADW@@;letter-spacing:@@HEADLS@@;line-height:1.06;text-wrap:balance;margin:0 0 .45em}
h1{font-size:clamp(42px,6.2vw,@@H1MAX@@)}
h2{font-size:clamp(32px,4.4vw,54px)}
h3{font-size:21px;line-height:1.25;letter-spacing:-.01em}
p{margin:0 0 1em}
a{color:inherit;text-decoration:none}
.wrap{max-width:1200px;margin:0 auto;padding:0 max(5vw,20px)}
section{padding:clamp(72px,10vw,140px) 0;position:relative}
.lede{font-size:clamp(18px,1.6vw,20px);color:var(--soft);max-width:54ch;transition:color .7s}
.kicker{display:inline-flex;align-items:center;gap:8px;font-weight:600;font-size:13px;letter-spacing:.08em;text-transform:uppercase;color:var(--acc);margin-bottom:20px}
.kicker::before{content:"";width:28px;height:1.5px;background:var(--acc2)}
html[data-tone=dark] .kicker{color:var(--kdark)}

#room{position:fixed;inset:-4%;z-index:-2;background:url(@@BG@@) @@BGPOS@@/cover no-repeat;opacity:@@BGOP@@;filter:saturate(.9);will-change:opacity,transform}
#veil{position:fixed;inset:0;z-index:-1;pointer-events:none;background:linear-gradient(90deg,rgba(@@BGRGB@@,.94) 0%,rgba(@@BGRGB@@,.8) 40%,rgba(@@BGRGB@@,.35) 100%),linear-gradient(180deg,rgba(@@BGRGB@@,0),rgba(@@BGRGB@@,.6) 90%)}
html[data-tone=dark] #veil{background:rgba(@@DARKRGB@@,.93)}
.panel{background:rgba(@@BGRGB@@,.82);transition:background-color .7s}
.panel.t{background:var(--tintA)}
html[data-tone=dark] .panel{background:rgba(@@DARKRGB@@,.6)}

header{position:fixed;inset:0 0 auto;z-index:50;transition:background-color .4s,box-shadow .4s,padding .4s;padding:18px 0}
header.scrolled{background:rgba(@@BGRGB@@,.82);backdrop-filter:saturate(1.4) blur(16px);-webkit-backdrop-filter:saturate(1.4) blur(16px);box-shadow:0 1px 0 rgba(0,0,0,.07);padding:10px 0}
html[data-tone=dark] header.scrolled{background:rgba(@@DARKRGB@@,.8);box-shadow:0 1px 0 rgba(255,255,255,.06)}
.nav{display:flex;align-items:center;gap:28px}
.logo{display:flex;align-items:center;gap:11px;margin-right:auto;line-height:1.1}
@@LOGOCSS@@
.links{display:flex;gap:26px;font-weight:500;font-size:15px;color:var(--soft)}
.links a:hover{color:var(--ink)}
.btn{display:inline-flex;align-items:center;justify-content:center;gap:8px;min-height:50px;padding:0 24px;border-radius:@@BTNR@@;font:600 16px @@BODYFONT@@,sans-serif;border:0;cursor:pointer;white-space:nowrap;transition:transform .25s ease,box-shadow .25s ease,background-color .25s}
.btn:hover{transform:translateY(-2px)}
.btn.pri{background:var(--acc);color:#fff;box-shadow:0 10px 30px -10px var(--accShadow)}
.btn.sec{background:rgba(255,255,255,.9);color:var(--ink);box-shadow:inset 0 0 0 1px var(--line)}
.btn.sm{min-height:44px;padding:0 18px;font-size:15px}
.btn:focus-visible,input:focus-visible,select:focus-visible,textarea:focus-visible,.chip input:focus-visible+span,.arrows button:focus-visible{outline:3px solid var(--acc2);outline-offset:3px}

.hero{min-height:100svh;display:flex;align-items:center;padding-top:120px}
.hero .wrap{display:grid;grid-template-columns:minmax(0,1.05fr) minmax(0,1fr);gap:56px;align-items:center;width:100%}
.hero h1 em{font-style:@@EMSTYLE@@;color:var(--acc)}
.cta{display:flex;flex-wrap:wrap;gap:12px;margin:30px 0 34px}
.proof{display:flex;align-items:center;gap:14px;font-size:15px;color:var(--soft)}
.stars{color:var(--star);letter-spacing:2px;font-size:17px}
.stage{position:relative;height:600px}
.glass{position:absolute;background:rgba(255,255,255,.88);backdrop-filter:blur(14px);-webkit-backdrop-filter:blur(14px);border:1px solid rgba(255,255,255,.95);border-radius:var(--r);box-shadow:0 30px 60px -24px rgba(0,0,0,.3),0 2px 6px rgba(0,0,0,.05);padding:20px 22px;will-change:transform;color:#1b1b1b}
.glass .muted{color:#5d6166}
.big{font:@@HEADW@@ 60px/1 @@HEADFONT@@;letter-spacing:-.03em}
.muted{color:var(--soft);font-size:15px}
.dot{display:inline-block;width:9px;height:9px;border-radius:50%;background:var(--acc);box-shadow:0 0 0 5px var(--acc3);margin-right:8px;vertical-align:1px}
@@FRAMECSS@@

.strip{padding:0 0 clamp(40px,6vw,80px)}
.stats{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));border-top:1px solid var(--line);border-bottom:1px solid var(--line)}
.stats div{padding:28px 22px;border-left:1px solid var(--line)}.stats div:first-child{border-left:0}
.stats b{display:block;font:@@HEADW@@ clamp(30px,3.6vw,46px)/1.05 @@HEADFONT@@;letter-spacing:-.02em;white-space:nowrap}
.stats span{color:var(--soft);font-size:15px}

.head{display:flex;justify-content:space-between;align-items:end;gap:24px;flex-wrap:wrap;margin-bottom:44px}
.head p{margin:0}
.svc{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:18px}
.s{background:var(--card);border:1px solid var(--line);border-radius:var(--r);padding:30px;transition:transform .35s ease,box-shadow .35s,border-color .35s}
.s:hover{transform:translateY(-6px);border-color:transparent;box-shadow:0 26px 50px -26px rgba(0,0,0,.3)}
.ic{width:50px;height:50px;border-radius:@@ICR@@;background:var(--acc3);display:grid;place-items:center;margin-bottom:22px}
.ic svg{width:24px;height:24px;stroke:var(--acc);fill:none;stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round}
.s p{color:var(--soft);font-size:16px;margin:0}

.work{display:grid;gap:22px;align-items:end}
.work.side{grid-template-columns:minmax(0,1fr) minmax(0,1fr) minmax(0,.9fr)}
.work.row{grid-template-columns:repeat(3,minmax(0,1fr))}
.ph{margin:0;border-radius:var(--r);overflow:hidden;position:relative;box-shadow:0 30px 60px -30px rgba(0,0,0,.45);background:#ddd;aspect-ratio:3/3.8}
.ph:nth-child(2){aspect-ratio:3/3.4}
.ph img{display:block;width:100%;height:100%;object-fit:cover;transform:scale(1.08);transition:transform 1.4s cubic-bezier(.2,.7,.2,1)}
.ph.in img{transform:scale(1)}
.ph figcaption{position:absolute;left:14px;right:14px;bottom:14px;background:rgba(255,255,255,.9);backdrop-filter:blur(8px);border-radius:12px;padding:10px 14px;font-size:14px;color:#1b1b1b}
.quoteblock{font:@@QW@@ clamp(24px,2.6vw,34px)/1.28 @@HEADFONT@@;margin:0 0 18px;letter-spacing:-.01em}
.quoteblock span{color:var(--acc);font-style:@@EMSTYLE@@}

.std .wrap{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:clamp(40px,7vw,100px);align-items:center}
.list{display:grid;gap:4px;margin:0;padding:0;list-style:none}
.list li{display:flex;gap:16px;padding:20px 0;border-bottom:1px solid var(--line)}
.list li:last-child{border-bottom:0}
.list b{font:@@HEADW@@ 19px @@HEADFONT@@;display:block;margin-bottom:2px}
.list p{margin:0;color:var(--soft);font-size:16px}
.num{flex:none;width:36px;height:36px;border-radius:50%;background:var(--acc3);color:var(--acc);display:grid;place-items:center}
.num svg{width:18px;height:18px;stroke:currentColor;fill:none;stroke-width:2.4;stroke-linecap:round;stroke-linejoin:round}

#reviews .head{margin-bottom:36px}
.score{display:flex;align-items:center;gap:18px}
.score .big{font-size:72px}
.rail{display:flex;gap:18px;overflow-x:auto;scroll-snap-type:x mandatory;padding:6px var(--edge) 28px;scroll-padding-inline:var(--edge);scrollbar-width:none}
.rail::-webkit-scrollbar{display:none}
.rv{flex:0 0 min(420px,84vw);scroll-snap-align:start;background:var(--card);border:1px solid var(--line);border-radius:var(--r);padding:30px;display:flex;flex-direction:column;transition:background-color .7s,border-color .7s,transform .35s}
.rv:hover{transform:translateY(-4px)}
.rv q{display:block;font-size:17px;line-height:1.6;margin:16px 0 26px;quotes:none;flex:1}
.who{display:flex;align-items:center;gap:12px;font-size:15px}
.who i{width:42px;height:42px;border-radius:50%;display:grid;place-items:center;font-style:normal;font-weight:700;color:#fff;flex:none}
.who small{display:block;color:var(--soft);font-size:13px}
.g{margin-left:auto;font-size:13px;color:var(--soft);white-space:nowrap}
.arrows{display:flex;gap:10px}
.arrows button{width:50px;height:50px;border-radius:50%;border:1px solid var(--line);background:var(--card);color:var(--ink);cursor:pointer;font-size:20px;transition:background-color .3s,border-color .7s,color .7s}
.arrows button:hover{background:var(--acc);color:#fff;border-color:var(--acc)}
.allrev{margin-top:8px;font-weight:600;color:var(--kdark);display:inline-block}

.q .wrap{display:grid;grid-template-columns:minmax(0,.9fr) minmax(0,1.1fr);gap:clamp(40px,6vw,90px);align-items:start}
.steps{list-style:none;padding:0;margin:30px 0 0;display:grid;gap:18px}
.steps li{display:flex;gap:14px;align-items:baseline;color:var(--soft)}
.steps b{color:var(--ink);font-weight:600}
.steps span{flex:none;font:700 14px @@BODYFONT@@,sans-serif;color:var(--acc);background:var(--acc3);border-radius:8px;padding:2px 9px}
form{background:var(--card);border:1px solid var(--line);border-radius:calc(var(--r) + 6px);padding:clamp(22px,3.4vw,40px);box-shadow:0 40px 80px -40px rgba(0,0,0,.35);display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:18px}
.full{grid-column:1/-1}
label,.lab{display:grid;gap:8px;font-weight:600;font-size:15px}
input,select,textarea{font:16px @@BODYFONT@@,sans-serif;min-height:52px;padding:0 16px;border-radius:12px;border:1px solid var(--line);background:var(--tint);color:var(--ink);width:100%;transition:border-color .2s,background-color .2s}
textarea{padding:14px 16px;min-height:96px;resize:vertical}
input:focus,select:focus,textarea:focus{border-color:var(--acc);background:#fff}
.chips{display:flex;flex-wrap:wrap;gap:8px}
.chip{position:relative}
.chip input{position:absolute;opacity:0;width:1px;height:1px}
.chip span{display:inline-flex;align-items:center;min-height:44px;padding:0 16px;border-radius:@@BTNR@@;border:1px solid var(--line);background:var(--card);font-weight:500;font-size:15px;cursor:pointer;transition:all .2s}
.chip input:checked+span{background:var(--acc);border-color:var(--acc);color:#fff}
.msg{grid-column:1/-1;border-radius:12px;padding:14px 16px;display:none;font-size:15px}
.msg.err{display:block;background:#fff0f0;color:#8a1c1c}.msg.ok{display:block;background:#e9f6ee;color:#14532d}

footer{border-top:1px solid var(--line);padding:44px 0;background:rgba(@@BGRGB@@,.94)}
footer .wrap{display:flex;flex-wrap:wrap;gap:20px 40px;justify-content:space-between;align-items:center;color:var(--soft);font-size:15px}
footer .wrap a.ext{color:var(--acc);font-weight:600}

.rev{opacity:0;transform:translateY(34px);transition:opacity .9s cubic-bezier(.2,.7,.2,1),transform .9s cubic-bezier(.2,.7,.2,1);transition-delay:var(--d,0s)}
.rev.in{opacity:1;transform:none}
.mob{display:none}
@media (max-width:980px){.links{display:none}.hero .wrap,.std .wrap,.q .wrap{grid-template-columns:minmax(0,1fr)}.svc{grid-template-columns:repeat(2,minmax(0,1fr))}
  .stage{height:520px;max-width:560px}.work.side,.work.row{grid-template-columns:minmax(0,1fr) minmax(0,1fr)}.workcopy{grid-column:1/-1;order:-1}}
@media (max-width:640px){
  .stats{grid-template-columns:minmax(0,1fr) minmax(0,1fr)}.svc{grid-template-columns:minmax(0,1fr)}
  .stats div:nth-child(3){border-left:0}.stats div:nth-child(-n+2){border-bottom:1px solid var(--line)}
  .stage{height:470px}.big{font-size:50px}
  .work.side,.work.row{grid-template-columns:minmax(0,1fr)}
  form{grid-template-columns:minmax(0,1fr)}
  .nav .btn{display:none}.logo small{display:none}
  .mob{display:flex;position:fixed;left:14px;right:14px;bottom:14px;z-index:60;gap:10px;transform:translateY(120%);transition:transform .4s ease}
  .mob.on{transform:none}.mob .btn{flex:1;box-shadow:0 12px 30px -8px rgba(0,0,0,.45)}
}
@media (prefers-reduced-motion:reduce){*{transition:none!important;animation:none!important}html{scroll-behavior:auto}.rev{opacity:1;transform:none}.ph img{transform:none}}
</style>
</head>
<body>
<div id="room" aria-hidden="true"></div><div id="veil" aria-hidden="true"></div>

<header id="hdr"><div class="wrap nav">
  <a class="logo" href="#top">@@LOGO@@</a>
  <nav class="links"><a href="#services">Services</a><a href="#work">@@WORKNAV@@</a><a href="#why">@@WHYNAV@@</a><a href="#reviews">Reviews</a></nav>
  <a class="btn pri sm tel" href="#">Call @@PHONEFMT@@</a>
</div></header>

<main id="top">
<section class="hero"><div class="wrap">
  <div>
    <div class="kicker rev">@@KICKER@@</div>
    <h1 class="rev" style="--d:.08s">@@H1@@</h1>
    <p class="lede rev" style="--d:.16s">@@LEDE@@</p>
    <div class="cta rev" style="--d:.24s"><a class="btn pri" href="#quote">@@CTA@@ →</a><a class="btn sec tel" href="#">Call or text</a></div>
    <div class="proof rev" style="--d:.32s"><span class="stars">@@STARS@@</span><span>@@PROOF@@</span></div>
  </div>
  <div class="stage" aria-hidden="true">
@@STAGE@@
  </div>
</div></section>

<div class="strip"><div class="wrap"><div class="stats">@@STATS@@</div></div></div>

<section id="services" class="panel"><div class="wrap">
  <div class="head">
    <div><div class="kicker rev">Services</div><h2 class="rev" style="--d:.06s">@@SVCH2@@</h2></div>
    <p class="lede rev" style="--d:.12s">@@SVCLEDE@@</p>
  </div>
  <div class="svc" id="svc"></div>
</div></section>

<section id="work"><div class="wrap">
@@WORK@@
</div></section>

<section id="why" class="std panel t"><div class="wrap">
  <div>
    <div class="kicker rev">@@WHYNAV@@</div>
    <p class="quoteblock rev" style="--d:.06s">@@WHYQ@@</p>
    <p class="muted rev" style="--d:.12s">@@WHYNOTE@@</p>
  </div>
  <ul class="list" id="whylist"></ul>
</div></section>

<section id="reviews">
  <div class="wrap head">
    <div>
      <div class="kicker rev">Reviews</div>
      <h2 class="rev" style="--d:.06s">@@REVH2@@</h2>
      <div class="score rev" style="--d:.12s"><span class="big">@@RATING@@</span><div><div class="stars">@@STARS@@</div><div class="muted">from @@COUNT@@ reviews on Google</div></div></div>
    </div>
    <div class="arrows rev"><button type="button" id="prev" aria-label="Previous reviews">←</button><button type="button" id="next" aria-label="Next reviews">→</button></div>
  </div>
  <div class="rail" id="rail" tabindex="0" aria-label="Customer reviews"></div>
  <div class="wrap"><a class="allrev" href="@@MAPS@@">Read all @@COUNT@@ reviews on Google →</a></div>
</section>

<section id="quote" class="q panel"><div class="wrap">
  <div>
    <div class="kicker rev">@@CTA@@</div>
    <h2 class="rev" style="--d:.06s">@@QH2@@</h2>
    <p class="lede rev" style="--d:.12s">@@QLEDE@@</p>
    <ol class="steps">@@STEPS@@</ol>
  </div>
  <form id="f" class="rev" style="--d:.1s" novalidate>
    <div class="lab full">@@CHIPLABEL@@<div class="chips" id="chips"></div></div>
    @@SELECTS@@
    <label>Name<input id="name" autocomplete="name"></label>
    <label>Phone<input id="phone" type="tel" autocomplete="tel"></label>
    <label class="full"><span>Anything we should know? <span class="muted" style="font-weight:400">(optional)</span></span><textarea id="notes" placeholder="@@NOTESPH@@"></textarea></label>
    <button class="btn pri full" type="submit">Request my @@CTALOWER@@</button>
    <div class="msg" id="msg" role="status"></div>
  </form>
</div></section>
</main>

<footer><div class="wrap">
  <a class="logo" href="#top">@@LOGO@@</a>
  <span>@@FOOTLINE@@</span>
  @@FOOTEXTRA@@
  <a class="tel" href="#" style="font-weight:600;color:var(--ink)">@@PHONEFMT@@</a>
</div></footer>

<div class="mob" id="mob"><a class="btn sec tel" href="#">Call</a><a class="btn pri" href="#quote">@@MOBCTA@@</a></div>

<script>
{
// ===== Business details: from the Google listing, reviews and the business's own photos =====
const PHONE = "@@PHONE@@";
const ico=@@ICOJSON@@;
@@SVCTODO@@
const SVC=@@SVCJSON@@;
const WHY=@@WHYJSON@@;
// Real Google reviews, first name + last initial.
const REV=@@REVJSON@@;
const COL=@@COLJSON@@;
const BIZ="@@SHORT@@";
const $=id=>document.getElementById(id);
const svg=k=>`<svg viewBox="0 0 24 24">${ico[k]}</svg>`;
$("svc").innerHTML=SVC.map(([k,t,d],i)=>`<div class="s rev" style="--d:${(i%3)*.08}s"><div class="ic">${svg(k)}</div><h3>${t}</h3><p>${d}</p></div>`).join("");
$("whylist").innerHTML=WHY.map(([t,d],i)=>`<li class="rev" style="--d:${i*.08}s"><span class="num">${svg("check")}</span><div><b>${t}</b><p>${d}</p></div></li>`).join("");
$("rail").innerHTML=REV.map(([n,w,t],i)=>`<article class="rv"><span class="stars">★★★★★</span><q>${t}</q><div class="who"><i style="background:${COL[i%COL.length]}">${n[0]}</i><div>${n}<small>${w}</small></div><span class="g">Google</span></div></article>`).join("");
$("chips").innerHTML=@@CHIPSJSON@@.map((c,i)=>`<label class="chip"><input type="checkbox" value="${c}" ${i==0?"checked":""}><span>${c}</span></label>`).join("");
document.querySelectorAll(".tel").forEach(a=>{a.href=PHONE?"tel:"+PHONE:"#quote";});

const hdr=$("hdr"),mob=$("mob"),room=$("room");
const floats=[...document.querySelectorAll("[data-speed]")],inner=[...document.querySelectorAll("[data-speed-img]")];
const reduce=matchMedia("(prefers-reduced-motion: reduce)").matches;
let ticking=false;
function onScroll(){
  const y=scrollY,h=innerHeight;
  hdr.classList.toggle("scrolled",y>20);
  mob.classList.toggle("on",y>h*.6);
  room.style.opacity=(@@BGOP@@-Math.min(1,y/(h*.9))*@@BGDROP@@).toFixed(3);
  if(!reduce){
    room.style.transform=`translate3d(0,${(-y*.04).toFixed(1)}px,0) scale(${(1+Math.min(y,h*2)/h*.03).toFixed(4)})`;
    if(y<h*1.4){for(const el of floats){el.style.transform=`translate3d(0,${(y*parseFloat(el.dataset.speed)).toFixed(1)}px,0)`;}
      for(const el of inner){el.style.transform=`translate3d(0,${(-y*parseFloat(el.dataset.speedImg)).toFixed(1)}px,0)`;}}
  }
  ticking=false;
}
addEventListener("scroll",()=>{if(!ticking){ticking=true;requestAnimationFrame(onScroll);}},{passive:true});
onScroll();
const io=new IntersectionObserver(es=>{for(const e of es){if(e.isIntersecting){e.target.classList.add("in");io.unobserve(e.target);}}},{rootMargin:"0px 0px -8% 0px",threshold:.08});
document.querySelectorAll(".rev").forEach(el=>io.observe(el));
const cio=new IntersectionObserver(es=>{for(const e of es){if(!e.isIntersecting)continue;cio.unobserve(e.target);
  const el=e.target,end=parseFloat(el.dataset.count),dec=+(el.dataset.dec||0);if(reduce)continue;const t0=performance.now();
  const step=t=>{const p=Math.min(1,(t-t0)/1100),v=end*(1-Math.pow(1-p,3));el.textContent=v.toFixed(dec);if(p<1)requestAnimationFrame(step);};requestAnimationFrame(step);}},{threshold:.6});
document.querySelectorAll("[data-count]").forEach(el=>cio.observe(el));
const tio=new IntersectionObserver(es=>{for(const e of es){document.documentElement.dataset.tone=e.isIntersecting?"dark":"";}},{rootMargin:"-40% 0px -40% 0px"});
tio.observe($("reviews"));
const rail=$("rail");
const page=d=>{const c=rail.querySelector(".rv");const w=c?c.getBoundingClientRect().width+18:420;rail.scrollBy({left:d*w,behavior:reduce?"auto":"smooth"});};
$("prev").addEventListener("click",()=>page(-1));$("next").addEventListener("click",()=>page(1));
rail.addEventListener("keydown",e=>{if(e.key==="ArrowRight"){e.preventDefault();page(1);}if(e.key==="ArrowLeft"){e.preventDefault();page(-1);}});
$("f").addEventListener("submit",e=>{
  e.preventDefault();const m=$("msg");
  const items=[...document.querySelectorAll("#chips input:checked")].map(i=>i.value);
  if(!$("name").value.trim()||$("phone").value.replace(/\D/g,"").length<10){m.className="msg err";m.textContent="Please add your name and a 10-digit phone number so "+BIZ+" can reach you.";return;}
  if(!items.length){m.className="msg err";m.textContent="Pick at least one option.";return;}
  m.className="msg ok";m.textContent="Thanks, "+$("name").value.trim().split(" ")[0]+"! "+BIZ+" will be in touch shortly.";
  // LIVE SITE: send to Formspree / Netlify Forms here so the request reaches the owner's phone and email.
});
}
</script>
</body>
</html>
"""


def hexrgb(h):
    h = h.lstrip("#")
    return ",".join(str(int(h[i:i + 2], 16)) for i in (0, 2, 4))


def build(c):
    t = TEMPLATE
    pal, dark = c["pal"], c["dark"]
    vars_ = ";".join(f"--{k}:{v}" for k, v in pal.items())
    darkv = ";".join(f"--{k}:{v}" for k, v in dark.items())
    stats = "".join(
        f'<div class="rev" style="--d:{i*.08:.2f}s"><b{(" data-count=%s" % s[2]) if len(s) > 2 else ""}{(" data-dec=%s" % s[3]) if len(s) > 3 else ""}>{s[0]}</b><span>{s[1]}</span></div>'
        for i, s in enumerate(c["stats"]))
    steps = "".join(f'<li class="rev" style="--d:{.16+i*.06:.2f}s"><span>{i+1}</span><div><b>{a}</b> {b}</div></li>' for i, (a, b) in enumerate(c["steps"]))
    def opt(o):  # a leading * marks the default option
        return f'<option selected>{o[1:]}</option>' if o.startswith("*") else f"<option>{o}</option>"
    selects = "".join(f'<label>{lab}<select>{"".join(opt(o) for o in opts)}</select></label>' for lab, opts in c["selects"])
    # work section
    photos = "".join(
        f'<figure class="ph rev" style="--d:{i*.1:.1f}s"><img src="{src}" alt="{alt}" loading="lazy">{f"<figcaption>{cap}</figcaption>" if cap else ""}</figure>'
        for i, (src, alt, cap) in enumerate(c["work"]["photos"]))
    copy = f'<div class="workcopy"><div class="kicker rev">{c["work"]["kicker"]}</div><p class="quoteblock rev" style="--d:.06s">{c["work"]["quote"]}</p><p class="muted rev" style="--d:.12s">{c["work"]["note"]}</p></div>'
    if c["work"]["layout"] == "side":
        work = f'<div class="work side">{photos}{copy}</div>'
    else:
        work = f'<div class="head" style="margin-bottom:34px">{copy}</div><div class="work row">{photos}</div>'
    used = {k for k, _, _ in c["svc"]} | {"check"}
    rep = {
        "TITLE": c["title"], "DESC": c["desc"], "FONTS": c["fonts"], "NOTES": c["notes"], "VARS": vars_, "DARK": darkv,
        "RADIUS": c["radius"], "STARS": c.get("stars", "★★★★★"), "BODYFONT": c["bodyfont"], "HEADFONT": c["headfont"], "HEADW": c["headw"], "HEADLS": c["headls"],
        "H1MAX": c.get("h1max", "80px"), "QW": c.get("qw", c["headw"]),
        "BG": c["bg"], "BGPOS": c["bgpos"], "BGOP": c["bgop"], "BGDROP": c["bgdrop"], "BGRGB": hexrgb(pal["bg"]), "DARKRGB": hexrgb(dark["bg"]),
        "LOGOCSS": c["logocss"], "LOGO": c["logo"], "BTNR": c["btnr"], "ICR": c["icr"], "EMSTYLE": c["em"], "FRAMECSS": FRAMES[c["frame"]],
        "WORKNAV": c["worknav"], "WHYNAV": c["whynav"], "PHONEFMT": c["phonefmt"], "PHONE": c["phone"], "KICKER": c["kicker"], "H1": c["h1"],
        "LEDE": c["lede"], "CTA": c["cta"], "CTALOWER": c["cta"].lower(), "PROOF": c["proof"], "STAGE": c["stage"], "STATS": stats,
        "SVCH2": c["svch2"], "SVCLEDE": c["svclede"], "WORK": work, "WHYQ": c["whyq"], "WHYNOTE": c["whynote"],
        "REVH2": c["revh2"], "RATING": c["rating"], "COUNT": str(c["count"]), "MAPS": c["maps"], "QH2": c["qh2"], "QLEDE": c["qlede"],
        "STEPS": steps, "CHIPLABEL": c["chiplabel"], "SELECTS": selects, "NOTESPH": c["notesph"], "FOOTLINE": c["footline"],
        "FOOTEXTRA": c.get("footextra", ""), "MOBCTA": c["mobcta"], "SHORT": c["short"],
        "ICOJSON": json.dumps({k: v for k, v in ICO.items() if k in used}), "SVCTODO": c.get("svctodo", ""),
        "SVCJSON": json.dumps(c["svc"], ensure_ascii=False), "WHYJSON": json.dumps(c["why"], ensure_ascii=False),
        "REVJSON": json.dumps(c["reviews"], ensure_ascii=False), "COLJSON": json.dumps(c["cols"]), "CHIPSJSON": json.dumps(c["chips"], ensure_ascii=False),
    }
    for k, v in rep.items():
        t = t.replace(f"@@{k}@@", v)
    assert "@@" not in t, t[t.index("@@") - 40: t.index("@@") + 40]
    out = ROOT / c["slug"]
    (out / "index.html").write_text(t)
    print(c["slug"], len(t) // 1024, "KB")


if __name__ == "__main__":
    slugs = sys.argv[1:] or sorted(d.name for d in ROOT.iterdir() if (d / "site.json").exists())
    for slug in slugs:
        f = ROOT / slug / "site.json"
        if not f.exists():
            sys.exit(f"No {f}. Write one first (copy another client's site.json).")
        build(resolve(json.loads(f.read_text()), ROOT / slug, {}))
