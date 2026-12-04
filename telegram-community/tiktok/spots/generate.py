#!/usr/bin/env python3
"""
Konfigurationen der Launch-Kampagne „Das Comeback“ (März → 8. April 2027).
Geschichte: Ben hat es schon einmal mit einer Community versucht, ist gescheitert, viele waren nicht überzeugt –
jetzt kommt er besser vorbereitet zurück. Ehrlich, ruhig, selbstbewusst („Aura“).

Spots mit Sprecher (voice/*.mp3 aus ElevenLabs + voice/*.words.json aus asr.py): Die Folien werden nach der Stimme getaktet,
jedes Wort erscheint genau dann, wenn es gesprochen wird. „hits“ sind die Treffer-Momente (Shake, Blitz, Funken, BRAAAM).
"""
import json, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
L = lambda text, size=120, gold=False, sub=False, red=False: {'text': text, 'size': size, 'gold': gold, 'sub': sub, 'red': red}
TAG = 'Das Comeback. Ehrlich &amp; transparent.'


def end(t, cta='Sei dabei', small='Kostenlos · Telegram · Link in der Bio', tagline=TAG):
    return {'type': 'end', 't': t, 'end': 99, 'cta': cta, 'small': small, 'tagline': tagline}


def spot(duration, slides):
    return {'duration': duration, 'aura': True, 'slides': slides}


# ── Stimme ──
norm = lambda w: re.sub(r'[^0-9a-zäöüß]', '', w.lower())


def units(slide):
    """Wort-Einheiten in derselben Reihenfolge wie in spot.html (Untertitel-Zeile = eine Einheit)."""
    out = []
    for l in slide['lines']:
        out += [l['text'].split(' ')[0]] if l['sub'] else l['text'].split(' ')
    return out


def sync(slide, words, a, b, at):
    """Zeitpunkt je Wort-Einheit: passendes gesprochenes Wort suchen, sonst das nächste nehmen."""
    seg = [w for w in words if a - 0.1 <= w['s'] < b]
    times, c = [], 0
    for u in units(slide):
        nu, hit = norm(u), None
        for j in range(c, min(len(seg), c + 4)):
            nw = norm(seg[j]['w'])
            if nu and nw and (nw == nu or nw.startswith(nu) or nu.startswith(nw)):
                hit = j; break
        hit = min(len(seg) - 1, c) if hit is None else hit
        times.append(round(at + seg[hit]['s'] - a, 2)); c = hit + 1
    return times


def voiced(name, parts, gap=0.35, lead=0.2, tail=0.55, cta='Sei dabei', small='Kostenlos · Telegram · Link in der Bio', end_voice=None):
    """Folien nach der Sprecher-Datei takten. parts = [(folie, min_dauer, (von, bis) in der MP3 oder None)]."""
    words = json.load(open(os.path.join(ROOT, 'voice', name + '.words.json')))
    slides, segs, t = [], [], 0.15
    for slide, min_dur, cut in parts:
        d = max(min_dur, lead + (cut[1] - cut[0]) + tail) if cut else min_dur
        sl = dict(slide, t=round(t, 2), end=round(t + d, 2))
        if cut:
            segs.append([cut[0], cut[1], round(t + lead, 2)])
            if sl['type'] == 'text':
                sl['wt'] = sync(sl, words, cut[0], cut[1], t + lead)
        slides.append(sl)
        t += d + gap
    te = round(t - gap + 0.3, 2)
    slides.append(end(te, cta, small))
    if end_voice:
        segs.append([end_voice[0], end_voice[1], round(te + 1.6, 2)])
    return {'duration': round(te + (5.2 if end_voice else 3.6), 1), 'aura': True, 'slides': slides,
            'voice': {'file': f'voice/{name}.mp3', 'segments': segs}}


