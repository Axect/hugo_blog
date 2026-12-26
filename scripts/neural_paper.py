"""Rebuild data/neural.json and static/neural/paper/*.webp from arXiv:2612.40083v1.

Usage: python3 scripts/neural_paper.py [path/to/paper-v1.pdf]

Each cue names a page and the first and last words of its excerpt. Words come from
`pdftotext -bbox-layout`; renders come from `pdftocairo`. Coordinates are PDF points
from the top left of the page. A mark spans one text line, from the median top to the
median bottom of the body-size words on that line, so tall math boxes never reach the
neighbouring lines. A crop spans the excerpt's lines and is cut through the blank gap
between rendered ink rows, so no fragment of an adjacent line enters the image.
"""
from pathlib import Path
import json
import re
import statistics
import subprocess
import sys
import tempfile
import unicodedata
import xml.etree.ElementTree as ET
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
PDF = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.home() / 'ai_tmp/neural-essay-20261225/paper-v1.pdf'
DATA = ROOT / 'data/neural.json'
OUT = ROOT / 'static/neural/paper'
CROP_DPI, PAGE_DPI = 216, 108      # 3x for excerpts, 1.5x for full pages
BODY = 10.5                        # body text word boxes are 9.96 pt tall
INK = 200                          # gray level below which a pixel counts as ink
NS = '{http://www.w3.org/1999/xhtml}'

# id: (page, first words, last words[, mark phrases[, options]])
# Mark phrases split the excerpt into sequential highlights; by default the whole excerpt is marked.
# `mask` paints out words on the excerpt's lines that lie outside it.
CUES = {
    'intro': (1, 'Autoregressive neural samplers build', 'one spin at a time,'),
    'self': (6, 'The sampler is trained without target samples', 'its own samples alone,'),
    'free': (20, 'The training criterion is the dimensionless', 'variational free energy of the model'),
    'reverse': (20, 'The dimensionless free energy of the target', 'the reverse KL divergence'),
    'joint': (20, 'A single temperature-conditioned model', 'jointly at several temperatures'),
    'row': (4, 'Label the elements of a cycle', 'alternately on the two sides of element 1'),
    'klbound': (15, 'No model with reach r can bring', 'below this positive value.'),
    'diagonal': (19, 'In diagonal order, F–J', '227 − 36 = 191, respectively.'),
    'coupling': (8, 'and divide by 4', 'directly with coupling'),
    'ranges': (7, 'the deviation in each of the five', 'same target (Appendix E.6).'),
    'measuredkl': (12, 'There the ESS and the estimated', '0.046 for seed 137.'),
    'susceptibility': (13, 'agree with the Wolff values within 1.3', 'combined standard errors at every size.'),
    'magnet': (2, 'Each spin σ', 'least two elements.'),
    'pi': (2, 'An autoregressive model fixes', 'one at a time.'),
    'pastfuture': (3, 'At step t, sites before', 'form the future.'),
    'spatial': (3, 'A sequential conditional differs', 'all other spins are fixed.'),
    'sequential': (3, 'fixes only the past', 'the future σ4'),
    'induced': (3, 'Summing over the future spin', 'from the original Hamiltonian.'),
    'cancel': (3, 'reappears as the denominator', 'product of the two conditionals.'),
    'panelA': (3, 'drops out of the left spatial', 'the right sequential conditional'),
    'panelB': (3, 'The window covers', 'R(π) = 3 (orange).'),
    'panelC': (3, 'In the folded order,', 'bonded only to spins already generated.'),
    'ringorder': (4, 'At the last step of Fig.', 'no future to sum over,'),
    'ringfold': (4, 'In Fig. 1(c),', 'already generated σ2 and σ4,'),
    'effective': (3, 'On a general lattice, too,', 'the effective past.'),
    'screen': (3, 'Conditioning on these spins', 'out the rest of the past'),
    'count': (5, 'The size of the effective past alone', 'in the effective past.'),
    'width': (5, 'the maximum size of the effective past', 'both quantities to 31.'),
    'longest': (4, 'Such cancellation is impossible', 'a longest bond.'),
    'sufficient': (4, 'The effective past therefore', 'steps. In Fig. 1(c),', ['The effective past therefore lies within the most recent R(π) steps.']),
    'temp': (4, 'The threshold is set by', 'not by thermal correlations.'),
    'reach': (3, 'Each conditional is a normalized', 'of the generation chain.'),
    'short': (4, 'For r < R(π), a distributional', 'cannot remove (Appendix B).'),
    'enough': (4, 'For r ≥ R(π), the representational', 'training are not guaranteed.'),
    'law': (4, 'target (1) can be represented', 'if and only if r ≥ R(π).'),
    'assume': (4, 'a finite lattice, let the', 'two single-spin terms.'),
    'open': (4, 'With open boundaries,', 'the longest span, L.'),
    'periodic': (4, 'With boundaries periodic in', 'becomes the threshold.'),
    'order': (4, 'Changing only the order,', 'also changes the threshold.'),
    'fold': (13, 'On periodic square lattices,', 'to the minimum 2L − 1.'),
    'distance': (17, 'row and column displacement', '(minimum-image convention).'),
    'sort': (17, 'The lattice distance to the base site', 'order of (d, −i, −j).'),
    'right': (17, 'within a shell visits rows', 'with j > 0 first.'),
    'optimal': (17, 'folded-shell order satisfies', 'for every integer L ≥ 3.'),
    'bias': (7, 'We use the term hidden bias', 'in standard observables.', None, {'mask': True}),
    'lost': (8, 'In the r = R − 1 models of', 'one for snake.'),
    'retained': (8, 'In the r = R models, by contrast', 'spins in the same block.'),
    'detour': (10, 'The induced interaction therefore helps', 'both missing bonds.'),
    'volume': (11, 'For the raster order on the periodic', 'N = L 3 at large L,'),
    'area': (11, 'On cubic lattices with even', 'O(L 2 ) = O(N 2/3 )'),
    'numbers': (11, 'The threshold falls from 448', 'to 217 at L = 12,'),
    'train': (12, 'Their ESS is at least 0.9', 'range 0.1 ≤ β ≤ 0.5'),
    'end': (13, 'For finite-state systems with only', 'if and only if r ≥ R(π).'),
    'cost': (2, 'For untrained single-layer models', 'relative to raster.'),
    'speed': (27, 'The time ratio of the two orders', 'and 15 at L = 128.'),
    'epoch': (27, 'They are 5.2 s', 'at L = 32 (a factor of 2.5).'),
    'span': (3, 'Two sites that are neighbors', 'far apart on the chain.'),
    'limit': (2, 'The reach must extend to', 'generation order stretches furthest.'),
    'group': (4, 'It groups the sites', 'and folds each shell.',
              ['It groups the sites at equal lattice distance from a base site into distance shells,']),
    'outward': (4, 'It groups the sites', 'and folds each shell.',
                ['generates the shells from the nearest outward,']),
    'folding': (4, 'It groups the sites', 'and folds each shell.', ['and folds each shell.']),
    'hidden': (13, 'Below it, every bond spanning', 'miss this structural error.'),
    'accuracy': (13, 'What reach suffices at', 'finite accuracy?'),
    'oldest': (2, 'a contiguous window must reach', 'to an ungenerated one.'),
    'probe': (2, 'Mixed differences of the model', 'without reference samples.'),
    'exponents': (13, 'All four effective exponent estimates', 'combined standard errors.'),
    'correction': (13, 'Without importance weights,', 'needed at this size.'),
    'exceptions': (13, 'In two of six trained', 'threshold on the same target.'),
    'intervention': (13, 'At criticality, reweighting', 'by about 0.07 each.'),
}


