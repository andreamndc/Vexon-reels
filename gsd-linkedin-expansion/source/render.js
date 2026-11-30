// usage: node render.js <outDir> <fps> [t1,t2,...]   (times list = preview stills only)
const { chromium } = require('playwright');
const path = require('path');
(async () => {
  const [outDir, fpsArg, times] = process.argv.slice(2);
  const fps = Number(fpsArg || 20);
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1200, height: 675 }, deviceScaleFactor: 1 });
  const logo = process.env.LOGO ? '?logo=' + encodeURIComponent(process.env.LOGO) : '';
  await page.goto('file://' + path.resolve(__dirname, 'gsd.html') + logo);
  await page.evaluate(() => document.fonts.ready);
  const stage = await page.$('#stage');
  const fn = process.env.MAP_ONLY ? 'renderMap' : 'render';
  const dur = process.env.MAP_ONLY ? 6.2 : 8.0;
  const ts = times ? times.split(',').map(Number) : [...Array(Math.round(dur * fps)).keys()].map(i => i / fps);
  for (const [i, t] of ts.entries()) {
    await page.evaluate(([fn, t]) => window[fn](t), [fn, t]);
    await stage.screenshot({ path: path.join(outDir, (times ? 't' + t : 'f' + String(i).padStart(4, '0')) + '.png') });
  }
  await browser.close();
})();
