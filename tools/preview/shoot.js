// Phone screenshot for the first outreach text, plus a quick health check.
//   node tools/preview/shoot.js ro-and-co-cleaning [more slugs...]
// Writes clients/<slug>/preview-phone.jpg: the top of the site on a 390px-wide phone, with the hero photo in view
// and the sticky call bar hidden. Prints page errors and broken images; fix those before sending.
const path = require('path');
const { chromium } = require('playwright');

(async () => {
  const slugs = process.argv.slice(2);
  if (!slugs.length) { console.error('usage: node tools/preview/shoot.js <slug> [slug...]'); process.exit(1); }
  const clients = path.resolve(__dirname, '..', '..', 'clients');
  const browser = await chromium.launch();
  let bad = 0;
  for (const slug of slugs) {
    const file = `file://${clients}/${slug}/index.html`;
    const page = await browser.newPage({ viewport: { width: 390, height: 1300 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true });
    const errors = [];
    page.on('pageerror', e => errors.push(e.message));
    page.on('console', m => m.type() === 'error' && errors.push(m.text()));
    await page.goto(file, { waitUntil: 'networkidle' });
    await page.addStyleTag({ content: '.hero{min-height:auto!important;padding-bottom:30px}.mob{display:none!important}' });
    await page.waitForTimeout(1800);
    // load lazy images too, so a picture further down the page that fails is caught
    const broken = await page.evaluate(async () => {
      const imgs = [...document.images];
      imgs.forEach(i => { i.loading = 'eager'; });
      await Promise.all(imgs.map(i => i.decode().catch(() => {})));
      return imgs.filter(i => !i.naturalWidth).length;
    });
    await page.screenshot({ path: `${clients}/${slug}/preview-phone.jpg`, type: 'jpeg', quality: 86 });
    await page.close();
    const ok = !errors.length && !broken;
    if (!ok) bad++;
    console.log(`${slug}: ${ok ? 'ok' : 'PROBLEMS'}  errors=${JSON.stringify(errors)} broken_images=${broken}  -> clients/${slug}/preview-phone.jpg`);
  }
  await browser.close();
  process.exit(bad ? 1 : 0);
})();
