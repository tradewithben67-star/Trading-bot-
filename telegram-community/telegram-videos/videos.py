#!/usr/bin/env python3
"""Fünf kurze Erklärvideos für die Telegram-Gruppe (Look wie der Spot „Vom Entry zum Ziel“). Erzeugt json/<id>.json für film.html.
Zeiten werden fortlaufend berechnet: jede Szene bekommt Start (t) und Ende (end). Vorher läuft das Logo-Intro (INTRO),
und jede Szene beginnt auf einem Schlag der Musik (BEAT = 0,6 s bei 100 BPM)."""
import json, math, os

HERE = os.path.dirname(os.path.abspath(__file__))
os.makedirs(os.path.join(HERE, 'json'), exist_ok=True)
GAP = 0.55   # Überblendung zwischen zwei Szenen
INTRO = 1.8  # Logo-Einschlag vor der ersten Szene
BEAT = 0.6   # Szenen starten auf dem Schlag
on_beat = lambda x: round(math.ceil(x / BEAT - 1e-6) * BEAT, 2)


def build(vid, title, scenes):
    t, out = INTRO, []
    for s, dur in scenes:
        out.append(dict(s, t=round(t, 2), end=round(t + dur, 2)))
        t = on_beat(t + dur + GAP)
    out[-1]['end'] = 999   # Endkarte bleibt stehen
    cfg = {'id': vid, 'title': title, 'intro': INTRO, 'beat': BEAT, 'duration': round(out[-1]['t'] + scenes[-1][1], 2), 'scenes': out}
    json.dump(cfg, open(os.path.join(HERE, 'json', f'{vid}.json'), 'w'), ensure_ascii=False, indent=1)
    print(f'{vid:16} {cfg["duration"]:5.1f} s  {len(out)} Szenen')
    return cfg


hero = lambda eyebrow, l1, l2, sub=None, **k: {'type': 'hero', 'eyebrow': eyebrow, 'lines': [{'text': l1}, {'text': l2, 'gold': True}], 'sub': sub, **k}
end = lambda badge: ({'type': 'end', 'badge': badge}, 5.6)

