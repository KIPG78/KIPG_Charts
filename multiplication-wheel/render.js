// Render wheel-of-24.svg to PNG with the pre-installed Chromium.
// usage: node render.js [scale]   (scale 1 = 3840x2160 UHD, 2 = 7680x4320 8K)
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

(async () => {
  const scale = Number(process.argv[2] || 1);
  const svg = fs.readFileSync(path.join(__dirname, 'wheel-of-24.svg'), 'utf8');
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 3840, height: 2160 }, deviceScaleFactor: scale });
  await page.setContent(`<!doctype html><html><body style="margin:0;background:#061629">${svg}</body></html>`);
  await page.evaluate(() => document.fonts.ready);
  const name = scale === 1 ? 'wheel-of-24-uhd.png' : `wheel-of-24-${3840 * scale}x${2160 * scale}.png`;
  await page.screenshot({ path: path.join(__dirname, name), clip: { x: 0, y: 0, width: 3840, height: 2160 } });
  await browser.close();
  console.log('wrote', name);
})();