# Zeitpunkte im Trade-Ablauf (wie in spot.html): Einstieg, Rücksetzer, TP1, TP2
TRADE_T = [0.9 + 7.6 * i / 40 for i in (7, 11, 21, 34)]


def add_hits(cfg):
    """Treffer-Momente: große Gold-Zeile (BRAAAM), rote Zeile (Glitch), sonst ein leichter Puls zum Folienstart."""
    hits = []
    for s in cfg['slides']:
        if s['type'] == 'text':
            u, big, y = 0, [], s.get('y', 760)
            for k, l in enumerate(s['lines']):
                if not l.get('sub') and (l.get('red') or (l.get('gold') and l.get('size', 120) >= 150)):
                    tt = s['wt'][u] + 0.08 if 'wt' in s else s['t'] + s.get('step', 0.35) * k + 0.3
                    big.append([round(tt, 2), 'fail' if l.get('red') else 'big', round(y + l['size'] * 0.55)])
                u += 1 if l.get('sub') else len(l['text'].split(' '))
                y += l.get('size', 120) * (1.5 if l.get('sub') else 1.08)
            hits += big or [[round(s['t'] + 0.05, 2), 'soft']]
        elif s['type'] in ('count', 'stat'):
            hits.append([round(s['t'] + 0.9, 2), 'big', 640 if s.get('tip') else 760])
        elif s['type'] == 'end':
            hits.append([s['t'], 'end', 650])
        elif s['type'] == 'trade':
            hits += [[round(s['t'] + 0.05, 2), 'soft'], [round(s['t'] + TRADE_T[2], 2), 'big', 700], [round(s['t'] + TRADE_T[3], 2), 'big', 560]]
        else:
            hits.append([round(s['t'] + 0.05, 2), 'soft'])
    cfg['hits'] = hits
    return cfg


