#!/usr/bin/env python3
"""Find local businesses that need a website, using the Google Places API (New).

Each run picks the niche x city searches that are due (never run, or older than
`research_after_days`), up to `searches_per_run`, and records every business found
in data/db.json so it is only reported once. New leads are written to
data/leads-YYYY-MM-DD.md (for writing outreach) and data/leads-YYYY-MM-DD.csv.

Lead tiers:
  A  no website, or only a Facebook/Instagram/Yelp page -> call or text
  B  has a website with clear problems, and an email was found on it -> email
  C  has a website with problems but no email found -> call
Businesses with a decent website are kept in the database but not reported.

Key: if GOOGLE_PLACES_API_KEY is set it is sent in the X-Goog-Api-Key header;
otherwise the request goes out without one (for a proxy that adds it).

Usage:
  python3 prospects/find.py                 # normal daily run
  python3 prospects/find.py --searches 3    # fewer searches
  python3 prospects/find.py --niche "pool service" --city "Gilbert, AZ"
  python3 prospects/find.py --dry-run       # show which searches are due, call nothing
  python3 prospects/find.py --recheck 2026-12-03   # re-check that day's lead websites, no searches
"""
import argparse, csv, datetime as dt, json, os, re, ssl, sys, time, urllib.error, urllib.request
from html import unescape
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
DB = DATA / "db.json"
CONFIG = json.loads((ROOT / "config.json").read_text())

SEARCH_URL = "https://places.googleapis.com/v1/places:searchText"
FIELDS = ",".join([
    "places.id", "places.displayName", "places.formattedAddress", "places.nationalPhoneNumber",
    "places.websiteUri", "places.rating", "places.userRatingCount", "places.googleMapsUri",
    "places.businessStatus", "places.primaryTypeDisplayName", "nextPageToken",
])
SOCIAL = ("facebook.com", "fb.com", "instagram.com", "yelp.com", "nextdoor.com", "thumbtack.com",
          "angi.com", "homeadvisor.com", "linktr.ee", "google.com", "business.site", "g.page", "tiktok.com")
BAD_EMAIL = re.compile(r"(example\.|sentry|wixpress|godaddy|domain\.com|yourdomain|email\.com|\.png|\.jpg|\.gif|\.webp|@2x)", re.I)
PARKED = re.compile(r'location\.href\s*=\s*["\']/lander|lander_system|ap:\s*"parking"|this domain (?:is|may be) for sale|domain registration has expired|id="expired-banner"|domain is parked|parkingcrew|sedoparking|bodis\.com', re.I)
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"
CTX = ssl.create_default_context()


def load_db():
    if DB.exists():
        return json.loads(DB.read_text())
    return {"places": {}, "searches": {}}


def save_db(db):
    DATA.mkdir(parents=True, exist_ok=True)
    tmp = DB.with_suffix(".tmp")
    tmp.write_text(json.dumps(db, indent=1, sort_keys=True))
    tmp.replace(DB)


def places_search(query, page_token=None):
    body = {"textQuery": query, "pageSize": 20}
    if page_token:
        body["pageToken"] = page_token
    headers = {"Content-Type": "application/json", "X-Goog-FieldMask": FIELDS}
    key = os.environ.get("GOOGLE_PLACES_API_KEY")
    if key:
        headers["X-Goog-Api-Key"] = key
    req = urllib.request.Request(SEARCH_URL, data=json.dumps(body).encode(), headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=30, context=CTX) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        msg = e.read().decode(errors="replace")[:500]
        sys.exit(f"Places API error {e.code} for '{query}': {msg}")


def classify_site(url):
    if not url:
        return "none"
    host = re.sub(r"^https?://(www\.)?", "", url.lower()).split("/")[0]
    if any(host == s or host.endswith("." + s) for s in SOCIAL):
        return "social"
    return "site"


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=12, context=CTX) as r:
        html = r.read(600_000).decode(errors="replace")
        return html, r.geturl(), time.time() - t0


