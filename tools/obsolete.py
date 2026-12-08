"""Re-judge the obsolete mark (†) on English words against today's usage, by Wiktionary's sense labels
(the kaikki.org extract; filter it to Dottore's words with work/obs/filt.py first -> work/obs/wikt_en.jsonl).

The dagger in the source text (Roget 1911, Gutenberg #10681) merges three different marks: Roget's own 1911 dagger,
MICRA's 1991 '|!' and its spell-checker flag '[obs3]' (which is how Allah, Brahma or titbit came to be 'obsolete').
None is kept as such. Here a word is obsolete when it is so today:
  - every sense Wiktionary gives it is labelled obsolete or archaic ('dated' still counts as current);
  - or it is current in some senses but the sense meant here (matched against the other words of its line) is one
    labelled obsolete or archaic;
  - a phrase Wiktionary lacks is obsolete when one of its words is.
Usage: python tools/obsolete.py [--apply]   (writes work/obs/review.tsv either way)"""
import glob, json, os, re, sys, collections
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OBS = os.path.join(ROOT, 'work', 'obs')
sys.path.insert(0, os.path.join(ROOT, 'work', 'cite'))
OLD = {'obsolete', 'archaic'}
SECS = ('N', 'V', 'Adj', 'Adv')
STOP = set('a an the of to in on at by for with and or as be is it its his her their one oneself no not all out up off '
           'from into upon over under than that this so do make get have give take go come put set'.split())

def load_wikt():
    W = collections.defaultdict(list)
    for l in open(os.path.join(OBS, 'wikt_en.jsonl'), encoding='utf-8'):
        d = json.loads(l); W[d['word']].append(d)
    return W

def tags(s): return set(s['tags']) | {t.lower() for t in s['raw']}

def senses(W, w):
    ds = W.get(w) or (W.get(w.lower()) if w != w.lower() else None) or (W.get(w[:1].upper() + w[1:]) if w[:1].islower() else None)
    if not ds: return None
    own = [s for d in ds for s in d['senses'] if not s['formof'] and s['g']]
    if own: return own
    alt = [s for d in ds for s in d['senses'] if s['formof']]
    return [{'tags': sorted(set().union(*map(tags, alt))) if alt else [], 'raw': [], 'g': (alt[0]['g'] if alt else ''), 'formof': True}]

def core(item):
    w = item.replace('†', '')
    w = re.sub(r'\s*\[[^\]]*\]', '', w); w = re.sub(r'\s*&c.*$', '', w); w = re.sub(r'\s+H\d{4}\b', '', w)
    return w.strip(' ;.')

def main():
    W = load_wikt()
    occ = []                      # (file, line no, item index, item, core, line words)
    for f in sorted(glob.glob(os.path.join(ROOT, 'entries', '*.txt'))):
        sec = None
        for i, l in enumerate(open(f, encoding='utf-8').read().split('\n')):
            if l and not l.startswith(' ') and ':' in l: sec = l.split(':')[0]
            if sec in SECS and l.startswith('  '):
                items = l.strip().split(', ')
                for j, it in enumerate(items):
                    c = core(it)
                    if c: occ.append((f, i, j, it, c, [core(x) for x in items]))
    # whole-word status
    def word_status(c):
        ss = senses(W, c)
        if ss is None: return 'absent', None
        old = [s for s in ss if tags(s) & OLD]
        if len(old) == len(ss): return 'old', ss
        return ('mixed' if old else 'current'), ss
    st = {}
    for o in occ:
        if o[4] not in st: st[o[4]] = word_status(o[4])
    def tok_status(c):
        toks = [t for t in re.findall(r"[A-Za-z][A-Za-z'-]*", c) if t.lower() not in STOP and len(t) > 2]
        old = []
        for t in toks:
            s, ss = st.get(t) or word_status(t)
            if s == 'old': old.append(t)
        return old
    # sense matching for words current in some senses and obsolete in others
    import emb, numpy as np
    mixed = [k for k, o in enumerate(occ) if st[o[4]][0] == 'mixed']
    ctx = [f"{occ[k][4]}: {', '.join(x for x in occ[k][5] if x != occ[k][4])[:300]}" for k in mixed]
    sense_txt = sorted({f"{occ[k][4]}: {s['g']}" for k in mixed for s in st[occ[k][4]][1]})
    E = dict(zip(sense_txt, emb.embed(sense_txt))) if sense_txt else {}
    C = emb.embed(ctx) if ctx else []
    decide = {}
    for n, k in enumerate(mixed):
        w = occ[k][4]; best_old = best_cur = -1; g_old = g_cur = ''
        for s in st[w][1]:
            c = float(E[f"{w}: {s['g']}"] @ C[n])
            if tags(s) & OLD:
                if c > best_old: best_old, g_old = c, s['g']
            elif c > best_cur: best_cur, g_cur = c, s['g']
        decide[k] = (best_old - best_cur >= 0.04, round(best_old, 3), round(best_cur, 3), g_old, g_cur)
    rows = []; newmark = {}
    for k, (f, i, j, it, c, _) in enumerate(occ):
        had = '†' in it; s = st[c][0]
        if s == 'old': mark, why = True, 'every sense obsolete/archaic: ' + '; '.join(x['g'] for x in st[c][1])[:160]
        elif s == 'current': mark, why = False, 'current'
        elif s == 'mixed':
            m, bo, bc, go, gc = decide[k]
            mark, why = m, f"sense here {'old' if m else 'current'} ({bo} vs {bc}): {go if m else gc}"[:200]
        else:
            old = tok_status(c); mark, why = bool(old), ('contains ' + ', '.join(old)) if old else 'not in Wiktionary; no obsolete word in it'
        newmark[(f, i, j)] = mark
        if mark != had: rows.append(('add' if mark else 'remove', s, c, os.path.basename(f)[:5], why))
    with open(os.path.join(OBS, 'review.tsv'), 'w', encoding='utf-8') as o:
        o.write('change\tstatus\tword\tentry\twhy\n')
        for r in sorted(rows, key=lambda r: (r[0], r[1], r[2].lower())): o.write('\t'.join(r) + '\n')
    cnt = collections.Counter((r[0], r[1]) for r in rows)
    print(len(occ), 'occurrences;', sum(newmark.values()), 'obsolete after review (was', sum('†' in o[3] for o in occ), ')'); print(dict(cnt))
    if '--apply' in sys.argv:
        by = collections.defaultdict(dict)
        for (f, i, j), m in newmark.items(): by[f].setdefault(i, {})[j] = m
        for f, lines in by.items():
            L = open(f, encoding='utf-8').read().split('\n')
            for i, js in lines.items():
                ind = L[i][:len(L[i]) - len(L[i].lstrip())]; items = L[i].strip().split(', ')
                for j, m in js.items():
                    it = items[j].replace('†', ''); c = core(it)
                    items[j] = it.replace(c, c + '†', 1) if m else it
                L[i] = ind + ', '.join(items)
            open(f, 'w', encoding='utf-8').write('\n'.join(L))
        print('applied')

if __name__ == '__main__':
    main()
