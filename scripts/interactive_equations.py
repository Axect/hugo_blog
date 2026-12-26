"""Compile the lecture's display equations with latex and dvisvgm (no remote fonts)."""
from html import escape
import json
from pathlib import Path
import re
import subprocess
import tempfile

PREAMBLE = r'''\documentclass[10pt]{article}
\usepackage{amsmath,amssymb,xcolor}
\definecolor{ink}{HTML}{123F66}
\definecolor{brick}{HTML}{B63724}
\pagestyle{empty}
\begin{document}
'''


def build(equations, output, manifest_path):
    output.mkdir(parents=True, exist_ok=True)
    scratch = Path.home() / 'ai_tmp/interactive-equations'
    scratch.mkdir(parents=True, exist_ok=True)
    manifest = {}
    with tempfile.TemporaryDirectory(dir=scratch) as tmp:
        folder = Path(tmp)
        body = ''.join(r'\noindent{\color{ink}$\displaystyle ' + tex + r'$}\newpage' + '\n'
                       for tex in equations.values())
        (folder / 'lecture.tex').write_text(PREAMBLE + body + r'\end{document}')
        subprocess.run(['latex', '-no-shell-escape', '-interaction=nonstopmode', '-halt-on-error', 'lecture.tex'],
                       cwd=tmp, check=True)
        subprocess.run(['dvisvgm', '--no-fonts', '--exact-bbox', '--page=1-', '--precision=4',
                        '--output=eq-%p.svg', 'lecture.dvi'], cwd=tmp, check=True)
        pages = sorted(folder.glob('eq-*.svg'), key=lambda p: int(p.stem.split('-')[1]))
        for (name, tex), page in zip(equations.items(), pages, strict=True):
            svg = page.read_text()
            view = re.search(r'''viewBox=['"]([^'"]+)''', svg)[1]
            _, _, width, height = map(float, view.split())
            svg = svg.replace('</svg>', f'<title>{escape(tex)}</title></svg>')
            (output / f'{name}.svg').write_text(svg)
            manifest[name] = {'tex': tex, 'width': round(width / 9.963, 3), 'height': round(height / 9.963, 3)}
    manifest_path.write_text(json.dumps(manifest, indent=2) + '\n')
