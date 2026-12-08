"""Term-anchored candidates: Werke sentences in which the entry's German head (its G field) stands as the subject of a
statement ("Das Dasein ist ..."), ranked with the entry's meaning (LaBSE cosine to its name, gloss and definition).

Where a modern translation is aligned to the sentence (document alignment, then a direct cosine check), the row carries
the English with the German; otherwise the German stands alone. Fills each entry towards FILL quotations, from volumes
it does not cite yet where possible. Writes tcand.jsonl for review.
"""
import json, os, re, sys, collections
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', '..', 'tools'))
DATA = os.environ.get('DOTTORE_CITE_DATA', os.path.join(HERE, '..', '..', 'work', 'cite'))
import entries, emb
from common import DE_TITLE, TRANSLATOR, MODERN
from assemble import TITLE, TEXTS_TITLE, PART, english_span

FILL = int(os.environ.get('FILL', 4)); MULT = int(os.environ.get('MULT', 1))
EXTRA = int(os.environ.get('EXTRA', 3))     # offered beyond the need, so that review can choose
S = [json.loads(l) for l in open(os.path.join(DATA, 'de_sents.jsonl'), encoding='utf-8')]
DE = np.load(os.path.join(DATA, 'de_emb.npy')).astype(np.float32)
ES = [json.loads(l) for l in open(os.path.join(DATA, 'en_sents.jsonl'), encoding='utf-8')]
EN = np.load(os.path.join(DATA, 'en_emb.npy')).astype(np.float32)
COPULA = re.compile(r'\b(?:ist|sind|heißt|heißen|besteht|bestehen|enthält|macht|bestimmt sich|zeigt sich|wird|werden|war|hat)\b')
ART = {'der', 'die', 'das', 'des', 'dem', 'den', 'ein', 'eine'}
GENERIC = {'Allgemeiner', 'Allgemeine', 'Charakter', 'Verhältnis', 'Form', 'Formen', 'Arten', 'Art', 'Seite', 'Seiten', 'Momente',
           'Bestimmungen', 'Unterschied', 'Entwicklung', 'Gestalt', 'Prinzip', 'Teil', 'Begriff', 'Stufe', 'Weise'}

def tok_re(w, last):
    w = w.replace('ss', '(?:ss|ß)') if 'ss' in w else w
    if w[0].isupper():
        return w + (r'(?:e?s|e?n|e|er|ern)?' if last else r'(?:e?s|e?n|e|er)?')
    stem = re.sub(r'(?:es|en|er|em|e)$', '', w)
    return stem + r'(?:e|en|er|es|em)?'

def patterns(g):
    """the head as a phrase; for a long title, also its most specific noun"""
    g = re.sub(r'\(.*?\)', '', g).strip()
    if not g or re.search(r'[–—/]', g): return []
    ws = [w for w in re.split(r'\s+', g) if w]
    if ws and ws[0].lower() in ART: ws = ws[1:]
    if not ws: return []
    pats = [(r'\b' + r'\s+'.join(tok_re(w, i == len(ws) - 1) for i, w in enumerate(ws)) + r'\b', 'phrase')]
    if len(ws) > 2:
        nouns = [w for w in ws if w[0].isupper() and w not in GENERIC and w.lower() not in ART and len(w) > 4]
        if nouns: pats.append((r'\b' + tok_re(max(nouns, key=len), True) + r'\b', 'noun'))
    return [(re.compile(p), kind) for p, kind in pats]

def ok_sentence(t):
    return 60 <= len(t) <= 450 and t[0].isupper() and not re.search(r'\d{2,}|\s\d+\s|[|]|S \d', t) \
        and re.search(r'[.!?«»]$', t) and t.count('»') == t.count('«')

