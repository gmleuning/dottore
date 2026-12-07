"""New citations from retr.jsonl: English from the translation, German from the document alignment.
Writes work/cite/new.jsonl: one row per proposed citation."""
import json, os, re, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
DATA = os.environ.get('DOTTORE_CITE_DATA', os.path.join(HERE, '..', '..', 'work', 'cite'))
import emb
from align import S, E, best_span
from align2 import trim
from common import TRANSLATOR, EN_WORK, DE_TITLE
from retrieve import WORK

ES = [json.loads(l) for l in open(os.path.join(DATA, 'en_sents.jsonl'), encoding='utf-8')]
EN = np.load(os.path.join(DATA, 'en_emb.npy')).astype(np.float32)
MAPS = {}
def docmap(key):
    if key not in MAPS:
        m = np.load(os.path.join(DATA, f'docmap_{key}.npy'))
        MAPS[key] = dict(zip(m[0].tolist(), m[1].tolist()))
    return MAPS[key]

PART = {'Zusatz': 'Addition', 'Anmerkung': 'Remark'}
TITLE = {'phen': 'The Phenomenology of Spirit', 'prop': 'The Philosophical Propaedeutic', 'sol': 'The Science of Logic',
         'enl': 'Encyclopedia', 'nat': 'Encyclopedia', 'mind': 'Encyclopedia', 'right': 'The Philosophy of Right',
         'hist': 'The Philosophy of History', 'aes1': 'Aesthetics', 'aes2': 'Aesthetics',
         'rel1': 'Lectures on the Philosophy of Religion', 'rel2': 'Lectures on the Philosophy of Religion',
         'rel3': 'Lectures on the Philosophy of Religion', 'hb1': 'Lectures on the History of Philosophy 1825–6',
         'hb2': 'Lectures on the History of Philosophy 1825–6', 'hb3': 'Lectures on the History of Philosophy 1825–6',
         'diff': "The Difference Between Fichte's and Schelling's System of Philosophy", 'waste': 'Aphorisms from the Wastebook',
         'esp': 'The Earliest System-Programme of German Idealism', 'poem': 'Eleusis'}
TEXTS_TITLE = {'enl': 'The Encyclopaedia Logic', 'nat': 'The Philosophy of Nature', 'mind': 'The Philosophy of Mind',
               'hb1': 'Lectures on the History of Philosophy', 'hb2': 'Lectures on the History of Philosophy',
               'hb3': 'Lectures on the History of Philosophy'}

def english_span(i):
    """the sentence, plus the next when it is short"""
    k = ES[i]['k']; ii = [i]
    while len(' '.join(ES[x]['t'] for x in ii)) < 110 and ii[-1] + 1 < len(EN) and ES[ii[-1] + 1]['k'] == k \
            and ES[ii[-1] + 1]['q'] >= 0.85 and len(ES[ii[-1] + 1]['t']) < 350:
        ii.append(ii[-1] + 1)
    return ii

def german_for(key, ii):
    dm = docmap(key)
    js = [dm[i] for i in ii if i in dm]
    if not js: return None
    vol = S[js[0]]['v']
    idx = np.array([x for x in range(min(js) - 4, max(js) + 5) if 0 <= x < len(S) and S[x]['v'] == vol])
    a, b, f = best_span(EN[ii] @ E[idx].T, len(ii))
    return int(idx[a]), int(idx[b])

def main(max_new=99, min_score=0.0, out_name='cand_new.jsonl', do_trim=False):
    R = [json.loads(l) for l in open(os.path.join(DATA, 'retr.jsonl'), encoding='utf-8')]
    rows = []
    for r in R:
        n = 0; used = set()
        for p in r['picks']:
            if n >= max_new: break
            if p['score'] < min_score: continue
            key = p['key']; ii = english_span(p['i'])
            en = ' '.join(ES[i]['t'] for i in ii)
            g = german_for(key, ii)
            if not g: continue
            a, b = g; de = ' '.join(S[x]['t'] for x in range(a, b + 1))
            v_en, v_de = emb.embed([en, de[:1500]])
            sc = float(v_de @ v_en); de_t = de
            if do_trim:
                import trim2
                de_t, sc2 = trim2.trim(en, de, v_en); sc = max(sc, sc2)
            v, page, para, part = S[a]['v'], S[a]['p'], S[a]['s'], S[a]['z']
            if key in ('phen',): para = ES[ii[0]]['n'] or ''
            elif key in ('enl', 'nat', 'mind', 'right', 'prop'): para = para or ES[ii[0]]['n'] or ''
            else: para = ''
            sign = '¶' if key == 'phen' else '§'
            loc = f"{sign}{para}" if para else f"Werke {v}, p. {page}"
            src = TITLE[key] + (f" {sign}{para}" + (f", {PART[part]}" if part in PART and key != 'phen' else '') if para else '')
            tr_name = TRANSLATOR[key]
            src += f" (tr. {tr_name})" if key != 'hist' else ' (tr. placeholder, after Sibree)'
            pend = S[b]['p']
            dsrc = f"{DE_TITLE[v]}{', §' + para if para and key != 'phen' else ''}, Werke {v}, S. {page}{'–' + str(pend) if pend != page else ''}"
            rows.append({'a': a, 'b': b, 'nid': r['nid'], 'name': r['name'], 'key': key, 'en_i': ii, 'en': en, 'src': src,
                         'de': de_t, 'de_src': dsrc, 'score': round(sc, 3), 'rscore': p['score'], 'sem': p['sem'],
                         'texts': [TEXTS_TITLE.get(key, TITLE[key]), loc], 'placeholder': key == 'hist'})
            used.add(WORK[key]); n += 1
    with open(os.path.join(DATA, out_name), 'w', encoding='utf-8') as o:
        for x in rows: o.write(json.dumps(x, ensure_ascii=False) + '\n')
    sc = np.array([x['score'] for x in rows])
    print(len(rows), 'new citations for', len({x['nid'] for x in rows}), 'entries; align quantiles', np.quantile(sc, [.1, .25, .5]).round(3))

if __name__ == '__main__':
    main()
