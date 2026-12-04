#!/usr/bin/env python3
"""Turn a send list into one folder per business, and check every text against outreach/STYLE.md.

  python3 tools/send_folder.py outreach/send-2026-12-05.md          # check, then write outreach/send-2026-12-05/
  python3 tools/send_folder.py outreach/send-2026-12-05.md --check  # only check the messages

The send list is the format of outreach/send-2026-12-04.md: a "## N. Business name" section per business with the
info line, "Preview: `clients/<slug>/index.html`", optional "Who:" and "Heads-up:" lines, then
"Text (attach the screenshot):" and "Voicemail:", each followed by one "> " line.

Each folder gets text.txt, voicemail.txt, screenshot.jpg (clients/<slug>/preview-phone.jpg), preview.html
(clients/<slug>/index.html, for the owner's eyes only) and a README with the phone number and the mark.py command.
"""
import argparse, re, shutil, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# The "Never" list in outreach/STYLE.md, as patterns.
NEVER = ["—", "hope this finds you", "came across your business", "wanted to reach out", "i noticed that", "digital world",
         "next level", "elevate", "leverage", "online presence", "seamless", "game-changer", "game changer", "solutions", "synergy"]
EMOJI = re.compile("[\U0001F300-\U0001FAFF☀-➿]")


def check(name, text, kind):
    problems = []
    low = text.lower()
    problems += [f'contains "{p}"' for p in NEVER if p in low]
    if EMOJI.search(text):
        problems.append("contains an emoji")
    if "!!" in text or text.count("!") > 1:
        problems.append("more than one exclamation mark")
    caps = [w for w in re.findall(r"\b[A-Z]{4,}\b", text)]
    if caps:
        problems.append(f"ALL CAPS: {', '.join(caps)}")
    if re.search(r"\$\s?\d", text):
        problems.append("mentions a price")
    if re.search(r"\b(ads?|advertising|lead gen|leads)\b", low):
        problems.append("mentions ads or leads (second message only)")
    if kind == "text":
        if len(text) > 320:
            problems.append(f"{len(text)} characters (limit 320)")
        if not text.rstrip().endswith("?"):
            problems.append("doesn't end with a question")
        if "keaton" not in low:
            problems.append("doesn't say who it's from")
    return [f"{name} ({kind}): {p}" for p in problems]


def parse(md):
    out = []
    for sec in re.split(r"\n## (?=\d+\. )", md)[1:]:
        sec = re.split(r"\n---|\n## ", sec)[0]
        lines = sec.splitlines()
        title = re.sub(r"^\d+\.\s*", "", lines[0]).strip()
        get = lambda pat: (m.group(1).strip() if (m := re.search(pat, sec, re.M)) else "")
        out.append({
            "title": title, "info": lines[1].strip(), "phone": lines[1].split(" · ")[0].strip(),
            "google": get(r"^Google: (\S+)"), "slug": get(r"clients/([^/`]+)/index\.html"),
            "who": get(r"^Who: (.+)$"), "heads": get(r"^Heads-up: (.+)$"),
            "text": get(r"^Text[^\n]*:\n> (.+)$"), "vm": get(r"Voicemail:\n> (.+)$"),
        })
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("sendlist")
    ap.add_argument("--check", action="store_true", help="only check the messages, write nothing")
    a = ap.parse_args()
    src = Path(a.sendlist).resolve()
    items = parse(src.read_text())
    if not items:
        sys.exit(f"No '## 1. Business' sections found in {src}")

    problems = []
    for it in items:
        for k in ("text", "vm", "slug"):
            if not it[k]:
                problems.append(f"{it['title']}: no {k} found")
        problems += check(it["title"], it["text"], "text") + check(it["title"], it["vm"], "voicemail")
        if it["slug"] and not (ROOT / "clients" / it["slug"] / "preview-phone.jpg").exists():
            problems.append(f"{it['title']}: clients/{it['slug']}/preview-phone.jpg is missing (run tools/preview/shoot.js)")
    openers = {}
    for it in items:
        key = " ".join(re.findall(r"[a-z']+", it["text"].lower())[:3])
        openers.setdefault(key, []).append(it["title"])
    problems += [f"same opening \"{k}...\": {', '.join(v)}" for k, v in openers.items() if len(v) > 1]

    for it in items:
        print(f"{len(it['text']):>4} chars  {it['title']}")
    if problems:
        print("\nFix these before sending:\n  " + "\n  ".join(problems))
        sys.exit(1)
    print("\nAll messages pass the STYLE.md checks. Still read each one out loud.")
    if a.check:
        return

    out = src.with_suffix("")
    out.mkdir(exist_ok=True)
    rows = []
    for i, it in enumerate(items, 1):
        folder = f"{i}-{it['slug']}"
        d = out / folder
        d.mkdir(exist_ok=True)
        shutil.copy(ROOT / "clients" / it["slug"] / "preview-phone.jpg", d / "screenshot.jpg")
        shutil.copy(ROOT / "clients" / it["slug"] / "index.html", d / "preview.html")
        (d / "text.txt").write_text(it["text"] + "\n")
        (d / "voicemail.txt").write_text(it["vm"] + "\n")
        mark = it["title"].split(" (")[0]
        notes = [f"# {it['title']}", "", f"Phone: {it['phone']}", it["info"]]
        if it["google"]:
            notes.append(f"Google: {it['google']}")
        notes.append("")
        if it["who"]:
            notes += [f"Who: {it['who']}", ""]
        if it["heads"]:
            notes += [f"Heads-up: {it['heads']}", ""]
        notes += [f"1. Text `text.txt` to {it['phone']} with `screenshot.jpg` attached. No link yet.",
                  "2. If no reply by the afternoon, call and leave `voicemail.txt`.",
                  "3. Then record it:", "", "```bash", f'python3 prospects/mark.py "{mark}" contacted', "```", "",
                  "`preview.html` is the full site, for you to look at. Don't send it."]
        (d / "README.md").write_text("\n".join(notes) + "\n")
        rows.append((folder, mark, it["phone"]))
    head = src.read_text().splitlines()[0].lstrip("# ").replace("Send list: ", "")
    idx = [f"# {head}: {len(items)} texts, ready to send", "",
           "One folder per business, in send order. In each one:",
           "- `text.txt`: the text message. Copy it as is.",
           "- `screenshot.jpg`: attach it to the text.",
           "- `voicemail.txt`: if they haven't replied by the afternoon, call and leave this.",
           "- `preview.html`: the full preview site, for you only. The link goes out only after they say yes.",
           "- `README.md`: phone number, who you're texting, and the command to log it.", "",
           "Send after 9 AM, one at a time, and read each text out loud before sending.", "",
           "| # | Folder | Business | Phone |", "|---|--------|----------|-------|"]
    idx += [f"| {i} | `{f}/` | {t} | {p} |" for i, (f, t, p) in enumerate(rows, 1)]
    idx += ["", f"Notes, heads-ups and the second-message ads line are in `{src.relative_to(ROOT)}`.",
            "When someone says yes, tell Claude who; their preview goes on a private link you can text them."]
    (out / "README.md").write_text("\n".join(idx) + "\n")
    print(f"Wrote {out.relative_to(ROOT)}/ ({len(items)} folders)")


if __name__ == "__main__":
    main()
