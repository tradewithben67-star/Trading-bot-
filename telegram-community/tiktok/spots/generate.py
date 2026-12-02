#!/usr/bin/env python3
"""
Konfigurationen der Launch-Kampagne (März → 8. April 2027).
Jeder Spot startet mit einem Hook in den ersten 1–2 Sekunden, liefert echten Inhalt und endet mit einem klaren Aufruf.
"""
import json, os

HERE = os.path.dirname(os.path.abspath(__file__))
L = lambda text, size=120, gold=False, sub=False: {'text': text, 'size': size, 'gold': gold, 'sub': sub}
SRC_CFD = 'Laut Pflicht-Risikohinweisen von CFD-Brokern in der EU (je nach Broker unterschiedlich)'


def end(t, cta='Kostenlos beitreten', small='Telegram · Link in der Bio', tagline=None):
    s = {'type': 'end', 't': t, 'end': 99, 'cta': cta, 'small': small}
    if tagline: s['tagline'] = tagline
    return s


SPOTS = {
    # ── Teaser: Problem → Lösung → Datum ──
    '01-teaser': {'duration': 18, 'slides': [
        {'type': 'stat', 't': 0.15, 'end': 3.6, 'pre': 'Bis zu', 'value': '89 %', 'label': 'der Privatanleger verlieren mit CFDs Geld.', 'src': SRC_CFD},
        {'type': 'text', 't': 4.0, 'end': 6.9, 'y': 720, 'lines': [L('Kein Plan.', 140), L('Kein Risiko-Management.', 96), L('Kein Stop-Loss.', 140, True)]},
        {'type': 'text', 't': 7.3, 'end': 10.4, 'y': 740, 'lines': [L('Ich mache es', 130), L('anders.', 170, True), L('Und du kannst dabei sein.', 54, sub=True)]},
        {'type': 'text', 't': 10.8, 'end': 13.6, 'y': 700, 'lines': [L('8. April.', 230, True), L('Merk dir das Datum.', 56, sub=True)]},
        end(14.1, 'Jetzt schon beitreten', 'Kostenlos · Telegram · Link in der Bio'),
    ]},
    # ── Road to: persönliche Geschichte ──
    '02-road-to-8-april': {'duration': 21, 'slides': [
        {'type': 'text', 't': 0.15, 'end': 3.1, 'y': 720, 'lines': [L('600 €.', 260, True), L('Mehr habe ich nicht.', 96)]},
        {'type': 'text', 't': 3.5, 'end': 6.4, 'y': 740, 'lines': [L('Am 8. April', 130), L('ist mein Geburtstag.', 110), L('Und mein erster Live-Trade.', 54, sub=True)]},
        {'type': 'text', 't': 6.8, 'end': 9.7, 'y': 760, 'lines': [L('Jeder Trade.', 130), L('Öffentlich.', 150, True), L('Gewinne. Und Verluste.', 54, sub=True)]},
        {'type': 'chart', 't': 10.1, 'end': 13.2, 'title': 'Road to …', 'sub': 'Schaffe ich es?<br>Finde es heraus.'},
        {'type': 'text', 't': 13.6, 'end': 16.4, 'y': 760, 'lines': [L('Folge der Reise.', 120), L('Lern mit.', 150, True)]},
        end(16.9, 'Sei dabei', 'Ab 8. April · Telegram · Link in der Bio'),
    ]},
    # ── Feature: Signale mit Fokus auf jede Zeile ──
    '03-feature-signale': {'duration': 21, 'slides': [
        {'type': 'text', 't': 0.15, 'end': 2.7, 'y': 720, 'lines': [L('Woher weißt du,', 120), L('wo du einsteigst?', 120, True)]},
        {'type': 'phone', 't': 3.1, 'end': 15.4, 'screen': 'signal', 'title': 'So sieht ein Signal aus.', 'sub': 'Gold · XAU/USD',
         'focus': [{'at': 2.4, 'row': 'f-dir', 'title': 'Die Richtung.', 'sub': 'BUY = steigt · SELL = fällt'},
                   {'at': 4.6, 'row': 'f-entry', 'title': 'Die Entry-Zone.', 'sub': 'In diesem Bereich steigst du ein.'},
                   {'at': 6.8, 'row': 'f-sl', 'title': 'Der Stop-Loss.', 'sub': 'Hier ist Schluss. Dein Risiko ist begrenzt.'},
                   {'at': 9.0, 'row': 'f-tp', 'title': 'Die Ziele.', 'sub': 'Mit Pips und Chance-Risiko (R).'}]},
        end(15.9, 'Kostenlos beitreten', 'Signale ab 8. April · Link in der Bio'),
    ]},
    # ── Feature: Live-Alarm mit echtem Kerzen-Chart ──
    '04-feature-alarm': {'duration': 20, 'slides': [
        {'type': 'text', 't': 0.15, 'end': 2.9, 'y': 700, 'lines': [L('Gold springt 18 $', 124), L('in 15 Minuten.', 130, True), L('Wusstest du es vorher?', 56, sub=True)]},
        {'type': 'candles', 't': 3.3, 'end': 8.6, 'title': 'Der Bot misst jede Kerze.', 'sub': 'Alle 15 Minuten · Vergleich mit den letzten 24 h'},
        {'type': 'phone', 't': 9.0, 'end': 14.0, 'screen': 'alert', 'title': 'Sofort-Alarm.', 'sub': 'Mit möglichen Gründen: Termine, News, Sessions.'},
        end(14.5),
    ]},
    # ── Feature: Lot-Rechner mit Rechenweg ──
    '05-feature-rechner': {'duration': 21, 'slides': [
        {'type': 'text', 't': 0.15, 'end': 2.7, 'y': 720, 'lines': [L('600 € Konto.', 130), L('Wie viel Lot?', 150, True)]},
        {'type': 'text', 't': 3.1, 'end': 6.4, 'y': 640, 'lines': [L('1 % Risiko = 6 € ≈ 6,50 $', 92), L('Stop: 5 $ = 50 Pips', 104), L('6,50 $ ÷ (5 $ × 100 Unzen)', 80, True), L('≈ 0,01 Lot', 150, True)]},
        {'type': 'phone', 't': 6.8, 'end': 11.8, 'screen': 'calc', 'title': 'Oder in 3 Sekunden.', 'sub': 'Direkt in Telegram – nur für dich.'},
        {'type': 'text', 't': 12.2, 'end': 15.0, 'y': 740, 'lines': [L('Zu große Positionen', 104), L('killen Konten.', 140, True), L('Nicht schlechte Trades.', 54, sub=True)]},
        end(15.5),
    ]},
    # ── Feature: Challenges ──
    '06-feature-challenges': {'duration': 18, 'slides': [
        {'type': 'text', 't': 0.15, 'end': 2.7, 'y': 700, 'lines': [L('Wo steht Gold', 130), L('am Freitag?', 150, True), L('Deine Meinung zählt.', 54, sub=True)]},
        {'type': 'phone', 't': 3.1, 'end': 8.6, 'screen': 'challenge', 'title': 'Jede Woche.', 'sub': 'Challenge, Prognose und Quiz.'},
        {'type': 'text', 't': 9.0, 'end': 11.9, 'y': 720, 'lines': [L('Montag: Aufgabe.', 110), L('Freitag: Auflösung.', 110, True), L('Jede Woche ein bisschen besser.', 54, sub=True)]},
        end(12.4),
    ]},
    # ── Launch-Tag ──
    '13-launch-heute': {'duration': 15, 'slides': [
        {'type': 'text', 't': 0.15, 'end': 3.4, 'y': 700, 'lines': [L('Heute.', 260, True), L('Es geht los.', 120)]},
        {'type': 'text', 't': 3.8, 'end': 6.6, 'y': 760, 'lines': [L('Live mit 600 €.', 120), L('Jeder Trade öffentlich.', 104, True)]},
        {'type': 'text', 't': 7.0, 'end': 9.8, 'y': 780, 'lines': [L('GoldTraderBen', 120), L('ist live.', 150, True)]},
        end(10.3, 'Jetzt beitreten', '8. April 2027 · Telegram · Link in der Bio'),
    ]},
}

