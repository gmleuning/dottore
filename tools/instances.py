"""Move grab-bag noun lines of the longest entries into an Instances section (Inst., after the Slang row).

The frequency, WordNet and coverage generators added long lines of assorted things to the biggest entries: foods
under Abstraction of Needs, household objects under The Means, months, weekdays and festivals under Time, jobs under
Division of Labour. They are instances of the concept, not words for it, and they buried the synonym groups. The
lines were read by hand: first the 65 entries of more than 250 words (89 noun lines of more than fifteen words), then
lines of five words or more in entries of any length that a WordNet screen picked out (mostly concrete words in three or
more WordNet categories; 16 chosen). tools/instances.tsv lists them; each is a true assortment, with no order or single
kind to it. Roget's own lists of one kind (swords, boats, dog breeds, bones, musical instruments) are left in N., where
they are ordered and belong, and so are lines that mix examples with words for the concept. Nothing is dropped.

A line is named by the core of its first word (unique within the entry's N.). It moves whole, in its place in the
order, with any [Slang] tags it carries. Lines already moved are skipped, so the routine is safe to run again; a
name found in neither N. nor Inst. is reported.

Usage: python tools/instances.py [--apply]   (without --apply: report only)"""
import collections, os, sys
import entries
from dedupe import tokens, core

TSV = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'instances.tsv')

def read():
    P = collections.defaultdict(list)
    for l in open(TSV, encoding='utf-8'):
        if l.strip() and not l.startswith('#'):
            nid, first = l.rstrip('\n').split('\t')[:2]; P[nid].append(first)
    return P

def main(apply):
    E = entries.load(); P = read(); changed = set(); n = collections.Counter(); missing = []
    for nid, firsts in P.items():
        e = E[nid]
        N = entries.to_lines('N', e.get('N', ''))
        inst = entries.to_lines('Inst', e['Inst']) if e.get('Inst') else []
        have = {core(tokens(l)[0]) for l in inst}
        want = set(firsts); keep = []
        for l in N:
            if core(tokens(l)[0]) in want: inst.append(l); n['lines'] += 1; n['words'] += (len(tokens(l)) + 1) // 2
            else: keep.append(l)
        missing += [(nid, f) for f in firsts if f not in have and f not in {core(tokens(l)[0]) for l in N}]
        if len(keep) != len(N):
            e['N'] = entries.from_lines('N', keep); e['Inst'] = entries.from_lines('Inst', inst); changed.add(nid)
    print(dict(n), 'moved in', len(changed), 'entries')
    if missing: print('not found:', missing)
    if apply:
        bad = entries.check({k: E[k] for k in changed})
        if bad: sys.exit(f'would not round-trip: {bad[:10]}')
        print(entries.save(E, only=changed), 'files changed')

if __name__ == '__main__':
    main('--apply' in sys.argv)
