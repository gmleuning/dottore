"""Round 10 slips found in QA (OCR, footnote numbers, a section numeral, a heading row). Idempotent; rewrites new10.jsonl."""
import json, os, re
HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.environ.get('DOTTORE_CITE_DATA', os.path.join(HERE, '..', '..', 'work', 'cite'))
SUB = [(r'vis-a`-vis', 'vis-à-vis'), (r'\. 254 This', '. This'), (r'univers:ifity', 'universality'), (r'a~d', 'and'),
       (r'abstract 321 self', 'abstract self'), (r'^III\. ', ''), (r'conceived 134 as', 'conceived as'), (r'unmittelbar sieb', 'unmittelbar sich'),
       (r'earth\. 1 3 We', 'earth. We'), (r'longing\^', 'longing,'), (r're sound', 'resound'), (r'true\. 72 The', 'true. The'),
       (r'account\. 57 This', 'account. This'),
       (r'semlance', 'semblance'), (r'constitutt;!s', 'constitutes'), (r'\\vish', 'wish'), (r'an\$Lspiritual', 'and spiritual'), (r'context\^', 'context,'),
       (r'irseXistencf;Ineo W1iat', 'its existence, only what'), (r'\[Verletzrmg\]', '[Verletzung]'), (r',$', ' …')]
DROP = {'t475',                      # a section heading, not a statement
        # wrong sense for the entry (the easy slips): Bilden / the god's statue / copy and original under the poetic image;
        # the Logic's 'determinate content' under the artist's theme; Leibniz's and the moral harmony under the harmony of abstract form;
        # physics and chemistry under the sculptor's gold, glass and wood; Schauspieler under Schauspiel; Genie des Feldherrn; etc.
        't2208', 't2210', 't2207', 't1149', 't1807', 't1994', 't2006', 't1997', 't1996', 't2131', 't2137', 't2145', 't2143',
        't2225', 't2310', 't2316', 't2322', 't2332', 't2334', 't2337', 't2348', 't2344', 't2346', 't2359', 't2465', 't2657',
        't2091', 't2080', 't2066', 't2067', 't2071', 't1767', 't1774', 't1768', 't1113'}
NO_DE = {'t1699', 't2652', 't2297'}   # the German found is a neighbouring sentence, not this one
p = os.path.join(DATA, 'new10.jsonl')
R = [json.loads(l) for l in open(p, encoding='utf-8')]
R = [r for r in R if r['pick'] not in DROP]
for r in R:
    if r['pick'] in NO_DE: r['de'] = r['de_src'] = ''
    for a, b in SUB:
        r['en'] = re.sub(a, b, r['en']); r['de'] = re.sub(a, b, r['de'] or '')
with open(p, 'w', encoding='utf-8') as o:
    for r in R: o.write(json.dumps(r, ensure_ascii=False) + '\n')
print(len(R), 'rows')
