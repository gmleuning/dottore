"""OCR repair for German quotations. A word is replaced only when it is rare in the Werke corpus (<= 3 times),
unknown to wordfreq's German list (zipf < 2.5), and one edit or one typical OCR confusion (li/h, rn/m, ...)
away from a word that occurs >= 200 times in the corpus. Inflections (prefix/suffix of each other) and
case-only differences are left alone."""
import collections, json, os, re
from wordfreq import zipf_frequency
HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.environ.get('DOTTORE_CITE_DATA', os.path.join(HERE, '..', '..', 'work', 'cite'))
WORD = re.compile(r"[A-Za-zÄÖÜäöüß]+")
ALPHA = 'abcdefghijklmnopqrstuvwxyzäöüß'
OCR = {'li': ['h'], 'h': ['li', 'b'], 'b': ['h'], 'rn': ['m'], 'm': ['rn', 'in'], 'ii': ['ü', 'u', 'n'], 'cl': ['d'],
       'tl': ['d'], 'iu': ['in'], 'ni': ['m'], 'fs': ['ß'], 'ss': ['ß'], 'c': ['e'], 'e': ['c'], 'j': ['f'], 'f': ['s'], 's': ['f']}
KEEP = {"Fernem", "Hermen", "realem", "Seinerseits"}
_freq = None
def freq():
    global _freq
    if _freq is None:
        c = collections.Counter()
        for l in open(os.path.join(DATA, 'de_sents.jsonl'), encoding='utf-8'):
            c.update(WORD.findall(json.loads(l)['t']))
        _freq = c
    return _freq
def candidates(w):
    sp = [(w[:i], w[i:]) for i in range(len(w) + 1)]
    out = set([a + b[1:] for a, b in sp if b] + [a + c + b[1:] for a, b in sp if b for c in ALPHA]
              + [a + c + b for a, b in sp for c in ALPHA] + [a + b[1] + b[0] + b[2:] for a, b in sp if len(b) > 1])
    for x, ys in OCR.items():
        for m in re.finditer(re.escape(x), w):
            for y in ys: out.add(w[:m.start()] + y + w[m.end():])
    return out
def fix_word(w, rare=3, common=200):
    F = freq()
    if w in KEEP or F[w] > rare or len(w) < 4 or zipf_frequency(w.lower(), 'de') >= 2.5: return w
    ok = [(F[x], x) for x in candidates(w) if F[x] >= common and x[0] == w[0]
          and not (x.startswith(w) or w.startswith(x)) and x.lower() != w.lower()]
    return max(ok)[1] if ok else w
def fix(text):
    changes = []
    def rep(m):
        w = m.group(); x = fix_word(w)
        if x != w: changes.append((w, x))
        return x
    return WORD.sub(rep, text), changes
if __name__ == '__main__':
    import sys
    for w in sys.argv[1:]: print(w, '->', fix_word(w), freq()[w])
