"""Compile the lecture's display equations with latex and dvisvgm (no remote fonts)."""
from html import escape
import json
from pathlib import Path
import re
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'static/neural/equations'
EQUATIONS = {
    'magnetization': r'm=\frac{1}{N}\sum_{i=1}^{N}\sigma_i,\qquad\sigma_i\in\{-1,+1\}',
    'score': r'\boldsymbol{\sigma}\sim q_\theta,\qquad\beta H(\boldsymbol{\sigma})+\ln q_\theta(\boldsymbol{\sigma})',
    'variational': r'\begin{aligned}\mathcal L_\beta(\theta)&=\mathbb E_{q_\theta}\bigl[\beta H+\ln q_\theta\bigr]\\&=\beta\langle H\rangle_{q_\theta}-S(q_\theta),\\ S(q_\theta)&=-\mathbb E_{q_\theta}[\ln q_\theta].\end{aligned}',
    'reverse': r'\begin{aligned}D_{\rm KL}(q_\theta\Vert p_\beta)&=\mathbb E_{q_\theta}\!\left[\ln\frac{q_\theta}{p_\beta}\right]\\&=\mathbb E_{q_\theta}[\ln q_\theta+\beta H]+\ln Z_\beta\\&={\color{brick}\mathcal L_\beta(\theta)+\ln Z_\beta}\geq 0.\end{aligned}',
    'window': r'W_t(r)=\{\max(1,t-r),\ldots,t-1\}',
    'boltzmann': r'p(\boldsymbol{\sigma})=\frac{e^{-\beta H(\boldsymbol{\sigma})}}{Z},\qquad \beta=\frac{1}{k_{\mathrm B}T}',
    'ising': r'H(\boldsymbol{\sigma})=-J\sum_{\{i,j\}\in\mathcal B}\sigma_i\sigma_j,\qquad J>0',
    'local': r'H_i(s)=-J\,s\underbrace{\sum_{j\sim i}\sigma_j}_{h_i},\quad s=\pm1',
    'heat': r'p_i(+1\mid h_i)=\frac{e^{\beta Jh_i}}{e^{\beta Jh_i}+e^{-\beta Jh_i}}',
    'row-max': r'R(\pi)=\max\{1,1,1,3\}=3',
    'fold-max': r'R(\pi)=\max\{2,1,2,1\}=2',
    'order': r'\pi\colon\Lambda\longrightarrow\{1,\ldots,N\},\qquad t=\pi(x),\quad x_t=\pi^{-1}(t)',
    'product': r'p(\boldsymbol{\sigma})=\prod_{t=1}^{N}p\bigl(\sigma_{x_t}\mid\sigma_{x_1},\ldots,\sigma_{x_{t-1}}\bigr)',
    'spatial': r'\begin{aligned}p(\sigma_3\mid {\color{gray}\sigma_1},\sigma_2,\sigma_4)&=p(\sigma_3\mid\sigma_2,\sigma_4)\\&\propto e^{K\sigma_3(\sigma_2+\sigma_4)}\end{aligned}',
    'sequential': r'\begin{aligned}p(\sigma_3\mid {\color{brick}\sigma_1},\sigma_2)&\propto e^{K\sigma_2\sigma_3}\!\sum_{\sigma_4=\pm1}e^{K\sigma_4({\color{brick}\sigma_1}+\sigma_3)}\\&=e^{K\sigma_2\sigma_3}\,2\cosh\!\bigl[K({\color{brick}\sigma_1}+\sigma_3)\bigr]\end{aligned}',
    'induced': r'\begin{aligned}p(\sigma_3\mid\sigma_1,\sigma_2)&\propto e^{K\sigma_2\sigma_3+{\color{brick}K^{\prime}\sigma_1\sigma_3}}\\ {\color{brick}K^{\prime}}&=\tfrac12\ln\cosh(2K)\end{aligned}',
    'restore': r'p(\boldsymbol{\sigma})=p(\sigma_1,\sigma_2,\sigma_3)\,p(\sigma_4\mid\sigma_1,\sigma_2,\sigma_3)',
    'span': r'R(\pi)=\max_{\{x,y\}\in\mathcal B}\bigl|\pi(x)-\pi(y)\bigr|',
    'short': r'r=2<R(\pi)=3',
    'enough': r'r=2=R(\pi)',
    'log': r'\log q(\boldsymbol{\sigma})=\sum_{t=1}^{N}\log q_t(\sigma_t\mid\boldsymbol{\sigma}_{W_t})',
    'past': r'P_t=\{x:\exists\,y\sim x,\ \pi(x)<t\leq\pi(y)\}',
    'width': r'R(\pi)=\max_{t:\,P_t\ne\varnothing}\!\Bigl[t-\min_{x\in P_t}\pi(x)\Bigr]',
    'threshold': r'p\in\mathcal Q_r(\pi)\quad\Longleftrightarrow\quad {\color{brick}r\geq R(\pi)}',
    'q10-up': r'q_{10}(\sigma_{10}\mid\sigma_3,\ldots,\sigma_9)\qquad {\color{brick}e^{+K\sigma_{10}}}',
    'q10-down': r'q_{10}(\sigma_{10}\mid\sigma_3,\ldots,\sigma_9)\qquad {\color{brick}e^{-K\sigma_{10}}}',
    'sufficient': r't-\pi(x)\leq\pi(y)-\pi(x)\leq R(\pi)',
    'minimum': r'\min_{\pi}R(\pi)=2L-1\qquad(L\geq3)',
    'odds': r'C_{FJ}(b)=\frac14\ln\frac{q(+,+\mid b)\,q(-,-\mid b)}{q(+,-\mid b)\,q(-,+\mid b)}',
    'ess': r'\mathrm{ESS}=\frac{\bigl(\sum_i\omega_i\bigr)^2}{n\sum_i\omega_i^2},\qquad\omega_i=\frac{e^{-\beta H(\boldsymbol{\sigma}^{(i)})}}{q_\theta(\boldsymbol{\sigma}^{(i)}\mid\beta)}',
    'volume': r'R_{\mathrm{raster}}=L^2(L-1)\sim L^3',
    'area': r'R_{\mathrm{KR}}=O(L^2)=O(N^{2/3})',
}

