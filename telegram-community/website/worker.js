/**
 * GoldTraderBen – Website + Lot-Rechner (Telegram Mini-App)
 * Läuft als eigener Cloudflare Worker ("www") und liest die Signal-Statistik
 * aus demselben KV-Speicher wie der Bot.
 *
 *  /            Startseite mit Live-Statistik
 *  /rechner     Lot-Rechner (auch als Mini-App im Telegram-Bot)
 *  /api/data    Statistik, Gold-Preis, EUR/USD als JSON
 *
 * Bilder werden beim Hochladen eingesetzt (__LOGO__, __ICON__).
 */

const LOGO = '__LOGO__';
const ICON = '__ICON__';
const LAUNCH = '2027-04-08T00:00:00+02:00';

export default {
  async fetch(request, env, ctx) {
    const url = new URL(request.url);
    const bot = env.BOT_USERNAME || 'GoldTraderBenBot';
    if (url.pathname === '/logo.jpg') return img(LOGO, 'image/jpeg');
    if (url.pathname === '/icon.png' || url.pathname === '/favicon.ico') return img(ICON, 'image/png');
    if (url.pathname === '/api/data') return Response.json(await data(env, ctx), { headers: { 'cache-control': 'public, max-age=60' } });
    if (url.pathname === '/rechner') return html(calcPage(bot));
    if (url.pathname === '/') return html(homePage(bot));
    return new Response('Nicht gefunden', { status: 404 });
  },
};

const img = (b64, type) =>
  new Response(Uint8Array.from(atob(b64), (c) => c.charCodeAt(0)), { headers: { 'content-type': type, 'cache-control': 'public, max-age=86400' } });
const html = (body) => new Response(body, { headers: { 'content-type': 'text/html; charset=utf-8' } });

async function getJson(u) {
  try {
    const r = await fetch(u, { headers: { 'user-agent': 'GoldTraderBen-Website', accept: 'application/json' } });
    return r.ok ? await r.json() : null;
  } catch {
    return null;
  }
}

async function data(env, ctx) {
  const cache = caches.default;
  const key = new Request('https://cache.local/api-data');
  const hit = await cache.match(key);
  if (hit) return hit.json();

  const [signals, gold, fx1, fx2] = await Promise.all([
    env.KV ? env.KV.get('signals', 'json') : null,
    getJson('https://api.gold-api.com/price/XAU'),
    getJson('https://api.frankfurter.app/latest?from=EUR&to=USD'),
    getJson('https://open.er-api.com/v6/latest/EUR'),
  ]);
  const list = Object.values(signals || {}).sort((a, b) => b.created - a.created);
  const counted = list.filter((s) => s.status !== 'cancel');
  const win = counted.filter((s) => s.status === 'win').length;
  const loss = counted.filter((s) => s.status === 'loss').length;
  const be = counted.filter((s) => s.status === 'be').length;
  const open = counted.filter((s) => !s.done).length;
  const sumR = counted.reduce((a, s) => a + (s.r || 0), 0);
  const eurusd = (fx1 && fx1.rates && fx1.rates.USD) || (fx2 && fx2.rates && fx2.rates.USD) || null;

  const out = {
    stats: { total: counted.length, win, loss, be, open, sumR: Math.round(sumR * 10) / 10, rate: win + loss ? Math.round((win / (win + loss)) * 100) : null },
    recent: list.slice(0, 8).map((s) => ({ pair: s.pair, dir: s.dir, status: s.status, r: s.r || 0, done: !!s.done, created: s.created })),
    gold: gold && Number(gold.price) ? Number(gold.price) : null,
    eurusd,
    updated: Date.now(),
  };
  ctx.waitUntil(cache.put(key, new Response(JSON.stringify(out), { headers: { 'cache-control': 'max-age=60' } })));
  return out;
}

// ─────────────────────────────────────────────────────────────────────
//  GEMEINSAMES DESIGN
// ─────────────────────────────────────────────────────────────────────

