// Browser test of install.html: node install/free/test_page.js  (prints PAGE OK or the failures)
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
const HERE = __dirname, page_ = 'file://' + path.join(HERE, 'install.html');
const texts = { preferences: 'preferences.txt', style: 'style.txt', project: 'project-instructions.txt', handoff: 'handoff-prompt.txt' };
(async () => {
  const fails = [], ok = m => console.log('ok   ' + m), bad = m => { fails.push(m); console.log('FAIL ' + m); };
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ acceptDownloads: true, permissions: ['clipboard-read', 'clipboard-write'] });
  const page = await ctx.newPage();
  const errors = []; page.on('pageerror', e => errors.push(String(e)));
  await page.goto(page_);
  const [popup] = await Promise.all([ctx.waitForEvent('page'), page.click('#go')]);
  popup.url().startsWith('https://claude.ai/settings/profile') || popup.url() === 'about:blank' ? ok('install button opens a tab: ' + popup.url()) : bad('install button opened ' + popup.url());
  await popup.close().catch(() => {});
  (await page.evaluate(() => navigator.clipboard.readText())) === fs.readFileSync(path.join(HERE, 'all-in-one.txt'), 'utf8') ? ok('install button copies all-in-one.txt') : bad('install button copy differs');
  await page.click('#extras summary');
  for (const [k, f] of Object.entries(texts)) {
    await page.click(`[data-copy="${k}"]`);
    const got = await page.evaluate(() => navigator.clipboard.readText());
    got === fs.readFileSync(path.join(HERE, f), 'utf8') ? ok(`copy ${k} = ${f}`) : bad(`copy ${k} differs from ${f}`);
    (await page.textContent(`[data-show="${k}"]`)) === got ? ok(`shown ${k}`) : bad(`shown ${k} differs`);
  }
  const zips = fs.readdirSync(path.join(HERE, 'zips')).filter(n => n.endsWith('.zip')).sort();
  for (const z of zips) {
    const [dl] = await Promise.all([page.waitForEvent('download'), page.click(`[data-zip="${z}"]`)]);
    const buf = fs.readFileSync(await dl.path());
    dl.suggestedFilename() === z && buf.equals(fs.readFileSync(path.join(HERE, 'zips', z))) ? ok(`download ${z}`) : bad(`download ${z} differs`);
  }
  const got = []; page.on('download', d => got.push(d.suggestedFilename()));
  await page.click('#all'); await page.waitForTimeout(900 * zips.length + 1500);
  JSON.stringify(got.sort()) === JSON.stringify(zips) ? ok(`download all: ${got.length} zips`) : bad(`download all gave ${got.length}: ${got}`);
  const links = await page.$$eval('a.btn', as => as.map(a => a.href));
  links.every(h => h.startsWith('https://claude.ai/')) ? ok(`${links.length} links to claude.ai`) : bad('link not claude.ai');
  await page.check('[data-step="prefs"] input'); await page.check('[data-step="skills"] input');
  await page.reload();
  const t = await page.textContent('#count');
  t === '2 of 6 steps done' && await page.isChecked('[data-step="prefs"] input') ? ok('ticks kept after reload') : bad(`ticks after reload: ${t}`);
  const phone = await browser.newPage({ viewport: { width: 390, height: 844 } }); await phone.goto(page_);
  (await phone.evaluate(() => document.documentElement.scrollWidth)) <= 390 ? ok('fits a phone screen') : bad('wider than a phone');
  await phone.screenshot({ path: path.join(HERE, '..', '..', 'scratch', 'free-install-phone.png'), fullPage: true }).catch(() => {});
  errors.length ? bad('page errors: ' + errors) : ok('no page errors');
  await browser.close();
  console.log(fails.length ? `PAGE FAILED (${fails.length})` : 'PAGE OK'); process.exit(fails.length ? 1 : 0);
})();
