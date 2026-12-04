# gilbert-web

A one-person web design business in Gilbert, AZ. We find local service businesses with no website
(or a weak one), write personal outreach the owner sends by hand, and build a preview site for anyone
who's interested. Outreach is never sent automatically: the owner reviews and sends every message.

## Layout
- `prospects/config.json`: niches, cities, filters, searches per run.
- `prospects/find.py`: searches the Google Places API (New), checks websites, writes `prospects/data/leads-DATE.md` and `.csv`. Everything ever found is in `prospects/data/db.json`, so each business is reported once.
- `prospects/mark.py`: record outcomes (contacted / interested / preview-sent / won / no). `--list` shows the pipeline.
- `outreach/STYLE.md`: the rules every message follows. Read it before writing any outreach.
- `outreach/drafts-DATE.md`: the day's drafts.
- `tools/preview/`: builds preview sites (`fetch_place.py` gathers facts and the business's own photos, `build.py` turns `clients/<slug>/site.json` into `index.html`, `shoot.js` takes the phone screenshot). Steps in `tools/preview/README.md`.
- `tools/send_folder.py`: checks a send list (`outreach/send-DATE.md`) against STYLE.md and splits it into one folder per business.
- `clients/<business-slug>/index.html`: preview sites. `clients/rene-home-cleaning/` is the reference design: copy its structure, look and scroll effects for new sites, and change content, colours and icons to fit the business.

## Daily routine ("run today's prospects")
1. `python3 prospects/find.py` (needs the Places API key; see below).
2. Read `prospects/data/leads-DATE.md`.
3. Write `outreach/drafts-DATE.md`: for each lead, a heading with name, phone/email and Google link, then
   - Tier A (no real website): one text message, plus a 2-line voicemail/call opener.
   - Tier B (weak website, email found): one email with subject line.
   - Tier C (weak website, no email): one text message mentioning the specific site problem.
   Follow `outreach/STYLE.md` exactly. Every draft must be specific to that business and sound human. Before finishing, re-check every draft against the "Never" list.
4. Commit and push.

## When a lead is interested
Build `clients/<slug>/index.html` from the reference design using only true facts about the business
(Google listing details, real reviews with first name + last initial, services they really offer).
Never invent prices, reviews, credentials, years in business or guarantees. Leave a clear TODO for unknowns.
Keep it a local file: do not publish a real business's site to a public link until the owner has agreed.
Tailor each preview to what the business really does (read its reviews and photos), with its own colours and character but the reference design's scroll effects.
Images: only photos the business uploaded itself (not customers' photos) plus free-licence (CC0) stock for backgrounds; note which is which in the file.
Embed images in index.html as data URIs so the single file opens with pictures in the app viewer.
Save a phone screenshot as `clients/<slug>/preview-phone.jpg`: the first text sends that screenshot, and the link only goes out after they say yes.
Use the tools in `tools/preview/` (see its README) rather than hand-copying a page.
Then `python3 prospects/mark.py "<name>" preview-sent`.

## Places API key
`find.py` sends `GOOGLE_PLACES_API_KEY` in the `X-Goog-Api-Key` header when that variable is set.
If a cloud network secret for places.googleapis.com is configured instead, it is added by the proxy.

## Sender details for outreach
Name: Keaton Bienusa (texts are signed with the first name, Keaton)
Mailing address for email signatures (CAN-SPAM): TODO (ask the owner; a PO box is fine)