VIDEOS = [
    ('1-willkommen', 'Willkommen', [
        (hero('Willkommen bei GoldTraderBen', 'Gold-Trading.', 'Klar und ehrlich.', 'In einer Minute weißt du,<br>wie hier alles funktioniert.'), 4.6),
        ({'type': 'bento', 'eyebrow': 'Der Aufbau', 'title': 'Drei Teile.<br>Ein Ort.', 'top': 640, 'cards': [
            {'icon': 'kanal', 'col': 'blue', 'title': 'Kanal', 'text': 'Signale, Briefing, Updates und Recaps.', 'w2': True},
            {'icon': 'chat', 'col': 'green', 'title': 'Community', 'text': 'Austausch, Fragen und Tagesumfrage.'},
            {'icon': 'bot', 'col': 'purple', 'title': 'Bot', 'text': 'Regeln, FAQ und Lot-Rechner.'}]}, 6.4),
        ({'type': 'phone', 'screen': 'signal', 'eyebrow': 'Der Kanal', 'title': 'Hier kommen die Signale.', 'sub': 'Mit Entry, Stop, Zielen – und einem kurzen Warum.'}, 6.0),
        ({'type': 'phone', 'screen': 'topics', 'eyebrow': 'Die Community', 'title': 'Nur vier Themen.', 'sub': 'Kein Suchen. Alles hat seinen Platz.'}, 5.6),
        ({'type': 'phone', 'screen': 'bot', 'eyebrow': 'Der Bot', 'title': 'Dein persönliches Menü.', 'sub': 'Regeln, FAQ, Performance und Lot-Rechner.'}, 5.6),
        ({'type': 'list', 'eyebrow': 'Unser Versprechen', 'title': 'Was dich erwartet.', 'items': [
            {'icon': 'eye', 'col': 'blue', 'title': 'Jeder Trade mit Ergebnis', 'text': 'Auch die Verluste. Nichts wird gelöscht.'},
            {'icon': 'shield', 'col': 'green', 'title': 'Risiko zuerst', 'text': 'Max. 1–2 % pro Trade. Immer mit Stop.'},
            {'icon': 'heart', 'col': 'pink', 'title': 'Kostenlos', 'text': 'Ändert sich daran etwas, erfährst du es zuerst.'}]}, 6.2),
        ({'type': 'steps', 'eyebrow': 'Los geht’s', 'title': 'Drei Schritte.', 'items': [
            {'title': 'Kanal-Mitteilungen an', 'text': 'Damit du kein Signal verpasst.'},
            {'title': 'Regeln & FAQ lesen', 'text': 'Im Bot: @GoldTraderBenBot'},
            {'title': 'Im Talk Hallo sagen', 'text': 'Kurz vorstellen – wir freuen uns.'}]}, 6.2),
        end('Teil 1 von 5 · Willkommen'),
    ]),
    ('2-signale', 'Signale lesen', [
        (hero('Teil 2 · Signale', 'Ein Signal.', 'Jede Zeile zählt.', 'So liest du es in zehn Sekunden.'), 4.0),
        ({'type': 'phone', 'screen': 'signal', 'eyebrow': 'Im Kanal', 'title': 'So sieht ein Signal aus.', 'sub': 'Gold · XAU/USD', 'focus': [
            {'at': 2.6, 'row': 'dir', 'title': 'Die Richtung.', 'sub': 'BUY: Gold soll steigen.<br>SELL: Gold soll fallen.'},
            {'at': 5.2, 'row': 'entry', 'title': 'Die Entry-Zone.', 'sub': 'In diesem Bereich steigst du ein.'},
            {'at': 7.8, 'row': 'sl', 'title': 'Der Stop-Loss.', 'sub': 'Hier ist Schluss. Dein Risiko ist begrenzt.'},
            {'at': 10.4, 'row': 'tp', 'title': 'Die Ziele.', 'sub': 'TP1 und TP2 – mit Pips und R.'},
            {'at': 13.0, 'row': 'why', 'title': 'Das Warum.', 'sub': 'Der Grund für den Trade. Zum Mitlernen.'},
            {'at': 15.6, 'row': 'be', 'title': 'Die Absicherung.', 'sub': 'Spätestens bei TP1 kommt der Stop auf Entry.'}]}, 18.4),
        ({'type': 'bento', 'eyebrow': 'Kurz erklärt', 'title': 'Pips und R.', 'top': 600, 'cards': [
            {'big': '10', 'title': 'Pips', 'text': 'Bei Gold sind 1 $ Bewegung genau 10 Pips.'},
            {'big': '2R', 'title': 'Chance', 'text': 'Doppelt so viel Gewinn wie Risiko.'},
            {'icon': 'cal', 'col': 'blue', 'title': 'Werktags 9–18 Uhr', 'text': 'In dieser Zeit kommen die Signale.', 'w2': True}]}, 6.6),
        ({'type': 'phone', 'screen': 'updates', 'eyebrow': 'Updates', 'title': 'Direkt unter dem Signal.', 'sub': 'Jedes Update als Antwort. Du verpasst nichts.'}, 6.4),
        ({'type': 'list', 'eyebrow': 'Alle Updates', 'title': 'Das bedeuten sie.', 'step': 0.28, 'top': 560, 'items': [
            {'icon': 'target', 'col': 'green', 'title': 'TP erreicht', 'text': 'Ziel getroffen – mit Pips und R.'},
            {'icon': 'shield', 'col': 'blue', 'title': 'Stop auf Entry', 'text': 'Ab jetzt ohne Risiko.'},
            {'icon': 'stop', 'col': 'red', 'title': 'SL erreicht', 'text': 'Gehört dazu. Das Risiko war begrenzt.'},
            {'icon': 'redo', 'col': 'orange', 'title': 'Re-Entry', 'text': 'Setup wieder aktiv – neues Update.'},
            {'icon': 'x', 'col': 'gray', 'title': 'Storno', 'text': 'Entry nicht erreicht. Nicht mehr handeln.'}]}, 7.4),
        (hero('Wichtig', 'Kein Signal', 'ist eine Garantie.', 'Handle nur mit Stop – und nur mit Geld,<br>das du verlieren kannst.'), 5.0),
        end('Teil 2 von 5 · Signale lesen'),
    ]),
    ('3-risiko', 'Risiko & Lot-Rechner', [
        (hero('Teil 3 · Risiko', 'Erst das Risiko.', 'Dann der Gewinn.', 'Die Regeln, die dein Konto schützen.', size='h2'), 4.2),
        ({'type': 'list', 'eyebrow': 'Die goldenen Regeln', 'title': 'Vier Regeln.<br>Immer.', 'step': 0.35, 'top': 720, 'items': [
            {'icon': 'pct', 'col': 'gold', 'title': 'Max. 1–2 % pro Trade', 'text': 'Bei 1.000 € sind das 10–20 €.'},
            {'icon': 'stop', 'col': 'red', 'title': 'Immer mit Stop-Loss', 'text': 'Ohne Ausnahme.'},
            {'icon': 'scale', 'col': 'blue', 'title': 'Nur ab 2R', 'text': 'Gewinn mindestens doppelt so groß wie Risiko.'},
            {'icon': 'shield', 'col': 'green', 'title': 'Bei TP1 absichern', 'text': 'Teilgewinn nehmen, Stop auf Entry.'}]}, 7.6),
        ({'type': 'stat', 'eyebrow': 'Rechenbeispiel', 'value': '40 %', 'label': 'Treffer können reichen.', 'y': 540,
          'sub': '4 Gewinner × 2R = +8R<br>6 Verlierer × 1R = −6R<br><span style="color:#f5f5f7">Ergebnis: +2R.</span>'}, 6.4),
        ({'type': 'phone', 'screen': 'calc', 'eyebrow': 'Lot-Rechner', 'title': 'Die richtige Größe.', 'sub': 'In Sekunden. Direkt in Telegram.', 'focus': [
            {'at': 2.4, 'row': 'acc', 'title': 'Kontogröße.', 'sub': 'Zum Beispiel 1.000 €.'},
            {'at': 4.6, 'row': 'risk', 'title': 'Risiko wählen.', 'sub': '0,5, 1 oder 2 % pro Trade.'},
            {'at': 6.8, 'row': 'sl', 'title': 'Stop-Abstand.', 'sub': 'Steht im Signal – hier 5 $ = 50 Pips.'},
            {'at': 9.0, 'row': 'res', 'title': 'Lotgröße ablesen.', 'sub': 'Fertig. Dein Risiko ist genau 1 %.'}]}, 11.6),
        ({'type': 'steps', 'eyebrow': 'So öffnest du ihn', 'title': 'Drei Tipps.', 'items': [
            {'title': '@GoldTraderBenBot öffnen', 'text': 'Oder im Kanal auf „Bot“ tippen.'},
            {'title': '„🧮 Lot-Rechner“ antippen', 'text': 'Öffnet sich direkt in Telegram.'},
            {'title': 'Werte eingeben', 'text': 'Lotgröße ablesen – fertig.'}]}, 6.0),
        end('Teil 3 von 5 · Risiko & Lot-Rechner'),
    ]),
    ('4-ablauf', 'Dein Tag', [
        (hero('Teil 4 · Ablauf', 'Jeden Werktag.', 'Gleicher Rhythmus.', 'So sieht ein Tag bei GoldTraderBen aus.', size='h2'), 4.2),
        ({'type': 'timeline', 'eyebrow': 'Ein Tag im Kanal', 'title': 'Von morgens<br>bis abends.', 'top': 700, 'step': 0.85, 'items': [
            {'icon': 'sun', 'col': 'orange', 'time': 'Morgens', 'title': 'Gold-Briefing', 'text': 'Preis, wichtige Zeiten, Termine.'},
            {'icon': 'chart', 'col': 'blue', 'time': '9 – 18 Uhr', 'title': 'Signale', 'text': 'Mit Entry, Stop, Zielen und Warum.'},
            {'icon': 'bolt', 'col': 'red', 'time': '8 – 21 Uhr', 'title': 'Live-Alarm', 'text': 'Wenn Gold plötzlich stark springt.'},
            {'icon': 'moon', 'col': 'indigo', 'time': 'Abends', 'title': 'Tages-Recap', 'text': 'Alle Ergebnisse – auch die Verluste.'}]}, 7.8),
        ({'type': 'phone', 'screen': 'briefing', 'eyebrow': 'Morgens', 'title': 'Das Gold-Briefing.', 'sub': 'Damit du weißt, was heute wichtig ist.'}, 5.8),
        ({'type': 'phone', 'screen': 'alert', 'eyebrow': 'Live-Alarm', 'title': 'Du weißt es zuerst.', 'sub': 'Ab 3× größerer Kerze als normal –<br>mit möglichen Gründen.'}, 5.8),
        ({'type': 'phone', 'screen': 'recap', 'eyebrow': 'Abends', 'title': 'Das Tages-Recap.', 'sub': 'Ehrlich. Jedes Signal zählt.'}, 5.8),
        ({'type': 'list', 'eyebrow': 'Die Woche', 'title': 'Und jede Woche.', 'step': 0.35, 'items': [
            {'icon': 'trophy', 'col': 'gold', 'title': 'Montag', 'text': 'Neue Challenge und Gold-Prognose.'},
            {'icon': 'poll', 'col': 'green', 'title': 'Dienstag – Freitag', 'text': 'Tagesumfrage: Wohin geht Gold?'},
            {'icon': 'cal', 'col': 'blue', 'title': 'Freitag', 'text': 'Auflösung, Gold-Quiz und Wochen-Recap.'}]}, 6.4),
        end('Teil 4 von 5 · Dein Tag'),
    ]),
    ('5-community', 'Die Community', [
        (hero('Teil 5 · Community', 'Zusammen', 'lernt man schneller.', 'Fragen stellen. Charts teilen. Besser werden.', size='h2'), 4.2),
        ({'type': 'phone', 'screen': 'join', 'eyebrow': 'Beitreten', 'title': 'Ein Tipp. Fertig.', 'sub': 'Regeln bestätigen – Spam-Bots bleiben draußen.'}, 6.0),
        ({'type': 'phone', 'screen': 'topics', 'eyebrow': 'Die Community', 'title': 'Vier Themen.', 'sub': 'Jedes mit seiner Aufgabe.', 'focus': [
            {'at': 2.4, 'row': 't0', 'title': '💬 Talk', 'sub': 'Austausch, Hallo sagen, Tagesumfrage.'},
            {'at': 4.6, 'row': 't1', 'title': '📌 Start hier', 'sub': 'Das Wichtigste auf einen Blick.'},
            {'at': 6.8, 'row': 't2', 'title': '📈 Signal-Talk', 'sub': 'Fragen, Charts und Ergebnisse zu Signalen.'},
            {'at': 9.0, 'row': 't3', 'title': '❓ Fragen', 'sub': 'Keine Frage ist zu klein.'}]}, 11.4),
        ({'type': 'phone', 'screen': 'poll', 'eyebrow': 'Mitmachen', 'title': 'Jeden Tag dabei.', 'sub': 'Tagesumfrage und Wochen-Challenge.'}, 6.6),
        ({'type': 'list', 'eyebrow': 'Die Regeln', 'title': 'Damit es hier<br>gut bleibt.', 'step': 0.3, 'top': 680, 'items': [
            {'icon': 'heart', 'col': 'pink', 'title': 'Respekt', 'text': 'Keine Beleidigungen, kein Flamen.'},
            {'icon': 'block', 'col': 'red', 'title': 'Kein Spam', 'text': 'Keine fremden Links oder Werbung.'},
            {'icon': 'folder', 'col': 'blue', 'title': 'Richtiges Thema', 'text': 'Signale im Signal-Talk, Fragen in Fragen.'},
            {'icon': 'chat', 'col': 'green', 'title': 'Keine DM-Tipps', 'text': 'Fragen offen stellen – alle lernen mit.'}]}, 7.0),
        (hero('Sicherheit', 'Admins schreiben', 'dich nie zuerst.', 'Bekommst du eine DM mit „Signalen“ oder<br>„Investments“: Betrug. Blockieren & melden.', size='h2'), 5.6),
        end('Teil 5 von 5 · Die Community'),
    ]),
]

if __name__ == '__main__':
    total = 0
    for vid, title, scenes in VIDEOS:
        total += build(vid, title, scenes)['duration']
    print(f'gesamt {total:.0f} s')