const HEAD = (title, extra = '') => `<!doctype html><html lang="de"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>${title}</title>
<meta name="description" content="GoldTraderBen – Gold-Trading-Community auf Telegram: Signale mit Entry-Zone, tägliches Gold-Briefing, Volatilitäts-Alarme und ehrliche Live-Statistik.">
<meta name="theme-color" content="#000000">
<meta property="og:title" content="GoldTraderBen"><meta property="og:description" content="Gold-Trading. Ehrlich & transparent."><meta property="og:image" content="/logo.jpg">
<link rel="icon" href="/icon.png"><link rel="apple-touch-icon" href="/icon.png">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Poppins:wght@600;700;800&family=Inter:wght@400;500;600&family=JetBrains+Mono:wght@500&display=swap">
${extra}
<style>
/* Schwarz wie das Logo, Gold für Gewinne/Akzente, Silber für Neutrales */
:root{--bg:#000;--surface:#0b0b0c;--raise:#131315;--line:#1f1f23;--fg:#f3f1ea;--muted:#9b988f;--gold:#e8b84a;--gold-soft:#e8b84a1f;--silver:#8a8f96;--loss:#c0574c;
--display:"Poppins",system-ui,sans-serif;--body:"Inter",-apple-system,system-ui,sans-serif;--mono:"JetBrains Mono",ui-monospace,monospace;color-scheme:dark}
*{box-sizing:border-box}html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.6 var(--body)}
a{color:inherit}
.wrap{max-width:1040px;margin:0 auto;padding-left:max(20px,env(safe-area-inset-left));padding-right:max(20px,env(safe-area-inset-right))}
h1,h2,h3{font-family:var(--display);line-height:1.1;margin:0;text-wrap:balance}
.eyebrow{font:600 12px/1 var(--body);letter-spacing:.16em;text-transform:uppercase;color:var(--gold)}
.muted{color:var(--muted)}
.btn{display:inline-flex;align-items:center;justify-content:center;gap:10px;padding:14px 22px;border-radius:999px;font:600 16px var(--body);text-decoration:none;border:1px solid var(--line);background:var(--raise);color:var(--fg);cursor:pointer}
.btn.gold{background:var(--gold);border-color:var(--gold);color:#120d02}
.btn:focus-visible,input:focus-visible,.chip:focus-visible{outline:2px solid var(--gold);outline-offset:3px}
.card{background:var(--surface);border:1px solid var(--line);border-radius:18px}
.num{font-variant-numeric:tabular-nums}
/* Rechner */
.calc{padding:22px;display:grid;gap:18px}
.field{display:grid;gap:8px}
.field label{font-size:13px;font-weight:600;color:var(--muted)}
.inp{display:flex;align-items:center;background:var(--raise);border:1px solid var(--line);border-radius:12px;padding:0 14px}
.inp input{flex:1;min-width:0;background:none;border:0;color:var(--fg);font:600 20px var(--mono);padding:13px 0}
.inp input:focus{outline:none}.inp:focus-within{border-color:var(--gold)}
.inp span{color:var(--muted);font:500 14px var(--mono)}
.chips{display:flex;gap:8px;flex-wrap:wrap}
.chip{border:1px solid var(--line);background:var(--raise);color:var(--fg);border-radius:999px;padding:8px 14px;font:600 14px var(--body);cursor:pointer}
.chip.on{border-color:var(--gold);background:var(--gold-soft);color:var(--gold)}
.result{border-radius:16px;background:linear-gradient(180deg,#17130a,#0d0b07);border:1px solid #3a2f14;padding:20px;display:grid;gap:6px;text-align:center}
.result .big{font:800 44px/1 var(--display);color:var(--gold)}
.result .rows{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-top:10px;text-align:left}
.result .rows div{background:#00000055;border-radius:10px;padding:10px 12px;display:grid}
.result .rows small{color:var(--muted);font-size:12px}
.result .rows b{font:600 16px var(--mono)}
.warn{color:var(--loss);font-size:14px}
.note{font-size:13px;color:var(--muted)}
@media (prefers-reduced-motion:reduce){*{transition:none!important}}
</style></head>`;

const CALC = `
<div class="calc card" id="calc">
  <div class="field"><label for="bal">Kontogröße</label><div class="inp"><input id="bal" inputmode="decimal" value="600"><span>€</span></div></div>
  <div class="field"><label for="risk">Risiko pro Trade</label>
    <div class="chips" role="group" aria-label="Risiko"><button class="chip" data-r="0.5">0,5 %</button><button class="chip on" data-r="1">1 %</button><button class="chip" data-r="2">2 %</button><button class="chip" data-r="3">3 %</button></div>
    <div class="inp"><input id="risk" inputmode="decimal" value="1"><span>%</span></div></div>
  <div class="field"><label for="sl">Abstand zum Stop-Loss</label>
    <div class="inp"><input id="sl" inputmode="decimal" value="5"><span>$ · <b id="slp">50</b> Pips</span></div></div>
  <div class="result" aria-live="polite">
    <small class="muted">Deine Lotgröße für Gold (XAU/USD)</small>
    <div class="big num" id="lots">0,06 Lot</div>
    <div class="warn" id="warn" hidden></div>
    <div class="rows">
      <div><small>Risiko in €</small><b class="num" id="riskEur">6,00 €</b></div>
      <div><small>Risiko in $</small><b class="num" id="riskUsd">–</b></div>
      <div><small>Pro 1 $ Bewegung</small><b class="num" id="perDollar">–</b></div>
      <div><small>EUR/USD</small><b class="num" id="fx">–</b></div>
    </div>
  </div>
  <p class="note">Berechnet mit 1 Lot = 100 Unzen (1 $ Bewegung = 100 $ pro Lot) – Standard bei den meisten Brokern. Abgerundet auf 0,01 Lot. Keine Finanzberatung.</p>
</div>`;