def key(text):
    """Comparison form: no whitespace and no hyphens, so line-break hyphenation never blocks a match."""
    return re.sub(r'[\s\-‐]+', '', unicodedata.normalize('NFKC', text))


def joined(ws, a, z, corpus):
    """Excerpt text with line-break hyphens resolved; a hyphen stays if the paper writes the compound inline."""
    out = []
    for i in range(a, z + 1):
        word = ws[i]['text']
        if out and out[-1].endswith('-') and ws[i - 1]['line'] != ws[i]['line']:
            head = out.pop()
            compound = re.sub(r'\W+$', '', head + word)
            out.append(head + word if compound in corpus else head[:-1] + word)
        else:
            out.append(word)
    return ' '.join(out)


def words(page):
    xml = subprocess.run(['pdftotext', '-f', str(page), '-l', str(page), '-bbox-layout', str(PDF), '-'],
                         capture_output=True, text=True, check=True).stdout
    # Poppler emits XML-forbidden control glyphs in the equation on page 6.
    root = ET.fromstring(re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f]', '\ufffd', xml))
    out = []
    for b, block in enumerate(root.iter(NS + 'block')):
        box = tuple(float(block.get(k)) for k in ('xMin', 'yMin', 'xMax', 'yMax'))
        for line in block.iter(NS + 'line'):
            ln = len({w['line'] for w in out})
            for w in line.iter(NS + 'word'):
                out.append({'text': w.text, 'line': ln, 'block': box,
                            'box': tuple(float(w.get(k)) for k in ('xMin', 'yMin', 'xMax', 'yMax'))})
    return out


def span(ws, first, last, start=0):
    """Indices of the words from `first` to `last`, matched without whitespace."""
    chars, owner = [], []
    for i, w in enumerate(ws):
        k = key(w['text'])
        chars.append(k)
        owner += [i] * len(k)
    flat = ''.join(chars)
    a = flat.find(key(first), sum(len(c) for c in chars[:start]))
    if a < 0:
        raise SystemExit(f'not found: {first!r}')
    z = flat.find(key(last), a)
    if z < 0:
        raise SystemExit(f'not found after {first!r}: {last!r}')
    return owner[a], owner[z + len(key(last)) - 1]