SPOTS = {
    # ── Teaser: Scheitern zugeben → Comeback ankündigen ──
    '01-teaser': voiced('01-teaser', [
        ({'type': 'text', 'y': 1080, 'art': 'tried', 'lines': [L('Ich hab’s schon', 120), L('mal versucht.', 120)]}, 2.2, (0.0, 1.35)),
        ({'type': 'text', 'y': 1080, 'art': 'crash', 'lines': [L('Und bin', 130), L('gescheitert.', 170, red=True)]}, 2.6, (1.35, 3.19)),
        ({'type': 'text', 'y': 1000, 'art': 'mistakes', 'lines': [L('Zu schnell.', 120), L('Zu laut.', 120), L('Zu wenig Plan.', 120, True)]}, 2.8, (3.45, 6.52)),
        ({'type': 'text', 'y': 1080, 'art': 'crowd', 'lines': [L('Viele waren nicht', 110), L('überzeugt.', 110), L('Sie hatten recht.', 58, sub=True)]}, 2.8, (6.78, 9.62)),
        ({'type': 'text', 'y': 1060, 'art': 'glow', 'lines': [L('Diesmal', 200, True), L('ist alles anders.', 110)]}, 2.6, (9.88, 12.12)),
        ({'type': 'text', 'y': 1060, 'art': 'calendar', 'lines': [L('8. April.', 220, True), L('Das Comeback.', 64, sub=True)]}, 2.4, (12.29, 14.3)),
    ]),
    # ── Road to: damals vs. diesmal ──
    '02-road-to-8-april': voiced('02-road-to-8-april', [
        ({'type': 'text', 'y': 1080, 'art': 'rules', 'lines': [L('Das Comeback', 130), L('hat Regeln.', 150, True)]}, 2.2, (0.0, 1.59)),
        ({'type': 'text', 'y': 1020, 'art': 'promise', 'mood': 'night', 'lines': [L('Letztes Mal:', 70, sub=True), L('Versprechen.', 130, red=True), L('Diesmal:', 70, sub=True), L('Beweise.', 160, True)]}, 2.8, (2.06, 5.78)),
        ({'type': 'text', 'y': 1020, 'art': 'stats', 'lines': [L('Letztes Mal:', 70, sub=True), L('Signale ohne Statistik.', 96), L('Diesmal:', 70, sub=True), L('Jedes Signal gezählt.', 110, True)]}, 2.8, (6.17, 11.43)),
        ({'type': 'text', 'y': 1020, 'art': 'together', 'lines': [L('Letztes Mal:', 70, sub=True), L('allein.', 130), L('Diesmal:', 70, sub=True), L('mit euch.', 160, True)]}, 2.8, (11.75, 14.93)),
        ({'type': 'chart', 'title': '600 €.', 'sub': 'Live. Öffentlich.<br>Gewinne und Verluste.'}, 3.0, (15.21, 18.19)),
        ({'type': 'text', 'y': 1040, 'art': 'birthday', 'lines': [L('8. April.', 200, True), L('Mein Geburtstag.', 104), L('Mein Comeback.', 104)]}, 2.8, (18.46, 21.9)),
    ]),
    # ── Feature: Signale ──
    '03-feature-signale': spot(34.4, [
        {'type': 'text', 't': 0.15, 'end': 4.4, 'step': 1.0, 'y': 1020, 'art': 'oldnew', 'lines': [L('Früher:', 70, sub=True), L('Einfach Signale raus.', 100), L('Heute:', 70, sub=True), L('Jedes Detail erklärt.', 110, True)]},
        {'type': 'phone', 't': 4.8, 'end': 17.2, 'screen': 'signal', 'title': 'So sieht ein Signal aus.', 'sub': 'Gold · XAU/USD',
         'focus': [{'at': 2.4, 'row': 'f-dir', 'title': 'Die Richtung.', 'sub': 'BUY = steigt · SELL = fällt'},
                   {'at': 4.6, 'row': 'f-entry', 'title': 'Die Entry-Zone.', 'sub': 'In diesem Bereich steigst du ein.'},
                   {'at': 6.8, 'row': 'f-sl', 'title': 'Der Stop-Loss.', 'sub': 'Hier ist Schluss. Dein Risiko ist begrenzt.'},
                   {'at': 9.0, 'row': 'f-tp', 'title': 'Die Ziele.', 'sub': 'Mit Pips und Chance-Risiko (R).'}]},
        {'type': 'trade', 't': 17.6, 'end': 27.6, 'title': 'So läuft der Trade.', 'sub': 'Ein Beispiel – Schritt für Schritt.'},
        end(28.0, 'Sei dabei', 'Signale ab 8. April · Link in der Bio'),
    ]),
    # ── Feature: Live-Alarm ──
    '04-feature-alarm': spot(22, [
        {'type': 'text', 't': 0.15, 'end': 2.9, 'y': 1060, 'art': 'speed', 'lines': [L('Gold springt 18 $', 124), L('in 15 Minuten.', 150, True), L('Diesmal verpasst du es nicht.', 56, sub=True)]},
        {'type': 'candles', 't': 3.3, 'end': 8.8, 'title': 'Der Bot misst jede Kerze.', 'sub': 'Alle 15 Minuten · Vergleich mit den letzten 24 h'},
        {'type': 'phone', 't': 9.2, 'end': 14.4, 'screen': 'alert', 'title': 'Sofort-Alarm.', 'sub': 'Mit möglichen Gründen: Termine, News, Sessions.'},
        end(14.9),
    ]),
    # ── Feature: Lot-Rechner – der größte Fehler von damals ──
    '05-feature-rechner': voiced('05-feature-rechner', [
        ({'type': 'text', 'y': 1080, 'art': 'think', 'lines': [L('Mein größter Fehler', 110), L('damals?', 150, True)]}, 2.2, (0.0, 1.79)),
        ({'type': 'text', 'y': 1080, 'art': 'weight', 'lines': [L('Zu große', 150), L('Positionen.', 150, red=True)]}, 2.2, (2.13, 3.67)),
        ({'type': 'text', 'y': 980, 'art': 'coins', 'lines': [L('1 % Risiko = 6 € ≈ 6,50 $', 92), L('Stop: 5 $ = 50 Pips', 104), L('6,50 $ ÷ (5 $ × 100 Unzen)', 80, True), L('≈ 0,01 Lot', 150, True)]}, 3.4, None),
        ({'type': 'phone', 'screen': 'calc', 'title': 'Heute: in 3 Sekunden.', 'sub': 'Direkt in Telegram – nur für dich.'}, 4.6, (4.01, 6.8)),
        ({'type': 'text', 'y': 1090, 'art': 'never', 'lines': [L('Nie wieder.', 180, True)]}, 2.2, (7.0, 7.93)),
    ]),
    # ── Feature: Challenges – zusammen statt allein ──
    '06-feature-challenges': spot(22.4, [
        {'type': 'text', 't': 0.15, 'end': 4.4, 'step': 1.0, 'y': 1020, 'art': 'talk', 'lines': [L('Damals:', 70, sub=True), L('Ich hab geredet.', 110), L('Heute:', 70, sub=True), L('Wir lernen zusammen.', 104, True)]},
        {'type': 'phone', 't': 4.8, 'end': 10.4, 'screen': 'challenge', 'title': 'Jede Woche.', 'sub': 'Challenge, Gold-Prognose und Quiz.'},
        {'type': 'text', 't': 10.8, 'end': 13.7, 'y': 1060, 'art': 'vote', 'lines': [L('Wo steht Gold', 120), L('am Freitag?', 150, True), L('Stimm ab. Jeden Montag.', 56, sub=True)]},
        end(14.2),
    ]),
    # ── Launch-Tag ──
    '13-launch-heute': voiced('13-launch-heute', [
        ({'type': 'text', 'y': 1060, 'art': 'back', 'lines': [L('Ich bin', 150), L('zurück.', 220, True)]}, 2.4, (0.0, 0.72)),
        ({'type': 'text', 'y': 1080, 'art': 'stay', 'lines': [L('Und diesmal', 130), L('bleibe ich.', 150, True)]}, 2.6, (0.72, 3.12)),
        ({'type': 'text', 'y': 1080, 'art': 'live', 'lines': [L('Live mit 600 €.', 120), L('Jeder Trade öffentlich.', 104, True)]}, 2.8, (3.43, 6.94)),
    ], small='8. April 2027 · Telegram · Link in der Bio', end_voice=(7.19, 8.05)),
}

