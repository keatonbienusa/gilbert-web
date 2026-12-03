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
Copy the closest existing one (`ro-and-co-cleaning`, `eco-shine-cleaning`, `the-cleaning-ladies`,
`arizona-certified-cleaners`) and change everything: content, fonts, palette (`pal`, `dark`), corner radius,
`frame` (`frame`, `circle`, `polaroids`, `offset`), background and logo. Make each site feel different from the others.
- Every fact must come from `place.json`, the business's own photos or its own material. Unknowns go in `notes` as TODO.
- Reviews: first name + last initial, quoted as written (trim with "…", never reword).
- Ratings under 4.5: set `"stars"` to show a faded fifth star, as in arizona-certified-cleaners.
- Images: `{{img:src/photos/p2.jpg|1000}}`, `{{png:src/logo.png}}`, `{{bg:<file>}}` from `backgrounds/` (unused one).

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
