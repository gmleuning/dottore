"""Register tags: drop [Coll.], one [Slang] without places, mark slang Wiktionary knows, and give heavy entries a Slang list.

1. Tags. [Coll.] goes, whatever its place ([Brit. Coll.], [U.S. Coll.]). Slang and vulgar tags lose their place
   ([Brit. Slang], [U.S. Slang] -> [Slang]; [Brit. Vulg.] -> [Vulg.]), and a bare place tag ([U.S.], [Brit.],
   [Austral.], [Scot.]) goes. ([Scott] names Walter Scott and stays.)
2. Unmarked slang. A word with no tag gets [Slang] (or [Vulg.]) when Wiktionary (the kaikki extract in work/obs)
   labels every sense it has in this part of speech slang (or vulgar). The extract's labels can belong to another
   sense than the one meant here (crickets under Insects, trillion under number), so the candidates were read and
   those listed in NOT_SLANG are left alone. Words with an ordinary sense as well are marked only where read by hand
   (IN_ENTRY: the word in that entry, in its slang sense).
3. Slang list. An entry with more than five slang or vulgar words gets a Slang section (after Adv.): every such word
   moves there, without its tag, one line for each word group it came from, in order. Entries with five or fewer keep
   their tagged words inline (the page sets the tags in the small type).

Usage: python tools/slang.py [--apply]   (without --apply: report only). Safe to run again."""
import collections, json, os, re, sys
import entries
from dedupe import tokens

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SECS = ('N', 'V', 'Adj', 'Adv')
PLACE = r'(?:Brit|U\.S|Austral|Scot|Am|Amer|Ir|Can|N\.Z)\.'
SLANG = re.compile(r'\s*\[(Slang|Vulg\.)\]')
MOVE_OVER = 5
# read by hand: Wiktionary's only sense is slang, but the word is meant in its ordinary sense here
NOT_SLANG = {'ATM', 'Al Capone', 'April showers', 'bad', 'crickets', 'dike', 'gnostic', 'jemmy', 'kin', 'lats', 'mac',
             'north and south', 'scores', 'stacks', 'trillion', 'twins', 'forty', 'chips', 'jones', 'cheese cutter',
             'make up to', 'scammer', 'pass gas', 'pub crawl', 'shotgun wedding', 'stink like a polecat',
             'stink to high heaven', 'hams', 'no go', 'beef up', 'no thing', 'rocks', 'tops', 'class',
             'Alsatia', 'street drug', 'be damned', 'layabout', 'draw a bead on'}
# read by hand: words Wiktionary also gives an ordinary sense, used here in their slang one (a slang sense of each is
# defined in the entry's own words: smashed 'drunk' under the feeling soul's intoxication, slammer 'jail' under punishment)
IN_ENTRY = {tuple(x.split(' ', 1)) for x in '''H0242 sidewinder|H0319 middy|H0319 tar|H0319 jolly|H0343 upper storey|H0344 pearly|H0353 chops|H0357 hoof|H0357 paw|H0357 trotter|H0357 nob|H0357 udder|H0367 scoff|H0367 prog|H0370 dunny|H0370 guff|H0370 jobbie|H0370 toot|H0387 hoo-ha|H0387 willy|H0387 stiff|H0387 come|H0389 lead poisoning|H0393 shrink|H0408 bub|H0415 pooped|H0428 buzzed|H0428 corned|H0428 disguised|H0428 elevated|H0428 fresh|H0428 get baked|H0428 get legless|H0428 get lit|H0428 get loaded|H0428 get plastered|H0428 get sloshed|H0428 get smashed|H0428 get stoned|H0428 get trashed|H0428 juiced|H0428 obfuscated|H0428 smashed|H0428 tight|H0428 top-heavy|H0428 cut|H0428 blaze|H0428 toke|H0428 mainline|H0428 snort|H0428 fix|H0428 tweak|H0428 roll|H0428 tripping|H0428 wired|H0428 strung out|H0428 cracked out|H0428 chase the dragon|H0428 blunt|H0428 joint|H0428 bud|H0451 gutted|H0462 gutted|H0455 batty|H0455 cracked|H0455 loon|H0455 loopy|H0455 nut|H0455 nutty|H0457 dope|H0457 jerk|H0457 ass|H0457 apartments to let|H0544 jerk|H0603 suck up|H0603 flannel|H0612 rumble|H0632 jock|H0636 crack up|H1151 crack up|H0710 diddle|H0710 spieler|H0710 capper|H0710 stool pigeon|H0710 catfish|H0713 hood|H0713 iceman|H0713 perp|H0713 torpedo|H0713 wise guy|H0713 bust|H0713 knock over|H0713 spieler|H0713 moll|H0717 clink|H0717 jug|H0717 slammer|H0717 stir|H0717 pen|H0717 send down|H0717 stretch|H0765 blunt|H0765 dust|H0765 kale|H0765 lettuce|H0765 lolly|H0765 mopus|H0765 needful|H0765 rhino|H0765 tin|H0759 banger|H0778 rap|H0781 bust|H0781 pinch|H0781 copper|H0782 crate|H0782 drag|H0803 shiv|H0803 shooter|H1115 sing'''.split('|')}
# read by hand: Wiktionary calls it vulgar, but it is only slang
ONLY_SLANG = {'dork'}

