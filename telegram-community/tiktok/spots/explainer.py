#!/usr/bin/env python3
"""Erklärvideo „Alles erklärt“: baut die Konfiguration spots/20-erklaervideo.json (Zeiten werden fortlaufend berechnet)."""
import json, os

HERE = os.path.dirname(os.path.abspath(__file__))
slides, t = [], 0.3


def add(slide, dur, gap=0.45):
    global t
    slide.update({'t': round(t, 2), 'end': round(t + dur, 2)})
    slides.append(slide)
    t += dur + gap


def chapter(n, title, sub=''):
    add({'type': 'chapter', 'n': n, 'title': title, 'sub': sub}, 2.6)


def bullets(title, items, sub='', size=100, hold=4.2, step=0.6):
    add({'type': 'bullets', 'title': title, 'sub': sub, 'size': size, 'items': items, 'step': step, 'top': 600 if sub else 520}, 0.8 + len(items) * step + hold)


def phone(screen, title, sub, dur=6.5):
    add({'type': 'phone', 'screen': screen, 'title': title, 'sub': sub}, dur, 0.9)


# ── Intro ──
add({'type': 'stat', 'pre': 'Bis zu', 'value': '89 %', 'label': 'der Privatanleger verlieren mit CFDs Geld.', 'src': 'Laut Pflicht-Risikohinweisen von CFD-Brokern in der EU (je nach Broker unterschiedlich)'}, 3.6)
add({'type': 'text', 'y': 1040, 'art': 'glow', 'lines': [{'text': 'Das Comeback.', 'size': 130}, {'text': 'Diesmal richtig.', 'size': 130, 'gold': True},
                                          {'text': 'Was dich erwartet – Schritt für Schritt.', 'size': 50, 'sub': True}]}, 4.2)

chapter('01', 'Der Aufbau', 'Ein Kanal. Eine Community.')
bullets('So einfach ist es', [
    ('📈', 'Kanal', 'Signale, Briefing, Updates & Recaps'),
    ('💬', 'Community', 'Austausch, Fragen & Tagesumfrage'),
    ('🤖', 'Bot', 'Dein Menü: Regeln, FAQ, Rechner'),
])
phone('topics', 'Nur 4 Themen.', 'Kein Suchen – alles an seinem Platz.', 6.0)

chapter('02', 'Beitreten', 'In unter einer Minute.')
bullets('So kommst du rein', [
    ('📈', 'Kanal', 'Link öffnen – sofort drin'),
    ('💬', 'Community', 'Beitritt anfragen'),
    ('📜', 'Regeln bestätigen', 'Der Bot schickt sie dir kurz zu'),
], hold=3.6)
phone('join', 'Ein Tipp. Fertig.', 'Spam-Bots bleiben draußen.', 5.8)

chapter('03', 'Signale lesen', 'Jede Zeile hat eine Bedeutung.')
add({'type': 'phone', 'screen': 'signal', 'title': 'So sieht ein Signal aus.', 'sub': 'Gold · XAU/USD',
     'focus': [{'at': 2.4, 'row': 'f-dir', 'title': 'Die Richtung.', 'sub': 'BUY = steigt · SELL = fällt'},
               {'at': 4.4, 'row': 'f-entry', 'title': 'Die Entry-Zone.', 'sub': 'In diesem Bereich steigst du ein.'},
               {'at': 6.4, 'row': 'f-sl', 'title': 'Der Stop-Loss.', 'sub': 'Hier ist Schluss – dein Risiko ist begrenzt.'},
               {'at': 8.4, 'row': 'f-tp', 'title': 'Die Ziele.', 'sub': 'Mit Pips und Chance-Risiko (R).'}]}, 11.2, 0.9)
