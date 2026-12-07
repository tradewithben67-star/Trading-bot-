// Rendert einen Bildbereich eines Videos: node frames.cjs apple.html cfg.json outDir startFrame endFrame [fps]
const { chromium } = require('playwright'); const fs = require('fs'); const path = require('path');
(async () => {
  const [html, cfgp, out, a, b, fpsArg] = process.argv.slice(2);
  const fps = +(fpsArg || 30);
  const cfg = JSON.parse(fs.readFileSync(cfgp, 'utf8'));
  const br = await chromium.launch(); const p = await br.newPage({ viewport: { width: 1080, height: 1920 } });
  p.on('pageerror', (e) => { console.error('Seitenfehler:', e.message); process.exit(1); });
  await p.addInitScript((tl) => { window.TIMELINE = tl; }, cfg);
  await p.goto('file://' + path.resolve(html)); await p.evaluate(() => window.READY);
  for (let f = +a; f < +b; f++) {
    await p.evaluate((t) => window.renderAt(t), f / fps);
    await p.screenshot({ path: path.join(out, String(f).padStart(5, '0') + '.jpg'), type: 'jpeg', quality: 92 });
  }
  await br.close();
})();
