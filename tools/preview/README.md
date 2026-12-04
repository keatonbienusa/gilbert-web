# Preview sites

How a lead becomes a preview site and a phone screenshot for the first text.
Rules for content live in CLAUDE.md ("When a lead is interested"); this is the how.

## 1. Gather the facts
```bash
python3 tools/preview/fetch_place.py "Business Name"
```
Writes `clients/<slug>/src/place.json` (listing + up to 5 reviews), the business's own photos in
`src/photos/`, and `src/contact-sheet.jpg` to choose from. Prints reviews, hours and the website check.
Also search the web for the business (other pages, flyers, a parked or "coming soon" domain): details found
there are fine to use if they're the business's own.

## 2. Write `clients/<slug>/site.json`
Copy the closest existing one and change everything: content, fonts, palette (`pal`, `dark`), corner radius,
`frame`, background and logo. Make each site feel different from the others. Hero frames and the stage markup they expect:
- `frame` (ro-and-co-cleaning, code-3-pool-cleaning): outlined rectangle.
- `circle` (eco-shine-cleaning, motley-pros): round photo, `<div class="ring">` behind.
- `polaroids` (the-cleaning-ladies): three pinned prints, needs three photos.
- `offset` (arizona-certified-cleaners): photo over a coloured slab, `<div class="slab">`.
- `arch` (sunset-carpet-cleaning): sun-shaped arch, `<div class="sun">` behind.
- `wave` (tropical-pool): morphing blob, `<div class="blob">` behind.
- `tilt` (junk-away-and-cleaning): tilted print over a striped band, `<div class="stripe">`, optional `<span class="tag">` label.
A wide photo in a tall frame crops people out: override the frame's size inline in `stage` (see junk-away-and-cleaning).
- Every fact must come from `place.json`, the business's own photos or its own material. Unknowns go in `notes` as TODO.
- Reviews: first name + last initial, quoted as written (trim with "…", never reword).
- Ratings under 4.5: set `"stars"` to show a faded fifth star, as in arizona-certified-cleaners.
- Images: `{{img:src/photos/p2.jpg|1000}}`, `{{png:src/logo.png}}`, `{{bg:<file>}}` from `backgrounds/` (unused one).
- No photos of their own on Google? Use CC0 stock in `src/stock/` for the hero, leave `work.photos` empty, say so in
  `notes`, and never caption stock as their work (motley-pros, tropical-pool).
- Check any website painted on their van, trailer or flyer too: Sunset's van domain turned out to be parked.

## 3. Build and screenshot
```bash
python3 tools/preview/build.py <slug>
```
```bash
node tools/preview/shoot.js <slug>
```
`index.html` is a single file with images embedded. Open it and read it through, then look at
`preview-phone.jpg`: that's what gets texted.

`clients/legacy-steamers` was built by hand before this tool existed, and `clients/rene-home-cleaning` is the
original reference; neither has a site.json.

## 4. Send folder
Write `outreach/send-DATE.md` in the format of `outreach/send-2026-12-05.md`, then:
```bash
python3 tools/send_folder.py outreach/send-DATE.md
```
It checks every text and voicemail against `outreach/STYLE.md` (length, em dashes, the "Never" phrases, emojis, caps,
prices, ads, repeated openings) and stops if anything fails. Then it writes `outreach/send-DATE/`, one folder per business
with the text, voicemail, screenshot, preview and a README. `--check` only runs the checks.