def band(ws, line):
    """Top and bottom of a text line from its body-size words."""
    boxes = [w['box'] for w in ws if w['line'] == line]
    body = [b for b in boxes if b[3] - b[1] < BODY] or boxes
    return statistics.median(b[1] for b in body), statistics.median(b[3] for b in body)


def marks(ws, a, z):
    out = []
    for line in sorted({ws[i]['line'] for i in range(a, z + 1)}):
        sel = [ws[i]['box'] for i in range(a, z + 1) if ws[i]['line'] == line]
        top, bottom = band(ws, line)
        out.append([min(b[0] for b in sel), top, max(b[2] for b in sel), bottom])
    return out


def edge(gray, x0, x1, row, step, limit):
    """Cut row between the excerpt's ink at `row` and the next ink found moving by `step`."""
    w, h = gray.size
    px = gray.load()

    def inked(y):
        return any(px[x, y] < INK for x in range(x0, x1 + 1))
    y = row
    while 0 < y < h - 1 and inked(y):
        y += step
    clear = y
    while 0 < y < h - 1 and abs(y - clear) < limit and not inked(y):
        y += step
    if abs(y - clear) >= limit or not 0 < y < h - 1:
        return clear + step * limit // 3
    return (clear + y) // 2


def render(page, dpi, folder):
    stem = Path(folder) / f'p{page}-{dpi}'
    subprocess.run(['pdftocairo', '-png', '-singlefile', '-r', str(dpi), '-f', str(page), '-l', str(page),
                    str(PDF), str(stem)], check=True)
    return Image.open(f'{stem}.png').convert('RGB')


def build():
    OUT.mkdir(parents=True, exist_ok=True)
    data, pages = {}, {}
    corpus = subprocess.run(['pdftotext', str(PDF), '-'], capture_output=True, text=True, check=True).stdout
    with tempfile.TemporaryDirectory(dir=Path.home() / 'ai_tmp') as folder:
        for cue, (page, first, last, *rest) in CUES.items():
            phrases = rest[0] if rest and rest[0] else None
            opts = rest[1] if len(rest) > 1 else {}
            if page not in pages:
                pages[page] = (words(page), render(page, CROP_DPI, folder))
                render(page, PAGE_DPI, folder).save(OUT / f'{page}.webp', quality=82, method=6)
            ws, image = pages[page]
            a, z = span(ws, first, last)
            if phrases:
                cursor, boxes = a, []
                for p in phrases:
                    i, j = span(ws, p.split()[0], p, cursor)
                    boxes += marks(ws, i, j)
                    cursor = j + 1
            else:
                boxes = marks(ws, a, z)
            lines = sorted({ws[i]['line'] for i in range(a, z + 1)})
            bx0, _, bx1, _ = ws[a]['block']
            for i in range(a, z + 1):
                bx0, bx1 = min(bx0, ws[i]['block'][0]), max(bx1, ws[i]['block'][2])
            s = CROP_DPI / 72
            x0, x1 = bx0 - 3, bx1 + 3
            gray = image.convert('L')
            (t0, b0), (t1, b1) = band(ws, lines[0]), band(ws, lines[-1])
            top = edge(gray, round(bx0 * s), round(bx1 * s), round((t0 + b0) / 2 * s), -1, round(9 * s)) / s
            bottom = edge(gray, round(bx0 * s), round(bx1 * s), round((t1 + b1) / 2 * s), 1, round(9 * s)) / s
            crop = image.crop((round(x0 * s), round(top * s), round(x1 * s), round(bottom * s)))
            if opts.get('mask'):
                pen = ImageDraw.Draw(crop)
                for i, w in enumerate(ws):
                    if w['line'] in lines and not a <= i <= z:
                        lt, lb = band(ws, w['line'])
                        wx0, wy0, wx1, wy1 = w['box']
                        pen.rectangle(((wx0 - x0) * s - 2, (min(lt, wy0) - top - 1) * s,
                                       (wx1 - x0) * s + 2, (max(lb, wy1) - top + 1) * s), fill='white')
            crop.save(OUT / f'{cue}.webp', quality=88, method=6)
            r = lambda v: round(v, 2)
            data[cue] = {'page': page, 'region': [r(x0), r(top), r(x1 - x0), r(bottom - top)],
                         'marks': [[r(v) for v in m] for m in boxes],
                         'text': joined(ws, a, z, corpus)}
    DATA.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n')
    used = {f'{c}.webp' for c in data} | {f'{p}.webp' for p in pages}
    for stale in OUT.glob('*.webp'):
        if stale.name not in used:
            stale.unlink()


if __name__ == '__main__':
    build()
