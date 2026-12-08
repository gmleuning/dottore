"""Apply hand-reviewed edits to the word lists: drop a word used in a wrong sense, or correct one.

The edits live in tools/term_edits.tsv, one row per entry and field:

    nid   field   action    terms                      new        reason
    H0099 V       drop      gybe | oogamy              (empty)    nautical / biological, no sense of difference
    H0690 N       replace   pi ce justificative        pièce justificative   lost accent

field is N, V, Adj, Adv (word groups), Phr (one phrase per line) or F (one language per line, 'Latin: a, b').
A term matches an item whose core (without the dagger, bracketed tags and '&c Hnnnn') is the term exactly; every
occurrence in the field is edited. A dropped item takes its separator with it (a group break '; ' passes to the next
item). The file is re-read on every run, so it is safe to apply again; a term no longer found is reported, so typos in
the list show up.

Usage: python tools/term_edits.py [--apply]   (without --apply: report only)"""
import collections, csv, os, re, sys
import entries
from dedupe import tokens, core, REF

HERE = os.path.dirname(os.path.abspath(__file__))
TSV = os.path.join(HERE, 'term_edits.tsv')

def read_edits():
    E = collections.defaultdict(list)
    with open(TSV, encoding='utf-8') as f:
        for r in csv.reader((l for l in f if l.strip() and not l.startswith('#')), delimiter='\t'):
            nid, field, action, terms = r[:4]; new = r[4] if len(r) > 4 else ''
            for t in terms.split(' | '): E[(nid, field)].append((action, t.strip(), new.strip()))
    return E

def edit_item(item, act, new):
    if act == 'drop': return None
    c = core(item)
    return item.replace(c, new, 1)

def edit_grouped(text, field, edits, hit):
    lines = entries.to_lines(field, text); out = []
    for l in lines:
        t = tokens(l)
        for i in range(0, len(t), 2):
            c = core(t[i])
            for act, term, new in edits:
                if c == term: t[i] = edit_item(t[i], act, new); hit.add(term); break
        s, pend = None, ''
        for i in range(0, len(t), 2):
            sep = t[i - 1] if i else ''
            if '; ' in (sep, pend): sep = '; '
            if t[i] is None: pend = sep; continue
            s = t[i] if s is None else s + (sep or ', ') + t[i]; pend = ''
        if s is not None: out.append(s)
    return entries.from_lines(field, out)

def edit_phr(text, edits, hit):
    out = []
    for l in entries.to_lines('Phr', text):
        c = core(l); keep = l
        for act, term, new in edits:
            if c == term: keep = edit_item(l, act, new); hit.add(term); break
        if keep is not None: out.append(keep)
    return entries.from_lines('Phr', out)

def edit_f(text, edits, hit):
    out = []
    for l in entries.to_lines('F', text):
        lang, _, rest = l.partition(': ')
        items = entries.split_depth0(rest, ', '); kept = []
        for it in items:
            c = core(it); keep = it
            for act, term, new in edits:
                if c == term: keep = edit_item(it, act, new); hit.add(term); break
            if keep is not None: kept.append(keep)
        if kept: out.append(f'{lang}: ' + ', '.join(kept))
    return entries.from_lines('F', out)

def main(apply):
    E = entries.load(); edits = read_edits(); changed = set(); n = collections.Counter(); missing = []
    for (nid, field), ed in sorted(edits.items()):
        e = E.get(nid)
        if not e or not e.get(field): missing += [(nid, field, t) for _, t, _ in ed]; continue
        hit = set()
        new = edit_phr(e[field], ed, hit) if field == 'Phr' else edit_f(e[field], ed, hit) if field == 'F' \
            else edit_grouped(e[field], field, ed, hit)
        for act, t, _ in ed:
            if t in hit: n[act] += 1
            else: missing.append((nid, field, t))
        if new != e[field]:
            if new: e[field] = new
            else: del e[field]
            changed.add(nid)
    print(dict(n), 'in', len(changed), 'entries')
    if missing: print(len(missing), 'not found:', missing[:40])
    if apply:
        bad = entries.check({k: E[k] for k in changed})
        if bad: sys.exit(f'would not round-trip: {bad[:10]}')
        print(entries.save(E, only=changed), 'files changed')

if __name__ == '__main__':
    main('--apply' in sys.argv)
