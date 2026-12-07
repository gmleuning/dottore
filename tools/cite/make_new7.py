"""Round 7: English-anchored candidates (egen.py -> ecand.jsonl) kept in review (keep7.txt) -> new7.jsonl."""
import json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); os.chdir(HERE); sys.path.insert(0, HERE)
DATA = os.environ.get('DOTTORE_CITE_DATA', os.path.join(HERE, '..', '..', 'work', 'cite'))
import spell, emb
import numpy as np
from tgen import S, DE, ES, EN
from common import DE_TITLE
from assemble import TITLE, PART
from make_new4 import fix2

CUT = ['Constitutional Law ', 'Poetic Diction ', 'General Character of Lyric ', 'The moments of becoming ', 'Combination of two measures ',
       'Absolute difference ', 'The solicitation of force ', 'The assertoric judgment ', 'The formal mechanical process ',
       'The Legislative Power ']
REP7 = [('obj ect', 'object'), ('opposition ally', 'oppositionally'), ('b ezogen', 'bezogen'), ('legislativepower', 'legislative power'),
        ('[Gerie/lt]', '[Gericht]'), ('rig!J.t', 'right'), ('[vorha7Idene1l]', '[vorhandenen]'), ('1lature', 'nature'),
        ('universalfomily', 'universal family'), ('difefrentiates', 'differentiates'), ('indifef rent', 'indifferent'), ('[{ziT sich]', '[an sich]'),
        ('in irs turn', 'in its turn'), (' ot it', ' of it'), ('a uthentic', 'authentic'), ('differentiated,d so', 'differentiated, so'),
        ('is th immediate', 'is the immediate'), ('property.!', 'property.'), (' sub late', ' sublate'), ('p arts', 'parts'), ('sens e', 'sense'),
        ('eclipti c', 'ecliptic'), ('de terminate', 'determinate'), ('un mediated', 'unmediated'), ('un moved', 'unmoved'), ('pre suppose', 'presuppose'),
        ('connected ness', 'connectedness'), ('un separated', 'unseparated'), ('un conditioned', 'unconditioned'), ('de spot', 'despot'),
        ('determined ly', 'determinately'), ('un clouded', 'unclouded'), ('ﬁ', 'fi'), ('conscious1less', 'consciousness'), ('ﬂ', 'fl'), ('self knowing', 'self-knowing'), ('being in itself', 'being-in-itself')]
NODE = {46, 493}           # German found nearby is not the passage
R = [json.loads(l) for l in open('ecand.jsonl', encoding='utf-8')]
keep = sorted({int(x) for x in open('keep7.txt').read().split()})
out = []
for i in keep:
    r = dict(R[i]); r['ecand'] = i; en = r['en']
    for c in CUT:
        if en.startswith(c): en = en[len(c):]
    for a, b in REP7: en = en.replace(a, b)
    r['en'] = fix2(re.sub(r'\s+', ' ', en)).strip()
    if r['de']:                 # re-find the German near the aligned sentence; keep it only on close agreement
        j = r['a']; v = S[j]['v']
        spans = [(a, a + n) for a in range(j - 6, j + 7) for n in (0, 1) if 0 <= a and a + n < len(S) and S[a]['v'] == v == S[a + n]['v']]
        texts = [' '.join(S[x]['t'] for x in range(a, b + 1)) for a, b in spans]
        cos = emb.embed(texts) @ EN[r['es']]
        k = int(np.argmax(cos)); best = float(cos[k]) - 0.02 * (spans[k][1] - spans[k][0])
        if best >= 0.80 and i not in NODE:
            a, b = spans[k]
            r['a'], r['b'], r['direct'] = a, b, round(best, 3)
            de = re.sub(r'^.{0,80}?(?:§\s*\S+|\$\d+|\bS \d+)\s+(?=[A-ZÄÖÜ])', '', texts[k])
            r['de'] = spell.fix(de)[0]
            para, part = S[a]['s'], S[a]['z']
            dpara = f", §{para}" + (f" {part}" if part else '') if para and v in (7, 8, 9, 10) else ''
            pe = S[b]['p']
            r['de_src'] = f"{DE_TITLE[v]}{dpara}, Werke {v}, S. {S[a]['p']}{'–' + str(pe) if pe != S[a]['p'] else ''}"
        else:
            r['de'] = r['de_src'] = ''; r['direct'] = round(best, 3)
    if r['key'] in ('enl', 'nat', 'mind', 'right'):   # § from the German, never from the English sentence index
        para = S[r['a']]['s'] if r['de'] else ''
        part = S[r['a']]['z'] if para else ''
        loc = f'§{para}' if para else ''
        r['src'] = TITLE[r['key']] + (f' {loc}' + (f', {PART[part]}' if part in PART else '') if loc else '') + r['src'][r['src'].index(' (tr.'):]
        r['texts'] = [r['texts'][0], loc]
    out.append(r)
with open('new7.jsonl', 'w', encoding='utf-8') as o:
    for r in out: o.write(json.dumps(r, ensure_ascii=False) + '\n')
print(len(out), 'rows;', sum(bool(r['de']) for r in out), 'with German;', len({r['nid'] for r in out}), 'entries')
