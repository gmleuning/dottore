"""Build the site repository's pages/dialectic.html: Dialectica's own book, Martianus Capella's Book IV, on its own
page, opened by clicking her figure on her main page (as il Dottore's figure opens his play).

  python tools/build_dialectic.py

The text is kept in one place, data/dialectic/martianus_capella_iv.md (Markdown with front matter): an opening
editorial note as a block quote; sections as paragraphs that begin with the bold section number, '**328** text' (a
bold number alone on a line heads the verse that follows); verse as block quotes, one line per line ('&emsp;' at the
start indents a line); footnotes '[^n]' with their text under '## Notes'; the square of opposition as the one fenced
block, drawn here as a figure. Edit the text there and run this (build_dottore.py runs it too)."""
import html, os, re, sys
from sitepath import PAGES
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
SRC = os.path.join(ROOT, 'data', 'dialectic', 'martianus_capella_iv.md')
md = open(SRC, encoding='utf-8').read()
md = re.sub(r'\A---\n.*?\n---\n', '', md, flags=re.S)
body, _, notes = md.partition('\n## Notes\n')
if not notes: sys.exit('no "## Notes" in ' + SRC)


def inline(t):
    t = html.escape(t.strip(), quote=False).replace('&amp;emsp;', '')
    t = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', t)
    t = re.sub(r'\*(.+?)\*', r'<em>\1</em>', t)
    t = re.sub(r'\[\^(\d+)\]', r'<sup><a href="#n\1" id="r\1">\1</a></sup>', t)
    # cross-references to sections: '§ 401', '§§ 363–383' link to the (first) section named
    return re.sub(r'(§§? )(\d{3})', r'<a class="ref" href="#s\2">\1\2</a>', t)


# The square of opposition (§ 401): the four corners with their labels and examples, the sides, and the diagonals.
SQUARE = '''<svg class="square" viewBox="0 0 560 300" role="img" aria-label="The square of opposition: universal affirmative, Every pleasure is a good, and universal negative, No pleasure is a good, at the top; particular affirmative, Some pleasure is a good, and particular negative, Some pleasure is not a good, at the bottom; diagonals join the universal affirmative to the particular negative and the universal negative to the particular affirmative.">
<text class="lb" x="40" y="22" font-size="15">universal affirmative</text><text x="40" y="44" font-size="16">Every pleasure is a good</text>
<text class="lb" x="520" y="22" font-size="15" text-anchor="end">universal negative</text><text x="520" y="44" font-size="16" text-anchor="end">No pleasure is a good</text>
<rect x="40" y="58" width="480" height="184"/><line x1="40" y1="58" x2="520" y2="242"/><line x1="520" y1="58" x2="40" y2="242"/>
<text x="40" y="264" font-size="16">Some pleasure is a good</text><text class="lb" x="40" y="286" font-size="15">particular affirmative</text>
<text x="520" y="264" font-size="16" text-anchor="end">Some pleasure is not a good</text><text class="lb" x="520" y="286" font-size="15" text-anchor="end">particular negative</text>
</svg>'''

out, pending, first_quote = [], None, True     # pending: a section number standing alone, waiting for its verse
for block in re.split(r'\n\s*\n', re.sub(r'```.*?```', '\n\n@@SQUARE@@\n\n', body, flags=re.S).strip()):
    block = block.strip()
    if block.startswith('# ') or block == '---': continue           # the file's own title; the rule before the notes
    if block == '@@SQUARE@@': out.append(SQUARE); continue
    m = re.fullmatch(r'\*\*(\d{3})\*\*', block)
    if m: pending = m.group(1); out.append(f'<a class="sn alone" id="s{pending}" href="#s{pending}">{pending}</a>'); continue
    if block.startswith('>'):
        lines = [re.sub(r'^>\s?', '', l) for l in block.split('\n')]
        if first_quote:                                               # the editorial note on signs and numbers
            first_quote = False; out.append(f'<p class="note">{inline(" ".join(lines))}</p>'); continue
        out.append('<div class="verse">' + ''.join(
            f'<span class="ln{" in" if l.lstrip().startswith("&emsp;") else ""}">{inline(l)}</span>' for l in lines) + '</div>')
        pending = None; continue
    m = re.match(r'\*\*(\d{3})\*\*\s*(.*)', block, re.S)
    if m:
        n = m.group(1); out.append(f'<p id="s{n}"><a class="sn" href="#s{n}">{n}</a>{inline(m.group(2))}</p>')
    else:
        out.append(f'<p>{inline(block)}</p>')

items = []
for m in re.finditer(r'^\[\^(\d+)\]:\s*(.+?)(?=\n\[\^|\Z)', notes.strip(), re.S | re.M):
    n = m.group(1)
    items.append(f'<li id="n{n}">{inline(m.group(2))} <a class="back-ref" href="#r{n}" aria-label="back to the text">&#8617;</a></li>')
refs = set(re.findall(r'\[\^(\d+)\]', body)); have = set(re.findall(r'id="n(\d+)"', ''.join(items)))
if refs != have: sys.exit(f'footnotes without text: {sorted(refs - have)}; notes never cited: {sorted(have - refs)}')

book = ('<h1>Dialectic</h1>\n<p class="sub">Martianus Capella, <em>The Marriage of Mercury and Philology</em>, Book IV<br>'
        'A new translation from the Latin</p>\n' + '\n'.join(out) +
        '\n<hr>\n<h2>Notes</h2>\n<ol class="notes">\n' + '\n'.join(items) + '\n</ol>')
page = open(os.path.join(ROOT, 'tools', 'dialectic_page.html'), encoding='utf-8').read()
dest = os.path.join(PAGES, 'dialectic.html')
open(dest, 'w', encoding='utf-8', newline='\n').write(page.replace('<!--BOOK-->', book))
print(len(re.findall(r'id="s\d+"', book)), 'sections,', len(items), 'notes ->', os.path.abspath(dest))