add({'type': 'trade', 'title': 'So läuft der Trade.', 'sub': 'Ein Beispiel – Schritt für Schritt.'}, 10.0)
bullets('Das bedeutet es', [
    ('🟢', 'BUY / 🔴 SELL', 'Auf steigende oder fallende Kurse'),
    ('📍', 'Entry-Zone', 'Bereich für deinen Einstieg (±3 $)'),
    ('🛑', 'Stop-Loss', 'Hier ist der Trade vorbei – immer gesetzt'),
    ('🎯', 'TP1 · TP2 · TP3', 'Die Gewinnziele'),
    ('💡', 'Warum', 'Der Grund für den Trade – zum Mitlernen'),
    ('📏', 'Pips', 'Bei Gold: 1 $ Bewegung = 10 Pips'),
    ('⚖️', 'R', '2R = doppelt so viel Gewinn wie Risiko'),
], hold=4.6)

chapter('04', 'Updates', 'Direkt unter dem Signal.')
phone('updates', 'Du verpasst nichts.', 'Jedes Update als Antwort aufs Signal.', 6.4)
bullets('Alle Updates', [
    ('🎯', 'TP erreicht', 'Ziel getroffen – mit Pips und R'),
    ('💰', 'Partials nehmen', 'Einen Teil des Gewinns sichern'),
    ('🛡', 'SL auf Break-Even', 'Stop auf Einstieg – risikofrei'),
    ('⚖️', 'BE erreicht', 'Ohne Verlust geschlossen'),
    ('🛑', 'SL erreicht', 'Gehört dazu – Risiko war begrenzt'),
    ('🔁', 'Re-Entry', 'Setup wieder aktiv – nochmal einsteigen'),
    ('❌', 'Storno', 'Entry nicht erreicht – nicht mehr handeln'),
], size=96, hold=4.6, step=0.55)

chapter('05', 'Risiko-Regeln', 'Das Wichtigste überhaupt.')
bullets('Die goldenen Regeln', [
    ('1️⃣', 'Max. 1–2 % pro Trade', 'Bei 1.000 € sind das 10–20 €'),
    ('2️⃣', 'Immer mit Stop-Loss', 'Ohne Ausnahme'),
    ('3️⃣', 'Nur ab 2R', 'Gewinn mindestens doppelt so groß wie Risiko'),
    ('4️⃣', 'Spätestens bei TP1 absichern', 'Teilgewinn nehmen, Stop auf Entry'),
], hold=4.2)
add({'type': 'text', 'y': 960, 'art': 'tally', 'lines': [{'text': '40 % Treffer', 'size': 150, 'gold': True}, {'text': 'reichen.', 'size': 150},
                                          {'text': '4 Gewinner × 2R = +8R · 6 Verlierer × 1R = −6R', 'size': 44, 'sub': True},
                                          {'text': 'Ergebnis: +2R. Risiko-Management schlägt Glück.', 'size': 44, 'sub': True}]}, 5.4)

chapter('06', 'Lot-Rechner', 'Wie groß darf deine Position sein?')
phone('calc', 'In Sekunden.', 'Öffnet sich direkt in Telegram – nur für dich.', 5.8)
bullets('So funktioniert er', [
    ('💶', 'Kontogröße eingeben', 'z. B. 1.000 €'),
    ('🎚', 'Risiko wählen', '0,5 · 1 · 2 %'),
    ('📏', 'Stop-Abstand in $', 'z. B. 5 $ = 50 Pips'),
    ('✅', 'Lotgröße ablesen', '1.000 € · 1 % · 5 $ → 0,02 Lot'),
], hold=4.0)

chapter('07', 'Gold-Briefing', 'Jeden Werktag am Morgen im Kanal.')
bullets('Im Briefing', [
    ('🥇', 'Gold-Preis', 'Mit Veränderung der letzten 24 Stunden'),
    ('🕘', 'Wichtige Zeiten', 'London 09:00 · US-Daten 14:30 · NY 15:30'),
    ('📅', 'Wirtschaftskalender', 'CPI, NFP, FED – bevor du tradest'),
], hold=3.8)

