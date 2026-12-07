"""Find further passages for every entry in the English translations of works it does not yet cite.
Head-term stems must occur (in the sentence or its neighbours); candidates are ranked by LaBSE similarity to the
entry's head and definition plus lexical weight. Writes work/cite/retr.jsonl."""
import json, math, os, re, sys, collections
import numpy as np
import snowballstemmer
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..')
DATA = os.environ.get('DOTTORE_CITE_DATA', os.path.join(HERE, '..', '..', 'work', 'cite'))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(ROOT, 'tools'))
import emb, entries
from common import vols_for
from docalign import TEXT_VOLS

ST = snowballstemmer.stemmer('english')
STOP = set('''the a an of and or in on to its it as such general generally is are be being by for with from into at
this that these those his her their our one two three first second third whole kind kinds form forms way ways stage
stages moment moments mode modes than which what as itself own other proper particular'''.split())
# texts from which new quotations may be drawn (keys of prep_en.TEXTS) and the work each belongs to
USE = {'phen': 3, 'prop': 4, 'sol': 5, 'enl': 8, 'nat': 9, 'mind': 10, 'right': 7, 'hist': 12, 'aes1': 13, 'aes2': 14,
       'rel1': 16, 'rel2': 16, 'rel3': 17, 'hb1': 18, 'hb2': 18, 'hb3': 19, 'esp': 1, 'poem': 1, 'waste': 2, 'diff': 2}
WORK = {'phen': 'phen', 'prop': 'prop', 'sol': 'sol', 'enl': 'enc', 'nat': 'enc', 'mind': 'enc', 'right': 'right',
        'hist': 'hist', 'aes1': 'aes', 'aes2': 'aes', 'rel1': 'rel', 'rel2': 'rel', 'rel3': 'rel', 'hb1': 'hp', 'hb2': 'hp',
        'hb3': 'hp', 'esp': 'early', 'poem': 'early', 'waste': 'jena', 'diff': 'jena'}

def stems(text):
    return [ST.stemWord(w) for w in re.findall(r"[a-z]+", text.lower()) if w not in STOP and len(w) > 2]

def cited_works(e):
    srcs = [l[2:] for l in (e.get('Citations') or '').split('\n') if l.startswith('— ')]
    w = set()
    for s in srcs:
        if 'Encyclop' in s or 'Berlin Phenomenology' in s: w.add('enc')
        if 'Phenomenology of Spirit' in s: w.add('phen')
        if 'Science of Logic' in s: w.add('sol')
        if 'Philosophy of Right' in s: w.add('right')
        if 'Aesthetics' in s: w.add('aes')
        if 'History of Philosophy' in s: w.add('hp')
        if 'Philosophy of Religion' in s: w.add('rel')
        if 'Philosophy of History' in s: w.add('hist')
    return w

def main(per_work=2, works_max=6):
    ES = [json.loads(l) for l in open(os.path.join(DATA, 'en_sents.jsonl'), encoding='utf-8')]
    EN = np.load(os.path.join(DATA, 'en_emb.npy')).astype(np.float32)
    ES = ES[:len(EN)]
    from editorial import hegel_mask
    hegel = hegel_mask(ES, list(USE))
    keep = np.array([s['k'] in USE and s['q'] >= 0.85 and 40 <= len(s['t']) <= 700 for s in ES]) & hegel
    toks = [set(stems(s['t'])) if keep[i] else set() for i, s in enumerate(ES)]
    inv = collections.defaultdict(list)
    for i, t in enumerate(toks):
        for w in t: inv[w].append(i)
    Ndoc = int(keep.sum()); idf = {w: math.log(Ndoc / (1 + len(v))) for w, v in inv.items()}
    N = entries.nodes(); ents = entries.load(); ids = sorted(ents)
    q = [f"{N[n]['name']}: {ents[n].get('Def') or ents[n].get('HGloss') or ''}"[:1200] for n in ids]
    Q = emb.embed(q); QH = emb.embed([N[n]['name'] for n in ids])
    out = open(os.path.join(DATA, 'retr.jsonl'), 'w', encoding='utf-8')
    for j, nid in enumerate(ids):
        e = ents[nid]; name = re.sub(r'\(.*?\)', '', N[nid]['name'])
        hs = [w for w in dict.fromkeys(stems(name)) if w in idf]
        cw = cited_works(e)
        if not hs: hs = []
        # sentences where the head terms occur (all of them for 1-2 terms, two-thirds for more), counting neighbours
        need = len(hs) if len(hs) <= 2 else math.ceil(len(hs) * 2 / 3)
        cnt = collections.Counter()
        for w in hs:
            hit = set()
            for i in inv.get(w, []):
                for d in (-1, 0, 1): hit.add(i + d)
            for i in hit: cnt[i] += 1
        cand = [i for i, c in cnt.items() if c >= need and 0 <= i < len(ES) and keep[i] and WORK[ES[i]['k']] not in cw]
        if not cand: out.write(json.dumps({'nid': nid, 'name': N[nid]['name'], 'terms': hs, 'picks': []}) + '\n'); continue
        cand = np.array(cand)
        sem = EN[cand] @ Q[j]; semh = EN[cand] @ QH[j]
        lex = np.array([sum(idf[w] for w in hs if w in toks[i]) / max(1e-6, sum(idf[w] for w in hs)) for i in cand])
        score = 0.6 * sem + 0.25 * semh + 0.15 * lex
        best = collections.defaultdict(list)
        for k in np.argsort(-score):
            i = int(cand[k]); wk = WORK[ES[i]['k']]
            if len(best[wk]) < per_work and all(abs(i - x['i']) > 6 for x in best[wk]):
                best[wk].append({'i': i, 'key': ES[i]['k'], 'score': round(float(score[k]), 3), 'sem': round(float(sem[k]), 3),
                                 'lex': round(float(lex[k]), 2), 't': ES[i]['t']})
        picks = sorted((x for v in best.values() for x in v), key=lambda x: -x['score'])
        works = []
        for x in picks:
            if WORK[x['key']] not in works: works.append(WORK[x['key']])
        picks = [x for x in picks if WORK[x['key']] in works[:works_max]]
        out.write(json.dumps({'nid': nid, 'name': N[nid]['name'], 'terms': hs, 'cited': sorted(cw), 'picks': picks}, ensure_ascii=False) + '\n')
    print('done')

if __name__ == '__main__':
    main()
