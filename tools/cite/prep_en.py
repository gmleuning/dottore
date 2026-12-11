"""English translations -> clean sentences: work/cite/en_sents.jsonl {k (text key), i, t, n (§/¶ if known), q (quality 0-1)}."""
import json, os, re
from wordfreq import zipf_frequency
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..'); T = os.path.join(ROOT, 'data', 'txt')
DATA = os.environ.get('DOTTORE_CITE_DATA', os.path.join(HERE, '..', '..', 'work', 'cite'))

# key: (file, work title as the panel names it, translator label, German volumes, modern?)
TEXTS = {
    'phen': (HERE + '/pdf/Hegel, GWF. 1807 The Phenomenology of Spirit (Pinkard 2018).txt', 'The Phenomenology of Spirit', 'Pinkard', [3], True),
    'prop': (HERE + '/pdf/Hegel, GWF. 1808-1811 The Philosophical Propaedeutic.txt', 'The Philosophical Propaedeutic', 'Miller', [4], True),
    'rel2': (HERE + '/pdf/Hegel, GWF. 1824-1827 Lectures on the Philosophy of Religion, Vol. II Determinate Religion.txt', 'Lectures on the Philosophy of Religion', 'Brown, Hodgson and Stewart', [16, 17], True),
    'rel3': (HERE + '/pdf/Hegel, GWF. 1824-1827 Lectures on the Philosophy of Religion, Vol. III Consummate Religion.txt', 'Lectures on the Philosophy of Religion', 'Brown, Hodgson and Stewart', [17], True),
    'sol': (T + '/Hegel, GWF. 1812 The Science of Logic.txt', 'The Science of Logic', 'di Giovanni', [5, 6], True),
    'enl': (T + '/Hegel, GWF. 1830 Encyclopedia Vol I. The Encyclopedia Logic (GSH).txt', 'The Encyclopaedia Logic', 'Geraets, Suchting and Harris', [8], True),
    'nat': (T + '/Hegel, GWF. 1830 Encyclopedia Vol II. The Philosophy of Nature (Miller).txt', 'The Philosophy of Nature', 'Miller', [9], True),
    'mind': (T + '/Hegel, GWF. 1830 Encyclopedia Vol III. The Philosophy of Mind (Inwood).txt', 'The Philosophy of Mind', 'Wallace and Miller, rev. Inwood', [10], True),
    'right': (T + '/Hegel, GWF. 1821 Elements of the Philosophy of Right.txt', 'The Philosophy of Right', 'Nisbet', [7], True),
    'aes1': (T + '/Hegel, GWF. 1820-29 Aesthetics I - Lectures on Fine Art.txt', 'Aesthetics', 'Knox', [13, 14], True),
    'aes2': (T + '/Hegel, GWF. 1820-29 Aesthetics II - Lectures on Fine Art.txt', 'Aesthetics', 'Knox', [14, 15], True),
    'rel1': (T + '/Hegel, GWF. 1824-1827 Lectures on the Philosophy of Religion Vol I Introduction and the Concept of Religion.txt', 'Lectures on the Philosophy of Religion', 'Brown, Hodgson and Stewart', [16], True),
    'hist': (T + '/Hegel, GWF. 1820 The Philosophy of History.txt', 'The Philosophy of History', 'Sibree', [12], False),
    'hp1': (HERE + '/en/pg51635.txt', 'Lectures on the History of Philosophy', 'Haldane', [18], False),
    'hp2': (HERE + '/en/pg51636.txt', 'Lectures on the History of Philosophy', 'Haldane and Simson', [18, 19], False),
    'hp3': (HERE + '/en/pg58169.txt', 'Lectures on the History of Philosophy', 'Haldane and Simson', [19, 20], False),
    'hb1': (HERE + '/pdf/Hegel, GWF. 1825-26 Lectures on the History of Philosophy 1825-26 Vol. I Introduction and Oriental Philosophy.txt', 'Lectures on the History of Philosophy 1825–6', 'Brown', [18], True),
    'hb2': (HERE + '/pdf/Hegel, GWF. 1825-26 Lectures on the History of Philosophy 1825-26 Vol. II Greek Philosophy.txt', 'Lectures on the History of Philosophy 1825–6', 'Brown', [18, 19], True),
    'hb3': (HERE + '/pdf/Hegel, GWF. 1825-26 Lectures on the History of Philosophy 1825-26 Vol. III Medieval and Modern Philosophy.txt', 'Lectures on the History of Philosophy 1825–6', 'Brown', [19, 20], True),
    'esp': (HERE + '/pdf/Hegel, GWF. 1797 Earliest Systematic Programme of German Idealism.txt', 'The Earliest System-Programme of German Idealism', 'Harris', [1], True),
    'poem': (HERE + '/pdf/Hegel, GWF. 1796-1800 Four Early Poems.txt', 'Eleusis', 'Harris', [1], True),
    'waste': (HERE + '/pdf/Hegel, GWF. 1803-06 Aphorisms from the Wastebook.txt', 'Aphorisms from the Wastebook', 'Klein, Roochnik and Tucker', [2], True),
    'diff': (HERE + '/pdf/Difference (Harris and Cerf).txt', 'The Difference Between Fichte\'s and Schelling\'s System of Philosophy', 'Harris and Cerf', [2], True),
}

