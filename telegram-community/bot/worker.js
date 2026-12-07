/**
 * ════════════════════════════════════════════════════════════════════
 *  TRADING COMMUNITY BOT  ·  läuft kostenlos auf Cloudflare Workers
 * ════════════════════════════════════════════════════════════════════
 *
 *  Kein PC nötig: Dieser Code läuft 24/7 in der Cloud (Cloudflare).
 *  Einrichtung komplett über iPad oder Handy – siehe README.md.
 *
 *  ── Pflicht-Einstellungen (Cloudflare → Settings → Variables) ──────
 *   BOT_TOKEN            (Secret)  Token von @BotFather
 *   WEBHOOK_SECRET       (Secret)  Eigenes Passwort, nur Buchstaben/Zahlen
 *   ADMIN_IDS                      Deine Telegram-User-ID(s), Komma-getrennt
 *
 *  ── Chats ───────────────────────────────────────────────────────────
 *   BRAND_NAME                     z. B. "GoldTraderBen"
 *   COMMUNITY_GROUP_ID             ID der Community-Gruppe (-100…)
 *   SIGNALS_CHANNEL_ID             ID des Signals-Kanals   (-100…)
 *   NEWS_CHANNEL_ID                ID des News-Kanals      (-100…)
 *
 *  ── Topic-IDs in der Community (optional) ──────────────────────────
 *   TOPIC_WELCOME                  Begrüßungen neuer Mitglieder
 *   TOPIC_NEWS                     Morgen-Briefing
 *   TOPIC_ANNOUNCE                 Admin-Posts in die Gruppe
 *   TOPIC_ALERTS                   TradingView-Alerts
 *
 *  ── Einladungs-Links (optional, für Buttons) ───────────────────────
 *   LINK_FOLDER                    t.me/addlist/… (alle Chats mit 1 Klick)
 *   LINK_COMMUNITY  LINK_SIGNALS  LINK_NEWS  LINK_SIGNAL_TALK
 *
 *  ── Schalter (optional) ────────────────────────────────────────────
 *   ANTI_LINK=false                Link-Schutz in der Gruppe ausschalten
 *   ALLOWED_DOMAINS                Erlaubte Link-Domains (Standard: tradingview.com)
 *   DELETE_JOIN_MESSAGES=false     „X ist beigetreten“-Meldungen behalten
 *   BRIEFING=false                 Morgen-Briefing ausschalten
 *   WELCOME_IMAGE_URL              Banner-Bild für /start
 *
 *  ── Speicher (optional, für Statistik) ─────────────────────────────
 *   KV-Namespace mit dem Variablennamen  KV  verbinden.
 * ════════════════════════════════════════════════════════════════════
 */

// ─────────────────────────────────────────────────────────────────────
//  TEXTE – hier kannst du alles umformulieren. {brand} = dein Name.
// ─────────────────────────────────────────────────────────────────────

const TEXT = {
  home: `<b>Willkommen bei {brand}</b> 👋

Gold-Signale (XAU/USD) mit klarem Entry, Stop und Zielen – jeder Trade transparent mit Ergebnis, auch die Verluste. Kostenlos.

📈 <b>Kanal</b> – Signale, Gold-Briefing, Updates & Recaps
💬 <b>Community</b> – Austausch, Fragen & Tagesumfrage

Wähle unten aus 👇`,

  rules: `📜 <b>Community-Regeln</b>

1️⃣ <b>Respekt</b> – Keine Beleidigungen, kein Flamen, keine Diskriminierung.

2️⃣ <b>Kein Spam & keine Werbung</b> – Keine fremden Gruppen, Referral-Links oder Angebote per DM.

3️⃣ <b>Richtiges Thema</b> – Signale & Charts in 📈 Signal-Talk, Fragen in ❓ Fragen, Smalltalk in 💬 Talk.

4️⃣ <b>Inhalte bleiben hier</b> – Signale nicht weiterverkaufen oder in andere Gruppen kopieren.

5️⃣ <b>Keine persönlichen Tipps</b> – Signale sind eine öffentliche Meinung, keine Beratung für dein Konto. Fragen dazu bitte offen in ❓ Fragen, nicht per DM.

6️⃣ <b>Eigenverantwortung</b> – Jeder Trade ist deine Entscheidung. Riskiere nur, was du verlieren kannst.

7️⃣ <b>Admins schreiben dich nie zuerst an</b> – Wer dir per DM „Investments“ anbietet, ist ein Betrüger. Blockieren & melden.

Verstöße ➜ Verwarnung, Stummschaltung oder Bann.`,

  disclaimer: `⚠️ <b>Risikohinweis</b>

Alle Inhalte von {brand} dienen ausschließlich der Bildung und Information. Sie sind <b>keine Anlage-, Finanz- oder Steuerberatung</b>.

Trading mit Gold, Forex, CFDs und Hebelprodukten ist mit einem <b>hohen Verlustrisiko</b> verbunden – bis hin zum Totalverlust. Vergangene Ergebnisse garantieren keine zukünftigen Gewinne.

Handle nur mit Geld, dessen Verlust du verkraften kannst, und riskiere pro Trade nur einen kleinen Teil deines Kontos (z. B. 1–2 %).`,

  faq: `❓ <b>Häufige Fragen</b>

<b>Wie lese ich ein Signal?</b>
Entry = Einstiegsbereich · Stop = Stop-Loss · TP = Gewinnziel. „2R“ heißt: doppelt so viel Gewinn wie Risiko.

<b>Wie viel riskiere ich pro Trade?</b>
Faustregel: max. 1–2 % deines Kontos. Positionsgröße = Risiko in € ÷ Abstand zum Stop.

<b>Was mache ich bei TP1?</b>
Teilgewinn sichern und den Stop auf Entry ziehen. Manchmal sichere ich schon früher ab, wenn der Markt kippt – das steht dann immer als Update direkt unter dem Signal.

<b>Wo stelle ich Fragen?</b>
Im Thema ❓ Fragen der Community.

<b>Wie viele Signale kommen?</b>
Nur Setups, die ich selbst trade – werktags zwischen 9 und 18 Uhr. Ein neuer Einstieg ins gleiche Setup kommt als Update unter das Signal, nicht als neues Signal.

<b>Ich habe eine komische DM bekommen?</b>
Ignorieren, blockieren, melden. Admins schreiben nie zuerst.`,

  welcomeGroup: `👋 Willkommen, {names}!

Schön, dass du bei <b>{brand}</b> bist. So startest du:
1. 📌 Kurz <b>Start hier</b> lesen
2. 🙋 Sag kurz Hallo – gleich hier im <b>Talk</b>
3. 📈 Den Kanal mit den Signalen abonnieren`,

  joinRequest: `👋 Hey {name}!

Du möchtest <b>{chat}</b> beitreten. Bitte lies kurz unsere Regeln und bestätige sie – {after}

`,

  adminHelp: `🛠 <b>Admin-Befehle</b>

<b>Control Center</b>
/dashboard – Überblick & Steuerung als Website (in Telegram oder im Browser)

<b>Signal posten</b>
⚡ Kurz: <code>/signal buy 4150</code> oder <code>/signale sell 4150</code>
➜ Stop automatisch 100 Pips weg, Ziele 1:1 · 1:2 · 1:3 · 1:4
Voll: <code>/signal XAUUSD buy 4150 4140 4165 4180</code>
Reihenfolge: Paar · buy/sell · Entry · Stop · TP1 · TP2 · TP3
• Ein Entry wie <code>4150</code> wird automatisch zur Zone <code>4147 – 4153</code>
• Eigene Zone geht auch: <code>4145-4150</code>
• Hebel: <code>10x</code> irgendwo einfügen
• Notiz: am Ende <code>| dein Text</code>
➜ Du bekommst eine Vorschau mit „Posten“-Button.

<b>Signal-Updates</b>
Am einfachsten über die Buttons unter dem geposteten Signal.
🏃 <b>Running:</b> /running ➜ Signal wählen ➜ Pips eintippen. Oder Button unter der Karte (z. B. <code>85</code>) ➜ wird unter dem Signal gepostet.
Oder: <code>/update ID tp1</code> · <code>running 85</code> (läuft mit +85 Pips) · <code>partial 50</code> (Partials nehmen) · <code>slbe</code> (SL auf BE ziehen) · <code>be</code> (BE erreicht) · <code>reentry</code> · <code>sl</code> · <code>cancel</code> · <code>close 1.5</code>
Freitext: <code>/update ID Teilgewinne sichern!</code>

<b>🚨 Alle Positionen schließen</b>
Knopf unten im Chat (oder /schliessen) ➜ Sicherheitsabfrage ➜ der Kanal bekommt sofort die Nachricht „Alle Positionen schließen“. Laufende Signale werden als geschlossen markiert.

<b>Beitritte</b>
Jede Anfrage kommt als Karte mit ✅ Annehmen / ❌ Ablehnen (auffällige Profile sind markiert).
/anfragen – offene Anfragen, „Alle unauffälligen annehmen“
/annahme – zwischen 👮 manuell und ⚡ automatisch wechseln

<b>Beliebige Posts</b>
Schick mir einfach Text, Foto, Video oder Sprachnachricht ➜ ich frage, wohin damit.

<b>Weitere</b>
/offen – laufende Signale
/stats – Performance
/briefing – Gold-Briefing jetzt im Kanal senden
/umfrage – Tagesumfrage jetzt in der Community senden
/plan – geplante Posts (z. B. Kampagnen-Videos)
/challenge – Wochen-Challenge + Prognose jetzt senden
/quiz – Prognose-Auflösung + Quiz jetzt senden
/vola – Gold-Volatilität jetzt prüfen (nur für dich)
/recap – Tages-Recap jetzt im Signals-Kanal posten
/rechnerpost – Lot-Rechner-Button in die Community posten
/id – IDs anzeigen (auch in Gruppen & Topics)`,
};

const LINE = '━━━━━━━━━━━━━━━';

// ─────────────────────────────────────────────────────────────────────
//  CLOUDFLARE EINSTIEG
// ─────────────────────────────────────────────────────────────────────

import DASHBOARD_HTML from './dashboard.html';

export default {
  async fetch(request, env, ctx) {
    const c = await loadConfig(env);
    const url = new URL(request.url);
    const keyOk = !!c.secret && url.searchParams.get('key') === c.secret;

    if (url.pathname === '/connect') {
      if (!keyOk) return html(page('🔒 Falscher Schlüssel', '<p>Bitte den vollständigen Link verwenden.</p>'), 403);
      if (request.method === 'POST') return html(await connectBot(c, request, url.origin));
      return html(connectPage(c, url));
    }

    if (url.pathname === '/admin' || url.pathname === '/admin/') {
      return new Response(DASHBOARD_HTML, { headers: { 'content-type': 'text/html; charset=utf-8', 'cache-control': 'no-store', 'x-robots-tag': 'noindex' } });
    }
    if (url.pathname === '/admin/api' && request.method === 'POST') {
      if (c.role === 'door') return Response.json({ error: 'Das Control Center läuft über den Haupt-Bot.' }, { status: 404 });
      return dashboardApi(c, request, ctx);
    }

    if (url.pathname === '/info') {
      if (!keyOk) return new Response('forbidden', { status: 403 });
      const me = c.token ? await tg(c, 'getMe') : null;
      const seen = c.kv ? (await c.kv.get('seen', 'json')) || {} : {};
      return Response.json({ bot: me && me.ok ? me.result : null, seen });
    }

    if (url.pathname === '/vola') {
      if (!keyOk) return new Response('forbidden', { status: 403 });
      return Response.json(await checkVolatility(c, { dry: true }));
    }

    if (url.pathname === '/invite') {
      if (!keyOk) return new Response('forbidden', { status: 403 });
      return Response.json(await createInviteLinks(c));
    }

    if (url.pathname === '/webhook' && request.method === 'POST') {
      if (!c.secret || request.headers.get('X-Telegram-Bot-Api-Secret-Token') !== c.secret) {
        return new Response('forbidden', { status: 403 });
      }
      const update = await request.json().catch(() => null);
      if (update) {
        try {
          await handleUpdate(c, update, ctx);
        } catch (e) {
          console.error('Fehler bei Update', e && e.stack ? e.stack : e);
        }
      }
      return new Response('ok');
    }

    if (url.pathname === '/setup') {
      if (!c.token || !c.secret) return html(setupMissingPage(c), 500);
      if (url.searchParams.get('key') !== c.secret) return html(page('🔒 Falscher Schlüssel', '<p>Hänge <code>?key=DEIN_WEBHOOK_SECRET</code> an die Adresse.</p>'), 403);
      return html(await runSetup(c, url.origin));
    }

    if (url.pathname === '/tv' && request.method === 'POST') {
      if (url.searchParams.get('key') !== c.secret) return new Response('forbidden', { status: 403 });
      const raw = await request.text();
      ctx.waitUntil(postTradingViewAlert(c, raw));
      return new Response('ok');
    }

    return html(page('✅ Bot läuft', `<p>Der Worker ist online.</p><p>Einrichtung: <code>/setup?key=…</code></p>`));
  },

  async scheduled(event, env, ctx) {
    const c = await loadConfig(env);
    if (c.role === 'door') return;
    const t = new Date(event.scheduledTime);
    // Freitag-Nachmittag (UTC) = Wochenrückblick, alles andere = Morgen-Briefing
    // Jeder Cron hat seine Aufgabe (Uhrzeiten in UTC)
    const jobs = {
      '30 6 * * MON-FRI': () => Promise.all([sendBriefing(c), sendDailyPoll(c)]),
      '0 7 * * MON': () => sendMondayChallenge(c),
      '0 16 * * FRI': () => sendFridayChallenge(c),
      '0 17 * * FRI': () => sendWeeklyRecap(c),
      '12,27,42,57 * * * *': () => Promise.all([checkVolatility(c), maybeDailyRecap(c), recordGrowth(c), runPlan(c)]),
    };
    const job = jobs[event.cron];
    if (job) ctx.waitUntil(job());
    else if (t.getUTCDay() === 5 && t.getUTCHours() >= 12) ctx.waitUntil(sendWeeklyRecap(c));
    else ctx.waitUntil(Promise.all([sendBriefing(c), sendDailyPoll(c)]));
  },
};

// ─────────────────────────────────────────────────────────────────────
//  CONTROL CENTER  (/admin)  – Überblick & Steuerung, nur für Admins
//  Anmeldung: als Telegram-Mini-App (signierte initData) oder per Browser-Link aus /dashboard (Sitzung im KV)
// ─────────────────────────────────────────────────────────────────────

const enc = new TextEncoder();
const hex = (buf) => [...new Uint8Array(buf)].map((b) => b.toString(16).padStart(2, '0')).join('');
async function hmac(key, data) {
  const k = await crypto.subtle.importKey('raw', typeof key === 'string' ? enc.encode(key) : key, { name: 'HMAC', hash: 'SHA-256' }, false, ['sign']);
  return crypto.subtle.sign('HMAC', k, enc.encode(data));
}

// Telegram-Mini-App: initData prüfen (https://core.telegram.org/bots/webapps#validating-data-received-via-the-mini-app)
async function webAppUser(c, initData) {
  if (!initData || !c.token) return null;
  const params = new URLSearchParams(initData);
  const hash = params.get('hash');
  if (!hash) return null;
  params.delete('hash');
  const check = [...params.entries()].sort(([a], [b]) => (a < b ? -1 : 1)).map(([k, v]) => `${k}=${v}`).join('\n');
  const secret = await hmac('WebAppData', c.token);
  if (hex(await hmac(secret, check)) !== hash) return null;
  if (Date.now() / 1000 - Number(params.get('auth_date') || 0) > 7 * 86400) return null;
  try { return JSON.parse(params.get('user') || 'null'); } catch { return null; }
}

async function dashboardAuth(c, request) {
  const init = request.headers.get('x-init');
  if (init) {
    const u = await webAppUser(c, init);
    if (u && isAdmin(c, u.id)) return { id: u.id, name: u.first_name || 'Admin' };
  }
  const sess = request.headers.get('x-session');
  if (sess && c.kv && /^[\w-]{20,}$/.test(sess)) {
    const v = await c.kv.get('sess:' + sess, 'json');
    if (v && isAdmin(c, v.id)) return v;
  }
  return null;
}

async function dashboardCommand(c, msg) {
  if (!c.kv) return send(c, msg.chat.id, '⚠️ Das Control Center braucht den KV-Speicher.');
  const tok = [...crypto.getRandomValues(new Uint8Array(24))].map((b) => b.toString(36).padStart(2, '0')).join('').slice(0, 32);
  await c.kv.put('sess:' + tok, JSON.stringify({ id: msg.from.id, name: msg.from.first_name || 'Admin' }), { expirationTtl: 14 * 86400 });
  const base = new URL('/admin', c.publicUrl || 'https://bot.goldtraderben.workers.dev').href;
  return send(c, msg.chat.id, `🖥 <b>Control Center</b>\n\nAlles auf einen Blick: Mitglieder, Signale, Anfragen, Gold-Kurs – und alles steuerbar.\n\n• <b>In Telegram</b>: öffnet sich direkt hier.\n• <b>Im Browser</b>: z. B. am iPad. Der Link gilt 14 Tage und nur für dich – <b>nicht teilen</b>.`, {
    reply_markup: { inline_keyboard: [
      [{ text: '🖥 Control Center öffnen', web_app: { url: base } }],
      [{ text: '🌐 Im Browser öffnen', url: `${base}#s=${tok}` }],
    ] },
  });
}

// Mitgliederzahlen
async function memberCounts(c) {
  const chats = [['community', c.groupId], ['signals', c.signalsId], ['news', c.newsId], ['challenge', c.challengeId]];
  const out = {};
  await Promise.all(chats.map(async ([k, id]) => {
    if (!id || (k === 'challenge' && id === c.groupId)) return;
    const r = await tg(c, 'getChatMemberCount', { chat_id: id });
    if (r.ok) out[k] = r.result;
  }));
  return out;
}

// Einmal pro Tag (deutsche Zeit) die Mitgliederzahlen speichern ➜ Wachstumskurve
async function recordGrowth(c, counts) {
  if (!c.kv) return;
  const day = new Date().toLocaleDateString('sv-SE', { timeZone: 'Europe/Berlin' });
  const g = (await c.kv.get('growth', 'json')) || [];
  if (g.length && g[g.length - 1].d === day && !counts) return g;
  const n = counts || (await memberCounts(c));
  if (!Object.keys(n).length) return g;
  const row = { d: day, ...n };
  if (g.length && g[g.length - 1].d === day) g[g.length - 1] = row; else g.push(row);
  while (g.length > 400) g.shift();
  await c.kv.put('growth', JSON.stringify(g));
  return g;
}

function signalView(sg) {
  const m = metrics(sg);
  return {
    id: sg.id, pair: sg.pair, dir: dirLabel(sg), entry: sg.entry, sl: sg.sl, tps: sg.tps, created: sg.created,
    status: sg.status, r: sg.r || 0, hits: sg.hits || [], done: !!sg.done, run: typeof sg.run === 'number' ? sg.run : null,
    slDist: m.sl, tpDist: m.tps.map((t) => t.dist), tpR: m.tps.map((t) => Math.round(t.r * 10) / 10), reentryOf: sg.reentryOf || null,
  };
}

