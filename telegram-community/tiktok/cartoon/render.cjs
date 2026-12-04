// Rendert cartoon.html zu MP4 (ohne Ton) – oder einzelne Standbilder.
//   node render.cjs video out.mp4 [fps=30] [teile=4]
//   node render.cjs stills ordner 1.5 7.2 …
const { chromium } = require('playwright');
const { spawn } = require('child_process');
const path = require('path');
const fs = require('fs');

const PAGE = 'file://' + path.join(__dirname, 'cartoon.html');

async function open(browser) {
  const p = await browser.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: 1 });
  await p.goto(PAGE);
  await p.evaluate(async () => { await Promise.all(['Bangers', 'Fredoka', 'Patrick Hand'].map((f) => document.fonts.load(`40px "${f}"`))); await document.fonts.ready; });
  return p;
}

async function chunk(browser, from, to, fps, file) {
  const p = await open(browser);
  const ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', String(fps), '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-pix_fmt', 'yuv420p', file], { stdio: ['pipe', 'inherit', 'inherit'] });
  for (let f = from; f < to; f++) {
    await p.evaluate((t) => window.renderAt(t), f / fps);
    const buf = await p.screenshot({ type: 'jpeg', quality: 93 });
    if (!ff.stdin.write(buf)) await new Promise((r) => ff.stdin.once('drain', r));
    if ((f - from) % 150 === 0) console.log(`${path.basename(file)}: ${f - from}/${to - from}`);
  }
  ff.stdin.end();
  await new Promise((r) => ff.on('close', r));
  await p.close();
}

(async () => {
  const [mode, out, ...rest] = process.argv.slice(2);
  const browser = await chromium.launch();
  if (mode === 'stills') {
    fs.mkdirSync(out, { recursive: true });
    const p = await open(browser);
    for (const t of rest.map(Number)) { await p.evaluate((x) => window.renderAt(x), t); await p.screenshot({ path: path.join(out, `t${String(t.toFixed(2)).padStart(6, '0')}.png`) }); }
  } else {
    const fps = Number(rest[0] || 30), parts = Number(rest[1] || 4);
    const p = await open(browser); const dur = await p.evaluate(() => window.DUR); await p.close();
    const total = Math.round(dur * fps), per = Math.ceil(total / parts), tmp = out + '.parts';
    fs.mkdirSync(tmp, { recursive: true });
    const files = [];
    await Promise.all([...Array(parts)].map((_, i) => { const f = path.join(tmp, `p${i}.mp4`); files.push(f); return chunk(browser, i * per, Math.min(total, (i + 1) * per), fps, f); }));
    fs.writeFileSync(path.join(tmp, 'list.txt'), files.map((f) => `file '${f}'`).join('\n'));
    await new Promise((r) => spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', path.join(tmp, 'list.txt'), '-c', 'copy', '-movflags', '+faststart', out], { stdio: 'inherit' }).on('close', r));
    fs.rmSync(tmp, { recursive: true, force: true });
    console.log('fertig:', out, `${dur}s`);
  }
  await browser.close();
})();