chapter('08', 'Live-Alarm', 'Wenn Gold verrückt spielt.')
add({'type': 'candles', 'title': 'Der Bot misst jede Kerze.', 'sub': 'Alle 15 Minuten · Vergleich mit den letzten 24 h'}, 5.4)
phone('alert', 'Du weißt es zuerst.', 'Mit möglichen Gründen.', 6.0)
bullets('So funktioniert er', [
    ('⏱', 'Alle 15 Minuten', 'Der Bot prüft jede neue Gold-Kerze'),
    ('📊', 'Vergleich mit Ø', 'Durchschnitt der letzten 24 Stunden'),
    ('⚡', 'Ab 3× größer', 'Sofort Alarm im Kanal (8–21 Uhr)'),
    ('🔎', 'Gründe', 'Termine, Schlagzeilen, Sessions'),
], hold=4.0)

chapter('09', 'Recaps & Statistik', 'Ehrlich. Auch die Verluste.')
phone('recap', 'Jeden Abend.', 'Tages-Recap im Kanal.', 5.6)
bullets('Volle Transparenz', [
    ('📋', 'Tages-Recap', 'Mo–Fr gegen 22 Uhr'),
    ('📊', 'Wochenrückblick', 'Jeden Freitag mit Top-Trade'),
    ('🌐', 'Live-Statistik', 'Auf der Website – automatisch'),
    ('🔍', 'Nichts wird versteckt', 'Jedes Signal zählt'),
], hold=4.0)

chapter('10', 'Challenges', 'Jede Woche besser.')
phone('challenge', 'Mitmachen lohnt sich.', 'Prognose, Quiz und Aufgaben.', 6.0)
bullets('Die Woche', [
    ('🟢', 'Montag', 'Neue Challenge + Gold-Prognose'),
    ('🔴', 'Freitag', 'Auflösung + Gold-Quiz'),
    ('🗳', 'Di–Fr', 'Tagesumfrage: Wohin geht Gold?'),
    ('📤', 'Mitmachen', 'Im Talk posten mit #Challenge'),
], hold=3.6)

chapter('11', 'Die Community', 'Respekt. Wissen. Austausch.')
bullets('Die Regeln', [
    ('🤝', 'Respekt', 'Keine Beleidigungen, kein Flamen'),
    ('🚫', 'Kein Spam', 'Keine fremden Links oder Werbung'),
    ('🗂', 'Richtiges Thema', 'Signale im Signal-Talk, Fragen in Fragen'),
    ('💬', 'Keine DM-Tipps', 'Fragen offen stellen – alle lernen mit'),
    ('⚠️', 'Admins schreiben nie zuerst', 'Wer dir DMs schickt, ist ein Betrüger'),
], hold=4.2)

chapter('12', 'Road to …', 'Der Start.')
add({'type': 'text', 'y': 1060, 'art': 'live', 'lines': [{'text': '8. April 2027.', 'size': 140, 'gold': True}, {'text': 'Live & öffentlich.', 'size': 120},
                                          {'text': 'Jeder Trade – Gewinne und Verluste.', 'size': 46, 'sub': True}]}, 4.6)
add({'type': 'text', 'y': 640, 'lines': [{'text': 'Wichtig.', 'size': 130, 'gold': True},
                                          {'text': 'Alle Inhalte dienen der Bildung.', 'size': 50, 'sub': True},
                                          {'text': 'Meinung, keine Anlageberatung.', 'size': 50, 'sub': True},
                                          {'text': 'Trading birgt hohe Risiken bis zum Totalverlust.', 'size': 50, 'sub': True},
                                          {'text': 'Riskiere nur, was du verlieren kannst.', 'size': 50, 'sub': True}]}, 5.2)
slides.append({'type': 'end', 't': round(t + 0.2, 2), 'end': 99, 'cta': 'Sei dabei', 'small': 'Kostenlos · Telegram · @GoldTraderBenBot', 'tagline': 'Das Comeback. Ehrlich &amp; transparent.'})
cfg = {'duration': round(t + 0.2 + 5.5, 1), 'aura': True, 'slides': slides}
import sys; sys.path.insert(0, HERE)
from generate import add_hits
add_hits(cfg)
json.dump(cfg, open(os.path.join(HERE, '20-erklaervideo.json'), 'w'), ensure_ascii=False, indent=1)
print('Länge', cfg['duration'], 's ·', len(slides), 'Folien')