# ── Countdowns: „Comeback in …“ + Tipp des Tages ──
TIPS = {
    30: 'Riskiere nie mehr als <b>1–2 %</b> deines Kontos pro Trade.',
    14: 'Kein Trade ohne <b>Stop-Loss</b>. Ohne Ausnahme.',
    7: 'Bei TP1: <b>Teilgewinn sichern</b> und Stop auf Entry ziehen.',
    3: 'Vor <b>CPI und NFP</b> keine neuen Trades – Gold springt.',
    1: 'Morgen ist es so weit. <b>Bist du dabei?</b>',
}
for i, n in enumerate([30, 14, 7, 3, 1]):
    SPOTS[f'{7 + i:02d}-countdown-{n}'] = spot(12, [
        {'type': 'count', 't': 0.15, 'end': 6.6, 'pre': 'Comeback in', 'value': n, 'label': 'Tag.' if n == 1 else 'Tagen.', 'sub': '8. April · GoldTraderBen', 'tip': TIPS[n]},
        end(7.1, 'Sei dabei'),
    ])

if __name__ == '__main__':
    for name, cfg in SPOTS.items():
        json.dump(add_hits(cfg), open(os.path.join(HERE, name + '.json'), 'w'), ensure_ascii=False, indent=1)
    print(len(SPOTS), 'Konfigurationen')