# Fig. 1 permits every permutation of the four physical sites.
for site in range(1, 5):
    for turn in range(1, 5):
        EQUATIONS[f'rank-{site}-{turn}'] = rf'\pi({site})={turn}'

# The order and selected turn can change independently in the live illustration.
for order in ('1234', '1423'):
    for t, site in enumerate(order, 1):
        EQUATIONS[f'map-{order}-{t}'] = rf't=\pi({site})={t}\quad\Longleftrightarrow\quad x_{t}={site}'
        past = ','.join(rf'\sigma_{x}' for x in order[:t-1])
        given = r'\mid ' + past if past else ''
        EQUATIONS[f'factor-{order}-{t}'] = rf't=\pi({site})={t}\colon\quad p(\sigma_{site}{given})'

PREAMBLE = r'''\documentclass[10pt]{article}
\usepackage{amsmath,amssymb,xcolor}
\definecolor{ink}{HTML}{123F66}
\definecolor{brick}{HTML}{B63724}
\pagestyle{empty}
\begin{document}
'''


def build():
    OUT.mkdir(exist_ok=True)
    scratch = Path.home() / 'ai_tmp/neural-equations'
    scratch.mkdir(parents=True, exist_ok=True)
    manifest = {}
    with tempfile.TemporaryDirectory(dir=scratch) as tmp:
        folder = Path(tmp)
        body = ''.join(r'\noindent{\color{ink}$\displaystyle ' + tex + r'$}\newpage' + '\n'
                       for tex in EQUATIONS.values())
        (folder / 'lecture.tex').write_text(PREAMBLE + body + r'\end{document}')
        subprocess.run(['latex', '-no-shell-escape', '-interaction=nonstopmode', '-halt-on-error', 'lecture.tex'],
                       cwd=tmp, check=True)
        subprocess.run(['dvisvgm', '--no-fonts', '--exact-bbox', '--page=1-', '--precision=4',
                        '--output=eq-%p.svg', 'lecture.dvi'], cwd=tmp, check=True)
        pages = sorted(folder.glob('eq-*.svg'), key=lambda p: int(p.stem.split('-')[1]))
        for (name, tex), page in zip(EQUATIONS.items(), pages, strict=True):
            svg = page.read_text()
            view = re.search(r'''viewBox=['"]([^'"]+)''', svg)[1]
            _, _, width, height = map(float, view.split())
            svg = svg.replace('</svg>', f'<title>{escape(tex)}</title></svg>')
            (OUT / f'{name}.svg').write_text(svg)
            manifest[name] = {'tex': tex, 'width': round(width / 9.963, 3), 'height': round(height / 9.963, 3)}
    (ROOT / 'data/lecture_math.json').write_text(json.dumps(manifest, indent=2) + '\n')


if __name__ == '__main__':
    build()