async function dashboardOverview(c) {
  const [me, wh, counts, gold, candles, all, joins, mode, door] = await Promise.all([
    tg(c, 'getMe'),
    tg(c, 'getWebhookInfo'),
    memberCounts(c),
    goldPrice().catch(() => ({})),
    goldCandles15m().catch(() => []),
    loadSignals(c),
    pendingJoins(c),
    joinMode(c),
    c.kv ? c.kv.get('door') : null,
  ]);
  const growth = await recordGrowth(c, counts);
  const list = Object.values(all).sort((a, b) => b.created - a.created);
  const now = new Date();
  const month = list.filter((x) => { const d = new Date(x.created); return d.getUTCFullYear() === now.getUTCFullYear() && d.getUTCMonth() === now.getUTCMonth(); });
  const week = list.filter((x) => Date.now() - x.created < 7 * 864e5);
  // Volatilität der letzten Kerze
  const doneK = candles.filter((k) => k.t + 15 * 60e3 <= Date.now());
  let vola = null;
  if (doneK.length > 40) {
    const last = doneK[doneK.length - 1], prev = doneK.slice(-97, -1);
    const avg = prev.reduce((a, k) => a + (k.h - k.l), 0) / prev.length;
    vola = { factor: (last.h - last.l) / avg, avgPips: Math.round(avg * 10), lastPips: Math.round((last.h - last.l) * 10), t: last.t, alertAt: c.volFactor };
  }
  const volState = c.kv ? (await c.kv.get('vol', 'json')) : null;
  return {
    brand: c.brand,
    bots: {
      main: me.ok ? me.result.username : null,
      door: door || null,
      webhook: wh.ok ? { ok: !wh.result.last_error_message, pending: wh.result.pending_update_count || 0, lastError: wh.result.last_error_message || null, lastErrorAt: wh.result.last_error_date ? wh.result.last_error_date * 1000 : null } : null,
    },
    counts,
    growth: (growth || []).slice(-120),
    gold: { price: gold.price || null, change: gold.change ?? null, candles: candles.slice(-96).map((k) => [k.t, Math.round(k.c * 100) / 100]) },
    vola, lastAlert: volState && volState.lastAlert ? volState.lastAlert : null,
    stats: { all: summarize(list), month: summarize(month), week: summarize(week) },
    open: list.filter((x) => !x.done).map(signalView),
    recent: list.slice(0, 40).map(signalView),
    equity: list.filter((x) => x.status !== 'cancel' && x.status !== 'open').sort((a, b) => a.created - b.created).map((x) => [x.created, Math.round((x.r || 0) * 100) / 100]),
    joins: joins.map((j) => ({ chatId: j.chat.id, chatTitle: j.chat.title, userId: j.from.id, name: `${j.from.first_name || ''} ${j.from.last_name || ''}`.trim(), username: j.from.username || null, lang: j.from.language_code || null, premium: !!j.from.is_premium, bio: j.bio || '', rules: !!j.rules, flags: j.flags || null, date: j.date })),
    joinMode: mode,
    settings: { zonePips: c.zonePips, quickSlPips: c.quickSlPips, quickRR: c.quickRR, volFactor: c.volFactor, links: c.links, website: c.website, targets: Object.entries(TARGETS).filter(([, t]) => t.chat(c)).map(([k, t]) => ({ key: k, label: t.label })) },
  };
}

// Beitritte: wenn der Einlass-Bot aktiv ist, mit seinem Token handeln (dann schreibt er den Leuten, nicht der Haupt-Bot)
async function joinCtx(c) {
  if (!c.kv || !(await c.kv.get('door'))) return c;
  const token = await c.kv.get('door_token');
  return token ? { ...c, token, role: 'door', mainBot: (await botUsername(c)) || c.mainBot } : c;
}

async function dashboardApi(c, request, ctx) {
  const who = await dashboardAuth(c, request);
  if (!who) return Response.json({ error: 'auth' }, { status: 401 });
  const body = await request.json().catch(() => ({}));
  const a = body.action;
  const J = (x) => Response.json(x);
  try {
    if (a === 'overview') return J({ me: who, ...(await dashboardOverview(c)) });

    if (a === 'preview') {
      const sg = parseSignal(String(body.text || ''), sigOpts(c));
      if (sg.error) return J({ error: sg.error.replace(/<[^>]+>/g, '') });
      const m = metrics(sg);
      return J({ sig: { dir: dirLabel(sg), pair: sg.pair, entryStr: sg.entryStr, slStr: sg.slStr, slDist: m.sl, tps: sg.tpStrs.map((t, i) => ({ price: t, dist: m.tps[i].dist, r: Math.round(m.tps[i].r * 10) / 10 })), note: sg.note || '' } });
    }
    if (a === 'post_signal') {
      const text = String(body.text || '');
      const sg = parseSignal(text, sigOpts(c));
      if (sg.error) return J({ error: sg.error.replace(/<[^>]+>/g, '') });
      const r = await send(c, c.signalsId, renderSignal(c, sg), { reply_markup: signalButtons(c) });
      if (!r.ok) return J({ error: r.description });
      const id = r.result.message_id;
      const cmd = text.startsWith('/') ? text : `/signal ${text}`;
      if (c.kv) { const all = await loadSignals(c); all[id] = newRecord(id, sg, cmd); await saveSignals(c, all); }
      // Karte mit Buttons auch im Bot-Chat, damit du unterwegs per Telegram weitermachen kannst
      await send(c, who.id, adminCard(c, sg, id), { reply_markup: quickKb(id, sg.tps.length, '') });
      return J({ ok: true, id });
    }
    if (a === 'update') {
      const id = Number(body.id), act = String(body.act || '');
      if (act === 'reentry') {
        const rec = (await loadSignals(c))[id];
        const sg = rec && rec.cmd ? parseSignal(rec.cmd, sigOpts(c)) : null;
        if (!sg || sg.error) return J({ error: 'Signal nicht gefunden.' });
        const re = await postReentry(c, id, sg, rec.cmd);
        return J(re.ok ? { ok: true, id: re.id } : { error: re.error });
      }
      if (!/^(tp[1-5]|sl|slbe|be|cancel|close|partial|running|text)$/.test(act)) return J({ error: 'Unbekannte Aktion' });
      const num = body.value === '' || body.value == null ? null : Number(String(body.value).replace(',', '.').replace('−', '-'));
      if ((act === 'running') && !Number.isFinite(num)) return J({ error: 'Bitte die Pips als Zahl eingeben.' });
      if (act === 'text' && !String(body.extra || '').trim()) return J({ error: 'Bitte einen Text eingeben.' });
      const rec = (await loadSignals(c))[id];
      const r = await publishUpdate(c, id, act, String(body.extra || ''), null, act === 'running' || act === 'close' ? num : null, rec && rec.status === 'win');
      return J(r.ok ? { ok: true } : { error: r.error });
    }
    if (a === 'close_all') {
      if (!c.signalsId) return J({ error: 'Kein Signals-Kanal eingestellt.' });
      const r = await closeAll(c, String(body.note || '').trim());
      return J(r.ok ? { ok: true, n: r.n } : { error: r.error });
    }
    if (a === 'join') {
      const kind = { approve: 'ja', decline: 'jn', ban: 'jb' }[body.kind];
      if (!kind) return J({ error: 'Unbekannt' });
      const jc = await joinCtx(c);
      const rec = c.kv ? await c.kv.get(jrKey(body.chatId, body.userId), 'json') : null;
      const r = await joinAct(jc, kind, String(body.chatId), String(body.userId), rec ? rec.chat.title : c.brand);
      return J(r.ok ? { ok: true } : { error: 'Anfrage nicht mehr offen (schon erledigt oder zurückgezogen).' });
    }
    if (a === 'join_bulk') {
      const jc = await joinCtx(c);
      const ready = (await pendingJoins(c)).filter((r) => r.rules && r.flags && !r.flags.length).slice(0, 20);
      let n = 0;
      for (const r of ready) if ((await joinAct(jc, 'ja', r.chat.id, r.from.id, r.chat.title)).ok) n++;
      return J({ ok: true, n });
    }
    if (a === 'join_mode') {
      const mode = body.mode === 'auto' ? 'auto' : 'manual';
      if (c.kv) await c.kv.put('joinMode', mode);
      return J({ ok: true, mode });
    }
    if (a === 'post') {
      const t = TARGETS[body.target];
      const raw = String(body.text || '').trim();
      if (!t || !t.chat(c)) return J({ error: 'Ziel nicht eingestellt.' });
      if (!raw) return J({ error: 'Bitte einen Text eingeben.' });
      // **fett** und __kursiv__ erlauben, sonst alles als Text
      const html = esc(raw).replace(/\*\*(.+?)\*\*/g, '<b>$1</b>').replace(/__(.+?)__/g, '<i>$1</i>');
      const extra = {};
      const topic = t.topic && t.topic(c);
      if (topic) extra.message_thread_id = topic;
      if (body.pin === true) extra.disable_notification = false;
      const r = await send(c, t.chat(c), html, extra);
      if (r.ok && body.pin) await tg(c, 'pinChatMessage', { chat_id: t.chat(c), message_id: r.result.message_id, disable_notification: true });
      return J(r.ok ? { ok: true } : { error: r.description });
    }
    if (a === 'run') {
      const jobs = {
        briefing: async () => ((await sendBriefing(c, true)) ? '✅ Briefing gesendet.' : '⚠️ Kein Ziel eingestellt.'),
        recap: async () => ((await sendDailyRecap(c)) ? '✅ Tages-Recap gepostet.' : '⚠️ Kein Signals-Kanal oder keine Signale heute.'),
        weekly: async () => ((await sendWeeklyRecap(c)) ? '✅ Wochenrückblick gesendet.' : 'ℹ️ Keine abgeschlossenen Signale in den letzten 7 Tagen.'),
        challenge: async () => ((await sendMondayChallenge(c)) ? '✅ Challenge + Prognose gesendet.' : '⚠️ Kein Challenge-Kanal eingestellt.'),
        quiz: async () => ((await sendFridayChallenge(c)) ? '✅ Auflösung + Quiz gesendet.' : '⚠️ Kein Challenge-Kanal eingestellt.'),
        vola: async () => { const r = await checkVolatility(c, { dry: true }); return r.text ? r.text.replace(/<[^>]+>/g, '') : `⚠️ ${r.error || 'Keine Daten'}`; },
      };
      const job = jobs[body.job];
      if (!job) return J({ error: 'Unbekannt' });
      return J({ ok: true, text: await job() });
    }
    return J({ error: 'Unbekannte Aktion' });
  } catch (e) {
    console.error('dashboard', e && e.stack ? e.stack : e);
    return J({ error: 'Fehler: ' + (e && e.message ? e.message : e) });
  }
}

// ─────────────────────────────────────────────────────────────────────
//  KONFIGURATION
// ─────────────────────────────────────────────────────────────────────

// Bot-Token: entweder als Cloudflare-Secret BOT_TOKEN oder über die Seite /connect (dann im KV-Speicher).
async function loadConfig(env) {
  const c = config(env);
  if (!c.token && c.kv) c.token = (await c.kv.get(tokenKey(c))) || undefined;
  return c;
}

const tokenKey = (c) => (c.role === 'door' ? 'door_token' : 'bot_token');

function config(env) {
  const list = (s) => String(s || '').split(',').map((x) => x.trim()).filter(Boolean);
  const id = (s) => (s && String(s).trim()) || null;
  const topic = (s) => (s && Number(s) > 0 ? Number(s) : undefined);
  const link = (s) => {
    if (!s) return null;
    const v = String(s).trim();
    return v.startsWith('http') ? v : 'https://' + v.replace(/^\/+/, '');
  };
  return {
    // „door“ = eigener Einlass-Bot, der nur Beitrittsanfragen bearbeitet (zweiter Worker, gleicher Code, gleicher KV)
    role: env.ROLE === 'door' ? 'door' : 'main',
    mainBot: String(env.MAIN_BOT || '').replace(/^@/, ''),
    token: env.BOT_TOKEN,
    secret: env.WEBHOOK_SECRET,
    brand: env.BRAND_NAME || 'GoldTraderBen',
    admins: list(env.ADMIN_IDS).map(Number).filter(Boolean),
    groupId: id(env.COMMUNITY_GROUP_ID),
    signalsId: id(env.SIGNALS_CHANNEL_ID),
    newsId: id(env.NEWS_CHANNEL_ID),
    topics: {
      welcome: topic(env.TOPIC_WELCOME),
      news: topic(env.TOPIC_NEWS),
      announce: topic(env.TOPIC_ANNOUNCE),
      alerts: topic(env.TOPIC_ALERTS),
    },
    links: {
      folder: link(env.LINK_FOLDER),
      community: link(env.LINK_COMMUNITY),
      signals: link(env.LINK_SIGNALS),
      news: link(env.LINK_NEWS),
      signalTalk: link(env.LINK_SIGNAL_TALK),
    },
    antiLink: env.ANTI_LINK !== 'false',
    allowedDomains: list(env.ALLOWED_DOMAINS || 'tradingview.com').map((d) => d.toLowerCase()),
    deleteJoin: env.DELETE_JOIN_MESSAGES !== 'false',
    briefing: env.BRIEFING !== 'false',
    welcomeImage: env.WELCOME_IMAGE_URL || null,
    // Gesamtbreite der automatischen Entry-Zone bei Gold in Pips (60 = 6 $, also ±3 $). 0 = aus.
    // Kurzform /signal buy 3652: Stop-Abstand in Pips und Ziele als Vielfache des Risikos
    quickSlPips: Number(env.QUICK_SL_PIPS || 100),
    quickRR: String(env.QUICK_RR || '1,2,3,4').split(',').map(Number).filter((x) => x > 0),
    zonePips: env.ENTRY_ZONE_PIPS !== undefined && env.ENTRY_ZONE_PIPS !== '' ? Number(env.ENTRY_ZONE_PIPS) : 60,
    kv: env.KV || null,
    website: (env.WEBSITE_URL || 'https://www.goldtraderben.workers.dev').replace(/\/$/, ''),
    challengeId: id(env.CHALLENGE_CHAT_ID),
    challengeTopic: topic(env.TOPIC_CHALLENGE),
    // Volatilitäts-Alarm: ab wie viel-fach der Durchschnittskerze gewarnt wird, Pause zwischen zwei Alarmen
    volFactor: Number(env.VOL_FACTOR || 2),
    volCooldownMin: Number(env.VOL_COOLDOWN_MIN || 45),
    volAlerts: env.VOL_ALERTS !== 'false',
    // Tages-Recap im Signals-Kanal: Stunde in deutscher Zeit (gesendet kurz vor voller Stunde + 1, also ~21:57)
    dailyRecap: env.DAILY_RECAP !== 'false',
    dailyRecapHour: Number(env.DAILY_RECAP_HOUR || 21),
  };
}

