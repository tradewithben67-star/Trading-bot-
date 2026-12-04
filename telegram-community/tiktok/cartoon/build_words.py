# Wort-Untertitel: Zeiten aus voice/story.words.json auf die Video-Zeitachse legen (gleiche Absätze wie mix.py) → words.js
import json, os, re
HERE = os.path.dirname(os.path.abspath(__file__))
from mix import SEGMENTS

words = json.load(open(os.path.join(HERE, 'voice/story.words.json')))
FIX = {'obssessed.': 'obsessed.', 'liefs.': "lief's.", 'ging': "ging's", 'es': None}
BAD = {'chaos', 'chaos.', 'umtreten', 'störenfried', 'fünf', 'sechs', 'keller', 'gescheitert', 'große', 'positionen', 'statistik', 'versprochen', 'eintrag'}
GOOD = {'trader', 'amerika', 'trading', 'gold', 'klick', 'obsessed', 'besser', 'community', 'nein', 'gelernt', 'risiko', 'signal', 'ehrlich', 'april', '2027', 'richtig', 'goldtraderben', 'dabei', 'comeback'}

out = []
for a, b, place in SEGMENTS:
    seg = [w for w in words if a <= w['s'] < b]
    for i, w in enumerate(seg):
        txt = w['w']
        if txt == 'es' and i and seg[i - 1]['w'] == 'ging': continue
        txt = FIX.get(txt, txt) if txt != 'es' else txt
        if txt == 'Gold' and i + 2 < len(seg) and seg[i + 1]['w'] == 'Trader':
            out.append({'w': 'GoldTraderBen,', 's': round(place + w['s'] - a, 3), 'e': round(place + seg[i + 2]['e'] - a, 3)}); seg[i + 1]['w'] = seg[i + 2]['w'] = '#'
            continue
        if txt == '#': continue
        out.append({'w': txt, 's': round(place + w['s'] - a, 3), 'e': round(place + w['e'] - a, 3)})

for w in out:
    k = re.sub(r'[^\wäöüß0-9]', '', w['w'].lower())
    w['k'] = 'bad' if k in BAD else 'good' if k in GOOD else ''

# Gruppen à max. 3 Wörter / 18 Zeichen, Umbruch nach Satzzeichen
groups, cur = [], []
for w in out:
    if cur and (len(cur) >= 3 or sum(len(x['w']) + 1 for x in cur) + len(w['w']) > 18 or re.search(r'[.?!]$', cur[-1]['w']) or (re.search(r',$', cur[-1]['w']) and len(cur) >= 2)):
        groups.append(cur); cur = []
    cur.append(w)
groups.append(cur)
G = []
for i, g in enumerate(groups):
    end = g[-1]['e'] + 0.45
    if i + 1 < len(groups): end = min(end, groups[i + 1][0]['s'])
    G.append({'s': g[0]['s'] - 0.05, 'e': round(end, 3), 'w': g})
open(os.path.join(HERE, 'words.js'), 'w').write('window.SUBS = ' + json.dumps(G, ensure_ascii=False) + ';\n')
print(len(out), 'Wörter,', len(G), 'Gruppen')
print(' | '.join(' '.join(x['w'] for x in g['w']) for g in G[:14]))
