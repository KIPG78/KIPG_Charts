// Render each named <g> layer of wheel-of-24.svg to its own transparent PNG,
// plus the flattened composite, for assembly into a layered PSD.
// usage: node render_layers.js  -> layers/00-composite.png, layers/01-*.png ...
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

(async () => {
  const dir = path.join(__dirname, 'layers');
  fs.rmSync(dir, { recursive: true, force: true });
  fs.mkdirSync(dir);
  const svg = fs.readFileSync(path.join(__dirname, 'wheel-of-24.svg'), 'utf8');
  const names = JSON.parse(fs.readFileSync(path.join(__dirname, 'layers.json'), 'utf8'));
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 3840, height: 2160 }, deviceScaleFactor: 1 });
  await page.setContent(`<!doctype html><html><body style="margin:0;background:transparent">${svg}</body></html>`);
  await page.evaluate(() => document.fonts.ready);
  const clip = { x: 0, y: 0, width: 3840, height: 2160 };

  await page.screenshot({ path: path.join(dir, '00-composite.png'), clip });
  for (let i = 0; i < names.length; i++) {
    const id = `layer-${String(i + 1).padStart(2, '0')}`;
    await page.evaluate((id) => {
      document.querySelectorAll('svg > g[id^="layer-"]').forEach(g => {
        g.style.display = g.id === id ? '' : 'none';
      });
    }, id);
    await page.screenshot({ path: path.join(dir, `${id}.png`), clip, omitBackground: true });
  }
  await browser.close();
  console.log('rendered composite +', names.length, 'layers');
})();
