#!/usr/bin/env python3
"""Erzeugt die Konfigurationen der Launch-Kampagne (März → 8. April 2027) als JSON-Dateien."""
import json, os

HERE = os.path.dirname(os.path.abspath(__file__))
T = lambda *lines: [dict(l) for l in lines]


def end(t, cta='Kostenlos beitreten', small='Telegram · Link in der Bio', tagline=None):
    s = {'type': 'end', 't': t, 'end': 99, 'cta': cta, 'small': small}
    if tagline: s['tagline'] = tagline
    return s


SPOTS = {
    '01-teaser': {'duration': 14, 'slides': [
        {'type': 'text', 't': 0.3, 'end': 3.4, 'y': 720, 'lines': T({'text': 'Etwas Neues', 'size': 150}, {'text': 'kommt.', 'size': 150, 'gold': True})},
        {'type': 'text', 't': 3.8, 'end': 6.6, 'y': 760, 'lines': T({'text': 'Für Gold-Trader.', 'size': 116}, {'text': 'Signale · Alarme · Community', 'size': 46, 'sub': True})},
        {'type': 'text', 't': 7.0, 'end': 9.8, 'y': 700, 'lines': T({'text': '8. April.', 'size': 230, 'gold': True}, {'text': 'Merk dir das Datum.', 'size': 56, 'sub': True})},
        end(10.3, 'Jetzt schon beitreten', 'Kostenlos · Telegram · Link in der Bio'),
    ]},
    '02-road-to-8-april': {'duration': 17, 'slides': [
        {'type': 'text', 't': 0.3, 'end': 3.2, 'y': 740, 'lines': T({'text': '8. April 2027.', 'size': 130, 'gold': True}, {'text': 'Mein Geburtstag.', 'size': 116})},
        {'type': 'text', 't': 3.6, 'end': 6.4, 'y': 740, 'lines': T({'text': 'Ich starte live.', 'size': 120}, {'text': 'Mit 600 €.', 'size': 150, 'gold': True})},
        {'type': 'text', 't': 6.8, 'end': 9.6, 'y': 740, 'lines': T({'text': 'Jeder Trade.', 'size': 130}, {'text': 'Öffentlich.', 'size': 130, 'gold': True})},
        {'type': 'chart', 't': 10.0, 'end': 12.8, 'title': 'Road to …', 'sub': 'Gewinne. Und Verluste.<br>Alles transparent.'},
        end(13.3, 'Sei dabei', 'Ab 8. April · Telegram · Link in der Bio'),
    ]},
    '03-feature-signale': {'duration': 12.5, 'slides': [
        {'type': 'text', 't': 0.3, 'end': 2.6, 'y': 800, 'lines': T({'text': 'Signale.', 'size': 230, 'gold': True})},
        {'type': 'phone', 't': 3.0, 'end': 7.8, 'screen': 'signal', 'title': 'Klar. Präzise.', 'sub': 'Entry-Zone, Stop und Ziele – mit Pips und R.'},
        end(8.8),
    ]},
    '04-feature-alarm': {'duration': 12.5, 'slides': [
        {'type': 'text', 't': 0.3, 'end': 2.6, 'y': 760, 'lines': T({'text': 'Gold bewegt sich.', 'size': 116}, {'text': 'Du weißt es zuerst.', 'size': 116, 'gold': True})},
        {'type': 'phone', 't': 3.0, 'end': 7.8, 'screen': 'alert', 'title': 'Live-Alarme.', 'sub': 'Bei ungewöhnlich starken Bewegungen – mit Gründen.'},
        end(8.8),
    ]},
    '05-feature-rechner': {'duration': 12.5, 'slides': [
        {'type': 'text', 't': 0.3, 'end': 2.6, 'y': 800, 'lines': T({'text': 'Wie viel Lot?', 'size': 150}, {'text': 'Nie wieder raten.', 'size': 56, 'sub': True})},
        {'type': 'phone', 't': 3.0, 'end': 7.8, 'screen': 'calc', 'title': 'In Sekunden.', 'sub': 'Dein Lot-Rechner. Nur für dich.'},
        end(8.8),
    ]},
    '06-feature-challenges': {'duration': 12.5, 'slides': [
        {'type': 'text', 't': 0.3, 'end': 2.6, 'y': 760, 'lines': T({'text': 'Jede Woche.', 'size': 130}, {'text': 'Eine Challenge.', 'size': 130, 'gold': True})},
        {'type': 'phone', 't': 3.0, 'end': 7.8, 'screen': 'challenge', 'title': 'Besser werden.', 'sub': 'Challenges, Gold-Prognose und Quiz.'},
        end(8.8),
    ]},
    '13-launch-heute': {'duration': 11, 'slides': [
        {'type': 'text', 't': 0.3, 'end': 3.4, 'y': 700, 'lines': T({'text': 'Heute.', 'size': 260, 'gold': True}, {'text': 'Es geht los.', 'size': 120})},
        {'type': 'text', 't': 3.8, 'end': 6.4, 'y': 780, 'lines': T({'text': 'GoldTraderBen', 'size': 120}, {'text': 'ist live.', 'size': 120, 'gold': True})},
        end(6.9, 'Jetzt beitreten', '8. April 2027 · Telegram · Link in der Bio'),
    ]},
}
for i, n in enumerate([30, 14, 7, 3, 1]):
    SPOTS[f'{7 + i:02d}-countdown-{n}'] = {'duration': 9.5, 'slides': [
        {'type': 'count', 't': 0.2, 'end': 4.8, 'pre': 'Noch', 'value': n, 'label': 'Tag.' if n == 1 else 'Tage.', 'sub': 'bis zum Start · 8. April'},
        end(5.3, 'Jetzt beitreten', 'Kostenlos · Telegram · Link in der Bio'),
    ]}

for name, cfg in SPOTS.items():
    json.dump(cfg, open(os.path.join(HERE, name + '.json'), 'w'), ensure_ascii=False, indent=1)
print(len(SPOTS), 'Konfigurationen')