def main():
    ENT = entries.load()
    # German already cited, or already offered (any round): not offered again
    used = set()
    for f in ('align5.jsonl', 'new.jsonl', 'new2.jsonl', 'new4.jsonl', 'cand_new.jsonl', 'new6.jsonl', 'new7.jsonl', 'tcand.jsonl', 'tcand8.jsonl', 'ecand8.jsonl', 'new8.jsonl', 'tcand9.jsonl', 'ecand9.jsonl'):
        p = os.path.join(DATA, f)
        if os.path.exists(p):
            for l in open(p, encoding='utf-8'):
                r = json.loads(l)
                if 'a' in r: used.update(range(r['a'] - 1, r['b'] + 2))
    for f in ('gsel.json', 'gsel4.json'):
        used.update(x['i'] for x in json.load(open(os.path.join(DATA, f), encoding='utf-8')))
    # best modern English sentence aligned to each German one
    best = {}
    for key in MODERN:
        p = os.path.join(DATA, f'docmap_{key}.npy')
        if key in ('esp', 'poem') or not os.path.exists(p): continue
        m = np.load(p); s = np.load(os.path.join(DATA, f'docsim_{key}.npy'))
        for es, de, sim in zip(m[0].tolist(), m[1].tolist(), s.tolist()):
            if sim >= 0.68 and sim > best.get(de, (None, None, 0))[2]: best[de] = (key, es, sim)
    # how many quotations each entry has, and which volumes it cites
    have = {}; vols = collections.defaultdict(set)
    for nid, e in ENT.items():
        c = e.get('Citations', '')
        have[nid] = sum(1 for l in c.split('\n') if l.strip() and not l.startswith(('— ', 'DE: ')))
        vols[nid].update(int(v) for v in re.findall(r'Werke (\d+)', c))
    TG = os.environ.get('TARGETS')                      # per-entry targets (targets.json); all earlier rounds are in the entries
    tgt = json.load(open(os.path.join(DATA, TG))) if TG else {n: FILL for n in have}
    need = {nid: tgt[nid] - n for nid, n in have.items() if n < tgt.get(nid, 0)}
    print(len(need), 'entries below', FILL, '; quotations needed', sum(need.values()))
    Q = emb.embed([f"{e.get('G', '')}: {ENT[nid].get('HGloss') or e.get('Gloss', '')} {e.get('Def', '')}"[:1000]
                   for nid, e in ((n, ENT[n]) for n in need)])
    Q = dict(zip(need, Q))
    texts = [x['t'] for x in S]
    BIG = '\n'.join(texts); starts = np.cumsum([0] + [len(t) + 1 for t in texts[:-1]])
    def hits(pat):
        js = sorted({int(np.searchsorted(starts, m.start(), 'right')) - 1 for m in pat.finditer(BIG)})
        return js
    rows = []
    for nid in need:
        pats = patterns(ENT[nid].get('G', ''))
        cands = []
        for pat, kind in pats:
            for j in hits(pat):
                t = texts[j]
                if j in used: continue
                m = pat.search(t)
                if not m or not ok_sentence(t): continue
                cos = float(DE[j] @ Q[nid])
                subj = m.start() <= 25 and bool(COPULA.search(t[m.end():m.end() + 60]))
                sc = cos + 0.12 * subj + 0.04 * min(len(pat.findall(t)) - 1, 2) - (0.06 if kind == 'noun' else 0)
                if (kind == 'phrase' and cos >= 0.40 and (subj or cos >= 0.52 and not os.environ.get('SUBJ_ONLY'))) or (kind == 'noun' and subj and cos >= 0.62 and not os.environ.get('SUBJ_ONLY')):
                    cands.append((sc, j, kind, subj, cos))
            if len(cands) >= 12: break
        cands.sort(reverse=True)
        picked, vs = [], set(vols[nid])
        for sc, j, kind, subj, cos in cands:            # new volumes first, then any
            if len(picked) >= need[nid] * MULT + EXTRA: break
            if S[j]['v'] not in vs: picked.append((sc, j, kind, subj, cos)); vs.add(S[j]['v'])
        for c in cands:
            if len(picked) >= need[nid] * MULT + EXTRA: break
            if c not in picked and all(abs(c[1] - p[1]) > 3 for p in picked): picked.append(c)
        for sc, j, kind, subj, cos in picked:
            used.update(range(j - 1, j + 2))
            v, page, para, part = S[j]['v'], S[j]['p'], S[j]['s'], S[j]['z']
            de = re.sub(r'^.{0,80}?(?:§\s*\S+|\$\d+|\bS \d+)\s+(?=[A-ZÄÖÜ])', '', S[j]['t']); row = {'nid': nid, 'name': ENT[nid].get('G', ''), 'a': j, 'b': j, 'tscore': round(sc, 3), 'cos': round(cos, 3),
                                   'kind': kind, 'subj': subj}
            al = best.get(j)
            en_ok = False
            if al:
                key, es, sim = al; ii = english_span(es); en = ' '.join(ES[i]['t'] for i in ii)
                direct = float(EN[ii].mean(0) @ DE[j]) if len(ii) > 1 else float(EN[es] @ DE[j])
                if direct >= 0.72 and 50 <= len(en) <= 600 and en[0].isupper() and key not in ('hist', 'hp1', 'hp2', 'hp3'):
                    en_ok = True
                    p_en = para if key in ('enl', 'nat', 'mind', 'right', 'prop') else (ES[ii[0]]['n'] or '' if key == 'phen' else '')
                    if key in ('enl', 'nat', 'mind', 'right', 'prop'): p_en = para or ES[ii[0]]['n'] or ''
                    sign = '¶' if key == 'phen' else '§'
                    src = TITLE[key] + (f" {sign}{p_en}" + (f", {PART[part]}" if part in PART and key != 'phen' else '') if p_en else '')
                    src += f" (tr. {TRANSLATOR[key]})"
                    dpara = f", §{para}" + (f" {part}" if part else '') if para and v in (7, 8, 9, 10) else ''
                    row.update(key=key, en_i=ii, en=en, src=src, de=de, de_src=f"{DE_TITLE[v]}{dpara}, Werke {v}, S. {page}",
                               direct=round(direct, 3), texts=[TEXTS_TITLE.get(key, TITLE[key]), f"{sign}{p_en}" if p_en else ''])
            if not en_ok:
                dpara = f", §{para}" + (f" {part}" if part else '') if para and v in (7, 8, 9, 10) else ''
                row.update(key=f'de{v}', en=de, src=f"{DE_TITLE[v]}{dpara}, Werke {v}, S. {page}", de='', de_src='',
                           texts=[DE_TITLE[v], dpara.lstrip(', ')])
            rows.append(row)
    with open(os.path.join(DATA, os.environ.get('OUT', 'tcand.jsonl')), 'w', encoding='utf-8') as o:
        for r in rows: o.write(json.dumps(r, ensure_ascii=False) + '\n')
    print(len(rows), 'candidates for', len({r['nid'] for r in rows}), 'entries;', sum(bool(r['de']) for r in rows), 'with English',
          collections.Counter(r['kind'] for r in rows), 'subject', sum(r['subj'] for r in rows))

if __name__ == '__main__':
    main()