def check_site(url):
    """Fetch the homepage and note problems a business owner would care about.

    Only a clear answer from the site's own server (404, 410, 5xx) counts as a dead site.
    Anything else (DNS failure, timeout, proxy refusal) is "could not check": a network
    that blocks a host must never turn a working site into a "your site is down" lead.
    """
    info = {"problems": [], "emails": [], "fetched": False}
    tries = [url]
    if url.startswith("http://"):  # many listings say http:// for sites that serve https
        tries.insert(0, "https://" + url[len("http://"):])
    last, html = None, None
    for u in tries:
        try:
            html, final, secs = fetch(u)
            break
        except urllib.error.HTTPError as e:
            last = e
            if e.code in (404, 410) or e.code >= 500:
                continue
            break
        except Exception as e:
            last = e
    if html is None:
        if isinstance(last, urllib.error.HTTPError) and (last.code in (404, 410) or last.code >= 500):
            info["problems"].append(f"site did not load (error {last.code})")
            info["dead"] = True
        else:
            info["problems"].append("could not check (" + str(getattr(last, "reason", last))[:60] + ")")
        return info
    info["fetched"] = True
    low = html.lower()
    if PARKED.search(low):
        info["problems"] = ["domain is parked: no real website"]
        info["dead"] = True
        return info
    if not final.startswith("https://"):
        info["problems"].append("not secure (no https)")
    if 'name="viewport"' not in low and "name='viewport'" not in low:
        info["problems"].append("not mobile-friendly")
    dash = r"\s*(?:-|–|—|&#x?[0-9a-f]+;|&[nm]dash;)\s*"  # 2011–2026 however the dash is written
    years = [] if re.search(r"(?:©|&copy;|copyright)[^<]{0,40}getfullyear", low) else [
        int(y) for y in re.findall(r"(?:©|&copy;|copyright)\s*(?:(?:19|20)\d{2}" + dash + r")?((?:19|20)\d{2})(?!" + dash + r")", low)]
    if years and max(years) <= dt.date.today().year - 3:
        info["problems"].append(f"looks outdated (copyright {max(years)})")
    if secs > 5:
        info["problems"].append(f"slow to load ({secs:.0f}s)")
    if "<form" not in low and "calendly" not in low and "housecallpro" not in low and "jobber" not in low:
        info["problems"].append("no quote or booking form")
    if len(re.sub(r"<[^>]+>", " ", low).split()) < 120:
        info["problems"].append("very little content")
    emails = set(unescape(m).strip(".") for m in re.findall(r"mailto:([^\"'?>\s]+)", html, re.I))
    emails |= set(EMAIL_RE.findall(re.sub(r"<script.*?</script>", " ", html, flags=re.S | re.I)))
    info["emails"] = sorted(e.lower() for e in emails if not BAD_EMAIL.search(e))[:3]
    return info


def tier(p):
    if p["site_kind"] in ("none", "social"):
        return "A"
    if p.get("dead"):
        return "A"
    if not p.get("fetched"):
        return "C"  # site couldn't be checked from here: list it so it isn't lost
    real_problems = [x for x in p.get("problems", []) if not x.startswith("could not check")]
    if len(real_problems) >= 2 or any(k in " ".join(real_problems) for k in ("mobile", "outdated", "secure")):
        return "B" if p.get("emails") else "C"
    return None  # decent site: not a lead


