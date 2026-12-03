#!/usr/bin/env python3
"""Record what happened with a lead.

  python3 prospects/mark.py "Rene Home" contacted
  python3 prospects/mark.py "Rene Home" interested
  python3 prospects/mark.py "Rene Home" won --note "$350 + $35/mo"
  python3 prospects/mark.py "Rene Home" no
  python3 prospects/mark.py --list            # everything you've contacted, by status

The first argument is a Places id or part of the business name.
"""
import argparse, datetime as dt, json
from pathlib import Path

DB = Path(__file__).resolve().parent / "data" / "db.json"
STATUSES = ["contacted", "interested", "preview-sent", "won", "no"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("who", nargs="?")
    ap.add_argument("status", nargs="?", choices=STATUSES)
    ap.add_argument("--note", default="")
    ap.add_argument("--list", action="store_true")
    a = ap.parse_args()
    db = json.loads(DB.read_text()) if DB.exists() else {"places": {}, "searches": {}}

    if a.list or not a.who:
        rows = [p for p in db["places"].values() if p.get("outcome") or p.get("contacted")]
        for s in reversed(STATUSES):
            group = [p for p in rows if (p.get("outcome") or "contacted") == s]
            if group:
                print(f"\n{s.upper()} ({len(group)})")
                for p in group:
                    print(f"  {p['name']} · {p['phone']} · {p.get('note', '')}")
        return

    hits = [p for pid, p in db["places"].items() if a.who == pid or a.who.lower() in p["name"].lower()]
    if len(hits) != 1:
        names = ", ".join(p["name"] for p in hits[:8]) or "none"
        raise SystemExit(f"Need exactly one match for '{a.who}', found: {names}")
    p, today = hits[0], dt.date.today().isoformat()
    if a.status == "contacted":
        p["contacted"] = p.get("contacted") or today
    else:
        p["outcome"] = a.status
        p["contacted"] = p.get("contacted") or today
    if a.note:
        p["note"] = a.note
    p.setdefault("history", []).append([today, a.status, a.note])
    DB.write_text(json.dumps(db, indent=1, sort_keys=True))
    print(f"{p['name']}: {a.status}")


if __name__ == "__main__":
    main()
