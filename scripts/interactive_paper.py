"""Build paper excerpts and page-coordinate highlights from a text PDF.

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
import tempfile
import unicodedata
import xml.etree.ElementTree as ET
from PIL import Image, ImageDraw

CROP_DPI, PAGE_DPI = 216, 108      # 3x for excerpts, 1.5x for full pages
BODY = 10.5                        # body text word boxes are 9.96 pt tall
INK = 200                          # gray level below which a pixel counts as ink
NS = '{http://www.w3.org/1999/xhtml}'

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


def words(pdf, page):
    xml = subprocess.run(['pdftotext', '-f', str(page), '-l', str(page), '-bbox-layout', str(pdf), '-'],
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
    page_node = root.find('.//' + NS + 'page')
    size = [float(page_node.get(k)) for k in ('width', 'height')]
    return out, size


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


def render(pdf, page, dpi, folder):
    stem = Path(folder) / f'p{page}-{dpi}'
    subprocess.run(['pdftocairo', '-png', '-singlefile', '-r', str(dpi), '-f', str(page), '-l', str(page),
                    str(pdf), str(stem)], check=True)
    return Image.open(f'{stem}.png').convert('RGB')


def build(pdf, cues, output, manifest_path):
    output.mkdir(parents=True, exist_ok=True)
    data, pages = {}, {}
    corpus = subprocess.run(['pdftotext', str(pdf), '-'], capture_output=True, text=True, check=True).stdout
    scratch = Path.home() / 'ai_tmp/interactive-paper'
    scratch.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=scratch) as folder:
        for cue, (page, first, last, *rest) in cues.items():
            phrases = rest[0] if rest and rest[0] else None
            opts = rest[1] if len(rest) > 1 else {}
            if page not in pages:
                pages[page] = (words(pdf, page), render(pdf, page, CROP_DPI, folder))
                render(pdf, page, PAGE_DPI, folder).save(output / f'{page}.webp', quality=82, method=6)
            (ws, size), image = pages[page]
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
            crop.save(output / f'{cue}.webp', quality=88, method=6)
            r = lambda v: round(v, 2)
            data[cue] = {'page': page, 'region': [r(x0), r(top), r(x1 - x0), r(bottom - top)],
                         'marks': [[r(v) for v in m] for m in boxes],
                         'text': joined(ws, a, z, corpus)}
            if size != [612, 792]:
                data[cue]['size'] = size
    manifest_path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n')
