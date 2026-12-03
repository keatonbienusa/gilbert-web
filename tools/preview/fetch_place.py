#!/usr/bin/env python3
"""Gather the true facts for a preview site: Google details, reviews and the business's own photos.

  python3 tools/preview/fetch_place.py "Legacy Steamers"          # a name from prospects/data/db.json
  python3 tools/preview/fetch_place.py ChIJC0oSF5oBK4cRgUC4JGdEdpM # or a Places id
  python3 tools/preview/fetch_place.py "Legacy Steamers" --slug legacy-steamers

Writes, in clients/<slug>/src/:
  place.json         the Google listing details and up to 5 reviews (the source of truth for the site's facts)
  photos/pN.jpg      only photos the business uploaded itself; customers' photos are skipped
  contact-sheet.jpg  all of those photos on one image, to pick from (not committed)
and prints a summary to write the site and the outreach from.

Uses GOOGLE_PLACES_API_KEY like prospects/find.py. Costs one Place Details call plus one call per photo.
"""
import argparse, io, json, os, re, sys, urllib.parse, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT / "prospects"))
from find import check_site, classify_site  # noqa: E402  (same website checks as the daily run)

FIELDS = ",".join(["id", "displayName", "formattedAddress", "nationalPhoneNumber", "websiteUri", "rating", "userRatingCount",
                   "googleMapsUri", "regularOpeningHours.weekdayDescriptions", "primaryTypeDisplayName", "editorialSummary",
                   "reviews", "photos", "businessStatus"])


def get(url, headers=None):
    req = urllib.request.Request(url, headers=headers or {})
    with urllib.request.urlopen(req, timeout=40) as r:
        return r.read()


def find_id(who):
    if who.startswith("ChIJ") or re.fullmatch(r"[A-Za-z0-9_-]{20,}", who):
        return who
    db = json.loads((ROOT / "prospects" / "data" / "db.json").read_text())
    hits = [p for p in db["places"].values() if who.lower() in p["name"].lower()]
    if not hits:
        sys.exit(f'No business matching "{who}" in prospects/data/db.json. Pass its Places id instead.')
    if len(hits) > 1:
        sys.exit("More than one match, pass the Places id:\n" + "\n".join(f'  {p["id"]}  {p["name"]} ({p["address"]})' for p in hits))
    return hits[0]["id"]


def slugify(name):
    s = re.sub(r"\b(llc|inc|co|services?)\b\.?", "", name.lower())
    return re.sub(r"[^a-z0-9]+", "-", s.replace("&", "and")).strip("-")


def short_name(full):
    parts = full.split()
    return parts[0] if len(parts) == 1 else f"{parts[0].capitalize()} {parts[-1][0].upper()}."


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("who", help="business name (from db.json) or Places id")
    ap.add_argument("--slug", help="client folder name (default: from the business name)")
    a = ap.parse_args()
    key = os.environ.get("GOOGLE_PLACES_API_KEY")
    headers = {"X-Goog-FieldMask": FIELDS}
    if key:
        headers["X-Goog-Api-Key"] = key
    pid = find_id(a.who)
    d = json.loads(get(f"https://places.googleapis.com/v1/places/{pid}", headers))
    name = d["displayName"]["text"]
    slug = a.slug or slugify(name)
    src = ROOT / "clients" / slug / "src"
    (src / "photos").mkdir(parents=True, exist_ok=True)

    # the business's own photos only
    from PIL import Image, ImageDraw
    own, thumbs = [], []
    for i, ph in enumerate(d.get("photos", [])):
        authors = [x.get("displayName", "") for x in ph.get("authorAttributions", [])]
        ph["uploaded_by_business"] = name in authors
        if not ph["uploaded_by_business"]:
            continue
        q = {"maxWidthPx": 1200}
        if key:
            q["key"] = key
        data = get(f"https://places.googleapis.com/v1/{ph['name']}/media?" + urllib.parse.urlencode(q))
        im = Image.open(io.BytesIO(data)).convert("RGB")
        im.save(src / "photos" / f"p{i}.jpg", quality=84, optimize=True)
        own.append(f"p{i}.jpg ({im.width}x{im.height})")
        t = im.copy(); t.thumbnail((300, 300))
        c = Image.new("RGB", (300, 320), "white"); c.paste(t, (0, 20)); ImageDraw.Draw(c).text((4, 4), f"p{i}", fill="red")
        thumbs.append(c)
    if thumbs:
        sheet = Image.new("RGB", (300 * 5, 320 * ((len(thumbs) + 4) // 5)), "white")
        for k, t in enumerate(thumbs):
            sheet.paste(t, ((k % 5) * 300, (k // 5) * 320))
        sheet.save(src / "contact-sheet.jpg", quality=80)

    site = d.get("websiteUri", "")
    kind = classify_site(site)
    d["website_check"] = check_site(site) if kind == "site" else {"kind": kind}
    (src / "place.json").write_text(json.dumps(d, indent=1, ensure_ascii=False) + "\n")

    print(f"{name}  ->  clients/{slug}/")
    print(f"  {d.get('rating')}★ from {d.get('userRatingCount')} reviews · {d.get('nationalPhoneNumber')} · {d.get('formattedAddress')}")
    print(f"  Google: {d.get('googleMapsUri', '').split('&')[0]}")
    print(f"  Website: {site or 'none'} ({kind})" + (f": {'; '.join(d['website_check'].get('problems', []))}" if kind == "site" else ""))
    for h in (d.get("regularOpeningHours") or {}).get("weekdayDescriptions", []):
        print("   ", h)
    print(f"  Own photos ({len(own)}): {', '.join(own) or 'none'}" + (f"  -> see src/contact-sheet.jpg" if own else ""))
    print(f"  Customer photos skipped: {sum(1 for p in d.get('photos', []) if not p['uploaded_by_business'])}")
    print("\nReviews (quote as first name + last initial):")
    for r in d.get("reviews", []):
        text = (r.get("originalText") or r.get("text") or {}).get("text", "").replace("\n", " ")
        print(f"\n  {short_name(r['authorAttribution']['displayName'])} · {r['rating']}★ · {r.get('relativePublishTimeDescription')}\n  {text}")


if __name__ == "__main__":
    main()
