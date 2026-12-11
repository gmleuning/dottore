"""Check the Werke page of every German quotation in entries/ against the Werke text itself.

Each German quotation (a DE: line, or a quotation cited from the Werke directly) is found in data/txt/Hegel, GWF. Werke NN ….md (one printed page per line, ending in its page number;
pages read by prep_de.pages_of), and the page(s) it stands on are compared with the 'Werke N, S. …' of its source
line. A quotation found only once is trusted; one not found, or found more than once, is left alone and listed.

    python tools/cite/check_pages.py          # report
    python tools/cite/check_pages.py --fix    # rewrite the wrong pages in entries/
"""
import bisect, glob, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from prep_de import pages_of
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')

def norm(s):
    s = s.replace('­', '')
    s = re.sub(r'(\w)- +(\w)', r'\1\2', s)
    s = re.sub(r'[»«„“”"\'‚‘’]', '', s)
    return re.sub(r'\s+', ' ', s).strip()

BOOKS = {}
def book(v):
    if v not in BOOKS:
        fs = glob.glob(os.path.join(ROOT, 'data', 'txt', f'Hegel, GWF. Werke {v:02d} *.md'))
        if not fs: BOOKS[v] = None
        else:
            pages, pno = pages_of(fs[0])
            raw = [int(p.split()[-1]) if p.split()[-1].isdigit() else None for p in pages]
            def sure(i):   # the line's own number is legible and agrees, or both its neighbours bear it out
                if raw[i] == pno[i]: return True
                return 0 < i < len(raw) - 1 and raw[i - 1] == pno[i] - 1 and raw[i + 1] == pno[i] + 1
            text, offs = '', []
            for p in pages:
                offs.append(len(text)); text += norm(re.sub(r'\s+\S{1,5}$', '', p)) + ' '
            BOOKS[v] = (text, offs, [(n if sure(i) else -n) for i, n in enumerate(pno)])
    return BOOKS[v]

def find(v, part, last=False):
    """Page of the start (or, with last, the end) of a quoted stretch, or None if not found exactly once."""
    text, offs, pno = book(v)
    ws = [(i, part[i:i + 40]) for i in range(0, max(1, len(part) - 40) + 1, 30)]
    if last: ws = ws[::-1]
    for i, w in ws:
        pos = text.find(w)
        if pos >= 0 and text.find(w, pos + 1) < 0:
            at = pos - i + (len(part) - 1 if last else 0)
            return pno[bisect.bisect_right(offs, max(0, min(at, len(text) - 1))) - 1]
    return None

def locate(v, de):
    q = norm(re.sub(r'^(…|\.\.\.)\s*', '', de))
    parts = [p.strip() for p in re.split(r'\s*(?:…|\.\.\.|\[…\])\s*', q) if len(p.strip()) >= 30]
    if not parts or not book(v): return None
    a, z = find(v, parts[0]), find(v, parts[-1], last=True)
    if a is None or z is None: return None
    if a < 0 or z < 0: return 'unsure', abs(a), abs(z)    # a garbled stretch of page numbers
    if z < a or z - a > 6: return None
    return a, z

def main(fix=False):
    SRC = re.compile(r'Werke (\d+), S\. (\d+)(?:[–-](\d+))?')
    bad, ok, unfound, unsure = [], 0, 0, []
    for f in sorted(glob.glob(os.path.join(ROOT, 'entries', 'H*.txt'))):
        L = open(f, encoding='utf-8').read().split('\n'); moved = {}
        cit = next((k for k, l in enumerate(L) if l.startswith('Citations:')), len(L))
        for i in range(cit + 1, len(L) - 1):
            q, s = L[i].strip(), L[i + 1].strip()
            if q.startswith('—') or not s.startswith('—'): continue      # a quotation, German or DE:, and its source
            m = SRC.search(L[i + 1])
            if not m: continue
            v, a = int(m.group(1)), int(m.group(2)); z = int(m.group(3) or a)
            r = locate(v, q[4:] if q.startswith('DE: ') else q)
            if r is None: unfound += 1; continue
            if r[0] == 'unsure':
                if not (a <= r[1] <= z or abs(a - r[1]) <= 2): unsure.append((os.path.basename(f), i + 2, m.group(0), f'S. {r[1]}?'))
                continue
            if (a, z) == r or (a <= r[0] and r[1] <= z and z - a <= 1): ok += 1; continue
            new = f'Werke {v}, S. {r[0]}' + (f'–{r[1]}' if r[1] != r[0] else '')
            bad.append((os.path.basename(f), i + 2, m.group(0), new))
            moved.setdefault(m.group(0), set()).add(new)
            if fix: L[i + 1] = L[i + 1][:m.start()] + new + L[i + 1][m.end():]
        if fix and moved:
            for k in range(cit):                     # the same pages listed under Texts move with their quotation,
                t = L[k].strip()                     # unless the page still holds another quotation
                if t in moved and len(moved[t]) == 1 and not any(SRC.search(l) and SRC.search(l).group(0) == t for l in L[cit:]):
                    L[k] = L[k].replace(t, next(iter(moved[t])))
            open(f, 'w', encoding='utf-8').write('\n'.join(L))
    for b in bad: print('\t'.join(map(str, b)))
    for b in unsure: print('\t'.join(map(str, b)) + '\tunsure')
    print(f'{ok} right, {len(bad)} {"fixed" if fix else "wrong"}, {len(unsure)} far off but on garbled page numbers '
          f'(left alone), {unfound} not found once (left alone)', file=sys.stderr)

if __name__ == '__main__':
    main('--fix' in sys.argv)