def word_ok(w):
    return zipf_frequency(w.lower(), 'en') > 1.5

def fix_joins(s):
    """OCR run-togethers: 'ofits' -> 'of its' when the whole is no word and both halves are common."""
    def f(m):
        w = m.group(0)
        if len(w) < 5 or zipf_frequency(w.lower(), 'en') > 2.8: return w
        for k in range(2, len(w) - 1):
            a, b = w[:k], w[k:]
            if zipf_frequency(a.lower(), 'en') > 4.5 and zipf_frequency(b.lower(), 'en') > 3.0: return a + ' ' + b
        return w
    return re.sub(r'[A-Za-z]+', f, s)

def quality(s):
    toks = re.findall(r"[A-Za-z’']+", s)
    if len(toks) < 5: return 0.0
    good = sum(1 for t in toks if word_ok(t.strip("’'")))
    junk = len(re.findall(r'[^\w\s.,;:!?\'’"“”()\[\]—–-]', s))
    if re.search(r'[~�■•{}|<>^_=]', s): return min(0.5, good / len(toks))
    return max(0.0, good / len(toks) - junk / max(1, len(s)) * 5)

SPLIT = re.compile(r'(?:(?<=[.!?])|(?<=[.!?][’”")\]]))\s+(?=[A-Z‘“"(\[])')
ABBR = re.compile(r'\b(?:i\.e|e\.g|cf|viz|Mr|Dr|St|vol|p|pp|ch|sect|Vol|ed|tr|trans|etc|ff|op|cit|ibid|no|No|§)\.$')

def main():
    out = open(os.path.join(DATA, 'en_sents.jsonl'), 'w', encoding='utf-8'); n = 0
    for key, (path, work, tr, vols, modern) in TEXTS.items():
        raw = open(path, encoding='utf-8', errors='replace').read()
        if '*** START OF' in raw: raw = raw.split('*** START OF', 1)[1].split('\n', 1)[1].split('*** END OF', 1)[0]
        keep = []
        pdf = '/pdf/' in path
        for l in raw.split('\n'):
            if key == 'phen' and re.match(r'\s{3,}\d{1,3}\.\s+\S', l): keep.append('')   # Pinkard's numbered paragraphs
            if pdf and re.match(r'\s{0,2}\d{1,3}\s+[A-Z]', l) and not re.match(r'\s*\d{1,3}\.', l): continue   # footnotes
            s = l.strip()
            if not s: keep.append(''); continue
            if re.fullmatch(r'[\dIVXLivxl\s.,*]+', s): continue                     # page numbers
            if len(s) < 60 and not re.search(r'[.!?;:,]$', s) and (sum(c.isupper() for c in s) > 0.5 * sum(c.isalpha() for c in s) or re.match(r'^\d+\s', s) or re.search(r'\s\d+$', s)):
                continue                                                            # running heads
            if re.match(r'^\d{1,3}\.\s*\[(Ed|Tr)\.?\]', s) or re.match(r'^\[Footnote', s): continue
            keep.append(s)
        text = '\n'.join(keep)
        if pdf: text = re.sub(r'(?<=[a-z.,;:!?”’"])\d{1,3}(?=[\s–—])', '', text)   # footnote markers
        text = re.sub(r'(\w)[-­]\n(\w)', r'\1\2', text)                               # hyphenation at line end
        text = re.sub(r'\n(?!\n)', ' ', text); text = re.sub(r'\n+', '\n', text)
        par = ''
        for para in text.split('\n'):
            para = re.sub(r'\s+', ' ', para).strip()
            if not para: continue
            m = re.match(r'(?:§\s?|¶\s?)?(\d{1,3})\.\s+[A-Z]', para) if key == 'phen' else re.match(r'§\s?(\d{1,3})\b', para)
            if m and key in ('phen', 'enl', 'nat', 'mind', 'right'): par = m.group(1)
            parts, buf = [], ''
            for p in SPLIT.split(para):
                buf = (buf + ' ' + p).strip() if buf else p
                if not ABBR.search(buf): parts.append(buf); buf = ''
            if buf: parts.append(buf)
            for s in parts:
                s = fix_joins(s)
                out.write(json.dumps({'k': key, 'i': n, 't': s, 'n': par, 'q': round(quality(s), 2)}, ensure_ascii=False) + '\n'); n += 1
    print(n, 'English sentences')

if __name__ == '__main__':
    main()