# ── Countdowns: jeder mit einem Tipp, damit jedes Video Mehrwert hat ──
TIPS = {
    30: 'Riskiere nie mehr als <b>1–2 %</b> deines Kontos pro Trade.',
    14: 'Kein Trade ohne <b>Stop-Loss</b>. Ohne Ausnahme.',
    7: 'Bei TP1: <b>Teilgewinn sichern</b> und Stop auf Entry ziehen.',
    3: 'Vor <b>CPI und NFP</b> keine neuen Trades – Gold springt.',
    1: 'Morgen geht’s los. <b>Bist du dabei?</b>',
}
for i, n in enumerate([30, 14, 7, 3, 1]):
    SPOTS[f'{7 + i:02d}-countdown-{n}'] = {'duration': 12, 'slides': [
        {'type': 'count', 't': 0.15, 'end': 6.6, 'pre': 'Noch', 'value': n, 'label': 'Tag.' if n == 1 else 'Tage.', 'sub': 'bis zum Start · 8. April', 'tip': TIPS[n]},
        end(7.1, 'Jetzt beitreten', 'Kostenlos · Telegram · Link in der Bio'),
    ]}

for name, cfg in SPOTS.items():
    json.dump(cfg, open(os.path.join(HERE, name + '.json'), 'w'), ensure_ascii=False, indent=1)
print(len(SPOTS), 'Konfigurationen')
