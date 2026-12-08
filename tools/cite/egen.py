"""English-anchored candidates: sentences of the modern translations in which the entry's English name stands as the
subject of a statement ("Becoming is ..."), ranked with the entry's meaning. The German comes from the document
alignment when it agrees (direct cosine); otherwise the English stands alone. Writes ecand.jsonl for review."""
import json, os, re, sys, csv, collections
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', '..', 'tools'))
DATA = os.environ.get('DOTTORE_CITE_DATA', os.path.join(HERE, '..', '..', 'work', 'cite'))
import entries, emb
from common import DE_TITLE, TRANSLATOR, MODERN
from assemble import TITLE, TEXTS_TITLE, PART
from tgen import S, DE, ES, EN
FILL = int(os.environ.get('FILL', 6)); EXTRA = int(os.environ.get('EXTRA', 2)); MULT = int(os.environ.get('MULT', 1))
COP = re.compile(r"\b(?:is|are|was|were|consists|contains|has|becomes|means|constitutes|exists|proves|appears)\b")
ART = r"(?:(?:The|This|Thus|Hence|Now|But|And|So|For|In|Such|A|An|Its|Their|Our|True|Genuine|Real)[ ,]+(?:the |this |a |an )?)*"

def norm(t): return re.sub(r'\W+', '', t.lower())[:60]

def pattern(name):
    n = re.sub(r'\(.*?\)|\[.*?\]', '', name).strip()
    n = re.sub(r'^(?:The|A|An)\s+', '', n)
    if not n or len(n) < 4 or re.search(r'[–—/:;,]| and | or | as | of the ', n): return None
    ws = n.split()
    if len(ws) > 4: return None
    last = re.escape(ws[-1]) + r'(?:s|es)?'
    body = r'\s+'.join([re.escape(w) for w in ws[:-1]] + [last])
    return re.compile(r'^' + ART + r'(' + body + r')\b', re.I)

def ok(t):
    return 60 <= len(t) <= 450 and t[0].isupper() and re.search(r'[.!?"”’]$', t) and not re.search(r'\d{2,}|�|\s[a-z]\s[a-z]\s', t)

def main():
    ENT = entries.load()
    names = {r['node_id']: r['name'] for r in csv.DictReader(open(os.path.join(HERE, '..', '..', 'data', 'hegel_nodes.csv'), encoding='utf-8-sig'))}
    have = {}; seen = set()
    for nid, e in ENT.items():
        c = e.get('Citations', '')
        qs = [l for l in c.split('\n') if l.strip() and not l.startswith(('— ', 'DE: '))]
        have[nid] = len(qs); seen.update(norm(q) for q in qs)
    for f in ('new2.jsonl', 'new3.jsonl', 'new4.jsonl', 'new6.jsonl', 'new7.jsonl', 'tcand.jsonl', 'ecand.jsonl', 'tcand8.jsonl', 'ecand8.jsonl', 'new8.jsonl', 'tcand9.jsonl', 'ecand9.jsonl'):
        p = os.path.join(DATA, f)
        if os.path.exists(p): seen.update(norm(json.loads(l)['en']) for l in open(p, encoding='utf-8'))
    TG = os.environ.get('TARGETS')                      # per-entry targets; earlier rounds are in the entries already
    tgt = json.load(open(os.path.join(DATA, TG))) if TG else {n: FILL for n in ENT}
    for f in os.environ.get('PENDING', '').split():     # quotations picked in this round but not yet applied
        for l in open(os.path.join(DATA, f), encoding='utf-8'): r = json.loads(l); have[r['nid']] = have.get(r['nid'], 0) + 1
    need = {n: tgt[n] - have.get(n, 0) for n in ENT if have.get(n, 0) < tgt.get(n, 0)}
    print(len(need), 'entries below', FILL, '; wanted', sum(need.values()))
    rev = {}
    for key in MODERN:
        p = os.path.join(DATA, f'docmap_{key}.npy')
        if key in ('esp', 'poem') or not os.path.exists(p): continue
        m = np.load(p); s = np.load(os.path.join(DATA, f'docsim_{key}.npy'))
        for es, de, sim in zip(m[0].tolist(), m[1].tolist(), s.tolist()):
            if sim >= 0.68: rev[es] = (de, sim)
    idx = [i for i, x in enumerate(ES) if x['k'] in MODERN and x['k'] not in ('esp', 'poem') and ok(x['t'])]
    print(len(idx), 'English sentences usable')
    nids = [n for n in need if pattern(names.get(n, ''))]
    Q = dict(zip(nids, emb.embed([f"{names[n]} ({ENT[n].get('G', '')}): {ENT[n].get('HGloss') or ENT[n].get('Gloss', '')} {ENT[n].get('Def', '')}"[:1000] for n in nids])))
    rows = []; used = set()
    for nid in nids:
        pat = pattern(names[nid]); cands = []
        for i in idx:
            t = ES[i]['t']; mm = pat.match(t)
            if not mm or not COP.search(t[mm.end():mm.end() + 40]) or norm(t) in seen or i in used: continue
            cos = float(EN[i] @ Q[nid])
            if cos >= 0.45: cands.append((cos, i))
        cands.sort(reverse=True); picked = []
        for cos, i in cands:
            if len(picked) >= need[nid] * MULT + EXTRA: break
            if all(abs(i - j) > 3 for _, j in picked): picked.append((cos, i))
        for cos, i in picked:
            used.add(i); x = ES[i]; key = x['k']; en = x['t']
            pn = x['n'] or ''
            sign = '¶' if key == 'phen' else '§'
            loc = f'{sign}{pn}' if pn and key in ('phen', 'enl', 'nat', 'mind', 'right', 'prop') else ''
            src = TITLE[key] + (f' {loc}' if loc else '') + f' (tr. {TRANSLATOR[key]})'
            row = {'nid': nid, 'name': names[nid], 'G': ENT[nid].get('G', ''), 'es': i, 'cos': round(cos, 3), 'key': key, 'en': en,
                   'src': src, 'de': '', 'de_src': '', 'texts': [TEXTS_TITLE.get(key, TITLE[key]), loc]}
            if i in rev:
                j, sim = rev[i]; direct = float(EN[i] @ DE[j])
                if direct >= 0.70:
                    v = S[j]['v']; para, part = S[j]['s'], S[j]['z']
                    dpara = f", §{para}" + (f" {part}" if part else '') if para and v in (7, 8, 9, 10) else ''
                    row.update(de=S[j]['t'], de_src=f"{DE_TITLE[v]}{dpara}, Werke {v}, S. {S[j]['p']}", direct=round(direct, 3), a=j, b=j)
            rows.append(row)
    with open(os.path.join(DATA, os.environ.get('OUT', 'ecand.jsonl')), 'w', encoding='utf-8') as o:
        for r in rows: o.write(json.dumps(r, ensure_ascii=False) + '\n')
    print(len(rows), 'candidates for', len({r['nid'] for r in rows}), 'entries;', sum(bool(r['de']) for r in rows), 'with German')

if __name__ == '__main__':
    main()
