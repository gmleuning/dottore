"""Round 8 (and later rounds: ROUND=9 reads tcand9/ecand9/keep9/need9 and writes new9): per-entry targets (targets.json). Term-anchored candidates (tgen.py -> tcand8.jsonl, ids t#) and
English-anchored candidates (egen.py -> ecand8.jsonl, ids e#) kept in review (keep8.txt) -> new8.jsonl.
Picks are listed in order of preference and capped per entry at what the entry still needs."""
import json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); os.chdir(HERE); sys.path.insert(0, HERE)
DATA = os.environ.get('DOTTORE_CITE_DATA', os.path.join(HERE, '..', '..', 'work', 'cite'))
import spell, emb
import numpy as np
RD = os.environ.get('ROUND', '8')
from tgen import S, EN
from common import DE_TITLE
from assemble import TITLE, PART
from make_new4 import fix2
from make_new3 import tidy
import ast
def _const(f, names):
    t = ast.parse(open(f, encoding='utf-8').read())
    return [ast.literal_eval(n.value) for name in names for n in t.body if isinstance(n, ast.Assign) and n.targets[0].id == name]
REP7, CUT = _const(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'make_new7.py'), ['REP7', 'CUT'])
REP6, = _const(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'make_new6.py'), ['REP6'])

REP8 = [(' 9 1 ', ' '), ('self relating', 'self-relating'), ('obj ectively', 'objectively'), ('un essential', 'unessential'),
        ('irs imme� diacy', 'its immediacy'), ('fom1erly', 'formerly'), ('M agnetism', 'Magnetism'), ('i s magnet', 'is magnet'),
        ('s ea,', 'sea,'), ('p lace', 'place'), ('i dentity', 'identity'), ('fal ling', 'falling'), ('e ffort', 'effort'),
        ('subj ect', 'subject'), ('extemal', 'external'), ('j ust', 'just'), ('p articularized', 'particularized'), ('s lowly', 'slowly'),
        ('natur� al', 'natural'), ('self� centred', 'self-centred'), ('determined ness', 'determinedness'), ('sub late', 'sublate'),
        ('un differentiated', 'undifferentiated'), ('un truth', 'untruth'), ('self hood', 'selfhood'), ('pre supposed', 'presupposed'),
        ('mas s', 'mass'), ('obj ectively', 'objectively'), ('fimher detennitled', 'further determined'), ('die concept', 'the concept'),
        ('detenninacy', 'determinacy'), ('ala thinking', 'of thinking'), ('Piaton', 'Platon'), ('Thaies', 'Thales'), ('Audi ', 'Auch '),
        ('Hindnrchgehende', 'Hindurchgehende'), ('Insicbgehen', 'Insichgehen'), ('darchsichtig', 'durchsichtig'), ('Kaiischem', 'Kalischem'),
        ('vernrittelt', 'vermittelt'), ('ErgrifFenwerdens', 'Ergriffenwerdens'), ('Vernunfi', 'Vernunft'), ('Leih und', 'Leib und'),
        ('sieh ganz', 'sich ganz'), ('Reflexion-in-sieh', 'Reflexion-in-sich'), ('fist]', '[ist]'), ('leb, der', 'Ich, der'),
        ('Heraküt', 'Heraklit'), ('Leibniz*', 'Leibniz’'), ('ancilla fideiy', 'ancilla fidei,'), ('welter', 'weiter')]
NODE8 = set()
T = [json.loads(l) for l in open(os.path.join(DATA, f'tcand{RD}.jsonl'), encoding='utf-8')]
_ep = os.path.join(DATA, f'ecand{RD}.jsonl')
E = [json.loads(l) for l in open(_ep, encoding='utf-8')] if os.path.exists(_ep) else []   # round 10 had no English-anchored pass
need = json.load(open(os.path.join(DATA, f'need{RD}.json')))      # per entry: targets.json minus its count before round 8 (as tgen.py computed it)

def rep(s, pairs):
    for a, b in pairs: s = s.replace(a, b)
    return s

def trow(i):
    r = dict(T[i]); r['tcand' + RD] = i
    if r['de']:
        r['en'] = fix2(re.sub(r'\s+', ' ', rep(r['en'], REP6 + REP8))).strip()
        r['de'] = spell.fix(rep(r['de'], REP8))[0]
    else:
        r['en'] = tidy(rep(r['en'], REP8))
    return r

def erow(i):
    r = dict(E[i]); r['ecand' + RD] = i; en = r['en']
    for c in CUT:
        if en.startswith(c): en = en[len(c):]
    r['en'] = fix2(re.sub(r'\s+', ' ', rep(en, REP7 + REP8))).strip()
    if r['de']:
        j = r['a']; v = S[j]['v']
        spans = [(a, a + n) for a in range(j - 6, j + 7) for n in (0, 1) if 0 <= a and a + n < len(S) and S[a]['v'] == v == S[a + n]['v']]
        texts = [' '.join(S[x]['t'] for x in range(a, b + 1)) for a, b in spans]
        cos = emb.embed(texts) @ EN[r['es']]
        k = int(np.argmax(cos)); best = float(cos[k]) - 0.02 * (spans[k][1] - spans[k][0])
        if best >= 0.80 and i not in NODE8:
            a, b = spans[k]
            r['a'], r['b'], r['direct'] = a, b, round(best, 3)
            de = re.sub(r'^.{0,80}?(?:§\s*\S+|\$\d+|\bS \d+)\s+(?=[A-ZÄÖÜ])', '', texts[k])
            r['de'] = spell.fix(rep(de, REP8))[0]
            para, part = S[a]['s'], S[a]['z']
            dpara = f", §{para}" + (f" {part}" if part else '') if para and v in (7, 8, 9, 10) else ''
            pe = S[b]['p']
            r['de_src'] = f"{DE_TITLE[v]}{dpara}, Werke {v}, S. {S[a]['p']}{'–' + str(pe) if pe != S[a]['p'] else ''}"
        else:
            r['de'] = r['de_src'] = ''; r['direct'] = round(best, 3)
    if r['key'] in ('enl', 'nat', 'mind', 'right'):
        para = S[r['a']]['s'] if r['de'] else ''
        part = S[r['a']]['z'] if para else ''
        loc = f'§{para}' if para else ''
        r['src'] = TITLE[r['key']] + (f' {loc}' + (f', {PART[part]}' if part in PART else '') if loc else '') + r['src'][r['src'].index(' (tr.'):]
        r['texts'] = [r['texts'][0], loc]
    return r

if __name__ == '__main__':
    ids = open(os.path.join(DATA, f'keep{RD}.txt')).read().split()
    out, seen, cnt = [], set(), {}
    for x in ids:
        r = trow(int(x[1:])) if x[0] == 't' else erow(int(x[1:]))
        nid = r['nid']
        k = re.sub(r'[^a-zäöüß]', '', (r['en']).lower())[:50]
        kd = re.sub(r'[^a-zäöüß]', '', (r['de'] or '').lower())[:50]
        if k in seen or (kd and kd in seen): continue
        if cnt.get(nid, 0) >= need.get(nid, 99): continue
        seen.add(k); kd and seen.add(kd); cnt[nid] = cnt.get(nid, 0) + 1
        r['pick'] = x; out.append(r)
    with open(os.path.join(DATA, f'new{RD}.jsonl'), 'w', encoding='utf-8') as o:
        for r in out: o.write(json.dumps(r, ensure_ascii=False) + '\n')
    print(len(out), 'rows;', sum(bool(r['de']) for r in out), 'with a second language;', len(cnt), 'entries')
