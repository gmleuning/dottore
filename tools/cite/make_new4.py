"""Round 3 (entries still without a new quotation): reviewed picks (keep4.json) from sel4.jsonl -> new4.jsonl. German only where it matches (>= 0.75)."""
import json, re, emb, trim2, spell
from make_new import fix_en
S = [json.loads(l) for l in open('sel4.jsonl', encoding='utf-8')]
keep = json.load(open('keep4.json'))
EN = {
 12: 'Hence, the distinction between continuous and discrete magnitude and extensive and intensive magnitude consists in this: that the former concerns quantity in general, whereas the latter concerns the limit or determinacy of quantity as such. Like continuous and discrete magnitude, extensive and intensive magnitude are not two species (each of which would contain a determinacy that would be lacking in the other); whatever has extensive magnitude has intensive magnitude as well, and vice versa.',
 17: 'This process of measure, which proves to be alternately a mere alteration of quantity and an overturning of quantity into quality, can be visualised in the image of a knotted line. We find these knotted lines first in nature, in a variety of forms.',
 151: 'Here, within the formal point of view of morality, conscience lacks this objective content, and is thus for itself the infinite formal certainty of itself, which for this very reason is at the same time the certainty of this subject.',
 240: 'The substance of the genius is the whole totality of reality, of life, and of character, not as a mere possibility, or capacity, or in-itself, but as activity and activation, as concrete subjectivity.',
 308: 'Thus Zeno first showed that movement contradicts itself, and that it therefore is not; likewise the Ancients recognised coming to be and passing away, the two kinds of becoming, as untrue determinations …',
}
REP4 = [('within it.But', 'within it. But'), ('un beautiful', 'unbeautiful'), ('claws-hoofs', 'claws—hoofs'), ('un truthful', 'untruthful'),
        ('de terminate', 'determinate'), ('im aged', 'imaged')]
REP2 = [('aetermines', 'determines'), ('u niversal', 'universal'), ('All ness', 'Allness'), ('con-cluding', 'concluding'),
        ('inunediate', 'immediate'), ('mainfoldness', 'manifoldness'), ('[bei siehl and', '[bei sich] and'),
        ('here.i In', 'here. In'), ('procurenlent', 'procurement'), ('ofmearls', 'of means'), ('satisfY', 'satisfy'),
        ('[Daseill]', '[Dasein]'), ('fomlalism', 'formalism'), ('fomi/y', 'family'), ('(/3)', '(β)'), ('(y)', '(γ)'),
        ('itselfi.e.', 'itself—i.e.'), ('[Sad ze]', '[Sache]'), ('[der Einzehzen]', '[der Einzelnen]'), ('husband/', 'husband'),
        ('splendorfomiliae', 'splendor familiae'), ('ch ildren', 'children'), ('o b ey', 'obey'), ('h on our', 'honour'),
        ('considera tion', 'consideration'), ('emotionsemotions', 'emotions—emotions'), ('pre eminent', 'pre-eminent'),
        ('Willkiir', 'Willkür'), ('[das Gewisse], I and', '[das Gewisse], and'), ('rIght act, m so far', 'right act, in so far'),
        ('realizes-Itself', 'realizes itself'), ('[Dasehl]', '[Dasein]'), ('rational. 6 This', 'rational. This'),
        ('customconstitutes', 'custom—constitutes'), ('aaion', 'action'), ('minute ly', 'minutely'), ('SophistslO', 'Sophists'),
        ('caIled', 'called'), (', IIO and', ', and'), ('qUite', 'quite'), ('given ness', 'givenness'), ('variouspredicates', 'various predicates'),
        ('behalfofall', 'behalf of all'), ('Statique chimique', 'Statique chimique'), ('selfcontradicting', 'self-contradicting'),
        ('whQ', 'who'), ('thing hood', 'thinghood'), ('connected ness', 'connectedness'), ('natural ness', 'naturalness')]
HEAD = re.compile(r'^(?:Philosophy of Right|Ethical Life|Abstract Right|Morality|World History)\s+(?:§\s?\S+\s+)?(?=[A-Z])')
def fix2(t):
    for a, b in REP2 + REP4: t = t.replace(a, b)
    t = HEAD.sub('', fix_en(t)).strip()
    if t.startswith('itself is made responsible for them. - '): t = t.split(' - ', 1)[1]
    if not re.search(r'[.!?"”’\')\]…]$', t):
        cut = max(t.rfind('. '), t.rfind('? '), t.rfind('! '))
        t = t[:cut + 1] if cut > 60 else t.rstrip(' ,;:-–—') + ' …'
    return t
def main():
    rows = []
    for i in keep:
        x = dict(S[i]); x['en'] = fix2(EN.get(i, x['en'])); x['sel4'] = i
        if x['score'] >= 0.75:
            v = emb.embed([x['en']])[0]; de, sc = trim2.trim(x['en'], x['de'], v)
            x['de'] = spell.fix(de)[0]; x['score_trim'] = round(sc, 3)
        else:
            x['de'] = ''; x['de_src'] = ''; x['score_trim'] = 0
        rows.append(x)
    with open('new4.jsonl', 'w', encoding='utf-8') as o:
        for x in rows: o.write(json.dumps(x, ensure_ascii=False) + '\n')
    print(len(rows), 'rows;', sum(1 for x in rows if x['de']), 'with German')

if __name__ == '__main__':
    main()
