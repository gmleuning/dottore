"""German-only citations: Werke passages with no modern English translation, chosen by hand from gsel.json.

Writes new3.jsonl, which build_plan.py reads after new.jsonl and new2.jsonl. The German stands as the
quotation itself (no DE line), with its Werke source; Texts gets the German title.
"""
import json, os, re
import spell
from common import DE_TITLE

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.environ.get('DOTTORE_CITE_DATA', os.path.join(HERE, '..', '..', 'work', 'cite'))
# (candidate file, reviewed keep list): the first pass over entries without a new quotation, then a second, looser one
SOURCES = [('gsel.json', 'keep3.txt'), ('gsel4.json', 'keep5.txt')]
# leading headings in the OCR text: the quotation starts at this string
START = {('gsel4.json', 27): 'Die Grenze', ('gsel4.json', 59): 'Das Absolute ist', ('gsel4.json', 310): 'Wenn die erste',
         ('gsel4.json', 311): 'Wir sind nunmehr', ('gsel4.json', 475): 'Die Scholastiker',
         ('gsel.json', 32): 'Das Wesen scheint', ('gsel.json', 36): 'Der Grund ist', ('gsel.json', 55): 'Im disjunktiven', ('gsel.json', 62): 'Der kategorische',
         ('gsel.json', 69): 'Die gewöhnliche Chemie', ('gsel.json', 131): 'Das Gefühl ist', ('gsel.json', 177): 'Der Begriff des Selbst', ('gsel.json', 265): 'Ebenso teilen',
         ('gsel.json', 290): 'So wie das Zendvolk', ('gsel.json', 294): 'Das persische Reich ist', ('gsel.json', 295): 'Ein Element,', ('gsel.json', 296): 'Griechenland ist',
         ('gsel.json', 297): 'Der Mensch verhält', ('gsel.json', 303): 'Die zweite Periode', ('gsel.json', 309): 'Die absolute Idee, wie', ('gsel.json', 326): 'Die bloße Manier',
         ('gsel.json', 350): 'Den Keim', ('gsel.json', 366): '»Was ist heilig?«', ('gsel.json', 451): 'Die poetische Phantasie', ('gsel.json', 467): 'Mit der Unterscheidung',
         ('gsel.json', 472): 'Die Verwirrung', ('gsel.json', 473): 'Die Bestimmung des Kampfes', ('gsel.json', 474): 'Die Form der Vermittlung', ('gsel.json', 490): 'In dieser ersten',
         ('gsel.json', 494): 'Die Fragmente', ('gsel.json', 513): 'Wir können von den Arabern', ('gsel.json', 515): 'An die Araber', ('gsel.json', 517): 'Die Hauptrevolution'}
MAXLEN = 480

def shorten(t):
    """Keep whole sentences up to MAXLEN; past that, cut at the last sentence end, else at a clause, with ' …'."""
    if len(t) <= MAXLEN: return t
    ends = [m.end() for m in re.finditer(r'[.!?](?=\s+[A-ZÄÖÜ„»(])', t[:MAXLEN])]
    ends = [e for e in ends if e >= 120]
    if ends: return t[:ends[-1]]
    cut = max(t.rfind(c, 0, MAXLEN) for c in (';', ':', ','))
    return t[:cut if cut > 150 else MAXLEN].rstrip(' ,;:-–—') + ' …'

# § labels the OCR got wrong: §82's text sits after its Zusatz; "§ 15" was read as "Su ."; Anmerkungen are not tracked in W7
SFIX = {('gsel.json', 253): ('82', ''), ('gsel4.json', 268): ('15', 'Anmerkung'), ('gsel4.json', 209): ('3', 'Anmerkung')}

# OCR misreadings that occur too often in the corpus for spell.py to treat as errors
WFIX = {'difFerenten': 'differenten', 'Oryktognosiey': 'Oryktognosie', 'seelenhafie': 'seelenhafte', 'Piaton': 'Platon',
        'Piatons': 'Platons', 'Sacfje': 'Sache', 'Thaies': 'Thales', 'Schulzisehe': 'Schulzesche', 'Sillograpb': 'Sillograph',
        'Malmonides': 'Maimonides', 'Zwekken': 'Zwecken', 'Partikularitaten': 'Partikularitäten', 'audi': 'auch', 'nnd': 'und',
        'Wahlende': 'Wählende', 'Secie': 'Seele'}

def tidy(t):
    t = t.replace('ent- Sprüngen', 'entsprungen')
    t = re.sub(r'\b(' + '|'.join(WFIX) + r')\b', lambda m: WFIX[m.group(1)], t)
    t = spell.fix(t)[0].strip()
    t = re.sub(r'\s+', ' ', t)
    t = t.replace("d.'h.", 'd. h.')
    t = re.sub(r'\*(?=[,.;:])', '', t)                        # footnote mark inside a sentence
    t = re.sub(r'(?<=[.!?])\s+[sS§]\s+(?=[A-ZÄÖÜ])', ' ', t)   # stray paragraph sign
    cuts = [m.start() for m in re.finditer(r'\s*\S*-?\s\*\s|"?\*\s+(?=[A-ZÄÖÜ])|\s*►|\s*\[zu §', t)]
    cuts = [c for c in cuts if c > 60]
    if cuts: t = t[:cuts[0]].rstrip(' ,;:-–—"') + ' …'
    # next subsection heading ("b) ...", "γ) ...", "II. ..."), also where the OCR made its full stop a comma
    m = re.search(r'(?:(?<=[.!?«»])|,)\s+(?:[a-zαβγδßy]{1,3}\)|[IVX]+\.|[A-D]\.|\d\.)\s+[A-ZÄÖÜ]', t)
    if m and m.start() > 60: t = t[:m.start()].rstrip(' ,;') + ('' if t[m.start() - 1] in '.!?«»' else '.')
    t = re.sub(r'\s+[a-z]\.$', '', t)                       # a dangling heading letter
    t = re.sub(r'\s+[-–]\s+\d\.\s+(?=[A-ZÄÖÜ])', ' ', t)      # "- 3. Es ist" inside a numbered paragraph
    if t and t[0].islower(): t = '… ' + t
    return re.sub(r'\s+[a-z]\.$', '', shorten(t))

def main():
    out = []
    for gf, kf in SOURCES:
        G = json.load(open(os.path.join(DATA, gf), encoding='utf-8'))
        for i in [int(x) for x in open(os.path.join(DATA, kf)).read().split()]:
            g = G[i]; t = g['t']
            if (gf, i) in START:
                k = t.find(START[gf, i]); assert k >= 0, (gf, i); t = t[k:]
            v = g['v']; s, z = SFIX.get((gf, i), (g['s'], g['z']))
            para = f", §{s}" + (f" {z}" if z else '') if s and v in (7, 8, 9, 10) else ''
            src = f"{DE_TITLE[v]}{para}, Werke {v}, S. {g['p']}"
            out.append({'nid': g['nid'], 'name': g['name'], 'key': f'de{v}', 'g': g['g'], 'en': tidy(t), 'src': src, 'de': '',
                        'de_src': '', 'texts': [DE_TITLE[v], para.lstrip(', ')], 'gsel': [gf, i], 'score': g['score']})
    with open(os.path.join(DATA, 'new3.jsonl'), 'w', encoding='utf-8') as f:
        for r in out: f.write(json.dumps(r, ensure_ascii=False) + '\n')
    print(len(out), 'German-only rows;', len({r['nid'] for r in out}), 'entries')

if __name__ == '__main__':
    main()