const isAdmin = (c, userId) => c.admins.includes(Number(userId));
const fill = (c, s, vars = {}) =>
  s.replace(/&(?![a-z]+;|#\d+;)/gi, '&amp;').replace(/\{(\w+)\}/g, (m, k) => (k === 'brand' ? esc(c.brand) : vars[k] !== undefined ? vars[k] : m));

// ─────────────────────────────────────────────────────────────────────
//  TELEGRAM-API
// ─────────────────────────────────────────────────────────────────────

async function tg(c, method, payload = {}) {
  const res = await fetch(`https://api.telegram.org/bot${c.token}/${method}`, {
    method: 'POST',
    headers: { 'content-type': 'application/json' },
    body: JSON.stringify(payload),
  });
  const data = await res.json().catch(() => ({ ok: false, description: `HTTP ${res.status}` }));
  if (!data.ok) console.warn(`Telegram ${method}:`, data.description);
  return data;
}

function send(c, chatId, text, extra = {}) {
  return tg(c, 'sendMessage', {
    chat_id: chatId,
    text,
    parse_mode: 'HTML',
    link_preview_options: { is_disabled: true },
    ...extra,
  });
}

function reply(c, msg, text, extra = {}) {
  const thread = msg.is_topic_message ? { message_thread_id: msg.message_thread_id } : {};
  return send(c, msg.chat.id, text, { ...thread, ...extra });
}

let BOT_USERNAME = null;
async function botUsername(c) {
  if (!BOT_USERNAME) {
    const me = await tg(c, 'getMe');
    BOT_USERNAME = me.ok ? me.result.username : null;
  }
  return BOT_USERNAME;
}

function parseCommand(text, username) {
  const m = /^\/([a-zA-Z0-9_]+)(?:@(\w+))?(?:\s+([\s\S]*))?$/.exec((text || '').trim());
  if (!m) return null;
  if (m[2] && username && m[2].toLowerCase() !== username.toLowerCase()) return null;
  return { name: m[1].toLowerCase(), args: (m[3] || '').trim() };
}

// ─────────────────────────────────────────────────────────────────────
//  UPDATE-VERTEILER
// ─────────────────────────────────────────────────────────────────────

async function handleUpdate(c, u, ctx) {
  if (c.role === 'door') return doorUpdate(c, u);
  ctx.waitUntil(recordSeen(c, u).catch((e) => console.warn('recordSeen', e)));
  if (u.callback_query) return onCallback(c, u.callback_query);
  if (u.chat_join_request) return onJoinRequest(c, u.chat_join_request);
  const msg = u.message;
  if (!msg || !msg.chat) return;
  if (msg.chat.type === 'private') return onPrivate(c, msg);
  if (msg.chat.type === 'group' || msg.chat.type === 'supergroup') return onGroup(c, msg, ctx);
}

// ─────────────────────────────────────────────────────────────────────
//  PRIVATER CHAT
// ─────────────────────────────────────────────────────────────────────

async function onPrivate(c, msg) {
  const admin = isAdmin(c, msg.from.id);
  const cmd = parseCommand(msg.text, await botUsername(c));

  if (!cmd) {
    const rt = msg.reply_to_message;
    if (admin && rt && rt.from && rt.from.is_bot && RUN_ASK.test(rt.text || '')) return runningReply(c, msg);
    if (admin && (msg.text || '').trim() === CLOSE_ALL_BTN) return closeAllAsk(c, msg.chat.id);
    if (admin) return askPostTarget(c, msg);
    return sendHome(c, msg.chat.id);
  }

  switch (cmd.name) {
    case 'start':
      if (cmd.args === 'rules') return send(c, msg.chat.id, fill(c, TEXT.rules), { reply_markup: backKb() });
      if (cmd.args === 'disclaimer') return send(c, msg.chat.id, fill(c, TEXT.disclaimer), { reply_markup: backKb() });
      if (cmd.args === 'faq') return send(c, msg.chat.id, fill(c, TEXT.faq), { reply_markup: backKb() });
      if (cmd.args === 'rechner') {
        return send(c, msg.chat.id, '🧮 <b>Lot-Rechner für Gold</b>\n\nTippe auf den Button – der Rechner öffnet sich direkt hier in Telegram.', {
          reply_markup: { inline_keyboard: [[{ text: '🧮 Rechner öffnen', web_app: { url: c.website + '/rechner' } }]] },
        });
      }
      return sendHome(c, msg.chat.id);
    case 'regeln':
    case 'rules':
      return send(c, msg.chat.id, fill(c, TEXT.rules), { reply_markup: backKb() });
    case 'disclaimer':
      return send(c, msg.chat.id, fill(c, TEXT.disclaimer), { reply_markup: backKb() });
    case 'faq':
      return send(c, msg.chat.id, fill(c, TEXT.faq), { reply_markup: backKb() });
    case 'links':
      return sendHome(c, msg.chat.id);
    case 'stats':
      return send(c, msg.chat.id, await statsText(c), { reply_markup: backKb() });
    case 'rechner':
    case 'lot':
      return send(c, msg.chat.id, '🧮 <b>Lot-Rechner für Gold</b>\n\nKontogröße, Risiko und Stop-Abstand eingeben – der Rechner zeigt dir sofort deine Lotgröße.', {
        reply_markup: { inline_keyboard: [[{ text: '🧮 Rechner öffnen', web_app: { url: c.website + '/rechner' } }]] },
      });
    case 'id':
      return send(c, msg.chat.id, `🪪 Deine User-ID: <code>${msg.from.id}</code>\n\nTipp: Leite mir einen Beitrag aus einem Kanal weiter, dann zeige ich dir die Kanal-ID.`);
    case 'hilfe':
    case 'help':
      return send(c, msg.chat.id, fill(c, admin ? TEXT.adminHelp : TEXT.faq), { reply_markup: admin ? adminKeyboard() : backKb() });
  }

  if (!admin) return sendHome(c, msg.chat.id);

  switch (cmd.name) {
    case 'admin':
      return send(c, msg.chat.id, fill(c, TEXT.adminHelp), { reply_markup: adminKeyboard() });
    case 'schliessen':
    case 'closeall':
    case 'alleschliessen':
      return closeAllAsk(c, msg.chat.id);
    case 'signal':
    case 'signale':
      return previewSignal(c, msg);
    case 'update':
      return updateCommand(c, msg, cmd.args);
    case 'dashboard':
    case 'cc':
      return dashboardCommand(c, msg);
    case 'anfragen':
      return joinsCommand(c, msg);
    case 'annahme':
      return joinModeCommand(c, msg);
    case 'running':
    case 'run':
      return runningCommand(c, msg, cmd.args);
    case 'offen':
      return send(c, msg.chat.id, await openSignalsText(c));
    case 'briefing': {
      const r = await sendBriefing(c, true);
      return send(c, msg.chat.id, r ? '✅ Briefing im Kanal gesendet.' : '⚠️ Kein Ziel: SIGNALS_CHANNEL_ID fehlt.');
    }
    case 'plan':
      return send(c, msg.chat.id, await planText(c));
    case 'umfrage': {
      const r = await sendDailyPoll(c, true);
      return send(c, msg.chat.id, r ? '✅ Tagesumfrage in der Community gesendet.' : '⚠️ Umfrage konnte nicht gesendet werden.');
    }
    case 'rueckblick': {
      const r = await sendWeeklyRecap(c);
      return send(c, msg.chat.id, r ? '✅ Wochenrückblick gesendet.' : 'ℹ️ Keine abgeschlossenen Signale in den letzten 7 Tagen (oder KV fehlt).');
    }
    case 'challenge': {
      const r = await sendMondayChallenge(c);
      return send(c, msg.chat.id, r ? '✅ Wochen-Challenge + Prognose gesendet.' : '⚠️ Kein Challenge-Kanal eingestellt (CHALLENGE_CHAT_ID).');
    }
    case 'rechnerpost': {
      // Nachricht mit Button in die Community: öffnet den Rechner als Mini-App, für jeden privat
      if (!c.groupId) return send(c, msg.chat.id, '⚠️ COMMUNITY_GROUP_ID fehlt.');
      const bot = await botUsername(c);
      const extra = { reply_markup: { inline_keyboard: [[{ text: '🧮 Lot-Rechner öffnen', url: `https://t.me/${bot}?startapp` }]] } };
      if (c.topics.announce) extra.message_thread_id = c.topics.announce;
      const r = await send(c, c.groupId, '🧮 <b>Lot-Rechner für Gold</b>\n\nWie groß darf deine Position sein? Kontogröße, Risiko und Stop eingeben – fertig.\n\nÖffnet sich nur für dich – niemand sieht deine Eingaben. 🔒', extra);
      return send(c, msg.chat.id, r.ok ? `✅ Gepostet. Tipp: Nachricht in der Gruppe gedrückt halten → „Anheften“.\n\n⚠️ Damit der Button direkt den Rechner öffnet, muss bei @BotFather die Mini-App eingeschaltet sein (Bot Settings → Configure Mini App → URL ${c.website}/rechner).` : `❌ ${esc(r.description)}`);
    }
    case 'recap': {
      const r = await sendDailyRecap(c);
      return send(c, msg.chat.id, r ? '✅ Tages-Recap im Signals-Kanal gepostet.' : '⚠️ Kein Signals-Kanal oder kein KV-Speicher eingestellt.');
    }
    case 'vola': {
      const r = await checkVolatility(c, { dry: true });
      return send(c, msg.chat.id, r.text || `⚠️ ${esc(r.error || 'Keine Daten')}`);
    }
    case 'quiz': {
      const r = await sendFridayChallenge(c);
      return send(c, msg.chat.id, r ? '✅ Auflösung + Quiz gesendet.' : '⚠️ Kein Challenge-Kanal eingestellt (CHALLENGE_CHAT_ID).');
    }
  }
  return send(c, msg.chat.id, 'Unbekannter Befehl. /admin zeigt alle Befehle.');
}

async function homeKb(c) {
  const L = c.links;
  const rows = [];
  if (L.folder) rows.push([{ text: '📂 Alles beitreten', url: L.folder }]);
  const chats = [];
  if (L.signals) chats.push({ text: '📈 Kanal: Signale & News', url: L.signals });
  if (L.news) chats.push({ text: '📣 News', url: L.news });
  if (chats.length) rows.push(chats);
  if (L.community) rows.push([{ text: '💬 Community', url: L.community }]);
  rows.push([
    { text: '📜 Regeln', callback_data: 'm:rules' },
    { text: '⚠️ Risiko', callback_data: 'm:disc' },
  ]);
  const last = [{ text: '❓ FAQ', callback_data: 'm:faq' }];
  if (c.kv) last.unshift({ text: '📊 Performance', callback_data: 'm:stats' });
  rows.push(last);
  if (c.website) rows.push([{ text: '🧮 Lot-Rechner', web_app: { url: c.website + '/rechner' } }, { text: '🌐 Website', url: c.website }]);
  return { inline_keyboard: rows };
}

const backKb = () => ({ inline_keyboard: [[{ text: '« Zurück zum Menü', callback_data: 'm:home' }]] });

async function sendHome(c, chatId) {
  const text = fill(c, TEXT.home);
  const reply_markup = await homeKb(c);
  if (c.welcomeImage) {
    const r = await tg(c, 'sendPhoto', { chat_id: chatId, photo: c.welcomeImage, caption: text, parse_mode: 'HTML', reply_markup });
    if (r.ok) return r;
  }
  return send(c, chatId, text, { reply_markup });
}

// ─────────────────────────────────────────────────────────────────────
//  GRUPPE
// ─────────────────────────────────────────────────────────────────────

async function onGroup(c, msg, ctx) {
  const inCommunity = String(msg.chat.id) === c.groupId;

  if (msg.new_chat_members) {
    if (inCommunity && c.deleteJoin) await tg(c, 'deleteMessage', { chat_id: msg.chat.id, message_id: msg.message_id });
    const humans = msg.new_chat_members.filter((m) => !m.is_bot);
    if (inCommunity && humans.length) await welcomeMembers(c, msg.chat.id, humans);
    return;
  }
  if (msg.left_chat_member) {
    if (inCommunity && c.deleteJoin) await tg(c, 'deleteMessage', { chat_id: msg.chat.id, message_id: msg.message_id });
    return;
  }

  const cmd = parseCommand(msg.text, await botUsername(c));
  if (cmd) return groupCommand(c, msg, cmd);

  if (inCommunity && c.antiLink) await antiLink(c, msg, ctx);
}

async function groupCommand(c, msg, cmd) {
  const bot = await botUsername(c);
  switch (cmd.name) {
    case 'regeln':
    case 'rules':
      return reply(c, msg, fill(c, TEXT.rules));
    case 'stats':
      return reply(c, msg, await statsText(c));
    case 'links':
      return reply(c, msg, `🔗 <b>Alle Links</b> findest du beim Bot:`, {
        reply_markup: { inline_keyboard: [[{ text: '🤖 Menü öffnen', url: `https://t.me/${bot}?start=links` }]] },
      });
    case 'id': {
      if (c.admins.length && !(await isGroupAdmin(c, msg))) return;
      const lines = [`🪪 <b>Gruppen-ID:</b> <code>${msg.chat.id}</code>`];
      if (msg.is_topic_message) lines.push(`🧵 <b>Topic-ID:</b> <code>${msg.message_thread_id}</code>`);
      else lines.push(`🧵 Topic-ID: – (allgemeines Topic oder keine Topics)`);
      if (msg.from) lines.push(`👤 <b>Deine User-ID:</b> <code>${msg.from.id}</code>`);
      return reply(c, msg, lines.join('\n'));
    }
  }
}

async function welcomeMembers(c, chatId, users) {
  const names = users.map((u) => `<a href="tg://user?id=${u.id}">${esc(u.first_name || 'Trader')}</a>`).join(', ');
  const bot = await botUsername(c);
  const row = [{ text: '📜 Regeln', url: `https://t.me/${bot}?start=rules` }];
  if (c.links.signals) row.push({ text: '📈 Zum Kanal', url: c.links.signals });
  const extra = { reply_markup: { inline_keyboard: [row] } };
  if (c.topics.welcome) extra.message_thread_id = c.topics.welcome;
  return send(c, chatId, fill(c, TEXT.welcomeGroup, { names }), extra);
}

async function isGroupAdmin(c, msg) {
  if (msg.sender_chat && String(msg.sender_chat.id) === String(msg.chat.id)) return true; // anonymer Admin
  if (msg.is_automatic_forward || (msg.from && msg.from.id === 777000)) return true; // verknüpfter Kanal
  if (!msg.from) return false;
  if (isAdmin(c, msg.from.id)) return true;
  const r = await tg(c, 'getChatMember', { chat_id: msg.chat.id, user_id: msg.from.id });
  return r.ok && ['creator', 'administrator'].includes(r.result.status);
}

async function antiLink(c, msg, ctx) {
  const entities = [...(msg.entities || []), ...(msg.caption_entities || [])];
  const text = msg.text || msg.caption || '';
  const urls = [];
  for (const e of entities) {
    if (e.type === 'text_link') urls.push(e.url);
    if (e.type === 'url') urls.push(text.substr(e.offset, e.length));
  }
  if (/t\.me\/|telegram\.me\//i.test(text)) urls.push('https://t.me/');
  if (!urls.length) return;

  const blocked = urls.some((u) => {
    try {
      const host = new URL(/^https?:\/\//i.test(u) ? u : 'https://' + u).hostname.toLowerCase().replace(/^www\./, '');
      return !c.allowedDomains.some((d) => host === d || host.endsWith('.' + d));
    } catch {
      return true;
    }
  });
  if (!blocked || (await isGroupAdmin(c, msg))) return;

  await tg(c, 'deleteMessage', { chat_id: msg.chat.id, message_id: msg.message_id });
  const name = esc((msg.from && msg.from.first_name) || 'Hey');
  const warn = await reply(c, msg, `🔗 ${name}, Links sind hier nur von Admins erlaubt (Ausnahme: ${c.allowedDomains.join(', ')}). Danke! 🙏`);
  if (warn.ok) {
    ctx.waitUntil(
      new Promise((r) => setTimeout(r, 15000)).then(() =>
        tg(c, 'deleteMessage', { chat_id: msg.chat.id, message_id: warn.result.message_id })
      )
    );
  }
}

// ─────────────────────────────────────────────────────────────────────
//  BEITRITTSANFRAGEN  (Regeln bestätigen ➜ automatisch freischalten)
// ─────────────────────────────────────────────────────────────────────

// Modus: „manual“ (Standard) = nach dem Bestätigen der Regeln bekommt der Admin eine Karte mit ✅/❌,
//        „auto“ = sofort freischalten. Umschalten mit /annahme.
async function joinMode(c) {
  return (c.kv && (await c.kv.get('joinMode'))) || 'manual';
}
const jrKey = (chatId, userId) => `jr:${chatId}:${userId}`;

async function onJoinRequest(c, req) {
  if (c.role === 'main' && c.kv && (await c.kv.get('door'))) return; // der Einlass-Bot übernimmt
  const manual = (await joinMode(c)) === 'manual';
  const rec = { from: req.from, bio: req.bio || '', chat: { id: req.chat.id, title: req.chat.title || c.brand }, date: Date.now(), rules: false };
  if (c.kv) await c.kv.put(jrKey(req.chat.id, req.from.id), JSON.stringify(rec), { expirationTtl: 30 * 86400 });
  const name = esc(req.from.first_name || 'Trader');
  const after = manual ? 'danach prüfe ich kurz deine Anfrage und schalte dich frei.' : 'danach wirst du sofort freigeschaltet.';
  const text = fill(c, TEXT.joinRequest, { name, chat: esc(rec.chat.title), after }) + fill(c, TEXT.rules);
  const r = await send(c, req.user_chat_id || req.from.id, text, {
    reply_markup: { inline_keyboard: [[{ text: '✅ Regeln gelesen & akzeptiert', callback_data: `acc:${req.chat.id}` }]] },
  });
  if (r.ok) return;
  // Nachricht kam nicht an: automatisch ➜ lieber freischalten, manuell ➜ trotzdem dem Admin vorlegen.
  if (manual) return sendJoinCard(c, rec, '⚠️ Konnte die Regeln nicht schicken (Bot blockiert?)');
  await tg(c, 'approveChatJoinRequest', { chat_id: req.chat.id, user_id: req.from.id });
}

// Typische Muster von Fake-Gurus, Betrügern und Admin-Kopien
const SUS = /(admin|support|official|offiziell|moderator|\bmod\b|team|goldtrader|\bgtb\b|vip|signal|invest|profit|mentor|coach|forex|krypto|crypto|btc|bitcoin|\bfx\b|money|rich|passive|income|einkommen|whatsapp|💰|💸|📈|🚀|💯)/i;

function joinFlags(from, bio, photos) {
  const f = [];
  const name = `${from.first_name || ''} ${from.last_name || ''} ${from.username || ''}`;
  const m = SUS.exec(name);
  if (m) f.push(`Name/Username enthält „${esc(m[1])}“`);
  if (/(t\.me\/|https?:\/\/|www\.|@\w{4,})/i.test(bio || '')) f.push('Link oder Kontakt in der Bio');
  const mb = SUS.exec(bio || '');
  if (mb) f.push(`Bio enthält „${esc(mb[1])}“`);
  if (!from.username && photos === 0) f.push('Kein Username und kein Profilbild');
  return f;
}

async function sendJoinCard(c, rec, extra = '') {
  const u = rec.from;
  const ph = await tg(c, 'getUserProfilePhotos', { user_id: u.id, limit: 1 });
  const photos = ph.ok ? ph.result.total_count : -1;
  const flags = joinFlags(u, rec.bio, photos);
  if (extra) flags.unshift(extra);
  rec.flags = flags;
  if (c.kv) await c.kv.put(jrKey(rec.chat.id, u.id), JSON.stringify(rec), { expirationTtl: 30 * 86400 });
  const full = esc(`${u.first_name || ''} ${u.last_name || ''}`.trim() || 'Ohne Namen');
  const text = `🚪 <b>Beitrittsanfrage</b> · ${esc(rec.chat.title)}

👤 <a href="tg://user?id=${u.id}">${full}</a> ${u.username ? '@' + esc(u.username) : '<i>(kein Username)</i>'}
🆔 <code>${u.id}</code>${u.language_code ? ` · 🌐 ${esc(u.language_code)}` : ''}${u.is_premium ? ' · ⭐ Premium' : ''}
🖼 Profilbild: ${photos > 0 ? 'ja' : photos === 0 ? 'nein' : '?'}
📝 Bio: ${rec.bio ? esc(rec.bio) : '–'}
${rec.rules ? '✅ Regeln akzeptiert' : '⏳ Regeln noch nicht bestätigt'}

${flags.length ? `⚠️ <b>Auffällig:</b>\n${flags.map((x) => '• ' + x).join('\n')}` : '🟢 Nichts Auffälliges'}`;
  const k = `${rec.chat.id}:${u.id}`;
  const kb = { inline_keyboard: [
    [{ text: '✅ Annehmen', callback_data: `ja:${k}` }, { text: '❌ Ablehnen', callback_data: `jn:${k}` }],
    [{ text: '🚫 Ablehnen & sperren', callback_data: `jb:${k}` }],
  ] };
  for (const a of c.admins) await send(c, a, text, { reply_markup: kb });
}

async function decideJoin(c, q, data, answer) {
  const [kind, chatId, userId] = data.split(':');
  const rec = c.kv ? JSON.parse((await c.kv.get(jrKey(chatId, userId))) || 'null') : null;
  const title = rec ? rec.chat.title : c.brand;
  const who = esc(q.from.first_name || 'Admin');
  const r = await joinAct(c, kind, chatId, userId, title);
  if (!r.ok) {
    await editText(c, q.message, `${q.message.text ? esc(q.message.text) : ''}\n\nℹ️ <b>Nicht mehr offen</b> – schon erledigt oder zurückgezogen.`, null);
    return answer('Anfrage ist nicht mehr offen.');
  }
  const label = kind === 'ja' ? '✅ <b>Angenommen</b>' : kind === 'jb' ? '🚫 <b>Abgelehnt & gesperrt</b>' : '❌ <b>Abgelehnt</b>';
  await editText(c, q.message, `${esc(q.message.text || '')}\n\n${label} von ${who}`, null);
  return answer(kind === 'ja' ? 'Angenommen ✅' : 'Abgelehnt');
}

// Annehmen/Ablehnen ausführen + Mitglied benachrichtigen
async function joinAct(c, kind, chatId, userId, title) {
  const rec = c.kv ? await c.kv.get(jrKey(chatId, userId), 'json') : null;
  // Nachricht ans Mitglied: neu senden (mit Benachrichtigung) – klappt das nicht, wird die Warte-Nachricht umgeschrieben
  const tell = async (text, kb) => {
    const r = await send(c, userId, text, kb ? { reply_markup: kb } : {});
    if (rec && rec.wait) await editText(c, { chat: { id: rec.wait.chat }, message_id: rec.wait.msg }, r.ok ? text.split('\n')[0] : text, r.ok ? null : kb || null);
  };
  if (kind === 'ja') {
    const r = await tg(c, 'approveChatJoinRequest', { chat_id: chatId, user_id: userId });
    const ok = r.ok || /USER_ALREADY_PARTICIPANT/i.test(r.description || '');
    if (ok) await tell(`🎉 <b>Du bist drin!</b>\n\nWillkommen bei <b>${esc(title)}</b>. ${c.role === 'door' ? 'Regeln, FAQ & Lot-Rechner findest du beim Haupt-Bot 👇' : 'Hier ist dein Menü 👇'}`, await welcomeKb(c));
    if (c.kv) await c.kv.delete(jrKey(chatId, userId));
    return { ok };
  }
  const r = await tg(c, 'declineChatJoinRequest', { chat_id: chatId, user_id: userId });
  if (kind === 'jb') await tg(c, 'banChatMember', { chat_id: chatId, user_id: userId });
  else if (r.ok) await tell(`Deine Anfrage für <b>${esc(title)}</b> wurde leider nicht angenommen.`);
  if (c.kv) await c.kv.delete(jrKey(chatId, userId));
  return { ok: r.ok || kind === 'jb' };
}

async function welcomeKb(c) {
  if (c.role !== 'door') return homeKb(c);
  return c.mainBot ? { inline_keyboard: [[{ text: `🤖 Zum ${c.brand}-Bot`, url: `https://t.me/${c.mainBot}?start=start` }]] } : null;
}

// ─────────────────────────────────────────────────────────────────────
//  EINLASS-BOT  (ROLE=door): nur Beitritte – Regeln schicken, Karten an Admins, annehmen/ablehnen
// ─────────────────────────────────────────────────────────────────────

async function doorUpdate(c, u) {
  if (u.chat_join_request) return onJoinRequest(c, u.chat_join_request);
  if (u.callback_query) {
    const q = u.callback_query;
    if (/^(acc:|j[anb]:|jall$|jcards$|jm:|noop$)/.test(q.data || '')) return onCallback(c, q);
    return tg(c, 'answerCallbackQuery', { callback_query_id: q.id });
  }
  const msg = u.message;
  if (!msg || !msg.chat || msg.chat.type !== 'private' || !msg.from) return;
  const cmd = parseCommand(msg.text, await botUsername(c));
  if (!isAdmin(c, msg.from.id)) {
    return send(c, msg.chat.id, `👋 Ich bin der <b>Einlass</b> von ${esc(c.brand)} und kümmere mich nur um Beitritte.\n\nRegeln, FAQ, Statistik & Lot-Rechner findest du beim Haupt-Bot 👇`, { reply_markup: await welcomeKb(c) });
  }
  if (cmd && cmd.name === 'anfragen') return joinsCommand(c, msg);
  if (cmd && cmd.name === 'annahme') return joinModeCommand(c, msg);
  if (cmd && cmd.name === 'id') return send(c, msg.chat.id, `🪪 Deine User-ID: <code>${msg.from.id}</code>`);
  const n = (await pendingJoins(c)).length;
  return send(c, msg.chat.id, `🚪 <b>Einlass-Bot</b>\n\nHier landen alle Beitrittsanfragen als Karte mit ✅ Annehmen / ❌ Ablehnen.\n\nOffen: <b>${n}</b>\n/anfragen – offene Anfragen, alle Unauffälligen auf einmal annehmen\n/annahme – 👮 manuell oder ⚡ automatisch`);
}

async function runDoorSetup(c, origin) {
  const rows = [];
  const ok = (label, r, detail = '') => rows.push(`<li class="${r ? 'ok' : 'bad'}"><b>${r ? '✅' : '❌'} ${label}</b>${detail ? `<br><small>${detail}</small>` : ''}</li>`);
  const me = await tg(c, 'getMe');
  ok('Einlass-Bot', me.ok, me.ok ? `@${me.result.username}` : esc(me.description));
  if (!me.ok) return page('Einlass-Bot', `<ul>${rows.join('')}</ul>`);
  BOT_USERNAME = me.result.username;
  const wh = await tg(c, 'setWebhook', { url: `${origin}/webhook`, secret_token: c.secret, allowed_updates: ['message', 'callback_query', 'chat_join_request'], drop_pending_updates: true });
  ok('Webhook verbunden', wh.ok, wh.ok ? `${origin}/webhook` : esc(wh.description));
  await tg(c, 'setMyCommands', { commands: [{ command: 'start', description: '🚪 Was macht dieser Bot?' }] });
  for (const a of c.admins) {
    await tg(c, 'setMyCommands', { commands: [
      { command: 'anfragen', description: '🚪 Offene Beitrittsanfragen' },
      { command: 'annahme', description: '👮 Manuell oder automatisch annehmen' },
    ], scope: { type: 'chat', chat_id: a } });
  }
  await tg(c, 'setMyDescription', { description: `Der Einlass von ${c.brand}: Ich schicke dir die Community-Regeln und schalte dich nach der Prüfung frei.` });
  await tg(c, 'setMyShortDescription', { short_description: `Einlass · ${c.brand}` });

  let allOk = true;
  for (const [label, chat] of [['Community-Gruppe', c.groupId], ['Signals-Kanal', c.signalsId]]) {
    if (!chat) continue;
    const m = await tg(c, 'getChatMember', { chat_id: chat, user_id: me.result.id });
    const good = m.ok && m.result.status === 'administrator' && m.result.can_invite_users;
    if (!good) allOk = false;
    ok(`Admin in ${label}`, good, good ? 'Darf Beitritte annehmen' : `Füge @${me.result.username} als Admin hinzu – Recht <b>„Nutzer hinzufügen“ / „Einladungslinks“</b> reicht.`);
  }
  for (const a of c.admins) {
    const r = await send(c, a, '✅ <b>Einlass-Bot ist bereit.</b>\nAb jetzt bekommst du hier alle Beitrittsanfragen. /anfragen zeigt die offenen.');
    ok(`Chat mit Admin ${a}`, r.ok, r.ok ? 'Testnachricht geschickt' : `Öffne @${me.result.username} und tippe <b>Start</b>, dann diese Seite neu laden.`);
  }
  // Erst wenn alles passt, gibt der Haupt-Bot die Anfragen ab – vorher bleibt alles wie gehabt.
  if (c.kv) {
    if (allOk) await c.kv.put('door', me.result.username);
    else await c.kv.delete('door');
  }
  ok('Übernahme vom Haupt-Bot', allOk, allOk ? 'Beitrittsanfragen laufen ab jetzt über den Einlass-Bot.' : 'Noch nicht – bis dahin kümmert sich weiter der Haupt-Bot.');
  return page('🚪 Einlass-Bot', `<ul>${rows.join('')}</ul>`);
}

async function pendingJoins(c) {
  if (!c.kv) return [];
  const out = [];
  let cursor;
  do {
    const l = await c.kv.list({ prefix: 'jr:', cursor });
    for (const k of l.keys) { const v = await c.kv.get(k.name, 'json'); if (v) out.push(v); }
    cursor = l.list_complete ? null : l.cursor;
  } while (cursor && out.length < 200);
  return out.sort((a, b) => a.date - b.date);
}

// /anfragen ➜ Übersicht + „Alle unauffälligen annehmen“
async function joinsCommand(c, msg) {
  const all = await pendingJoins(c);
  const mode = await joinMode(c);
  if (!all.length) return send(c, msg.chat.id, `✅ Keine offenen Beitrittsanfragen.\n\nModus: ${mode === 'manual' ? '👮 Manuell (du bestätigst)' : '⚡ Automatisch'} · ändern mit /annahme`);
  const ready = all.filter((r) => r.rules && r.flags && !r.flags.length);
  const lines = all.slice(0, 25).map((r) => `${!r.rules ? '⏳' : r.flags && r.flags.length ? '⚠️' : '🟢'} ${esc(r.from.first_name || '?')}${r.from.username ? ' @' + esc(r.from.username) : ''} · ${esc(r.chat.title)}`);
  const kb = [];
  if (ready.length) kb.push([{ text: `✅ Alle unauffälligen annehmen (${ready.length})`, callback_data: 'jall' }]);
  kb.push([{ text: '📋 Karten nochmal schicken', callback_data: 'jcards' }]);
  return send(c, msg.chat.id, `🚪 <b>Offene Beitrittsanfragen: ${all.length}</b>\n\n${lines.join('\n')}${all.length > 25 ? '\n…' : ''}\n\n🟢 unauffällig · ⚠️ prüfen · ⏳ Regeln noch nicht bestätigt`, { reply_markup: { inline_keyboard: kb } });
}

async function joinsBulk(c, q, data, answer) {
  const all = await pendingJoins(c);
  if (data === 'jcards') {
    for (const r of all.filter((x) => x.rules).slice(0, 10)) await sendJoinCard(c, r);
    return answer('Karten geschickt (max. 10)');
  }
  const ready = all.filter((r) => r.rules && r.flags && !r.flags.length).slice(0, 15);
  let n = 0;
  for (const r of ready) if ((await joinAct(c, 'ja', r.chat.id, r.from.id, r.chat.title)).ok) n++;
  const left = all.filter((r) => r.rules && r.flags && !r.flags.length).length - ready.length;
  await editText(c, q.message, `✅ <b>${n} angenommen.</b>${left > 0 ? `\nNoch ${left} unauffällige übrig – nochmal /anfragen.` : ''}\n\nAuffällige (⚠️) bitte einzeln prüfen: /anfragen ➜ „Karten nochmal schicken“.`, null);
  return answer(`${n} angenommen`);
}

async function joinModeCommand(c, msg) {
  const mode = await joinMode(c);
  return send(c, msg.chat.id, `🚪 <b>Beitritte</b>\n\nAktuell: ${mode === 'manual' ? '👮 <b>Manuell</b> – du bekommst jede Anfrage als Karte und tippst ✅ oder ❌.' : '⚡ <b>Automatisch</b> – wer die Regeln bestätigt, ist sofort drin.'}`, {
    reply_markup: { inline_keyboard: [[
      { text: `${mode === 'manual' ? '✔️ ' : ''}👮 Manuell`, callback_data: 'jm:manual' },
      { text: `${mode === 'auto' ? '✔️ ' : ''}⚡ Automatisch`, callback_data: 'jm:auto' },
    ]] },
  });
}

// ─────────────────────────────────────────────────────────────────────
//  BUTTONS
// ─────────────────────────────────────────────────────────────────────

async function onCallback(c, q) {
  const data = q.data || '';
  const msg = q.message;
  const answer = (text, alert = false) => tg(c, 'answerCallbackQuery', { callback_query_id: q.id, text, show_alert: alert });

  // Menü-Seiten (für alle)
  if (data.startsWith('m:')) {
    const page = data.slice(2);
    let text;
    let kb = backKb();
    if (page === 'home') {
      text = fill(c, TEXT.home);
      kb = await homeKb(c);
    } else if (page === 'rules') text = fill(c, TEXT.rules);
    else if (page === 'disc') text = fill(c, TEXT.disclaimer);
    else if (page === 'faq') text = fill(c, TEXT.faq);
    else if (page === 'stats') text = await statsText(c);
    if (text && msg) await editText(c, msg, text, kb);
    return answer();
  }

  // Beitrittsanfrage bestätigen
  if (data.startsWith('acc:')) {
    const chatId = data.slice(4);
    if ((await joinMode(c)) === 'manual') {
      const stored = c.kv ? await c.kv.get(jrKey(chatId, q.from.id), 'json') : null;
      if (stored && stored.rules) return answer('Danke – deine Anfrage wird schon geprüft. ⏳');
      const rec = stored || { from: q.from, bio: '', chat: { id: chatId, title: c.brand }, date: Date.now() };
      rec.rules = true;
      rec.wait = { chat: msg.chat.id, msg: msg.message_id };
      await sendJoinCard(c, rec);
      await editText(c, msg, `✅ <b>Danke, ${esc(q.from.first_name || 'Trader')}!</b>\n\nDeine Anfrage wird kurz geprüft – du bekommst hier Bescheid, sobald du drin bist. ⏳`, null);
      return answer('Danke! ⏳');
    }
    const r = await tg(c, 'approveChatJoinRequest', { chat_id: chatId, user_id: q.from.id });
    const already = !r.ok && /USER_ALREADY_PARTICIPANT/i.test(r.description || '');
    if (r.ok || already) {
      await editText(c, msg, `✅ <b>Du bist drin!</b>\n\nWillkommen bei ${esc(c.brand)}. ${c.role === 'door' ? 'Regeln, FAQ & Lot-Rechner findest du beim Haupt-Bot' : 'Hier ist dein Menü'} 👇`, await welcomeKb(c));
      return answer('Willkommen! 🎉');
    }
    await editText(c, msg, '⏳ Diese Anfrage ist abgelaufen. Bitte tritt einfach nochmal über den Einladungs-Link bei.', null);
    return answer();
  }

  if (data === 'noop') return answer();

  // Ab hier nur Admins
  if (!isAdmin(c, q.from.id)) return answer('Nur für Admins.', true);

  if (data === 'sig:post') return postSignal(c, q, answer);
  if (data === 'sig:drop') {
    await editText(c, msg, '🗑 Signal verworfen.', null);
    return answer();
  }
  if (data.startsWith('p:')) return postToTarget(c, q, data.slice(2), answer);
  if (/^j[anb]:/.test(data)) return decideJoin(c, q, data, answer);
  if (data === 'jall' || data === 'jcards') return joinsBulk(c, q, data, answer);
  if (data.startsWith('jm:')) {
    const mode = data.slice(3) === 'auto' ? 'auto' : 'manual';
    if (c.kv) await c.kv.put('joinMode', mode);
    await editText(c, msg, `🚪 <b>Beitritte</b>\n\nJetzt: ${mode === 'manual' ? '👮 <b>Manuell</b> – du bestätigst jede Anfrage.' : '⚡ <b>Automatisch</b> – wer die Regeln bestätigt, ist sofort drin.'}`, null);
    return answer('Gespeichert ✅');
  }
  if (data === 'ca:ask') { await closeAllAsk(c, msg.chat.id); return answer('Bitte bestätigen 👇'); }
  if (data === 'ca:x') { await editText(c, msg, '✖️ Abgebrochen – nichts gepostet.', null); return answer(); }
  if (data === 'ca:go') {
    await editText(c, msg, '⏳ Wird gepostet …', null);   // Knöpfe sofort weg: kein doppeltes Posten
    const r = await closeAll(c);
    await editText(c, msg, r.ok ? closeAllDone(r) : `❌ Fehler: ${esc(r.error)}`, null);
    return answer(r.ok ? '🚨 Gepostet ✅' : 'Fehler', !r.ok);
  }
  if (data.startsWith('ur:')) return askRunningPips(c, q, Number(data.slice(3)), answer);
  if (/^u[cb]?:/.test(data)) return quickUpdate(c, q, data, answer);
  return answer();
}

async function editText(c, msg, text, kb) {
  if (!msg) return;
  const base = { chat_id: msg.chat.id, message_id: msg.message_id, parse_mode: 'HTML' };
  const reply_markup = kb || { inline_keyboard: [] };
  if (msg.photo) return tg(c, 'editMessageCaption', { ...base, caption: text, reply_markup });
  return tg(c, 'editMessageText', { ...base, text, reply_markup, link_preview_options: { is_disabled: true } });
}

// ─────────────────────────────────────────────────────────────────────
//  ADMIN: BELIEBIGE POSTS VERTEILEN
// ─────────────────────────────────────────────────────────────────────

const TARGETS = {
  news: { label: '📣 News', chat: (c) => c.newsId },
  signals: { label: '📈 Kanal', chat: (c) => c.signalsId },
  community: { label: '💬 Community', chat: (c) => c.groupId, topic: (c) => c.topics.announce },
};

async function askPostTarget(c, msg) {
  const fwd = msg.forward_origin && msg.forward_origin.type === 'channel' ? msg.forward_origin.chat : null;
  let info = fwd ? `\n\n🪪 Kanal „${esc(fwd.title)}“ hat die ID <code>${fwd.id}</code>` : '';
  if (msg.photo) info += `\n\n🖼 Bild-ID (z. B. für WELCOME_IMAGE_URL):\n<code>${msg.photo[msg.photo.length - 1].file_id}</code>`;
  const buttons = Object.entries(TARGETS)
    .filter(([, t]) => t.chat(c))
    .map(([k, t]) => ({ text: t.label, callback_data: `p:${k}` }));
  if (!buttons.length) {
    return send(c, msg.chat.id, `ℹ️ Noch keine Kanäle eingerichtet (NEWS_CHANNEL_ID, SIGNALS_CHANNEL_ID, COMMUNITY_GROUP_ID).${info}`);
  }
  const rows = [buttons, [{ text: '✖️ Abbrechen', callback_data: 'p:x' }]];
  return send(c, msg.chat.id, `📤 <b>Wohin soll das?</b>${info}`, {
    reply_parameters: { message_id: msg.message_id },
    reply_markup: { inline_keyboard: rows },
  });
}

async function postToTarget(c, q, key, answer) {
  const msg = q.message;
  if (key === 'x') {
    await editText(c, msg, '✖️ Abgebrochen.', null);
    return answer();
  }
  const target = TARGETS[key];
  const source = msg && msg.reply_to_message;
  if (!target || !source) return answer('Originalnachricht nicht gefunden.', true);
  const payload = { chat_id: target.chat(c), from_chat_id: msg.chat.id, message_id: source.message_id };
  const topic = target.topic && target.topic(c);
  if (topic) payload.message_thread_id = topic;
  const r = await tg(c, 'copyMessage', payload);
  if (!r.ok) return answer(`Fehler: ${r.description}`, true);
  await editText(c, msg, `✅ Gepostet in ${target.label}`, null);
  return answer('Gepostet ✅');
}

// ─────────────────────────────────────────────────────────────────────
//  SIGNALE
// ─────────────────────────────────────────────────────────────────────

const SIGNAL_USAGE = `Format:
<code>/signal PAAR buy|sell ENTRY STOP TP1 [TP2] [TP3]</code>

Beispiele:
<code>/signal XAUUSD buy 4150 4140 4165 4180</code>
<code>/signal XAUUSD sell 4172-4175 4182 4160 4150 4140 | Rejection am Widerstand</code>
<code>/signal XAUUSD buy 4150 4143 4160 4170 4190</code>`;

// Optionen für den Signal-Parser: Entry-Zone und Kurzform (/signal buy 3652 ➜ SL 100 Pips, TPs 1:1 … 1:4)
const sigOpts = (c) => ({ zonePips: c.zonePips, quickSlPips: c.quickSlPips, quickRR: c.quickRR });

function parseSignal(raw, opts = {}) {
  const body = String(raw || '').replace(/^\/signale?(@\w+)?/i, '').trim();
  const [main, ...rest] = body.split('|');
  const note = rest.join('|').trim();
  let tokens = main.trim().split(/\s+/).filter(Boolean);

  let leverage = null;
  tokens = tokens.filter((t) => {
    const m = /^(?:x(\d+(?:[.,]\d+)?)|(\d+(?:[.,]\d+)?)x)$/i.exec(t);
    if (m) {
      leverage = (m[1] || m[2]).replace(',', '.');
      return false;
    }
    return true;
  });

  // Kurzform: „buy 3652“ oder „XAUUSD sell 3690“ ➜ Stop und Ziele automatisch
  const DIR = /^(long|l|buy|kauf|short|s|sell|verkauf)$/i;
  let quick = false;
  if ((tokens.length === 2 && DIR.test(tokens[0])) || (tokens.length === 3 && DIR.test(tokens[1]) && !DIR.test(tokens[0]))) {
    if (tokens.length === 2) tokens.unshift('XAUUSD');
    if (!isGold({ pair: tokens[0].toUpperCase() })) return { error: 'Die Kurzform (nur Richtung + Preis) gibt es nur für Gold.' };
    const parts = tokens[2].split(/[-–—\/]/).filter(Boolean).map((x) => x.replace(',', '.'));
    const vals = parts.map(Number);
    if (!vals.length || vals.length > 2 || vals.some((v) => !Number.isFinite(v) || v <= 0)) return { error: 'Entry ist keine gültige Zahl.' };
    const mid = vals.reduce((a, b) => a + b, 0) / vals.length;
    const dec = Math.min(2, Math.max(...parts.map((x) => (x.split('.')[1] || '').length), (String(mid).split('.')[1] || '').length));
    const step = (opts.quickSlPips || 100) / 10; // Gold: 10 Pips = 1 $
    const sgn = /^(long|l|buy|kauf)$/i.test(tokens[1]) ? 1 : -1;
    const f = (v) => v.toFixed(dec);
    tokens = [tokens[0], tokens[1], tokens[2], f(mid - sgn * step), ...(opts.quickRR || [1, 2, 3, 4]).map((r) => f(mid + sgn * step * r))];
    quick = true;
  }

  if (tokens.length < 5) return { error: 'Zu wenig Angaben. Kurz: <code>/signal buy 3652</code> · Voll: <code>/signal XAUUSD buy 3652 3640 3675 3690</code>' };

  const pair = tokens.shift().toUpperCase().replace(/^#/, '');
  const d = tokens.shift().toUpperCase();
  const dir = ['LONG', 'L', 'BUY', 'KAUF'].includes(d) ? 'LONG' : ['SHORT', 'S', 'SELL', 'VERKAUF'].includes(d) ? 'SHORT' : null;
  if (!dir) return { error: `„${esc(d)}“ ist keine Richtung – nimm long oder short.` };

  const num = (s) => {
    const str = String(s).replace(',', '.');
    const v = Number(str);
    return Number.isFinite(v) && v > 0 ? { v, str } : null;
  };

  const m = /^(.+?)(USDT|USDC|BUSD|USD|EUR|BTC|ETH|JPY|GBP|CHF|AUD|CAD|NZD)$/.exec(pair);
  const display = pair.includes('/') ? pair : m ? `${m[1]}/${m[2]}` : pair;
  const base = display.split('/')[0].replace(/[^A-Z0-9]/g, '');
  const gold = isGold({ pair: display });
  const tag = gold ? 'GOLD #XAUUSD' : base;

  let entryParts = tokens.shift().split(/[-–—\/]/).filter(Boolean).map(num);
  if (!entryParts.length || entryParts.length > 2 || entryParts.some((x) => !x)) return { error: 'Entry ist keine gültige Zahl.' };
  const sl = num(tokens.shift());
  if (!sl) return { error: 'Stop ist keine gültige Zahl.' };
  const tps = tokens.slice(0, 5).map(num);
  if (!tps.length || tps.some((x) => !x)) return { error: 'Mindestens ein gültiges Ziel (TP) fehlt.' };

  // Einzelner Entry bei Gold ➜ automatisch Zone um den Preis (Breite in Pips, 10 Pips = 1 $)
  if (entryParts.length === 1 && gold && opts.zonePips > 0) {
    const half = opts.zonePips / 10 / 2;
    const decimals = Math.max((entryParts[0].str.split('.')[1] || '').length, (String(half).split('.')[1] || '').length);
    const fmt = (v) => ({ v, str: v.toFixed(decimals) });
    entryParts = [fmt(entryParts[0].v - half), fmt(entryParts[0].v + half)];
  }
  entryParts.sort((a, b) => a.v - b.v);

  const lo = entryParts[0].v;
  const hi = entryParts[entryParts.length - 1].v;
  const entry = (lo + hi) / 2;

  if (dir === 'LONG' && sl.v >= lo) return { error: 'Bei LONG muss der Stop <b>unter</b> dem Entry liegen.' };
  if (dir === 'SHORT' && sl.v <= hi) return { error: 'Bei SHORT muss der Stop <b>über</b> dem Entry liegen.' };
  if (tps.some((tp) => (dir === 'LONG' ? tp.v <= hi : tp.v >= lo))) {
    return { error: `Bei ${dir} müssen alle Ziele ${dir === 'LONG' ? 'über' : 'unter'} dem Entry liegen.` };
  }

  return {
    pair: display,
    tag,
    dir,
    entry,
    entryStr: entryParts.length === 2 ? `${entryParts[0].str} – ${entryParts[1].str}` : entryParts[0].str,
    sl: sl.v,
    slStr: sl.str,
    tps: tps.map((t) => t.v),
    tpStrs: tps.map((t) => t.str),
    leverage,
    note,
    quick,
  };
}

// Gold (XAU/USD): Abstände in Pips statt Prozent. 1 Pip = 0,10 $ (üblich in Gold-Signalgruppen).
const isGold = (sig) => /^(XAU|GOLD)/.test(String(sig.pair || ''));
const dirLabel = (sig) => (isGold(sig) ? (sig.dir === 'LONG' ? 'BUY' : 'SELL') : sig.dir);

function metrics(sig) {
  const s = sig.dir === 'LONG' ? 1 : -1;
  const risk = Math.abs(sig.entry - sig.sl);
  const gold = isGold(sig);
  const dist = (price) => {
    const d = s * (price - sig.entry);
    if (!gold) return pct((d / sig.entry) * 100);
    return `${d > 0 ? '+' : d < 0 ? '−' : '±'}${Math.round(Math.abs(d) * 10).toLocaleString('de-DE')} Pips`;
  };
  return {
    sl: dist(sig.sl),
    tps: sig.tps.map((tp) => ({ dist: dist(tp), r: Math.abs(tp - sig.entry) / risk })),
  };
}

function renderSignal(c, sig) {
  const m = metrics(sig);
  const L = [];
  L.push(`${sig.dir === 'LONG' ? '🟢' : '🔴'} <b>${dirLabel(sig)}</b> · <b>${esc(sig.pair)}</b>${sig.leverage ? `  ·  ⚡ ${esc(sig.leverage)}x` : ''}`);
  L.push(LINE);
  L.push(`📍 <b>${sig.entryStr.includes("–") ? "Entry-Zone" : "Entry"}</b>   <code>${esc(sig.entryStr)}</code>`);
  L.push(`🛑 <b>Stop</b>    <code>${esc(sig.slStr)}</code>  <i>(${m.sl} · −1R)</i>`);
  sig.tpStrs.forEach((t, i) => {
    L.push(`🎯 <b>TP${i + 1}</b>     <code>${esc(t)}</code>  <i>(${m.tps[i].dist} · ${num1(m.tps[i].r)}R)</i>`);
  });
  L.push(LINE);
  if (sig.note) L.push(`💡 <b>Warum:</b> ${esc(sig.note)}`, '');
  L.push(`⚖️ Risiko max. 1–2 % pro Trade${sig.tps.length > 1 ? '\n🛡 Stop auf Entry spätestens bei TP1 – Update kommt hier' : ''}`);
  L.push('');
  L.push(`#${sig.tag} #${dirLabel(sig)}`);
  L.push(`<i>Meinung, keine Anlageberatung · ${esc(c.brand)}</i>`);
  return L.join('\n');
}

async function previewSignal(c, msg) {
  if (!c.signalsId) return send(c, msg.chat.id, '⚠️ SIGNALS_CHANNEL_ID ist noch nicht eingestellt.');
  const sig = parseSignal(msg.text, sigOpts(c));
  if (sig.error) return send(c, msg.chat.id, `❌ ${sig.error}\n\n${SIGNAL_USAGE}`);
  const hint = sig.note ? '' : '\n\n💡 <i>Tipp: Häng mit <code>| Grund</code> kurz an, warum du den Trade nimmst – z. B. <code>| Retest 4150 nach Ausbruch</code>.</i>';
  return send(c, msg.chat.id, `👀 <b>Vorschau</b> – so erscheint es im Kanal:\n\n${renderSignal(c, sig)}${hint}`, {
    reply_parameters: { message_id: msg.message_id },
    reply_markup: {
      inline_keyboard: [[
        { text: '✅ Jetzt posten', callback_data: 'sig:post' },
        { text: '🗑 Verwerfen', callback_data: 'sig:drop' },
      ]],
    },
  });
}

function signalButtons(c) {
  const row = [];
  if (c.links.signalTalk) row.push({ text: '💬 Diskutieren', url: c.links.signalTalk });
  else if (c.links.community) row.push({ text: '💬 Community', url: c.links.community });
  return row.length ? { inline_keyboard: [row] } : undefined;
}

async function postSignal(c, q, answer) {
  const msg = q.message;
  const source = msg && msg.reply_to_message;
  if (!source || !source.text) return answer('Original-Befehl nicht gefunden – bitte /signal neu senden.', true);
  const sig = parseSignal(source.text, sigOpts(c));
  if (sig.error) return answer(sig.error.replace(/<[^>]+>/g, ''), true);

  const r = await send(c, c.signalsId, renderSignal(c, sig), { reply_markup: signalButtons(c) });
  if (!r.ok) return answer(`Fehler: ${r.description}`, true);
  const id = r.result.message_id;

  if (c.kv) {
    const all = await loadSignals(c);
    all[id] = newRecord(id, sig, source.text);
    await saveSignals(c, all);
  }

  await editText(c, msg, adminCard(c, sig, id), quickKb(id, sig.tps.length, ''));
  return answer('Signal gepostet ✅');
}

function newRecord(id, sig, cmd, extra = {}) {
  return { id, pair: sig.pair, dir: sig.dir, entry: sig.entry, sl: sig.sl, tps: sig.tps, cmd, created: Date.now(), status: 'open', r: 0, hits: [], done: false, ...extra };
}

// Re-Entry: dasselbe Setup wird erneut gepostet (als Antwort auf das Original) und zählt als eigener Trade.
async function postReentry(c, origId, sig, cmd) {
  const text = `🔁 <b>RE-ENTRY</b> – das Setup ist wieder aktiv!\n\n${renderSignal(c, sig)}`;
  const r = await send(c, c.signalsId, text, {
    reply_parameters: { message_id: origId, allow_sending_without_reply: true },
    reply_markup: signalButtons(c),
  });
  if (!r.ok) return { ok: false, error: r.description };
  const id = r.result.message_id;
  if (c.kv) {
    const all = await loadSignals(c);
    all[id] = newRecord(id, sig, cmd, { reentryOf: origId });
    await saveSignals(c, all);
  }
  return { ok: true, id };
}

// Karte nach Abschluss. run = alle TPs getroffen ➜ „Running“ bleibt für den Runner verfügbar ("R" im Status merkt sich das)
const reentryKb = (id, run = false) => ({
  inline_keyboard: [
    ...(run ? [[{ text: '🏃 Running (Pips eintragen)', callback_data: `ur:${id}` }]] : []),
    [{ text: '🔁 Re-Entry', callback_data: `u:${id}:reentry:${run ? 'FR' : 'F'}` }],
  ],
});

function adminCard(c, sig, id, final) {
  return `${renderSignal(c, sig)}\n\n✅ <b>Gepostet</b> · ID <code>${id}</code>\n${final ? `🏁 <b>Abgeschlossen:</b> ${final}` : 'Updates per Button 👇'}`;
}

const ACTIONS = {
  tp1: '🎯 TP1', tp2: '🎯 TP2', tp3: '🎯 TP3', tp4: '🎯 TP4', tp5: '🎯 TP5',
  sl: '🛑 Stop-Loss', slbe: '🛡 SL auf BE', be: '⚖️ BE erreicht', cancel: '❌ Storno', close: '✅ Geschlossen', reentry: '🔁 Re-Entry', partial: '💰 Partials', running: '🏃 Running',
};

function quickKb(id, nTps, hits) {
  const tpRow = [];
  for (let i = 1; i <= nTps; i++) {
    const done = hits.includes(String(i));
    tpRow.push(done ? { text: `✔️ TP${i}`, callback_data: 'noop' } : { text: `🎯 TP${i}`, callback_data: `u:${id}:tp${i}:${hits}` });
  }
  const rows = [];
  for (let i = 0; i < tpRow.length; i += 3) rows.push(tpRow.slice(i, i + 3));
  // "b" in hits = Hinweis "SL auf BE" wurde schon gepostet
  // Hinweise an die Community (Trade läuft weiter)
  rows.push([
    { text: '💰 Partials nehmen', callback_data: `u:${id}:partial:${hits}` },
    hits.includes('b')
      ? { text: '✔️ SL auf BE', callback_data: 'noop' }
      : { text: '🛡 SL auf BE ziehen', callback_data: `u:${id}:slbe:${hits}` },
  ]);
  rows.push([{ text: '🏃 Running (Pips eintragen)', callback_data: `ur:${id}` }]);
  // Trade beendet
  rows.push([
    { text: '⚖️ BE erreicht', callback_data: `u:${id}:be:${hits}` },
    { text: '🛑 SL erreicht', callback_data: `u:${id}:sl:${hits}` },
  ]);
  rows.push([
    { text: '❌ Storno', callback_data: `u:${id}:cancel:${hits}` },
    { text: '🔁 Re-Entry', callback_data: `u:${id}:reentry:${hits}` },
  ]);
  rows.push([{ text: CLOSE_ALL_BTN, callback_data: 'ca:ask' }]);
  return { inline_keyboard: rows };
}

async function quickUpdate(c, q, data, answer) {
  const msg = q.message;
  const [kind, idStr, act, hits = ''] = data.split(':');
  const id = Number(idStr);
  const source = msg && msg.reply_to_message;
  const sig = source && source.text ? parseSignal(source.text, sigOpts(c)) : null;
  const nTps = sig && !sig.error ? sig.tps.length : 3;

  if (kind === 'ub') {
    let h = act || '';
    if (h === 'F' && c.kv) { const rec = (await loadSignals(c))[id]; if (rec && rec.status === 'win') h = 'FR'; }
    await tg(c, 'editMessageReplyMarkup', { chat_id: msg.chat.id, message_id: msg.message_id, reply_markup: h.includes('F') ? reentryKb(id, h.includes('R')) : quickKb(id, nTps, h) });
    return answer();
  }
  if (kind === 'u') {
    // Sicherheitsabfrage – verhindert versehentliche Posts
    await tg(c, 'editMessageReplyMarkup', {
      chat_id: msg.chat.id,
      message_id: msg.message_id,
      reply_markup: {
        inline_keyboard: [[
          { text: `Ja, ${ACTIONS[act]} posten`, callback_data: `uc:${id}:${act}:${hits}` },
          { text: '↩️ Zurück', callback_data: `ub:${id}:${hits}` },
        ]],
      },
    });
    return answer();
  }

  // kind === 'uc' ➜ ausführen
  if (act === 'reentry') {
    if (!sig || sig.error) return answer('Original-Signal nicht gefunden – nutze /update ID reentry.', true);
    const re = await postReentry(c, id, sig, source.text);
    if (!re.ok) return answer(`Fehler: ${re.error}`, true);
    // Alte Karte zurücksetzen, neue Karte mit eigenen Update-Buttons für den Re-Entry
    await tg(c, 'editMessageReplyMarkup', { chat_id: msg.chat.id, message_id: msg.message_id, reply_markup: hits.includes('F') ? reentryKb(id, hits.includes('R')) : quickKb(id, nTps, hits) });
    await send(c, msg.chat.id, `🔁 <b>Re-Entry</b> zu Signal <code>${id}</code>\n\n${adminCard(c, sig, re.id)}`, {
      reply_parameters: { message_id: source.message_id, allow_sending_without_reply: true },
      reply_markup: quickKb(re.id, nTps, ''),
    });
    return answer('🔁 Re-Entry gepostet ✅');
  }
  const result = await publishUpdate(c, id, act, '', sig && !sig.error ? sig : null, null, /\d/.test(hits));
  if (!result.ok) return answer(`Fehler: ${result.error}`, true);

  const tpN = /^tp(\d)$/.exec(act);
  const newHits = tpN ? hits + tpN[1] : act === 'slbe' ? hits + 'b' : hits;
  const final = act !== 'slbe' && act !== 'partial' && (!tpN || Number(tpN[1]) >= nTps);
  if (final && sig && !sig.error) {
    await editText(c, msg, adminCard(c, sig, id, ACTIONS[act]), act === 'cancel' ? null : reentryKb(id, !!tpN));
  } else {
    await tg(c, 'editMessageReplyMarkup', { chat_id: msg.chat.id, message_id: msg.message_id, reply_markup: final ? reentryKb(id, !!tpN) : quickKb(id, nTps, newHits) });
  }
  return answer(`${ACTIONS[act]} gepostet ✅`);
}

// ── Running: Admin trägt die aktuellen Pips selbst ein ──
const RUN_ASK = /Running · Signal (\d+)/;

async function askRunningPips(c, q, id, answer) {
  await askRunning(c, q.message.chat.id, id);
  return answer('Pips eintippen 👇');
}

async function askRunning(c, chatId, id) {
  return send(c, chatId, `🏃 <b>Running · Signal ${id}</b>\nWie viele Pips läuft der Trade gerade?\n\nAntworte einfach mit der Zahl, z. B. <code>85</code> oder <code>-20</code>.\nOptional mit Notiz: <code>85 Läuft sauber Richtung TP2</code>`, {
    reply_markup: { force_reply: true, input_field_placeholder: 'Pips, z. B. 85' },
  });
}

// /running ➜ Auswahl der Signale (laufend + mit Treffern der letzten 14 Tage), /running 51 ➜ Pips-Frage, /running 51 85 ➜ sofort posten
async function runningCommand(c, msg, args) {
  const m = /^(\d+)\s*([\s\S]*)$/.exec(args || '');
  if (m && m[2].trim()) return updateCommand(c, msg, `${m[1]} running ${m[2].trim()}`);
  if (m) return askRunning(c, msg.chat.id, Number(m[1]));
  if (!c.kv) return send(c, msg.chat.id, 'Format: <code>/running ID</code> oder <code>/running ID 85</code>');
  const since = Date.now() - 14 * 864e5;
  const list = Object.values(await loadSignals(c))
    .filter((s) => (!s.done || s.status === 'win') && s.status !== 'cancel' && s.created > since)
    .sort((a, b) => b.created - a.created).slice(0, 8);
  if (!list.length) return send(c, msg.chat.id, 'Keine passenden Signale gefunden. Nutze <code>/running ID</code>.');
  return send(c, msg.chat.id, '🏃 <b>Running</b> – für welches Signal?', {
    reply_markup: { inline_keyboard: list.map((s) => [{
      text: `${s.dir === 'LONG' ? '🟢' : '🔴'} ${s.id} · ${s.pair} ${dirLabel(s)} · ${s.hits.length ? `TP${Math.max(...s.hits)} ✔️` : 'offen'}${typeof s.run === 'number' ? ` · ${fmtPips(s.run)}` : ''}`,
      callback_data: `ur:${s.id}`,
    }]) },
  });
}

function parsePips(text) {
  const m = /^\s*([+\-−]?\d+(?:[.,]\d+)?)\s*(?:pips?)?\b\s*([\s\S]*)$/i.exec(String(text || ''));
  if (!m) return null;
  return { pips: Number(m[1].replace('−', '-').replace(',', '.')), note: m[2].trim() };
}

async function runningReply(c, msg) {
  const id = Number(RUN_ASK.exec(msg.reply_to_message.text)[1]);
  const p = parsePips(msg.text);
  if (!p) {
    return send(c, msg.chat.id, `🏃 <b>Running · Signal ${id}</b>\nBitte nur die Pips als Zahl, z. B. <code>85</code> oder <code>-20</code>.`, {
      reply_markup: { force_reply: true, input_field_placeholder: 'Pips, z. B. 85' },
    });
  }
  const r = await publishUpdate(c, id, 'running', p.note, null, p.pips);
  return send(c, msg.chat.id, r.ok ? `✅ 🏃 Running <b>${fmtPips(p.pips)}</b> zu Signal <code>${id}</code> gepostet.` : `❌ ${esc(r.error)}`);
}

const fmtPips = (n) => `${n > 0 ? '+' : n < 0 ? '−' : '±'}${Math.abs(n).toLocaleString('de-DE', { maximumFractionDigits: 1 })} Pips`;

async function updateCommand(c, msg, args) {
  const m = /^(\d+)\s*([\s\S]*)$/.exec(args);
  if (!m) return send(c, msg.chat.id, 'Format: <code>/update ID tp1</code> · <code>partial 50</code> · <code>slbe</code> · <code>be</code> · <code>sl</code> · <code>cancel</code> · <code>close 1.5</code> · oder Freitext\n\n/offen zeigt die IDs.');
  const id = Number(m[1]);
  const rest = m[2].trim();
  if (/^re-?entry\b/i.test(rest)) {
    const rec = c.kv ? (await loadSignals(c))[id] : null;
    const sig = rec && rec.cmd ? parseSignal(rec.cmd, sigOpts(c)) : null;
    if (!sig || sig.error) return send(c, msg.chat.id, `❌ Signal <code>${id}</code> nicht gefunden. Nutze den 🔁-Button unter der Signal-Karte oder poste ein neues /signal.`);
    const re = await postReentry(c, id, sig, rec.cmd);
    return send(c, msg.chat.id, re.ok ? `✅ Re-Entry gepostet · neue ID <code>${re.id}</code>\nUpdates dazu: <code>/update ${re.id} tp1</code>` : `❌ ${esc(re.error)}`);
  }
  const run = /^(?:running|run|läuft)\b\s*([\s\S]*)$/i.exec(rest);
  if (run) {
    const p = parsePips(run[1]);
    if (!p) return send(c, msg.chat.id, 'Format: <code>/update ID running 85</code> (Pips, auch negativ möglich)');
    const r = await publishUpdate(c, id, 'running', p.note, null, p.pips);
    return send(c, msg.chat.id, r.ok ? `✅ 🏃 Running <b>${fmtPips(p.pips)}</b> zu Signal <code>${id}</code> gepostet.` : `❌ ${esc(r.error)}`);
  }
  const a = /^(tp[1-5]|slbe|sl|be|cancel|close|partials?)\b\s*([\s\S]*)$/i.exec(rest);
  let act = 'text';
  let extra = rest;
  let rValue = null;
  if (a) {
    act = a[1].toLowerCase().replace(/^partials$/, 'partial');
    extra = a[2].trim();
    if (act === 'close') {
      const rm = /^([+-]?\d+(?:[.,]\d+)?)\s*R?\b\s*([\s\S]*)$/i.exec(extra);
      if (rm) {
        rValue = Number(rm[1].replace(',', '.'));
        extra = rm[2].trim();
      }
    }
  }
  if (act === 'text' && !extra) return send(c, msg.chat.id, 'Bitte einen Text oder ein Kürzel (tp1, sl, be …) angeben.');
  const r = await publishUpdate(c, id, act, extra, null, rValue);
  return send(c, msg.chat.id, r.ok ? `✅ Update zu Signal <code>${id}</code> gepostet.` : `❌ ${esc(r.error)}`);
}

async function publishUpdate(c, id, act, extra, sigFromCard, rValue = null, priorWin = false) {
  const all = c.kv ? await loadSignals(c) : {};
  const rec = all[id];
  const sig = sigFromCard || rec || null;
  const text = updateText(sig, act, extra, rValue, priorWin || (rec && rec.status === 'win'));

  const r = await send(c, c.signalsId, text, { reply_parameters: { message_id: id, allow_sending_without_reply: true } });
  if (!r.ok) return { ok: false, error: r.description };

  if (rec && act !== 'text') {
    applyResult(rec, act, rValue);
    await saveSignals(c, all);
  }
  return { ok: true };
}

function updateText(sig, act, extra, rValue, wasWin) {
  const head = sig ? ` · ${esc(sig.pair)} ${dirLabel(sig)}` : '';
  const m = sig ? metrics(sig) : null;
  const note = extra ? `\n\n💬 ${esc(extra)}` : '';
  const tp = /^tp(\d)$/.exec(act);

  if (tp) {
    const n = Number(tp[1]);
    const t = m && m.tps[n - 1];
    const last = sig && n >= sig.tps.length;
    let s = `🎯 <b>TP${n} erreicht!</b>${head}`;
    if (t) s += `\n<b>${t.dist}</b> · <b>+${num1(t.r)}R</b> 🔥`;
    if (n === 1 && !last) s += '\n🛡 Jetzt Stop auf Entry ziehen – ab hier risikofrei.';
    if (last) s += '\n🏁 Alle Ziele erreicht – Trade abgeschlossen!';
    return s + note;
  }
  if (act === 'sl') {
    if (wasWin) return `🛡 <b>Rest-Position ausgestoppt</b>${head}\nDie Gewinne aus den Zielen bleiben gesichert.` + note;
    return `🛑 <b>Stop-Loss erreicht</b>${head}\n<b>${m ? m.sl + ' · ' : ''}−1R</b> · Gehört dazu – Risk-Management schützt das Konto. Nächstes Setup kommt. 💪` + note;
  }
  if (act === 'partial') {
    const share = /^\d{1,3}$/.test(String(extra || '').replace('%', '').trim()) ? `${String(extra).replace('%', '').trim()} %` : null;
    return `💰 <b>Partials nehmen!</b>${head}\nSichert jetzt ${share ? `<b>${share}</b> eurer Position` : 'einen Teil eurer Position (z. B. 50 %)'} – der Rest läuft weiter. 🔒` + (share ? '' : note);
  }
  if (act === 'running') {
    const pips = rValue || 0;
    const risk = sig && sig.entry && sig.sl ? Math.abs(sig.entry - sig.sl) * 10 : 0;
    const r = risk && isGold(sig) ? ` · <b>${pips >= 0 ? '+' : '−'}${num1(Math.abs(pips) / risk)}R</b>` : '';
    const line = pips > 0 && sig && sig.done && wasWin ? 'Alle Ziele erreicht – der Runner läuft weiter. 🚀' : pips > 0 ? 'Trade läuft im Plus – weiter geht’s. 🔥' : pips < 0 ? 'Trade läuft – der Stop bleibt gesetzt. ⏳' : 'Trade läuft um den Entry. ⏳';
    return `🏃 <b>Running</b>${head}\n<b>${fmtPips(pips)}</b>${r}\n${line}` + note;
  }
  if (act === 'slbe') return `🛡 <b>SL auf Break-Even ziehen!</b>${head}\nSetzt euren Stop-Loss jetzt auf euren Einstiegspreis – ab hier ist der Trade risikofrei. 🔒` + note;
  if (act === 'be') {
    if (wasWin) return `⚖️ <b>Break-Even erreicht</b>${head}\nRest-Position bei Entry geschlossen – die Gewinne aus den Zielen bleiben gesichert. ✅` + note;
    return `⚖️ <b>Break-Even erreicht</b>${head}\nDer Kurs ist zurück auf den Entry gelaufen – Trade ohne Verlust geschlossen. ✅` + note;
  }
  if (act === 'cancel') return `❌ <b>Signal storniert</b>${head}\nEntry wurde nicht erreicht – bitte keine Order mehr platzieren.` + note;
  if (act === 'close') {
    const r = rValue !== null ? `\n<b>${rValue > 0 ? '+' : rValue < 0 ? '−' : '±'}${num1(Math.abs(rValue))}R</b>` : '';
    return `✅ <b>Trade geschlossen</b>${head}${r}` + note;
  }
  return `📌 <b>Update</b>${head}\n\n${esc(extra)}`;
}

function applyResult(rec, act, rValue) {
  const tp = /^tp(\d)$/.exec(act);
  if (tp) {
    const n = Number(tp[1]);
    const r = metrics(rec).tps[n - 1];
    if (!rec.hits.includes(n)) rec.hits.push(n);
    rec.status = 'win';
    rec.r = Math.max(rec.r || 0, r ? r.r : 0);
    if (n >= rec.tps.length) rec.done = true;
  } else if (act === 'running') {
    rec.run = rValue;
  } else if (act === 'sl') {
    if (rec.status !== 'win') {
      rec.status = 'loss';
      rec.r = -1;
    }
    rec.done = true;
  } else if (act === 'be') {
    if (rec.status !== 'win') {
      rec.status = 'be';
      rec.r = 0;
    }
    rec.done = true;
  } else if (act === 'cancel') {
    rec.status = 'cancel';
    rec.r = 0;
    rec.done = true;
  } else if (act === 'close') {
    if (rValue !== null) {
      rec.r = rValue;
      rec.status = rValue > 0 ? 'win' : rValue < 0 ? 'loss' : 'be';
    } else if (rec.status === 'open') {
      rec.status = 'be';
    }
    rec.done = true;
  }
  rec.updated = Date.now();
}

// ─────────────────────────────────────────────────────────────────────
//  STATISTIK (benötigt KV)
// ─────────────────────────────────────────────────────────────────────

async function loadSignals(c) {
  if (!c.kv) return {};
  return (await c.kv.get('signals', 'json')) || {};
}

async function saveSignals(c, all) {
  if (c.kv) await c.kv.put('signals', JSON.stringify(all));
}

function summarize(list) {
  const win = list.filter((s) => s.status === 'win').length;
  const loss = list.filter((s) => s.status === 'loss').length;
  const be = list.filter((s) => s.status === 'be').length;
  const open = list.filter((s) => s.status === 'open').length;
  const sumR = list.filter((s) => s.status !== 'cancel').reduce((a, s) => a + (s.r || 0), 0);
  const total = list.filter((s) => s.status !== 'cancel').length;
  const rate = win + loss ? Math.round((win / (win + loss)) * 100) : null;
  return { win, loss, be, open, sumR, total, rate };
}

function summaryLines(s) {
  return [
    `Signale <b>${s.total}</b> · ✅ ${s.win} · ❌ ${s.loss} · ⚖️ ${s.be}${s.open ? ` · ⏳ ${s.open}` : ''}`,
    `Trefferquote <b>${s.rate === null ? '–' : s.rate + ' %'}</b> · Ergebnis <b>${s.sumR >= 0 ? '+' : '−'}${num1(Math.abs(s.sumR))}R</b>`,
  ].join('\n');
}

async function statsText(c) {
  if (!c.kv) return '📊 Die Performance-Statistik ist noch nicht aktiviert.';
  const list = Object.values(await loadSignals(c));
  if (!list.length) return '📊 Noch keine Signale erfasst – die Statistik startet mit dem ersten Signal.';
  const now = new Date();
  const month = list.filter((s) => {
    const d = new Date(s.created);
    return d.getUTCFullYear() === now.getUTCFullYear() && d.getUTCMonth() === now.getUTCMonth();
  });
  const monthName = now.toLocaleDateString('de-DE', { month: 'long', timeZone: 'Europe/Berlin' });
  return [
    `📊 <b>Performance · ${esc(c.brand)}</b>`,
    '',
    `<b>${monthName}</b>`,
    month.length ? summaryLines(summarize(month)) : 'Noch keine Signale diesen Monat.',
    '',
    '<b>Gesamt</b>',
    summaryLines(summarize(list)),
    '',
    '<i>R = Vielfaches des Risikos (Abstand Entry ➜ Stop). Stornierte Signale zählen nicht.</i>',
  ].join('\n');
}

async function openSignalsText(c) {
  if (!c.kv) return 'ℹ️ Ohne KV-Speicher kann ich keine Liste führen. Nutze die Buttons unter deinen Signal-Karten.';
  const open = Object.values(await loadSignals(c)).filter((s) => !s.done).sort((a, b) => b.created - a.created);
  if (!open.length) return '✅ Keine laufenden Signale.';
  const lines = open.slice(0, 30).map((s) => {
    const state = s.hits.length ? `TP${Math.max(...s.hits)} ✔️` : 'offen';
    return `<code>${s.id}</code> · ${s.dir === 'LONG' ? '🟢' : '🔴'} ${esc(s.pair)} ${dirLabel(s)} · ${state}${typeof s.run === 'number' ? ` · 🏃 ${fmtPips(s.run)}` : ''}`;
  });
  return `⏳ <b>Laufende Signale</b>\n\n${lines.join('\n')}\n\nUpdate: <code>/update ID tp1</code> · <code>/update ID running 85</code>`;
}

// ── 🚨 Alle Positionen schließen: ein Knopf ➜ Sicherheitsabfrage ➜ automatische Nachricht im Kanal ──
const CLOSE_ALL_BTN = '🚨 Alle Positionen schließen';
// Fester Knopf unten im Bot-Chat (nur für Admins)
const adminKeyboard = () => ({ keyboard: [[{ text: CLOSE_ALL_BTN }]], resize_keyboard: true, is_persistent: true, input_field_placeholder: 'Signal, Befehl oder Post …' });
const openList = async (c) => Object.values(await loadSignals(c)).filter((s) => !s.done && s.status !== 'cancel').sort((a, b) => a.created - b.created);
const channelLink = (c, id) => (/^-100\d+$/.test(String(c.signalsId)) ? `https://t.me/c/${String(c.signalsId).slice(4)}/${id}` : null);

function closeAllText(c, open, note = '') {
  const lines = open.slice(0, 12).map((s) => {
    const link = channelLink(c, s.id);
    const label = `${s.dir === 'LONG' ? '🟢' : '🔴'} ${esc(s.pair)} ${dirLabel(s)}${s.hits.length ? ` · TP${Math.max(...s.hits)} ✔️` : ''}`;
    return `• ${link ? `<a href="${link}">${label}</a>` : label}`;
  });
  return [
    `🚨 <b>ALLE POSITIONEN SCHLIESSEN</b>`,
    '',
    'Bitte schließt jetzt <b>alle offenen Positionen</b> – auch Teilpositionen und Runner.',
    'Offene Orders, die noch nicht ausgelöst wurden, bitte <b>löschen</b>.',
    ...(lines.length ? ['', '<b>Betrifft:</b>', ...lines] : []),
    ...(note ? ['', `💬 ${esc(note)}`] : []),
    '',
    'Danke fürs schnelle Umsetzen! 🙏',
    '<i>Meinung, keine Anlageberatung.</i>',
  ].join('\n');
}

async function closeAllAsk(c, chatId) {
  if (!c.signalsId) return send(c, chatId, '⚠️ Kein Signals-Kanal eingestellt (SIGNALS_CHANNEL_ID).');
  const open = await openList(c);
  const info = open.length ? `Laufende Signale: <b>${open.length}</b> – werden danach als geschlossen markiert.` : 'Laut Liste läuft gerade kein Signal – die Nachricht geht trotzdem raus.';
  return send(c, chatId, `<b>${CLOSE_ALL_BTN}?</b>\n\nDiese Nachricht geht <b>sofort</b> in den Kanal:\n${LINE}\n${closeAllText(c, open)}\n${LINE}\n${info}`, {
    reply_markup: { inline_keyboard: [[{ text: '✅ Ja, jetzt posten', callback_data: 'ca:go' }, { text: '✖️ Abbrechen', callback_data: 'ca:x' }]] },
    link_preview_options: { is_disabled: true },
  });
}

async function closeAll(c, note = '') {
  const open = await openList(c);
  const r = await send(c, c.signalsId, closeAllText(c, open, note), { link_preview_options: { is_disabled: true } });
  if (!r.ok) return { ok: false, error: r.description };
  if (open.length && c.kv) {
    const all = await loadSignals(c);
    for (const s of open) if (all[s.id]) { applyResult(all[s.id], 'close', null); all[s.id].closedAll = Date.now(); }
    await saveSignals(c, all);
  }
  return { ok: true, id: r.result.message_id, n: open.length, ids: open.map((s) => s.id) };
}

const closeAllDone = (r) => `✅ <b>Gepostet:</b> „Alle Positionen schließen“ ist im Kanal.\n${r.n ? `${r.n} Signal${r.n > 1 ? 'e' : ''} als geschlossen markiert (<code>${r.ids.join('</code>, <code>')}</code>). Gewinner bleiben Gewinner, offene ohne Ziel zählen als Break-Even.` : 'Es lief laut Liste kein Signal.'}`;

// ─────────────────────────────────────────────────────────────────────
//  AUTOMATISCHE POSTS
// ─────────────────────────────────────────────────────────────────────

// Gold-Spotpreis (gold-api.com, ohne Schlüssel) + 24h-Veränderung über PAX Gold (CoinGecko, folgt dem Goldpreis)
async function goldPrice() {
  const [spot, paxg] = await Promise.all([
    getJson('https://api.gold-api.com/price/XAU'),
    getJson('https://api.coingecko.com/api/v3/simple/price?ids=pax-gold&vs_currencies=usd&include_24hr_change=true'),
  ]);
  const px = paxg && paxg['pax-gold'];
  const price = (spot && Number(spot.price)) || (px && px.usd) || null;
  const change = px && typeof px.usd_24h_change === 'number' ? px.usd_24h_change : null;
  return { price, change };
}

const usd = (n) => '$' + Number(n).toLocaleString('de-DE', { minimumFractionDigits: 0, maximumFractionDigits: 0 });

async function sendBriefing(c, force = false) {
  const target = c.signalsId || c.groupId;
  if ((!c.briefing && !force) || !target) return false;
  const { price, change } = await goldPrice();

  const day = new Date().toLocaleDateString('de-DE', { weekday: 'long', day: 'numeric', month: 'long', timeZone: 'Europe/Berlin' });
  const L = [`☀️ <b>Guten Morgen, Gold-Trader!</b>`, `<i>${day}</i>`, ''];

  if (price) {
    const arrow = change === null ? '🥇' : change >= 0 ? '🟢' : '🔴';
    const p = price.toLocaleString('de-DE', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
    L.push('<b>Gold-Check</b>');
    L.push(`${arrow} XAU/USD  <code>$${p}</code>${change === null ? '' : `  ${pct(change)} (24h)`}`);
    L.push('');
  }

  L.push('<b>Wichtige Zeiten (deutsche Zeit)</b>');
  L.push('🇬🇧 London-Open 09:00');
  L.push('🇺🇸 US-Daten meist 14:30 · NY-Open 15:30');
  L.push('');
  L.push('📅 CPI, NFP oder FED heute? Gold kann stark schwanken – check den Kalender.');
  L.push('🎯 Plane deinen Trade – trade deinen Plan.');

  const row = [{ text: '📅 Wirtschaftskalender', url: 'https://www.forexfactory.com/calendar' }];
  if (c.links.community) row.push({ text: '💬 Community', url: c.links.community });
  const extra = { reply_markup: { inline_keyboard: [row] } };
  if (target === c.groupId && c.topics.news) extra.message_thread_id = c.topics.news;
  const r = await send(c, target, L.join('\n'), extra);
  return r.ok;
}

// ─────────────────────────────────────────────────────────────────────
//  GEPLANTE POSTS  (z. B. Videos der Launch-Kampagne)
//  KV „plan“ = [{ id, at (ms), chat: 'signals' | 'community', video (file_id), caption (HTML), pin, done }]
//  Wird alle 15 Minuten geprüft. Mehr als 6 Stunden verpasst ➜ wird übersprungen statt verspätet gepostet.
// ─────────────────────────────────────────────────────────────────────

async function runPlan(c) {
  if (!c.kv) return false;
  const plan = (await c.kv.get('plan', 'json')) || [];
  const now = Date.now();
  let changed = false;
  for (const p of plan) {
    if (p.done || p.at > now) continue;
    changed = true;
    if (now - p.at > 6 * 3600e3) { p.done = 'übersprungen (zu spät)'; continue; }
    const chat = p.chat === 'community' ? c.groupId : c.signalsId;
    if (!chat) { p.done = 'kein Ziel'; continue; }
    const extra = { caption: p.caption || '', parse_mode: 'HTML', supports_streaming: true, disable_notification: !!p.silent };
    if (c.links.community && p.chat !== 'community') extra.reply_markup = { inline_keyboard: [[{ text: '💬 Zur Community', url: c.links.community }]] };
    const r = await tg(c, 'sendVideo', { chat_id: chat, video: p.video, ...extra });
    if (r.ok) {
      p.done = 'gesendet';
      p.messageId = r.result.message_id;
      if (p.pin) await tg(c, 'pinChatMessage', { chat_id: chat, message_id: r.result.message_id, disable_notification: true });
    } else {
      p.tries = (p.tries || 0) + 1;
      if (p.tries >= 3) p.done = 'Fehler: ' + (r.description || '?');
    }
  }
  if (changed) await c.kv.put('plan', JSON.stringify(plan));
  return true;
}

async function planText(c) {
  const plan = c.kv ? (await c.kv.get('plan', 'json')) || [] : [];
  if (!plan.length) return '🗓 Keine geplanten Posts.';
  const fmt = (ms) => new Date(ms).toLocaleString('de-DE', { weekday: 'short', day: '2-digit', month: '2-digit', year: 'numeric', hour: '2-digit', minute: '2-digit', timeZone: 'Europe/Berlin' });
  const open = plan.filter((p) => !p.done).sort((a, b) => a.at - b.at);
  const past = plan.filter((p) => p.done);
  const L = ['🗓 <b>Geplante Posts</b>', LINE];
  L.push(...(open.length ? open.map((p) => `⏳ ${fmt(p.at)} · ${p.chat === 'community' ? '💬' : '📈'} ${esc(p.title || p.id)}`) : ['Nichts mehr offen.']));
  if (past.length) L.push('', `<i>Erledigt: ${past.length}</i>`);
  return L.join('\n');
}

// Tagesumfrage in der Community (Di–Fr; montags kommt die Wochen-Prognose der Challenge)
async function sendDailyPoll(c, force = false) {
  if (!c.groupId) return false;
  if (!force && new Date().getUTCDay() === 1) return false;
  const r = await tg(c, 'sendPoll', {
    chat_id: c.groupId,
    question: '🥇 Gold heute – wohin geht die Reise?',
    options: ['📈 Hoch', '📉 Runter', '↔️ Seitwärts', '👀 Ich schaue nur zu'].map((text) => ({ text })),
    is_anonymous: false,
    disable_notification: true,
  });
  return r.ok;
}

// ─────────────────────────────────────────────────────────────────────
//  CHALLENGES  (Montag: Aufgabe + Prognose · Freitag: Auflösung + Quiz)
// ─────────────────────────────────────────────────────────────────────

// Jede Woche kommt die nächste Aufgabe dran (nach Kalenderwoche).
const CHALLENGES = [
  { title: '🎯 Level-Jäger', task: 'Markiere auf dem 4H-Chart von Gold die 3 wichtigsten Support- und Widerstands-Level für diese Woche.', where: '💬 Talk' },
  { title: '📓 Journal-Woche', task: 'Dokumentiere diese Woche jeden Trade (auch Demo): Entry, SL, TP, Grund und wie du dich gefühlt hast.', where: '💬 Talk' },
  { title: '🛑 Stop-Loss-Disziplin', task: '5 Tage lang: kein Trade ohne Stop-Loss – und der Stop wird nie vergrößert. Schaffst du es?', where: '💬 Talk' },
  { title: '🇬🇧 Session-Beobachter', task: 'Beobachte jeden Tag die London-Eröffnung (09:00). Notiere: In welche Richtung lief Gold in der ersten Stunde?', where: '💬 Talk' },
  { title: '📅 News-Detektiv', task: 'Finde die 3 wichtigsten US-Termine dieser Woche und erkläre in einem Satz, wie sie Gold bewegen könnten.', where: '📰 Markt & News' },
  { title: '🔁 Backtest-Woche', task: 'Such im Gold-Chart der letzten 2 Monate 10 Beispiele für dein Lieblings-Setup. Wie viele davon wären Gewinner gewesen?', where: '💬 Talk' },
  { title: '🧮 Lotgrößen-Profi', task: 'Berechne für 3 Trades deine Lotgröße bei 1 % Risiko. Poste deine Rechnung – wir prüfen gemeinsam.', where: '💬 Talk' },
  { title: '🧘 Geduld-Challenge', task: 'Maximal 3 Trades in der ganzen Woche – nur deine besten A+-Setups. Qualität statt Quantität.', where: '💬 Talk' },
  { title: '📐 Trend-Check', task: 'Zeichne den Trend auf dem Tages- und dem 1H-Chart. Zeigen beide in dieselbe Richtung?', where: '💬 Talk' },
  { title: '🔍 Fehler-Analyse', task: 'Nimm deinen schlechtesten Trade des Monats und schreib 3 Dinge auf, die du daraus gelernt hast.', where: '💬 Talk' },
  { title: '📝 Mein Trading-Plan', task: 'Schreib deinen Trading-Plan in 5 Sätzen: Wann tradest du, welches Setup, wie viel Risiko, welche Regeln?', where: '💬 Talk' },
  { title: '💶 Demo-Sprint', task: 'Starte ein Demo-Konto und versuche, die Woche mit max. 1 % Risiko pro Trade im Plus zu beenden.', where: '💬 Talk' },
];

// Quiz-Fragen: die erste Antwort ist immer die richtige (wird beim Senden gemischt).
const QUIZ = [
  { q: 'Wie viele Pips sind 1 $ Bewegung bei Gold (XAU/USD)?', a: ['10 Pips', '1 Pip', '100 Pips', '0,1 Pips'], e: 'In den meisten Gold-Signalgruppen gilt: 1 Pip = 0,10 $, also 1 $ = 10 Pips. Manche Broker zählen anders – check deinen.' },
  { q: 'Welcher US-Termin bewegt Gold oft am stärksten?', a: ['NFP (Arbeitsmarktbericht)', 'Ifo-Index Deutschland', 'Einzelhandel Japan', 'Öl-Lagerbestände'], e: 'NFP kommt meist am 1. Freitag im Monat um 14:30 Uhr deutscher Zeit – Gold kann dann in Sekunden stark springen.' },
  { q: 'Was passiert mit Gold oft, wenn der US-Dollar stark steigt?', a: ['Gold fällt eher', 'Gold steigt eher', 'Gold wird nicht gehandelt', 'Gold verdoppelt sich'], e: 'Gold wird in Dollar gehandelt. Ein starker Dollar drückt den Goldpreis oft – aber nicht immer.' },
  { q: 'Konto 1.000 €, Risiko 1 % pro Trade. Wie viel darfst du riskieren?', a: ['10 €', '100 €', '1 €', '20 €'], e: '1 % von 1.000 € = 10 €. So überlebst du auch eine Serie von Verlusten.' },
  { q: 'Was bedeutet „2R“ bei einem Trade?', a: ['Gewinn = 2× dein Risiko', '2 % Gewinn', 'Zwei Trades gleichzeitig', 'Hebel 2'], e: 'R = dein Risiko (Abstand Entry ➜ Stop). 2R heißt: doppelt so viel Gewinn wie Risiko.' },
  { q: 'Wann öffnet London (deutsche Zeit)?', a: ['09:00 Uhr', '15:30 Uhr', '01:00 Uhr', '12:00 Uhr'], e: 'London öffnet um 09:00 deutscher Zeit – oft startet dann die erste große Bewegung des Tages.' },
  { q: 'Wofür steht CPI?', a: ['Verbraucherpreise (Inflation)', 'Zinsentscheid der FED', 'Arbeitsmarktbericht', 'Goldreserven der USA'], e: 'CPI misst die Inflation. Überraschende Zahlen bewegen Zinserwartungen – und damit Gold.' },
  { q: 'Bei einem BUY liegt der Stop-Loss …', a: ['unter dem Entry', 'über dem Entry', 'auf dem Gewinnziel', 'gar nicht – braucht man nicht'], e: 'Bei BUY rechnest du mit steigenden Kursen. Der Stop schützt dich darunter, falls es fällt.' },
  { q: 'Was bedeutet „SL auf Break-Even ziehen“?', a: ['Stop auf den Einstiegspreis setzen', 'Trade im Verlust schließen', 'Position verdoppeln', 'Hebel erhöhen'], e: 'Liegt der Stop auf dem Entry, kannst du mit dem Trade nichts mehr verlieren.' },
  { q: 'Wer entscheidet über die US-Leitzinsen?', a: ['Die FED (FOMC)', 'Die EZB', 'Der IWF', 'Die Bundesbank'], e: 'Die FED-Sitzungen (FOMC) gehören zu den wichtigsten Terminen für Gold.' },
  { q: '10 Trades, 40 % Treffer, Gewinner +3R, Verlierer −1R. Ergebnis?', a: ['+6R', '−2R', '+12R', '0R'], e: '4 × 3R = +12R, 6 × −1R = −6R → +6R. Auch mit weniger als 50 % Treffern kann man gewinnen!' },
  { q: 'Was ist FOMO beim Trading?', a: ['Angst, etwas zu verpassen', 'Ein Ordertyp', 'Ein Indikator', 'Eine Börsenzeit'], e: 'FOMO verleitet zu Trades ohne Plan. Kein Setup = kein Trade.' },
  { q: 'Was ist eine Entry-Zone?', a: ['Preisbereich für den Einstieg', 'Das Gewinnziel', 'Der Stop-Bereich', 'Die Handelszeit'], e: 'Statt eines exakten Preises gibt eine Zone etwas Spielraum für den Einstieg.' },
  { q: 'Ein Trade läuft gegen dich. Was solltest du NICHT tun?', a: ['Den Stop-Loss vergrößern', 'Den Plan befolgen', 'Ruhig bleiben', 'Den Stop lassen, wo er ist'], e: 'Den Stop zu vergrößern macht aus kleinen Verlusten große. Der Stop ist dein Schutz.' },
  { q: 'Wann bewegt sich Gold oft am stärksten?', a: ['Überschneidung London/New York (14–17 Uhr)', 'Sonntagnacht', 'Mittags in Asien', 'Samstags'], e: 'Wenn London und New York gleichzeitig handeln und US-Daten kommen, ist am meisten los.' },
  { q: 'Welche Order kauft automatisch, wenn der Preis auf ein TIEFERES Level fällt?', a: ['Buy Limit', 'Buy Stop', 'Sell Limit', 'Market Sell'], e: 'Buy Limit = kaufen unter dem aktuellen Preis. Buy Stop = kaufen über dem aktuellen Preis.' },
];

function challengeTarget(c) {
  if (!c.challengeId) return null;
  return c.challengeTopic ? { chat_id: c.challengeId, message_thread_id: c.challengeTopic } : { chat_id: c.challengeId };
}

async function sendMondayChallenge(c) {
  const target = challengeTarget(c);
  if (!target) return false;
  const kw = isoWeek(new Date());
  const ch = CHALLENGES[kw % CHALLENGES.length];

  const L = [
    `🏆 <b>WOCHEN-CHALLENGE · KW ${kw}</b>`,
    LINE,
    `<b>${esc(ch.title)}</b>`,
    esc(ch.task),
    '',
    '📤 <b>So machst du mit:</b>',
    `Poste dein Ergebnis bis Freitag in der Community im Thema <b>${esc(ch.where)}</b> mit <code>#Challenge${kw}</code>`,
    '',
    '🏅 Die besten Beiträge stellen wir am Freitag vor.',
    LINE,
  ];
  const { price } = await goldPrice();
  if (price) L.push('👇 Und jetzt deine <b>Wochen-Prognose</b>:');
  const row = c.links.community ? { reply_markup: { inline_keyboard: [[{ text: '💬 Zur Community', url: c.links.community }]] } } : {};
  const r = await send(c, target.chat_id, L.join('\n'), { ...target, ...row });
  if (!r.ok) return false;

  if (price) {
    const up = price * 1.01;
    const down = price * 0.99;
    const poll = await tg(c, 'sendPoll', {
      ...target,
      question: `🔮 Gold steht bei ${usd(price)}. Wo steht Gold am Freitag?`,
      options: [
        { text: `🚀 Über ${usd(up)} (mehr als +1 %)` },
        { text: `📈 ${usd(price)} bis ${usd(up)}` },
        { text: `📉 ${usd(down)} bis ${usd(price)}` },
        { text: `💥 Unter ${usd(down)} (mehr als −1 %)` },
      ],
      is_anonymous: true,
    });
    if (poll.ok && c.kv) {
      await c.kv.put('prediction', JSON.stringify({ week: kw, price, chat: target.chat_id, msg: poll.result.message_id }));
    }
  }
  return true;
}

async function sendFridayChallenge(c) {
  const target = challengeTarget(c);
  if (!target) return false;
  const kw = isoWeek(new Date());

  // 1) Auflösung der Wochen-Prognose
  const pred = c.kv ? await c.kv.get('prediction', 'json') : null;
  if (pred && pred.week === kw) {
    const { price } = await goldPrice();
    if (price) {
      const ch = ((price - pred.price) / pred.price) * 100;
      const answer = ch > 1 ? '🚀 Über +1 %' : ch >= 0 ? '📈 Leicht gestiegen (0 bis +1 %)' : ch >= -1 ? '📉 Leicht gefallen (0 bis −1 %)' : '💥 Unter −1 %';
      await tg(c, 'stopPoll', { chat_id: pred.chat, message_id: pred.msg });
      await send(c, pred.chat, [
        '🔮 <b>Auflösung der Wochen-Prognose</b>',
        `Montag: <code>${usd(pred.price)}</code> ➜ jetzt: <code>${usd(price)}</code> (${pct(ch)})`,
        '',
        `✅ Richtig war: <b>${answer}</b>`,
        'Wer lag richtig? 😎',
      ].join('\n'), { ...target, reply_parameters: { message_id: pred.msg, allow_sending_without_reply: true } });
      await c.kv.delete('prediction');
    }
  }

  // 2) Quiz der Woche (Antworten gemischt, damit die richtige nicht immer oben steht)
  const quiz = QUIZ[kw % QUIZ.length];
  const shift = kw % quiz.a.length;
  const options = quiz.a.map((_, i) => quiz.a[(i + shift) % quiz.a.length]);
  const correct = (quiz.a.length - shift) % quiz.a.length;
  await send(c, target.chat_id, `🧠 <b>GOLD-QUIZ · KW ${kw}</b>\nWer weiß es? Die Auflösung siehst du nach deiner Antwort. 👇`, target);
  await tg(c, 'sendPoll', {
    ...target,
    question: quiz.q,
    options: options.map((text) => ({ text })),
    type: 'quiz',
    correct_option_id: correct,
    explanation: quiz.e.slice(0, 200),
    is_anonymous: true,
  });

  // 3) Erinnerung an die Challenge
  const chg = CHALLENGES[kw % CHALLENGES.length];
  await send(c, target.chat_id, `🏆 Letzte Chance für die Challenge <b>${esc(chg.title)}</b>!\nPoste dein Ergebnis heute noch mit <code>#Challenge${kw}</code>. Schönes Wochenende! 🏖`, target);
  return true;
}

// ─────────────────────────────────────────────────────────────────────
//  VOLATILITÄTS-ALARM  (15-Minuten-Kerzen von Gold)
// ─────────────────────────────────────────────────────────────────────

// 15-Min-Kerzen von Gold (Gold-Future GC=F über Yahoo Finance, ohne Schlüssel)
async function goldCandles15m() {
  const r = await fetch('https://query1.finance.yahoo.com/v8/finance/chart/GC=F?interval=15m&range=5d', {
    headers: { 'user-agent': 'Mozilla/5.0 (compatible; GoldTraderBenBot/1.0)', accept: 'application/json' },
  });
  if (!r.ok) throw new Error(`Kursdaten nicht erreichbar (HTTP ${r.status})`);
  const j = await r.json();
  const res = j && j.chart && j.chart.result && j.chart.result[0];
  if (!res || !res.timestamp) throw new Error('Keine Kursdaten erhalten');
  const q = res.indicators.quote[0];
  const out = [];
  res.timestamp.forEach((t, i) => {
    const o = q.open[i], h = q.high[i], l = q.low[i], cl = q.close[i];
    if ([o, h, l, cl].every((v) => typeof v === 'number')) out.push({ t: t * 1000, o, h, l, c: cl });
  });
  return out;
}

const berlinTime = (ms) => new Date(ms).toLocaleTimeString('de-DE', { hour: '2-digit', minute: '2-digit', timeZone: 'Europe/Berlin' });

// Wirtschaftstermine dieser Woche (ForexFactory-Kalender, ohne Schlüssel).
// Der Anbieter erlaubt nur wenige Abrufe – deshalb bis zu 3 Std. zwischenspeichern, notfalls ältere Kopie nutzen.
async function econCalendar(c) {
  const cached = c.kv ? await c.kv.get('calendar', 'json') : null;
  if (cached && Date.now() - cached.at < 3 * 3600e3) return cached.data;
  const fresh = await getJson('https://nfs.faireconomy.media/ff_calendar_thisweek.json');
  if (Array.isArray(fresh)) {
    if (c.kv) await c.kv.put('calendar', JSON.stringify({ at: Date.now(), data: fresh }));
    return fresh;
  }
  return cached ? cached.data : null;
}

async function econEventsNear(c, ms) {
  const cal = await econCalendar(c);
  if (!Array.isArray(cal)) return [];
  return cal
    .filter((e) => ['USD'].includes(e.country) && ['High', 'Medium'].includes(e.impact))
    .map((e) => ({ ...e, ms: Date.parse(e.date) }))
    .filter((e) => Number.isFinite(e.ms) && e.ms >= ms - 35 * 60e3 && e.ms <= ms + 15 * 60e3)
    .slice(0, 3);
}

// Aktuelle Gold-Schlagzeilen der letzten Stunde (Google News RSS)
async function goldHeadlines() {
  try {
    const r = await fetch('https://news.google.com/rss/search?q=gold+price+OR+XAUUSD+when:1h&hl=en-US&gl=US&ceid=US:en', { headers: { 'user-agent': 'Mozilla/5.0' } });
    if (!r.ok) return [];
    const xml = await r.text();
    const items = [...xml.matchAll(/<item>([\s\S]*?)<\/item>/g)].slice(0, 2);
    const dec = (x) => x.replace(/<!\[CDATA\[|\]\]>/g, '').replace(/&amp;/g, '&').replace(/&quot;/g, '"').replace(/&#39;/g, "'").replace(/&lt;/g, '<').replace(/&gt;/g, '>').trim();
    return items.map((m) => {
      const get = (tag) => { const x = new RegExp(`<${tag}[^>]*>([\\s\\S]*?)</${tag}>`).exec(m[1]); return x ? dec(x[1]) : ''; };
      const source = get('source');
      let title = get('title');
      if (source && title.endsWith(' - ' + source)) title = title.slice(0, -(source.length + 3));
      return { title, source, ms: Date.parse(get('pubDate')) };
    }).filter((h) => h.title);
  } catch {
    return [];
  }
}

function sessionReason(ms) {
  const hm = berlinTime(ms);
  const [h, m] = hm.split(':').map(Number);
  const min = h * 60 + m;
  if (min >= 8 * 60 + 45 && min <= 9 * 60 + 30) return '🇬🇧 London-Eröffnung (09:00)';
  if (min >= 14 * 60 + 15 && min <= 14 * 60 + 45) return '🇺🇸 Typische Zeit für US-Wirtschaftsdaten (14:30)';
  if (min >= 15 * 60 + 15 && min <= 16 * 60) return '🇺🇸 New-York-Eröffnung (15:30)';
  if (min >= 19 * 60 + 45 && min <= 20 * 60 + 45) return '🏛 Typische Zeit für FED-Entscheidungen (20:00)';
  return null;
}

async function checkVolatility(c, opts = {}) {
  if (!opts.dry && (!c.volAlerts || !(c.signalsId || c.groupId))) return { ok: false };
  let candles;
  try {
    candles = await goldCandles15m();
  } catch (e) {
    return { ok: false, error: e.message };
  }
  const now = Date.now();
  const done = candles.filter((k) => k.t + 15 * 60e3 <= now); // nur abgeschlossene Kerzen
  if (done.length < 30) return { ok: false, error: 'Zu wenig Kerzen (Markt geschlossen?)' };
  const last = done[done.length - 1];
  const prev = done.slice(-97, -1); // die 96 Kerzen davor = 24 Stunden
  const avg = prev.reduce((a, k) => a + (k.h - k.l), 0) / prev.length;
  const range = last.h - last.l;
  const factor = range / avg;
  const move = last.c - last.o;
  const movePct = (move / last.o) * 100;
  const pips = (v) => Math.round(Math.abs(v) * 10).toLocaleString('de-DE');
  const dollars = (v) => Math.abs(v).toLocaleString('de-DE', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  const fresh = now - (last.t + 15 * 60e3) < 40 * 60e3; // Kerze nicht älter als 40 Min.

  const stats = [
    `🕒 15-Min-Kerze <b>${berlinTime(last.t)}–${berlinTime(last.t + 15 * 60e3)}</b>`,
    `${move >= 0 ? '🟢' : '🔴'} ${move >= 0 ? '+' : '−'}$${dollars(move)} (${move >= 0 ? '+' : '−'}${Math.abs(movePct).toLocaleString('de-DE', { minimumFractionDigits: 2, maximumFractionDigits: 2 })} %) · Spanne $${dollars(range)} (${pips(range)} Pips)`,
    `📏 <b>${num1(factor)}× ${factor >= 1 ? 'größer als' : 'so groß wie'}</b> der Durchschnitt (Ø $${dollars(avg)} · ${pips(avg)} Pips, letzte 24 h)`,
  ];

  if (opts.dry) {
    const verdict = factor >= c.volFactor ? '⚡ Das wäre ein Alarm.' : `✅ Normal – Alarm erst ab ${num1(c.volFactor)}×.`;
    const [cal, news] = await Promise.all([econCalendar(c), goldHeadlines()]);
    const src = `Quellen: Kalender ${Array.isArray(cal) ? '✅' : '❌'} · News ${news.length ? '✅' : '–'}`;
    return { ok: true, text: [`⚡ <b>Gold-Volatilität (Test)</b>`, ...stats, '', verdict, `<i>${src}</i>`, fresh ? '' : '<i>Hinweis: Die letzte Kerze ist älter – Markt evtl. geschlossen.</i>'].join('\n') };
  }
  if (factor < c.volFactor || !fresh) return { ok: true, alerted: false, factor };
  // Nachtruhe: keine Alarme zwischen 21 und 8 Uhr deutscher Zeit
  const hr = Number(new Date(now).toLocaleString('en-GB', { hour: '2-digit', hour12: false, timeZone: 'Europe/Berlin' }));
  if (hr < 8 || hr >= 21) return { ok: true, alerted: false, factor, quiet: true };

  // nicht doppelt warnen + Pause zwischen Alarmen
  const state = c.kv ? (await c.kv.get('vol', 'json')) || {} : {};
  if (state.lastCandle === last.t) return { ok: true, alerted: false };
  if (state.lastAlert && now - state.lastAlert < c.volCooldownMin * 60e3 && factor < (state.lastFactor || 0) * 1.5) return { ok: true, alerted: false };

  const [events, news] = await Promise.all([econEventsNear(c, last.t), goldHeadlines()]);
  const reasons = [];
  for (const e of events) {
    const fc = e.forecast ? ` – Prognose ${esc(e.forecast)}` : '';
    reasons.push(`📅 US-Termin um ${berlinTime(e.ms)}: <b>${esc(e.title)}</b>${fc}`);
  }
  for (const h of news) {
    const ago = Number.isFinite(h.ms) ? ` · vor ${Math.max(1, Math.round((now - h.ms) / 60e3))} Min.` : '';
    reasons.push(`📰 „${esc(h.title.slice(0, 140))}“${h.source ? ` (${esc(h.source)}${ago})` : ''}`);
  }
  const ses = sessionReason(last.t);
  if (ses) reasons.push(ses);
  if (!reasons.length) reasons.push('🔍 Kein Termin und keine Schlagzeile gefunden – evtl. große Orders, Stopps oder Liquiditäts-Jagd.');

  const text = [
    `⚡ <b>Starke Bewegung bei Gold!</b>`,
    ...stats,
    '',
    '<b>Mögliche Gründe</b>',
    ...reasons,
    '',
    '⚠️ Hohe Volatilität – Risiko anpassen, Spreads können steigen.',
    `<i>Daten: Gold-Future (GC) · ${esc(c.brand)}</i>`,
  ].join('\n');
  const volTarget = c.signalsId || c.groupId;
  const extra = volTarget === c.groupId && c.topics.news ? { message_thread_id: c.topics.news } : {};
  const r = await send(c, volTarget, text, extra);
  if (r.ok && c.kv) await c.kv.put('vol', JSON.stringify({ lastCandle: last.t, lastAlert: now, lastFactor: factor }));
  return { ok: r.ok, alerted: r.ok, factor };
}

// ─────────────────────────────────────────────────────────────────────
//  TAGES-RECAP  (jeden Handelstag abends im Signals-Kanal)
// ─────────────────────────────────────────────────────────────────────

const berlinParts = (ms) => {
  const f = new Intl.DateTimeFormat('en-GB', { timeZone: 'Europe/Berlin', weekday: 'short', hour: '2-digit', minute: '2-digit', hour12: false, year: 'numeric', month: '2-digit', day: '2-digit' });
  const o = Object.fromEntries(f.formatToParts(new Date(ms)).map((x) => [x.type, x.value]));
  return { day: `${o.year}-${o.month}-${o.day}`, weekday: o.weekday, hour: Number(o.hour) % 24, minute: Number(o.minute) };
};

async function maybeDailyRecap(c) {
  if (!c.dailyRecap || !c.kv || !c.signalsId) return false;
  const now = berlinParts(Date.now());
  if (now.weekday === 'Sat' || now.weekday === 'Sun') return false;
  if (now.hour !== c.dailyRecapHour || now.minute < 50) return false;
  if ((await c.kv.get('dailyRecap')) === now.day) return false; // heute schon gesendet
  const ok = await sendDailyRecap(c);
  if (ok) await c.kv.put('dailyRecap', now.day);
  return ok;
}

function recapLine(s) {
  const dir = `${s.dir === 'LONG' ? '🟢' : '🔴'} ${esc(s.pair)} ${dirLabel(s)}`;
  const tp = s.hits && s.hits.length ? `TP${Math.max(...s.hits)}` : '';
  const r = (v) => `${v > 0 ? '+' : v < 0 ? '−' : '±'}${num1(Math.abs(v))}R`;
  if (s.status === 'cancel') return `${dir} · ❌ storniert`;
  if (!s.done) return `${dir} · ⏳ läuft${tp ? ` (${tp} ✔️ · ${r(s.r)})` : ''}`;
  if (s.status === 'win') return `${dir} · ✅ ${tp || 'Gewinn'} · <b>${r(s.r)}</b>`;
  if (s.status === 'loss') return `${dir} · 🛑 SL · <b>${r(s.r)}</b>`;
  return `${dir} · ⚖️ Break-Even · <b>±0,0R</b>`;
}

async function sendDailyRecap(c) {
  if (!c.kv || !c.signalsId) return false;
  const all = Object.values(await loadSignals(c)).sort((a, b) => a.created - b.created);
  const today = berlinParts(Date.now()).day;
  const isToday = (ms) => ms && berlinParts(ms).day === today;

  // heute gepostet ODER heute abgeschlossen
  const todays = all.filter((s) => isToday(s.created) || (s.done && isToday(s.updated)));
  // noch offen von früheren Tagen
  const running = all.filter((s) => !s.done && s.status !== 'cancel' && !isToday(s.created));
  const counted = todays.filter((s) => s.status !== 'cancel');
  const closed = counted.filter((s) => s.done);
  const dayR = closed.reduce((a, s) => a + (s.r || 0), 0);
  const openR = counted.filter((s) => !s.done).reduce((a, s) => a + (s.r || 0), 0);
  const kw = isoWeek(new Date());
  const weekR = all.filter((s) => s.status !== 'cancel' && Date.now() - s.created < 7 * 864e5 && isoWeek(new Date(s.created)) === kw).reduce((a, s) => a + (s.r || 0), 0);
  const fmtR = (v) => `${v >= 0 ? '+' : '−'}${num1(Math.abs(v))}R`;
  const date = new Date().toLocaleDateString('de-DE', { weekday: 'long', day: 'numeric', month: 'long', timeZone: 'Europe/Berlin' });

  const L = [`📋 <b>TAGES-RECAP</b> · ${date}`, LINE];
  if (!todays.length && !running.length) {
    L.push('Heute kein Signal. 🧘', 'Kein sauberes Setup = kein Trade. Geduld ist auch eine Position.');
  } else {
    if (todays.length) L.push(...todays.map(recapLine));
    else L.push('Heute kein neues Signal.');
    if (running.length) L.push('', '<b>Laufen weiter</b>', ...running.map(recapLine));
    const win = closed.filter((s) => s.status === 'win').length;
    const loss = closed.filter((s) => s.status === 'loss').length;
    const be = counted.filter((s) => s.done && s.status === 'be').length;
    const open = counted.filter((s) => !s.done).length;
    L.push(LINE);
    if (counted.length) {
      L.push(`Heute: <b>${counted.length}</b> ${counted.length === 1 ? 'Signal' : 'Signale'} · ✅ ${win} · 🛑 ${loss} · ⚖️ ${be}${open ? ` · ⏳ ${open}` : ''}`);
      L.push(`Ergebnis heute (geschlossen): <b>${fmtR(dayR)}</b>`);
    }
    L.push(`Woche (KW ${kw}): <b>${fmtR(weekR)}</b>`);
  }
  L.push('', `<i>Meinung, keine Anlageberatung · ${esc(c.brand)}</i>`);
  const r = await send(c, c.signalsId, L.join('\n'));
  return r.ok;
}

async function sendWeeklyRecap(c) {
  const target = c.signalsId;
  if (!c.kv || !target) return false;
  const weekAgo = Date.now() - 7 * 864e5;
  const list = Object.values(await loadSignals(c)).filter((s) => s.created >= weekAgo && s.status !== 'cancel');
  if (!list.length) return false;
  const s = summarize(list);
  const best = list.filter((x) => x.status === 'win').sort((a, b) => b.r - a.r)[0];
  const kw = isoWeek(new Date());
  const L = [`📊 <b>Wochenrückblick · KW ${kw}</b>`, LINE, summaryLines(s)];
  if (best) L.push('', `🏆 <b>Top-Trade:</b> ${esc(best.pair)} ${dirLabel(best)} · +${num1(best.r)}R`);
  L.push(LINE, 'Schönes Wochenende – und denkt dran: Kapital schützen geht vor. 🏖', `<i>Meinung, keine Anlageberatung · ${esc(c.brand)}</i>`);
  const r = await send(c, target, L.join('\n'));
  return r.ok;
}

async function postTradingViewAlert(c, raw) {
  let text = raw;
  try {
    const j = JSON.parse(raw);
    text = j.text || j.message || raw;
  } catch {}
  const chat = c.groupId;
  if (!chat) return;
  const extra = c.topics.alerts ? { message_thread_id: c.topics.alerts } : {};
  await send(c, chat, `🔔 <b>TradingView-Alert</b>\n\n${esc(String(text).slice(0, 3500))}`, extra);
}

// ─────────────────────────────────────────────────────────────────────
//  EINRICHTUNG  (/setup?key=…)
// ─────────────────────────────────────────────────────────────────────

async function runSetup(c, origin) {
  if (c.role === 'door') return runDoorSetup(c, origin);
  const rows = [];
  const ok = (label, r, detail = '') => rows.push(`<li class="${r ? 'ok' : 'bad'}"><b>${r ? '✅' : '❌'} ${label}</b>${detail ? `<br><small>${detail}</small>` : ''}</li>`);

  const me = await tg(c, 'getMe');
  ok('Bot-Token', me.ok, me.ok ? `@${me.result.username}` : esc(me.description));
  if (!me.ok) return page('Einrichtung', `<ul>${rows.join('')}</ul>`);
  BOT_USERNAME = me.result.username;

  const wh = await tg(c, 'setWebhook', {
    url: `${origin}/webhook`,
    secret_token: c.secret,
    allowed_updates: ['message', 'channel_post', 'callback_query', 'chat_join_request', 'my_chat_member'],
    drop_pending_updates: true,
  });
  ok('Webhook verbunden', wh.ok, wh.ok ? `${origin}/webhook` : esc(wh.description));

  const userCmds = [
    { command: 'start', description: '🏠 Hauptmenü & alle Links' },
    { command: 'regeln', description: '📜 Community-Regeln' },
    { command: 'stats', description: '📊 Signal-Performance' },
    { command: 'rechner', description: '🧮 Lot-Rechner für Gold' },
    { command: 'faq', description: '❓ Häufige Fragen' },
    { command: 'disclaimer', description: '⚠️ Risikohinweis' },
  ];
  const r1 = await tg(c, 'setMyCommands', { commands: userCmds, scope: { type: 'all_private_chats' } });
  const r2 = await tg(c, 'setMyCommands', {
    commands: [
      { command: 'regeln', description: '📜 Community-Regeln' },
      { command: 'stats', description: '📊 Signal-Performance' },
      { command: 'links', description: '🔗 Alle Kanäle' },
    ],
    scope: { type: 'all_group_chats' },
  });
  ok('Befehlsmenü für Mitglieder', r1.ok && r2.ok);

  const adminCmds = [
    { command: 'dashboard', description: '🖥 Control Center öffnen' },
    { command: 'signal', description: '📈 Neues Signal – z. B. /signal buy 3652' },
    { command: 'offen', description: '⏳ Laufende Signale' },
    { command: 'schliessen', description: '🚨 Alle Positionen schließen (Nachricht in den Kanal)' },
    { command: 'update', description: '🔄 Update zu einem Signal' },
    { command: 'running', description: '🏃 Running – Pips zu einem Signal posten' },
    { command: 'anfragen', description: '🚪 Offene Beitrittsanfragen' },
    { command: 'annahme', description: '👮 Beitritte: manuell oder automatisch' },
    { command: 'stats', description: '📊 Performance' },
    { command: 'briefing', description: '☀️ Gold-Briefing jetzt senden' },
    { command: 'rueckblick', description: '🗓 Wochenrückblick jetzt senden' },
    { command: 'challenge', description: '🏆 Wochen-Challenge jetzt senden' },
    { command: 'quiz', description: '🧠 Prognose-Auflösung + Quiz jetzt senden' },
    { command: 'vola', description: '⚡ Gold-Volatilität jetzt prüfen' },
    { command: 'recap', description: '📋 Tages-Recap jetzt posten' },
    { command: 'rechnerpost', description: '🧮 Rechner-Button in die Community posten' },
    { command: 'rechner', description: '🧮 Lot-Rechner' },
    { command: 'id', description: '🪪 IDs anzeigen' },
    { command: 'admin', description: '🛠 Admin-Hilfe' },
    { command: 'start', description: '🏠 Hauptmenü' },
  ];
  for (const a of c.admins) {
    const r = await tg(c, 'setMyCommands', { commands: adminCmds, scope: { type: 'chat', chat_id: a } });
    ok(`Admin-Menü für ${a}`, r.ok, r.ok ? '' : 'Schreib dem Bot zuerst /start und lade diese Seite neu.');
  }
  if (!c.admins.length) ok('ADMIN_IDS', false, 'Noch leer. Schreib dem Bot /id, trag die Zahl als ADMIN_IDS ein und lade diese Seite neu.');

  await tg(c, 'setMyDescription', {
    description: `📈 Der offizielle Bot von ${c.brand}.\n\nGold-Signale (XAU/USD) mit klarem Entry, Stop und Zielen – jeder Trade transparent, auch die Verluste.\n\nHier bekommst du:\n• Kanal & Community mit einem Tipp\n• Regeln, FAQ & Performance\n• Lot-Rechner\n\nTippe auf „Starten“ 👇`,
  });
  await tg(c, 'setMyShortDescription', { short_description: `Gold-Signale mit Entry, Stop & Zielen – transparent, auch die Verluste. Kanal & Community: hier entlang 📈` });
  ok('Bot-Beschreibung gesetzt', true);

  for (const [label, chat] of [['Community-Gruppe', c.groupId], ['Signals-Kanal', c.signalsId], ['News-Kanal', c.newsId]]) {
    if (!chat) {
      ok(label, false, 'ID noch nicht eingetragen.');
      continue;
    }
    const info = await tg(c, 'getChat', { chat_id: chat });
    const mem = await tg(c, 'getChatMember', { chat_id: chat, user_id: me.result.id });
    const adminOk = mem.ok && mem.result.status === 'administrator';
    let detail = info.ok ? esc(info.result.title) : esc(info.description);
    if (info.ok && !adminOk) detail += ' – ⚠️ Bot ist dort noch kein Admin';
    if (label === 'Community-Gruppe' && info.ok && !info.result.is_forum) detail += ' – ℹ️ Topics sind nicht aktiviert';
    ok(label, info.ok && adminOk, detail);
  }

  ok('Statistik-Speicher (KV)', !!c.kv, c.kv ? '' : 'Optional – ohne KV gibt es keine /stats und keinen Wochenrückblick.');
  rows.push(`<li><b>🔗 Links:</b> ${Object.entries(c.links).map(([k, v]) => `${k} ${v ? '✅' : '–'}`).join(' · ')}</li>`);

  return page('Einrichtung', `<ul>${rows.join('')}</ul><p>Fertig? Öffne <a href="https://t.me/${me.result.username}">@${me.result.username}</a> und tippe /start.</p>`);
}

// ─────────────────────────────────────────────────────────────────────
//  VERBINDEN & IDs MERKEN  (/connect, /info, /invite)
// ─────────────────────────────────────────────────────────────────────

function connectPage(c, url) {
  const done = c.token ? '<p class="ok-note">✅ Ein Bot ist bereits verbunden. Du kannst ihn hier ersetzen.</p>' : '';
  return page(
    '🤖 Bot verbinden',
    `${done}<p>Füge hier den Token ein, den dir <b>@BotFather</b> geschickt hat (sieht aus wie <code>7123456789:AAF…</code>).</p>
<form method="post" action="/connect?key=${encodeURIComponent(url.searchParams.get('key'))}">
<input name="token" autocomplete="off" autocapitalize="off" spellcheck="false" placeholder="7123456789:AAF…" required
 style="width:100%;font:16px monospace;padding:14px;border-radius:10px;border:1px solid #2a3442;background:#0b1016;color:#e8edf3;box-sizing:border-box">
<button style="margin-top:14px;width:100%;padding:14px;font:600 17px -apple-system,sans-serif;border:0;border-radius:10px;background:#2fbf71;color:#04130b">Bot verbinden</button>
</form><p><small>Der Token wird nur in deinem Cloudflare-Konto gespeichert.</small></p>`
  );
}

async function connectBot(c, request, origin) {
  if (!c.kv) return page('⚠️ Speicher fehlt', '<p>Der KV-Speicher ist nicht verbunden.</p>');
  const form = await request.formData().catch(() => null);
  // Tolerant: findet den Token auch in der kompletten BotFather-Nachricht, ignoriert Leerzeichen/Zeilenumbrüche/unsichtbare Zeichen
  const raw = String((form && form.get('token')) || '');
  const clean = raw.replace(/[\s\u00A0\u200B-\u200D\u2060\uFEFF]/g, '').replace(/[‐-―−]/g, '-');
  const found = /(\d{6,12}:[A-Za-z0-9_-]{30,})/.exec(clean);
  const token = found ? found[1] : '';
  const shown = esc(clean.slice(0, 6)) + (clean.length > 6 ? '…' : '') + ` (${clean.length} Zeichen)`;
  if (!token) {
    return page('❌ Kein Token gefunden', `<p>Eingefügt wurde: <code>${shown}</code></p><p>Ein Bot-Token sieht so aus: <code>7123456789:AAF…</code> – Zahlen, Doppelpunkt, dann ca. 35 Buchstaben.</p><p><b>Tipp:</b> In @BotFather auf den Token <b>tippen</b> (nicht gedrückt halten) – dann ist er kopiert. Du kannst auch die ganze Nachricht einfügen.</p>`);
  }
  const test = await tg({ ...c, token }, 'getMe');
  if (!test.ok) return page('❌ Telegram kennt diesen Token nicht', `<p>Gefunden: <code>${esc(token.slice(0, 6))}…</code> · Antwort von Telegram: ${esc(test.description)}</p><p>Hast du bei @BotFather den Token neu erstellt (/revoke)? Dann gilt nur noch der neueste. Hol ihn dir mit <code>/mybots</code> ➜ Bot wählen ➜ <b>API Token</b>.</p>`);
  await c.kv.put(tokenKey(c), token);
  c.token = token;
  BOT_USERNAME = null;
  return runSetup(c, origin);
}

let SEEN_CACHE = null;
async function recordSeen(c, u) {
  if (!c.kv) return;
  const seen = SEEN_CACHE || (await c.kv.get('seen', 'json')) || {};
  seen.chats = seen.chats || {};
  seen.users = seen.users || {};
  seen.topics = seen.topics || {};
  let changed = false;
  const put = (obj, key, val) => {
    if (JSON.stringify(obj[key]) !== JSON.stringify(val)) {
      obj[key] = val;
      changed = true;
    }
  };

  if (u.my_chat_member) {
    const m = u.my_chat_member;
    put(seen.chats, m.chat.id, { title: m.chat.title || '', type: m.chat.type, is_forum: !!m.chat.is_forum, bot: m.new_chat_member.status });
  }
  const msg = u.message || u.channel_post || (u.callback_query && u.callback_query.message);
  if (msg && msg.chat) {
    const ch = msg.chat;
    if (ch.type === 'private' && u.message && msg.from) {
      put(seen.users, msg.from.id, { name: msg.from.first_name || '', username: msg.from.username || '' });
    } else if (ch.type !== 'private') {
      const prev = seen.chats[ch.id] || {};
      put(seen.chats, ch.id, { ...prev, title: ch.title || prev.title || '', type: ch.type, is_forum: !!ch.is_forum || !!prev.is_forum });
      if (msg.message_thread_id && (msg.is_topic_message || msg.forum_topic_created)) {
        const created = msg.forum_topic_created || (msg.reply_to_message && msg.reply_to_message.forum_topic_created);
        const edited = msg.forum_topic_edited && msg.forum_topic_edited.name;
        const key = `${ch.id}:${msg.message_thread_id}`;
        const old = seen.topics[key] || {};
        put(seen.topics, key, { chat: ch.id, thread: msg.message_thread_id, name: edited || (created && created.name) || old.name || '' });
      }
    }
  }
  SEEN_CACHE = seen;
  if (changed) await c.kv.put('seen', JSON.stringify(seen));
}

async function createInviteLinks(c) {
  const out = {};
  const make = async (key, chat, joinRequest) => {
    if (!chat) return;
    const r = await tg(c, 'createChatInviteLink', { chat_id: chat, name: `${c.brand} ${key}`, creates_join_request: joinRequest });
    out[key] = r.ok ? r.result.invite_link : { error: r.description };
  };
  await make('community', c.groupId, true);
  await make('signals', c.signalsId, true);
  await make('news', c.newsId, false);
  return out;
}

function setupMissingPage(c) {
  return page(
    '⚙️ Fast geschafft',
    `<p>Es fehlen noch Pflicht-Einstellungen:</p><ul>${!c.token ? '<li class="bad">Bot-Token – über <code>/connect?key=…</code> eintragen oder als Secret BOT_TOKEN</li>' : ''}${!c.secret ? '<li class="bad">WEBHOOK_SECRET</li>' : ''}</ul>`
  );
}

// ─────────────────────────────────────────────────────────────────────
//  HELFER
// ─────────────────────────────────────────────────────────────────────

function esc(s) {
  return String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
}

function num1(n) {
  return Number(n).toLocaleString('de-DE', { minimumFractionDigits: 1, maximumFractionDigits: 1 });
}

function pct(n) {
  const sign = n > 0 ? '+' : n < 0 ? '−' : '±';
  return `${sign}${num1(Math.abs(n))} %`;
}

function isoWeek(d) {
  const t = new Date(Date.UTC(d.getUTCFullYear(), d.getUTCMonth(), d.getUTCDate()));
  const day = t.getUTCDay() || 7;
  t.setUTCDate(t.getUTCDate() + 4 - day);
  const y = new Date(Date.UTC(t.getUTCFullYear(), 0, 1));
  return Math.ceil(((t - y) / 864e5 + 1) / 7);
}

async function getJson(url) {
  try {
    const r = await fetch(url, { headers: { accept: 'application/json', 'user-agent': 'telegram-community-bot' } });
    return r.ok ? await r.json() : null;
  } catch {
    return null;
  }
}

function html(body, status = 200) {
  return new Response(body, { status, headers: { 'content-type': 'text/html; charset=utf-8' } });
}

function page(title, body) {
  return `<!doctype html><html lang="de"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>${title}</title>
<style>body{font:16px/1.5 -apple-system,system-ui,sans-serif;max-width:640px;margin:0 auto;padding:24px 16px;background:#0e1116;color:#e8edf3}
h1{font-size:22px}ul{list-style:none;padding:0}li{padding:12px 14px;margin:8px 0;border-radius:10px;background:#171c24}
li.ok{border-left:4px solid #2fbf71}li.bad{border-left:4px solid #e5534b}small{color:#9aa7b4}code{background:#232a35;padding:2px 6px;border-radius:6px}a{color:#5aa9ff}</style>
</head><body><h1>${title}</h1>${body}</body></html>`;
}