const CALC_JS = `
<script>
(() => {
  const $ = (id) => document.getElementById(id);
  const num = (v) => Number(String(v).replace(',', '.'));
  const de = (n, d = 2) => n.toLocaleString('de-DE', { minimumFractionDigits: d, maximumFractionDigits: d });
  let fx = 1.08;
  const calc = () => {
    const bal = num($('bal').value), risk = num($('risk').value), sl = num($('sl').value);
    $('slp').textContent = isFinite(sl) ? Math.round(sl * 10).toLocaleString('de-DE') : '–';
    document.querySelectorAll('.chip').forEach((c) => c.classList.toggle('on', num(c.dataset.r) === risk));
    const warn = $('warn'); warn.hidden = true;
    if (!(bal > 0 && risk > 0 && sl > 0)) { $('lots').textContent = '–'; return; }
    const riskEur = bal * risk / 100, riskUsd = riskEur * fx;
    const raw = riskUsd / (sl * 100), lots = Math.floor(raw * 100 + 1e-9) / 100;
    $('lots').textContent = de(lots) + ' Lot';
    $('riskEur').textContent = de(riskEur) + ' €';
    $('riskUsd').textContent = de(riskUsd) + ' $';
    $('perDollar').textContent = de(lots * 100) + ' $';
    $('fx').textContent = de(fx, 4);
    if (lots < 0.01) { warn.hidden = false; warn.textContent = 'Unter 0,01 Lot – Stop zu weit oder Risiko zu klein. Kleinster Trade: 0,01 Lot.'; }
    else if (risk > 2) { warn.hidden = false; warn.textContent = 'Mehr als 2 % Risiko pro Trade ist sehr aggressiv.'; }
  };
  ['bal', 'risk', 'sl'].forEach((id) => $(id).addEventListener('input', calc));
  document.querySelectorAll('.chip').forEach((c) => c.addEventListener('click', () => { $('risk').value = c.dataset.r.replace('.', ','); calc(); }));
  try { const v = localStorage.getItem('gtb-bal'); if (v) $('bal').value = v; } catch {}
  $('bal').addEventListener('change', () => { try { localStorage.setItem('gtb-bal', $('bal').value); } catch {} });
  calc();
  fetch('/api/data').then((r) => r.json()).then((d) => { if (d.eurusd) { fx = d.eurusd; calc(); } window.GTB_DATA = d; document.dispatchEvent(new Event('gtb-data')); }).catch(() => {});
})();
</script>`;

// ─────────────────────────────────────────────────────────────────────
//  LOT-RECHNER (Mini-App)
// ─────────────────────────────────────────────────────────────────────

function calcPage(bot) {
  return `${HEAD('Lot-Rechner · GoldTraderBen', '<script src="https://telegram.org/js/telegram-web-app.js"></script>')}
<body>
<main class="wrap" style="padding-block:20px 32px;display:grid;gap:16px;max-width:560px">
  <header style="display:flex;align-items:center;gap:12px">
    <img src="/icon.png" alt="" width="44" height="44" style="border-radius:50%">
    <div><div class="eyebrow">GoldTraderBen</div><h1 style="font-size:24px">Lot-Rechner</h1></div>
  </header>
  ${CALC}
  <a class="btn" id="back" href="https://t.me/${bot}">Zurück zum Bot</a>
</main>
${CALC_JS}
<script>
  const tg = window.Telegram && window.Telegram.WebApp;
  if (tg && tg.initData !== undefined) { tg.ready(); tg.expand(); tg.setHeaderColor('#000000'); tg.setBackgroundColor('#000000');
    document.getElementById('back').addEventListener('click', (e) => { if (tg.close) { e.preventDefault(); tg.close(); } }); }
</script>
</body></html>`;
}

