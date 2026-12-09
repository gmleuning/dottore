"""Re-judge the obsolete mark (†) on English words against today's usage.

The dagger in the source text (Roget 1911, Gutenberg #10681) merges three different marks: Roget's own dagger for
words obsolete in 1911, MICRA's 1991 '|!' and its spell-checker flag '[obs3]' (which is how Allah, Brahma or titbit
came to be 'obsolete' while Jahweh was not). The tag [Obs.] has the same origin. None is kept as such; today is the bar.

A word is marked (†, obsolete or archaic: the two are treated as one set) when
  - Wiktionary (the kaikki.org extract) labels every sense it has in this part of speech 'obsolete' or 'archaic', and it
    is not common today (wordfreq Zipf below 4; above that the label usually leaked from a nested sense); or
  - it was marked before and the sense meant here, matched against the other words of its line, is one so labelled; or
  - Wiktionary gives it no such label, it was marked before, and it has no measurable frequency in modern English.
'Dated' words are current. Inflected forms of current words are current. Hegel's own vocabulary (a noun or adjective
used four times or more in the modern translations, e.g. chemism, diremption) is never marked. A phrase Wiktionary lacks
is marked when one of its words is. CURRENT and OBSOLETE below are hand-checked overrides.

Inputs, in work/obs/: wikt_en.jsonl (the kaikki extract filtered to Dottore's words by filt.py) and
hegel_en_tokens.json (word counts of the modern translations). Needs `pip install wordfreq`.
Usage: python tools/obsolete.py [--apply]   (writes work/obs/review.tsv either way)"""
import glob, json, os, re, sys, collections
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OBS = os.path.join(ROOT, 'work', 'obs')
sys.path.insert(0, os.path.join(ROOT, 'work', 'cite'))
OLD = {'obsolete', 'archaic'}             # tags that make a sense not current
SECS = ('N', 'V', 'Adj', 'Adv', 'Slang', 'Inst')
# checked by hand: the extract labels these obsolete or archaic in every sense, but the label belongs to a nested
# sense (tags leak between senses); they are current
CURRENT = {'extenuate', 'adulterate', 'alight', 'anatomize', 'betroth', 'caucus', 'lucerne', 'scot-free',
           'venturesome', 'fiord', 'carnal knowledge', 'barmy'}
