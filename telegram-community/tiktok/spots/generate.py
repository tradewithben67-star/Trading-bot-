#!/usr/bin/env python3
"""
Konfigurationen der Launch-Kampagne „Das Comeback“ (März → 8. April 2027).
Geschichte: Ben hat es schon einmal mit einer Community versucht, ist gescheitert, viele waren nicht überzeugt –
jetzt kommt er besser vorbereitet zurück. Ehrlich, ruhig, selbstbewusst („Aura“).
Jeder Spot: Hook in den ersten 1–2 Sekunden, echter Inhalt, klarer Aufruf.
"""
import json, os

HERE = os.path.dirname(os.path.abspath(__file__))
L = lambda text, size=120, gold=False, sub=False: {'text': text, 'size': size, 'gold': gold, 'sub': sub}
TAG = 'Das Comeback. Ehrlich &amp; transparent.'


def end(t, cta='Sei dabei', small='Kostenlos · Telegram · Link in der Bio', tagline=TAG):
    return {'type': 'end', 't': t, 'end': 99, 'cta': cta, 'small': small, 'tagline': tagline}


def spot(duration, slides):
    return {'duration': duration, 'aura': True, 'slides': slides}


SPOTS = {
    # ── Teaser: Scheitern zugeben → Comeback ankündigen ──
    '01-teaser': spot(21, [
        {'type': 'text', 't': 0.15, 'end': 3.0, 'y': 760, 'lines': [L('Ich hab’s schon', 120), L('mal versucht.', 120)]},
        {'type': 'text', 't': 3.4, 'end': 5.9, 'y': 800, 'lines': [L('Und bin', 130), L('gescheitert.', 170, True)]},
        {'type': 'text', 't': 6.3, 'end': 9.1, 'y': 720, 'lines': [L('Zu schnell.', 120), L('Zu laut.', 120), L('Zu wenig Plan.', 120, True)]},
        {'type': 'text', 't': 9.5, 'end': 12.3, 'y': 760, 'lines': [L('Viele waren nicht', 110), L('überzeugt.', 110), L('Sie hatten recht.', 58, sub=True)]},
        {'type': 'text', 't': 12.7, 'end': 15.6, 'y': 740, 'lines': [L('Diesmal', 200, True), L('ist alles anders.', 110)]},
        {'type': 'text', 't': 16.0, 'end': 17.6, 'y': 760, 'lines': [L('8. April.', 220, True), L('Das Comeback.', 64, sub=True)]},
        end(17.9),
    ]),
    # ── Road to: damals vs. diesmal ──
    '02-road-to-8-april': spot(24, [
        {'type': 'text', 't': 0.15, 'end': 2.9, 'y': 760, 'lines': [L('Das Comeback', 130), L('hat Regeln.', 130, True)]},
        {'type': 'text', 't': 3.3, 'end': 6.2, 'y': 720, 'lines': [L('Letztes Mal:', 70, sub=True), L('Versprechen.', 130), L('Diesmal:', 70, sub=True), L('Beweise.', 160, True)]},
        {'type': 'text', 't': 6.6, 'end': 9.5, 'y': 720, 'lines': [L('Letztes Mal:', 70, sub=True), L('Signale ohne Statistik.', 96), L('Diesmal:', 70, sub=True), L('Jedes Signal gezählt.', 110, True)]},
        {'type': 'text', 't': 9.9, 'end': 12.8, 'y': 720, 'lines': [L('Letztes Mal:', 70, sub=True), L('allein.', 130), L('Diesmal:', 70, sub=True), L('mit euch.', 160, True)]},
        {'type': 'chart', 't': 13.2, 'end': 16.2, 'title': 'Road to …', 'sub': '600 €. Live. Öffentlich.<br>Gewinne und Verluste.'},
        {'type': 'text', 't': 16.6, 'end': 19.6, 'y': 740, 'lines': [L('8. April.', 200, True), L('Mein Geburtstag.', 104), L('Mein Comeback.', 104)]},
        end(20.0),
    ]),
    # ── Feature: Signale ──
    '03-feature-signale': spot(23, [
        {'type': 'text', 't': 0.15, 'end': 3.0, 'y': 720, 'lines': [L('Früher:', 70, sub=True), L('Einfach Signale raus.', 100), L('Heute:', 70, sub=True), L('Jedes Detail erklärt.', 110, True)]},
        {'type': 'phone', 't': 3.4, 'end': 15.8, 'screen': 'signal', 'title': 'So sieht ein Signal aus.', 'sub': 'Gold · XAU/USD',
         'focus': [{'at': 2.4, 'row': 'f-dir', 'title': 'Die Richtung.', 'sub': 'BUY = steigt · SELL = fällt'},
                   {'at': 4.6, 'row': 'f-entry', 'title': 'Die Entry-Zone.', 'sub': 'In diesem Bereich steigst du ein.'},
                   {'at': 6.8, 'row': 'f-sl', 'title': 'Der Stop-Loss.', 'sub': 'Hier ist Schluss. Dein Risiko ist begrenzt.'},
                   {'at': 9.0, 'row': 'f-tp', 'title': 'Die Ziele.', 'sub': 'Mit Pips und Chance-Risiko (R).'}]},
        end(16.3, 'Sei dabei', 'Signale ab 8. April · Link in der Bio'),
    ]),
    # ── Feature: Live-Alarm ──
    '04-feature-alarm': spot(22, [
        {'type': 'text', 't': 0.15, 'end': 2.9, 'y': 700, 'lines': [L('Gold springt 18 $', 124), L('in 15 Minuten.', 130, True), L('Diesmal verpasst du es nicht.', 56, sub=True)]},
        {'type': 'candles', 't': 3.3, 'end': 8.8, 'title': 'Der Bot misst jede Kerze.', 'sub': 'Alle 15 Minuten · Vergleich mit den letzten 24 h'},
        {'type': 'phone', 't': 9.2, 'end': 14.4, 'screen': 'alert', 'title': 'Sofort-Alarm.', 'sub': 'Mit möglichen Gründen: Termine, News, Sessions.'},
        end(14.9),
    ]),
    # ── Feature: Lot-Rechner – der größte Fehler von damals ──
    '05-feature-rechner': spot(24, [
        {'type': 'text', 't': 0.15, 'end': 2.9, 'y': 740, 'lines': [L('Mein größter Fehler', 110), L('damals?', 150, True)]},
        {'type': 'text', 't': 3.3, 'end': 5.8, 'y': 760, 'lines': [L('Zu große', 150), L('Positionen.', 150, True)]},
        {'type': 'text', 't': 6.2, 'end': 9.4, 'y': 640, 'lines': [L('1 % Risiko = 6 € ≈ 6,50 $', 92), L('Stop: 5 $ = 50 Pips', 104), L('6,50 $ ÷ (5 $ × 100 Unzen)', 80, True), L('≈ 0,01 Lot', 150, True)]},
        {'type': 'phone', 't': 9.8, 'end': 14.8, 'screen': 'calc', 'title': 'Heute: in 3 Sekunden.', 'sub': 'Direkt in Telegram – nur für dich.'},
        {'type': 'text', 't': 15.2, 'end': 18.0, 'y': 780, 'lines': [L('Nie wieder.', 180, True)]},
        end(18.4),
    ]),
    # ── Feature: Challenges – zusammen statt allein ──
    '06-feature-challenges': spot(21, [
        {'type': 'text', 't': 0.15, 'end': 3.0, 'y': 720, 'lines': [L('Damals:', 70, sub=True), L('Ich hab geredet.', 110), L('Heute:', 70, sub=True), L('Wir lernen zusammen.', 104, True)]},
        {'type': 'phone', 't': 3.4, 'end': 9.0, 'screen': 'challenge', 'title': 'Jede Woche.', 'sub': 'Challenge, Gold-Prognose und Quiz.'},
        {'type': 'text', 't': 9.4, 'end': 12.3, 'y': 720, 'lines': [L('Wo steht Gold', 120), L('am Freitag?', 150, True), L('Stimm ab. Jeden Montag.', 56, sub=True)]},
        end(12.8),
    ]),
    # ── Launch-Tag ──
    '13-launch-heute': spot(17, [
        {'type': 'text', 't': 0.15, 'end': 3.4, 'y': 720, 'lines': [L('Ich bin', 150), L('zurück.', 220, True)]},
        {'type': 'text', 't': 3.8, 'end': 6.6, 'y': 760, 'lines': [L('Und diesmal', 130), L('bleibe ich.', 150, True)]},
        {'type': 'text', 't': 7.0, 'end': 9.8, 'y': 760, 'lines': [L('Live mit 600 €.', 120), L('Jeder Trade öffentlich.', 104, True)]},
        end(10.2, 'Jetzt beitreten', '8. April 2027 · Telegram · Link in der Bio'),
    ]),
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

for name, cfg in SPOTS.items():
    json.dump(cfg, open(os.path.join(HERE, name + '.json'), 'w'), ensure_ascii=False, indent=1)
print(len(SPOTS), 'Konfigurationen')