// ─────────────────────────────────────────────────────────────────────
//  STARTSEITE
// ─────────────────────────────────────────────────────────────────────

function homePage(bot) {
  const join = `https://t.me/${bot}?start=links`;
  return `${HEAD('GoldTraderBen')}
<style>
.top{position:sticky;top:0;z-index:5;background:#000000e6;backdrop-filter:blur(10px);border-bottom:1px solid var(--line)}
.top .wrap{display:flex;align-items:center;gap:12px;padding-block:12px}
.top .name{font:700 18px var(--display);flex:1}
.top .btn{padding:10px 16px;font-size:14px}
.hero{display:grid;grid-template-columns:1.05fr .95fr;gap:40px;align-items:center;padding-block:56px 40px}
.hero h1{font-size:clamp(38px,6vw,64px);letter-spacing:-.02em}
.hero h1 em{font-style:normal;color:var(--gold)}
.hero p.lead{font-size:18px;color:var(--muted);max-width:52ch;margin:18px 0 26px}
.hero .ctas{display:flex;gap:12px;flex-wrap:wrap}
.hero img{width:100%;max-width:460px;justify-self:center;border-radius:50%;box-shadow:0 0 0 1px var(--line),0 30px 80px #e8b84a14}
.price{margin-top:22px;display:inline-flex;gap:10px;align-items:center;font:500 14px var(--mono);color:var(--muted)}
.price b{color:var(--fg)}
.dot{width:8px;height:8px;border-radius:50%;background:var(--gold);box-shadow:0 0 12px var(--gold)}
section{padding-block:44px}
.sec-head{display:grid;gap:8px;margin-bottom:24px}
.sec-head h2{font-size:clamp(28px,4vw,38px)}
.kpis{display:grid;grid-template-columns:repeat(4,1fr);gap:12px}
.kpi{padding:18px;display:grid;gap:4px}
.kpi small{color:var(--muted);font-size:13px}
.kpi b{font:700 30px var(--display)}
.kpi b.gold{color:var(--gold)}
.badge{display:inline-block;font:600 12px var(--body);padding:4px 10px;border-radius:999px;background:var(--gold-soft);color:var(--gold);border:1px solid #e8b84a40}
.recent{margin-top:14px;overflow-x:auto}
table{width:100%;border-collapse:collapse;font-size:15px}
th,td{text-align:left;padding:12px 16px;border-bottom:1px solid var(--line);white-space:nowrap}
th{color:var(--muted);font-weight:600;font-size:13px}
tr:last-child td{border-bottom:0}
.st{font-weight:600}.st.win{color:var(--gold)}.st.loss{color:var(--loss)}.st.be,.st.open,.st.cancel{color:var(--silver)}
.empty{padding:22px;color:var(--muted)}
.count{display:grid;grid-template-columns:1fr auto;gap:24px;align-items:center;padding:28px}
.count .digits{display:flex;gap:10px}
.count .digits div{background:var(--raise);border:1px solid var(--line);border-radius:14px;padding:12px 14px;text-align:center;min-width:76px}
.count .digits b{display:block;font:800 30px var(--display);color:var(--gold)}
.count .digits small{color:var(--muted);font-size:12px}
.feats{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}
.feat{padding:22px;display:grid;gap:8px;align-content:start}
.feat .ic{font-size:24px}
.feat h3{font-size:19px}
.feat p{margin:0;color:var(--muted);font-size:15px}
.calcwrap{display:grid;grid-template-columns:.9fr 1.1fr;gap:28px;align-items:start}
.cta{padding:36px;text-align:center;display:grid;gap:14px;justify-items:center;background:radial-gradient(120% 140% at 50% 0%,#1a1508,#0b0b0c 60%)}
.cta h2{font-size:clamp(26px,4vw,36px)}
footer{border-top:1px solid var(--line);padding-block:28px 40px;color:var(--muted);font-size:13px}
@media (max-width:860px){.hero{grid-template-columns:1fr;padding-top:32px}.hero img{max-width:320px;order:-1}.kpis{grid-template-columns:repeat(2,1fr)}.feats{grid-template-columns:1fr 1fr}.calcwrap{grid-template-columns:1fr}.count{grid-template-columns:1fr}}
@media (max-width:520px){.feats{grid-template-columns:1fr}.count .digits div{min-width:0;flex:1}.top .name{font-size:16px}}
</style>
<body>
<div class="top"><div class="wrap"><img src="/icon.png" alt="" width="34" height="34" style="border-radius:50%"><span class="name">GoldTraderBen</span><a class="btn gold" href="${join}">Beitreten</a></div></div>

<main>
<div class="wrap hero">
  <div>
    <span class="eyebrow">Gold-Trading-Community · Telegram</span>
    <h1 style="margin-top:14px">Gold traden.<br><em>Ehrlich</em> &amp; transparent.</h1>
    <p class="lead">Signale mit Entry-Zone, Stop und Zielen, ein tägliches Gold-Briefing, Live-Alarme bei starken Bewegungen und eine Statistik, die nichts versteckt – alles kostenlos auf Telegram.</p>
    <div class="ctas"><a class="btn gold" href="${join}">Kostenlos beitreten</a><a class="btn" href="#rechner">Lot-Rechner</a></div>
    <div class="price"><span class="dot"></span>XAU/USD <b class="num" id="gold">–</b></div>
  </div>
  <img src="/logo.jpg" alt="GoldTraderBen Logo: GTB aus Glas vor einem Gold-Chart" width="460" height="460">
</div>

<section class="wrap" id="statistik">
  <div class="sec-head"><span class="eyebrow">Live-Statistik</span><h2>Jedes Signal zählt. Auch die Verluste.</h2>
  <p class="muted" style="margin:0">Die Zahlen kommen direkt aus dem Signal-Bot – automatisch, ohne Nachbearbeitung. <span class="badge" id="phase">Demo-Phase</span></p></div>
  <div class="kpis">
    <div class="kpi card"><small>Trefferquote</small><b class="num gold" id="k-rate">–</b></div>
    <div class="kpi card"><small>Ergebnis</small><b class="num" id="k-r">–</b></div>
    <div class="kpi card"><small>Signale</small><b class="num" id="k-total">–</b></div>
    <div class="kpi card"><small>✅ / ❌ / ⚖️</small><b class="num" id="k-wlb">–</b></div>
  </div>
  <div class="card recent"><table><thead><tr><th>Datum</th><th>Signal</th><th>Status</th><th>Ergebnis</th></tr></thead><tbody id="recent"><tr><td colspan="4" class="empty">Lade Signale …</td></tr></tbody></table></div>
  <p class="note" style="margin-top:10px">R = Vielfaches des Risikos (Abstand Entry ➜ Stop). Stornierte Signale zählen nicht.</p>
</section>

<section class="wrap">
  <div class="card count">
    <div><span class="eyebrow">Road to …</span><h2 style="font-size:clamp(24px,3.5vw,32px);margin-top:10px">Echtgeld-Start am 8. April 2027</h2><p class="muted" style="margin:8px 0 0">Ab dann trade ich live mit 600 € Startkapital – jeder Trade öffentlich.</p></div>
    <div class="digits" aria-label="Countdown"><div><b class="num" id="cd-d">–</b><small>Tage</small></div><div><b class="num" id="cd-h">–</b><small>Std.</small></div><div><b class="num" id="cd-m">–</b><small>Min.</small></div></div>
  </div>
</section>

<section class="wrap">
  <div class="sec-head"><span class="eyebrow">Was dich erwartet</span><h2>Alles für Gold. An einem Ort.</h2></div>
  <div class="feats">
    <div class="feat card"><span class="ic">📈</span><h3>Signale</h3><p>Entry-Zone, Stop-Loss, bis zu drei Ziele – mit Pips und Chance-Risiko. Updates kommen direkt unter dem Signal.</p></div>
    <div class="feat card"><span class="ic">☀️</span><h3>Gold-Briefing</h3><p>Jeden Werktag morgens: Gold-Preis, Veränderung und die wichtigen Uhrzeiten des Tages.</p></div>
    <div class="feat card"><span class="ic">⚡</span><h3>Volatilitäts-Alarm</h3><p>Bewegt sich Gold doppelt so stark wie normal, kommt sofort ein Alarm – mit möglichen Gründen.</p></div>
    <div class="feat card"><span class="ic">🏆</span><h3>Challenges</h3><p>Jeden Montag eine Aufgabe und eine Gold-Prognose, freitags Auflösung und Quiz.</p></div>
    <div class="feat card"><span class="ic">💬</span><h3>Community</h3><p>Talk, Chart-Analysen, Education, Wins &amp; Losses und Q&amp;A – sauber sortiert in Themen.</p></div>
    <div class="feat card"><span class="ic">🤖</span><h3>Eigener Bot</h3><p>Regeln, FAQ, Performance und der Lot-Rechner – alles mit einem Tipp in Telegram.</p></div>
  </div>
</section>

<section class="wrap" id="rechner">
  <div class="calcwrap">
    <div class="sec-head"><span class="eyebrow">Werkzeug</span><h2>Lot-Rechner für Gold</h2>
      <p class="muted" style="margin:0">Wie groß darf deine Position sein? Kontogröße, Risiko und Stop eingeben – fertig. Den Rechner gibt es auch direkt im Telegram-Bot.</p></div>
    ${CALC}
  </div>
</section>

<section class="wrap">
  <div class="card cta"><h2>Bereit für Gold?</h2><p class="muted" style="margin:0;max-width:46ch">Tritt der Community bei – kostenlos. Der Bot schickt dir alle Kanäle und die Regeln.</p><a class="btn gold" href="${join}">Jetzt beitreten</a></div>
</section>
</main>

<footer><div class="wrap">
  <p style="margin:0 0 8px"><b style="color:var(--fg)">⚠️ Risikohinweis:</b> Alle Inhalte dienen ausschließlich der Bildung und Information und sind keine Anlage-, Finanz- oder Steuerberatung. Trading mit Gold, CFDs und Hebelprodukten ist mit hohen Verlustrisiken bis zum Totalverlust verbunden. Vergangene Ergebnisse sind keine Garantie für die Zukunft.</p>
  <p style="margin:0">© ${new Date().getFullYear()} GoldTraderBen</p>
</div></footer>

${CALC_JS}
<script>
(() => {
  const $ = (id) => document.getElementById(id);
  const de = (n, d = 1) => n.toLocaleString('de-DE', { minimumFractionDigits: d, maximumFractionDigits: d });
  // Countdown
  const launch = new Date('${LAUNCH}').getTime();
  const tick = () => { let ms = Math.max(0, launch - Date.now()); const d = Math.floor(ms / 864e5); ms -= d * 864e5; const h = Math.floor(ms / 36e5); ms -= h * 36e5; const m = Math.floor(ms / 6e4);
    $('cd-d').textContent = d; $('cd-h').textContent = h; $('cd-m').textContent = m; $('phase').textContent = Date.now() < launch ? 'Demo-Phase bis 8. April 2027' : 'Echtgeld'; };
  tick(); setInterval(tick, 30000);
  // Statistik
  const STATUS = { win: ['Gewinn', 'win'], loss: ['Verlust', 'loss'], be: ['Break-Even', 'be'], open: ['Läuft', 'open'], cancel: ['Storniert', 'cancel'] };
  const render = () => {
    const d = window.GTB_DATA; if (!d) return;
    if (d.gold) $('gold').textContent = '$' + d.gold.toLocaleString('de-DE', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
    const s = d.stats;
    $('k-rate').textContent = s.rate === null ? '–' : s.rate + ' %';
    $('k-r').textContent = s.total ? (s.sumR >= 0 ? '+' : '−') + de(Math.abs(s.sumR)) + 'R' : '–';
    $('k-total').textContent = s.total;
    $('k-wlb').textContent = s.win + ' / ' + s.loss + ' / ' + s.be;
    const tb = $('recent');
    if (!d.recent.length) { tb.innerHTML = '<tr><td colspan="4" class="empty">Die Statistik startet mit dem ersten Signal.</td></tr>'; return; }
    tb.innerHTML = d.recent.map((x) => {
      const st = !x.done && x.status !== 'cancel' ? (x.status === 'win' ? ['Läuft · im Gewinn', 'win'] : STATUS.open) : (STATUS[x.status] || STATUS.open);
      const gold = /^XAU/.test(x.pair); const dir = gold ? (x.dir === 'LONG' ? 'BUY' : 'SELL') : x.dir;
      const r = x.status === 'cancel' || (!x.done && !x.r) ? '–' : (x.r > 0 ? '+' : x.r < 0 ? '−' : '±') + de(Math.abs(x.r)) + 'R';
      const date = new Date(x.created).toLocaleDateString('de-DE', { day: '2-digit', month: '2-digit' });
      return '<tr><td class="num">' + date + '</td><td>' + (x.dir === 'LONG' ? '🟢 ' : '🔴 ') + String(x.pair).replace(/[<>&"]/g, '') + ' ' + dir + '</td><td class="st ' + st[1] + '">' + st[0] + '</td><td class="num">' + r + '</td></tr>';
    }).join('');
  };
  document.addEventListener('gtb-data', render); render();
})();
</script>
</body></html>`;
}