# checked by hand: archaic, but the extract lacks the word (Jahweh, now Yahweh) or lost its label (welkin)
OBSOLETE = {'Jahweh': 'archaic spelling of Yahweh', 'welkin': 'archaic or poetic: the sky'}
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
                items = re.split(r'(?:, |; )', l.strip())
                for j, it in enumerate(items):
                    c = core(it)
                    if c: occ.append((f, i, j, it, c, [core(x) for x in items], sec))
    from wordfreq import zipf_frequency
    HEG = {w for w, n in json.load(open(os.path.join(OBS, 'hegel_en_tokens.json'))).items() if n >= 4}   # Hegel's own terms (chemism, geognosy): nouns and adjectives only
    POS = {'N': {'noun', 'name', 'phrase', 'prep_phrase', 'proverb'}, 'V': {'verb', 'phrase'},
           'Adj': {'adj', 'phrase', 'prep_phrase'}, 'Adv': {'adv', 'phrase', 'prep_phrase'}}
    def lookup(c):
        return W.get(c) or (W.get(c.lower()) if c != c.lower() else None) or (W.get(c[:1].upper() + c[1:]) if c[:1].islower() else None)
    def zipfq(c): return zipf_frequency(c, 'en')
    def unused(c): return ' ' not in c and zipf_frequency(c, 'en') == 0
    def word_status(c, sec):
        if c.lower() in HEG and sec in ('N', 'Adj'): return 'hegel', None
        if c in CURRENT: return 'current', []
        if c in OBSOLETE: return 'old', [{'tags': ['archaic'], 'raw': [], 'g': OBSOLETE[c], 'formof': False}]
        ds = lookup(c)
        if not ds: return ('unused' if unused(c) else 'absent'), None
        inpos = [d for d in ds if d['pos'] in POS.get(sec, ())] or ds
        own = [s for d in inpos for s in d['senses'] if not s['formof'] and s['g']]
        form_cur = any(s['formof'] and not (tags(s) & OLD) for d in inpos for s in d['senses'])
        old = [s for s in own if tags(s) & OLD]
        cur = [s for s in own if not (tags(s) & OLD)]
        if not cur and not form_cur:
            if own: return 'old', own
            forms = [s for d in inpos for s in d['senses'] if s['formof']]
            return ('old' if any(tags(s) & OLD for s in forms) else 'unused' if unused(c) else 'current'), forms
        if old and cur: return 'mixed', own
        return 'current', own
    st = {}
    for o in occ:
        sec = o[6]
        if (o[4], sec) not in st: st[(o[4], sec)] = word_status(o[4], sec)
    def tok_old(c):
        toks = [t for t in re.findall(r"[A-Za-z][A-Za-z'-]*", c) if t.lower() not in STOP and len(t) > 2]
        if len(toks) <= 1 and ' ' not in c: return []
        return [t for t in toks if t[:1].islower() and t.lower() not in HEG and word_status(t, None)[0] == 'old']   # positive evidence only; not names
    import emb, numpy as np
    mixed = [k for k, o in enumerate(occ) if st[(o[4], o[6])][0] == 'mixed']
    ctx = [f"{occ[k][4]}: {', '.join(x for x in occ[k][5] if x != occ[k][4])[:300]}" for k in mixed]
    sense_txt = sorted({f"{occ[k][4]}: {s['g']}" for k in mixed for s in st[(occ[k][4], occ[k][6])][1]})
    E = dict(zip(sense_txt, emb.embed(sense_txt))) if sense_txt else {}
    C = emb.embed(ctx) if ctx else []
    decide = {}
    for n, k in enumerate(mixed):
        w = occ[k][4]; best_old = best_cur = -1; g_old = g_cur = ''
        for s in st[(w, occ[k][6])][1]:
            c = float(E[f"{w}: {s['g']}"] @ C[n])
            if tags(s) & OLD:
                if c > best_old: best_old, g_old = c, s['g']
            elif c > best_cur: best_cur, g_cur = c, s['g']
        decide[k] = (best_old >= 0.55 and best_old - best_cur >= 0.15, round(best_old, 3), round(best_cur, 3), g_old, g_cur)
    rows = []; newmark = {}
    for k, (f, i, j, it, c, _, sec) in enumerate(occ):
        had = '†' in it or '[Obs.]' in it; s, ss = st[(c, sec)]
        if s == 'old':                            # the extract's tags can leak between nested senses: add a mark only
            if had or zipfq(c) < 4: mark, why = True, 'obsolete or archaic in every sense: ' + '; '.join(x['g'] for x in ss)[:160]
            else: mark, why = False, 'labelled obsolete or archaic, but common today (frequency %.1f)' % zipfq(c)
        elif s == 'unused':                       # no label, no frequency: no modern evidence either way
            mark, why = had, 'no modern evidence (not in Wiktionary, no frequency): left as it was'
        elif s == 'hegel': mark, why = False, "in Hegel's vocabulary (modern translations)"
        elif s == 'current':
            if ' ' not in c and zipfq(c) == 0: mark, why = had, 'listed without label but no frequency: left as it was'
            else: mark, why = False, 'current'
        elif s == 'mixed':
            m, bo, bc, go, gc = decide[k]
            if m and not had: m = False                         # sense matching is too unreliable to add a mark on
            if not m and had and ' ' not in c and zipfq(c) == 0:  # no confident match: same rule as an unlabelled word
                m, gc = True, 'no confident sense match and no frequency: left as it was'
            mark, why = m, f"sense here {'old' if m else 'current'} ({bo} vs {bc}): {go if m else gc}"[:200]
        else:
            old = [t for t in tok_old(c) if zipfq(t) < 4]
            mark, why = (True, 'contains ' + ', '.join(old)) if old else (had, 'not in Wiktionary; no obsolete word in it: left as it was')
        newmark[(f, i, j)] = mark
        if mark != had: rows.append(('add' if mark else 'remove', s, c, os.path.basename(f)[:5], why))
    with open(os.path.join(OBS, 'review.tsv'), 'w', encoding='utf-8') as o:
        o.write('change\tstatus\tword\tentry\twhy\n')
        for r in sorted(rows, key=lambda r: (r[0], r[1], r[2].lower())): o.write('\t'.join(r) + '\n')
    cnt = collections.Counter((r[0], r[1]) for r in rows)
    print(len(occ), 'occurrences;', sum(newmark.values()), 'obsolete after review (was', sum('†' in o[3] or '[Obs.]' in o[3] for o in occ), ')'); print(dict(cnt))
    if '--apply' in sys.argv:
        by = collections.defaultdict(dict)
        for (f, i, j), m in newmark.items(): by[f].setdefault(i, {})[j] = m
        for f, lines in by.items():
            L = open(f, encoding='utf-8').read().split('\n')
            for i, js in lines.items():
                ind = L[i][:len(L[i]) - len(L[i].lstrip())]; parts = re.split(r'(, |; )', L[i].strip())
                items, seps = parts[0::2], parts[1::2]
                for j, m in js.items():
                    it = items[j].replace('†', '').replace(' [Obs.]', ''); c = core(it)
                    items[j] = it.replace(c, c + '†', 1) if m else it
                L[i] = ind + ''.join(x + (seps[n] if n < len(seps) else '') for n, x in enumerate(items))
            open(f, 'w', encoding='utf-8').write('\n'.join(L))
        print('applied')

if __name__ == '__main__':
    main()
