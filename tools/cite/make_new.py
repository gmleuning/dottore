"""Hand-reviewed picks (keep.json) from sel.jsonl -> new.jsonl, with OCR fixes to the English and German trimmed."""
import json, re, emb, trim2, spell
S = [json.loads(l) for l in open('sel.jsonl', encoding='utf-8')]
keep = [i for i in json.load(open('keep.json')) if i != 57]
EN = {
 7: "Only in this pure indeterminacy, and because of it, is being nothing—something that cannot be said; what distinguishes it from nothing is something merely meant.",
 289: "But even anthropology would find alien a metaphysics in which this form of immediacy is made into a soul-thing, into an atom like the atoms of matter.",
 478: "The purpose as content is the determinateness as it exists in and for itself, present in the object as indifferent and external; but the activity of the purpose is the truth of the process on the one side, and, as negative unity, the sublation of the reflective …",
 541: "Similarly, the definition of God set up by what is called Deism is just the understanding's concept of God, whereas the Christian religion, which knows God as the Trinity, contains reason's concept of God.",
 71: "The next determination is that the numbers [to be calculated] are equal throughout, so that they form One unit, and there is an annumeration of them; the counting of these numbers is multiplication—in this case it does not matter how the determinations of annumeration and unit are distributed between the two numbers that are the factors (which of them is taken as the annumerator and which as the unit).",
}
REP = [('ﬁ', 'fi'), ('ﬂ', 'fl'), ('non- b eing', 'non-being'), ('absolutely-un differentiated', 'absolutely-undifferentiated'),
       ('qua ntitative', 'quantitative'), ('indIfferent', 'indifferent'), ('material p oints', 'material points'),
       ('universa l', 'universal'), ('prooing', 'proving'), ('co1Ztingent', 'contingent'), ('extenzal', 'external'),
       ('[Dingetz]', '[Dingen]'), ('totalitywas', 'totality was'), ('truth.*6', 'truth.'), ('Seruatlt', 'Servant'),
       ('itselfofits', 'itself of its'), ('ofcomprehending', 'of comprehending'), ('knowledge. 1 Reason', 'knowledge. Reason'),
       ('knowledge of reason.2', 'knowledge of reason.'), ('implicita identity', 'implicit identity'), ('sat isfied', 'satisfied'),
       ('sllch unfortllnate', 'such unfortunate'), ('[Eristenz]', '[Existenz]'), ('consciousi:iess', 'consciousness'),
       ('what I spirit', 'what spirit'), ('s pirituality', 'spirituality'), ('thing,66', 'thing,'), ('un moved', 'unmoved'),
       ('de terminate', 'determinate'), ('pre supposed', 'presupposed'), ('free-standing ness', 'free-standingness'),
       ('other ness', 'otherness'), ('un differentiated', 'undifferentiated'), ('sub late', 'sublate'), ('ex pounds', 'expounds'),
       ('im parted', 'imparted'), ('re asserted', 'reasserted'), ('self subsistence', 'self-subsistence'), ('ofmy', 'of my'),
       ('war ding', 'warding'), ('fix ate', 'fixate'), ('sing ly', 'singly'), ('De ism', 'Deism'), ('mert:ly', 'merely')]
def fix_en(t):
    for a, b in REP: t = t.replace(a, b)
    t = re.sub(r'(?<=[a-z,;.])(\d{1,3})(?=\s|$)', '', t)          # footnote numbers glued to words
    t = re.sub(r'\s+([;,.:])', r'\1', t); t = re.sub(r'\s{2,}', ' ', t)
    return t.strip()
def main():
    rows = []
    for i in keep:
        x = dict(S[i]); x['en'] = fix_en(EN.get(i, x['en']))
        v = emb.embed([x['en']])[0]
        de, sc = trim2.trim(x['en'], x['de'], v)
        x['de'], ch = spell.fix(de); x['score_trim'] = round(sc, 3); x['sel'] = i
        rows.append(x)
    with open('new.jsonl', 'w', encoding='utf-8') as o:
        for x in rows: o.write(json.dumps(x, ensure_ascii=False) + '\n')
    print(len(rows), 'new; trimmed-score quantiles', sorted(r['score_trim'] for r in rows)[::20])

if __name__ == '__main__':
    main()
