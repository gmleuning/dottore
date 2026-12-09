"""Remove a term listed twice in the same section of an entry (N, V, Adj, Adv: same word; Phr: same phrase).
The first occurrence stays where it is; if only the later one carried a cross-reference (&c Hnnnn), the
reference moves to the first. Usage: python tools/dedupe.py [--apply]   (without --apply: report only)"""
import re, sys, collections
import entries

SECTIONS = ('N', 'V', 'Adj', 'Adv', 'Slang', 'Inst')
REF = re.compile(r'\s*&c\s+H\d{4}')

def tokens(line):
    """Split a line into items and separators (', ' or '; ') at bracket depth 0."""
    out, buf, depth, i = [], '', 0, 0
    while i < len(line):
        ch = line[i]
        if ch in '[(': depth += 1
        elif ch in '])': depth = max(0, depth - 1)
        if depth == 0 and line.startswith((', ', '; '), i):
            out += [buf, line[i:i + 2]]; buf = ''; i += 2; continue
        buf += ch; i += 1
    return out + [buf]

def core(item):
    c = REF.sub('', item)
    c = re.sub(r'\s*\[[^\]]*\]', '', c).replace('†', '')
    return re.sub(r'\s+', ' ', c).strip()          # case kept: the Word is not a word

def dedupe_section(text, field):
    lines = entries.to_lines(field, text); seen = {}; dropped = []
    toks = [tokens(l) for l in lines]
    for li, t in enumerate(toks):
        for ti in range(0, len(t), 2):
            k = core(t[ti])
            if not k: continue
            if k in seen:
                lj, tj = seen[k]; ref = REF.search(t[ti])
                if ref and not REF.search(toks[lj][tj]): toks[lj][tj] = toks[lj][tj].rstrip() + ref.group()
                dropped.append(t[ti].strip()); t[ti] = None
            else: seen[k] = (li, ti)
    out = []
    for t in toks:
        s, pend = None, ''                  # a removed item's '; ' (a group break) passes to the next kept item
        for i in range(0, len(t), 2):
            sep = t[i - 1] if i else ''
            if '; ' in (sep, pend): sep = '; '
            if t[i] is None: pend = sep; continue
            s = t[i] if s is None else s + (sep or ', ') + t[i]; pend = ''
        if s is not None: out.append(s)
    return entries.from_lines(field, out), dropped

def dedupe_phr(text):
    lines = entries.to_lines('Phr', text); seen = set(); out = []; dropped = []
    for l in lines:
        k = core(l)
        if k in seen: dropped.append(l); continue
        seen.add(k); out.append(l)
    return entries.from_lines('Phr', out), dropped

def main(apply):
    E = entries.load(); changed = []; n = collections.Counter()
    for nid, e in E.items():
        hit = False
        for f in SECTIONS + ('Phr',):
            if not e.get(f): continue
            new, dropped = dedupe_phr(e[f]) if f == 'Phr' else dedupe_section(e[f], f)
            if dropped:
                hit = True; n[f] += len(dropped)
                print(f'{nid} {f}: ' + ' | '.join(dropped))
                e[f] = new
        if hit: changed.append(nid)
    print(dict(n), sum(n.values()), 'repeats in', len(changed), 'entries')
    if apply:
        bad = entries.check({k: E[k] for k in changed})
        if bad: sys.exit(f'would not round-trip: {bad[:10]}')
        print(entries.save(E, only=changed), 'files changed')

if __name__ == '__main__':
    main('--apply' in sys.argv)
