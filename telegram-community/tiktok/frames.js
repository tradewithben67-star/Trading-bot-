// Rendert jedes Bild der Animation (render.html) als JPG.
// node frames.js render.html timeline.json ausgabeOrdner fps
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

(async () => {
  const [html, tlPath, outDir, fpsArg] = process.argv.slice(2);
  const fps = Number(fpsArg || 30);
  const timeline = JSON.parse(fs.readFileSync(tlPath, 'utf8'));
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: 1 });
  await page.addInitScript((tl) => { window.TIMELINE = tl; }, timeline);
  await page.goto('file://' + path.resolve(html));
  await page.evaluate(() => window.READY);
  const n = Math.ceil(timeline.duration * fps);
  for (let f = 0; f < n; f++) {
    await page.evaluate((t) => window.renderAt(t), f / fps);
    await page.screenshot({ path: path.join(outDir, String(f).padStart(5, '0') + '.jpg'), type: 'jpeg', quality: 90 });
    if (f % 150 === 0) process.stdout.write(`  Bild ${f}/${n}\n`);
  }
  await browser.close();
})();