def due_searches(db, args):
    if args.niche or args.city:
        niches = [args.niche] if args.niche else CONFIG["niches"]
        cities = [args.city] if args.city else CONFIG["cities"]
        return [f"{n} in {c}" for n in niches for c in cities]
    cutoff = (dt.date.today() - dt.timedelta(days=CONFIG["research_after_days"])).isoformat()
    todo = [f"{n} in {c}" for n in CONFIG["niches"] for c in CONFIG["cities"]]
    todo = [q for q in todo if db["searches"].get(q, "0000") < cutoff]
    todo.sort(key=lambda q: db["searches"].get(q, "0000"))
    return todo[: args.searches or CONFIG["searches_per_run"]]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--searches", type=int)
    ap.add_argument("--niche")
    ap.add_argument("--city")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--recheck", metavar="DATE", help="re-check the websites of leads found on DATE (YYYY-MM-DD) and rewrite that day's leads files; no searches")
    args = ap.parse_args()

    db = load_db()
    if args.recheck:
        return recheck(db, args.recheck)
    queries = due_searches(db, args)
    if args.dry_run:
        print("Searches due:", *queries, sep="\n  ")
        return
    if not queries:
        print("Nothing due: every search ran recently. Add niches or cities to config.json.")
        return

    today = dt.date.today().isoformat()
    new = []
    for q in queries:
        niche = q.split(" in ")[0]
        token, found = None, 0
        for _ in range(CONFIG["pages_per_search"]):
            res = places_search(q, token)
            for pl in res.get("places", []):
                found += 1
                pid = pl["id"]
                if pid in db["places"]:
                    continue
                p = {
                    "id": pid, "name": pl.get("displayName", {}).get("text", ""),
                    "niche": niche, "query": q, "found": today,
                    "address": pl.get("formattedAddress", ""), "phone": pl.get("nationalPhoneNumber", ""),
                    "website": pl.get("websiteUri", ""), "rating": pl.get("rating", 0),
                    "reviews": pl.get("userRatingCount", 0), "maps": pl.get("googleMapsUri", ""),
                    "status": pl.get("businessStatus", ""), "type": pl.get("primaryTypeDisplayName", {}).get("text", ""),
                    "contacted": None, "outcome": None,
                }
                p["site_kind"] = classify_site(p["website"])
                db["places"][pid] = p
                if p["status"] not in ("", "OPERATIONAL"):
                    continue
                if p["reviews"] < CONFIG["min_reviews"] or (p["rating"] or 0) < CONFIG["min_rating"]:
                    continue
                if p["site_kind"] == "site":
                    p.update(check_site(p["website"]))
                p["tier"] = tier(p)
                if p["tier"]:
                    new.append(p)
            token = res.get("nextPageToken")
            if not token:
                break
            time.sleep(2)
        db["searches"][q] = today
        save_db(db)
        print(f"{q}: {found} businesses")

    order = {"A": 0, "B": 1, "C": 2}
    # the day's file lists every lead found today, so a second run doesn't overwrite the first
    day = [p for p in db["places"].values() if p.get("found") == today and p.get("tier")]
    day.sort(key=lambda p: (order[p["tier"]], -(p["reviews"] or 0)))
    write_outputs(day, today)
    counts = {t: sum(p["tier"] == t for p in new) for t in "ABC"}
    print(f"\n{len(new)} new leads: {counts['A']} call/text (A), {counts['B']} email (B), {counts['C']} call (C)")
    if len(day) > len(new):
        print(f"({len(day)} leads found today in all, listed together in the day's file)")
    print(f"-> prospects/data/leads-{today}.md")


def recheck(db, day):
    leads = []
    for p in db["places"].values():
        if p.get("found") != day or not p.get("tier"):
            continue
        if p["site_kind"] == "site":
            for k in ("problems", "emails", "fetched", "dead"):
                p.pop(k, None)
            p.update(check_site(p["website"]))
        p["tier"] = tier(p)
        if p["tier"]:
            leads.append(p)
    save_db(db)
    order = {"A": 0, "B": 1, "C": 2}
    leads.sort(key=lambda p: (order[p["tier"]], -(p["reviews"] or 0)))
    write_outputs(leads, day)
    counts = {t: sum(p["tier"] == t for p in leads) for t in "ABC"}
    print(f"{len(leads)} leads after re-check: {counts['A']} A, {counts['B']} B, {counts['C']} C")


def write_outputs(leads, today):
    DATA.mkdir(parents=True, exist_ok=True)
    with open(DATA / f"leads-{today}.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["tier", "name", "niche", "rating", "reviews", "phone", "email", "website", "problems", "address", "maps"])
        for p in leads:
            w.writerow([p["tier"], p["name"], p["niche"], p["rating"], p["reviews"], p["phone"],
                        ", ".join(p.get("emails", [])), p["website"], "; ".join(p.get("problems", [])),
                        p["address"], p["maps"]])
    label = {"A": "No real website: call or text", "B": "Weak website, email found: email",
             "C": "Weak website, no email: call"}
    lines = [f"# Leads found {today}", ""]
    for t in "ABC":
        group = [p for p in leads if p["tier"] == t]
        if not group:
            continue
        lines += [f"## Tier {t}: {label[t]} ({len(group)})", ""]
        for p in group:
            site = {"none": "no website", "social": f"only a social page ({p['website']})"}.get(p["site_kind"], p["website"])
            lines += [f"### {p['name']}",
                      f"- {p['niche']} · {p['rating']}★ from {p['reviews']} reviews · {p['address']}",
                      f"- Phone: {p['phone'] or 'none listed'}" + (f" · Email: {', '.join(p['emails'])}" if p.get("emails") else ""),
                      f"- Website: {site}"]
            if p.get("problems"):
                lines.append(f"- Site problems: {'; '.join(p['problems'])}")
            lines += [f"- Google: {p['maps']}", f"- id: `{p['id']}`", ""]
    (DATA / f"leads-{today}.md").write_text("\n".join(lines))


if __name__ == "__main__":
    main()