def retag(s):
    s = re.sub(r'\s*\[(?:' + PLACE + r'\s+)?Coll\.\]', '', s)
    s = re.sub(r'\[' + PLACE + r'\s+Slang\]', '[Slang]', s)
    s = re.sub(r'\[' + PLACE + r'\s+Vulg\.\]', '[Vulg.]', s)
    s = re.sub(r'\s*\[' + PLACE + r'\]', '', s)
    return s

def wikt():
    W = collections.defaultdict(list)
    for l in open(os.path.join(ROOT, 'work', 'obs', 'wikt_en.jsonl'), encoding='utf-8'):
        d = json.loads(l); W[d['word']].append(d)
    return W

POS = {'N': {'noun', 'name', 'phrase'}, 'V': {'verb', 'phrase'}, 'Adj': {'adj', 'phrase'}, 'Adv': {'adv', 'phrase'}}
def tagset(s): return {t.lower() for t in s['tags']} | {t.lower() for t in s['raw']}

def word(item): return re.sub(r'\s*\[[^\]]*\]|\s*&c.*|†', '', item).strip(' .')

def register(W, w, sec, nid=None):
    if (nid, w) in IN_ENTRY: return 'Slang'
    if w in NOT_SLANG: return None
    own = [s for d in W.get(w, []) if d['pos'] in POS[sec] for s in d['senses'] if not s['formof'] and s['g']]
    if not own or not all(tagset(s) & {'slang', 'vulgar'} for s in own): return None
    return 'Vulg.' if w not in ONLY_SLANG and any('vulgar' in tagset(s) for s in own) else 'Slang'

def mark(item, tag):
    """put the tag after the word, before a cross-reference"""
    m = re.search(r'\s*&c\s+H\d{4}', item)
    k = m.start() if m else len(item.rstrip())
    return item[:k].rstrip() + f' [{tag}]' + item[k:]

def main(apply):
    E = entries.load(); W = wikt(); changed = set(); n = collections.Counter(); marked = []
    for nid, e in E.items():
        before = dict(e)
        for f in SECS + ('Phr', 'F', 'Slang'):
            if e.get(f): e[f] = retag(e[f])
        # 2. mark unmarked slang
        for f in SECS:
            if not e.get(f): continue
            out = []
            for l in entries.to_lines(f, e[f]):
                t = tokens(l)
                for i in range(0, len(t), 2):
                    if re.search(r'\[[^\]]*\]', t[i]) and SLANG.search(t[i]): continue
                    tag = register(W, word(t[i]), f, nid)
                    if tag: t[i] = mark(t[i], tag); marked.append((nid, word(t[i]), tag)); n['marked'] += 1
                out.append(''.join(t))
            e[f] = entries.from_lines(f, out)
        # 3. a Slang list for heavy entries
        count = sum(len(SLANG.findall(e.get(f, ''))) for f in SECS)
        if count > MOVE_OVER or (count and e.get('Slang')):   # an entry with a Slang list keeps all its slang there
            moved = entries.to_lines('Slang', e['Slang']) if e.get('Slang') else []
            for f in SECS:
                if not e.get(f): continue
                keep_lines = []
                for l in entries.to_lines(f, e[f]):
                    t = tokens(l); out_items = []
                    for i in range(0, len(t), 2):
                        if SLANG.search(t[i]): out_items.append(SLANG.sub('', t[i]).strip()); t[i] = None
                    if out_items: moved.append(', '.join(out_items)); n['moved'] += len(out_items)
                    s, pend = None, ''
                    for i in range(0, len(t), 2):
                        sep = t[i - 1] if i else ''
                        if '; ' in (sep, pend): sep = '; '
                        if t[i] is None: pend = sep; continue
                        s = t[i] if s is None else s + (sep or ', ') + t[i]; pend = ''
                    if s is not None and s.strip(' .'): keep_lines.append(s)
                if keep_lines: e[f] = entries.from_lines(f, keep_lines)
                else: del e[f]
            e['Slang'] = entries.from_lines('Slang', moved); n['lists'] += 1
        if e != before: changed.add(nid)
    tags = collections.Counter(t for e in E.values() for f in SECS + ('Phr',) for t in re.findall(r'\[(Slang|Vulg\.|Coll\.)\]', e.get(f, '')))
    print(dict(n), len(changed), 'entries changed; tags left inline:', dict(tags))
    for m in marked: print('  marked', *m)
    if apply:
        bad = entries.check({k: E[k] for k in changed})
        if bad: sys.exit(f'would not round-trip: {bad[:10]}')
        print(entries.save(E, only=changed), 'files changed')

if __name__ == '__main__':
    main('--apply' in sys.argv)
