"""Rebuild the lecture's OFL subsets with fontTools and woff2_compress."""
from pathlib import Path
import subprocess
import tempfile
from fontTools import subset
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'static/interactive/fonts'
TTF = Path('/usr/share/fonts/TTF')
CHALK = Path.home() / '.local/share/fonts/chalk'


def build():
    corpus = ''.join(p.read_text() for pattern in ('content/posts/**/*.md', 'layouts/posts/interactive.html',
                     'static/*/*.js', 'static/*/*.css') for p in ROOT.glob(pattern))
    korean = {ord(c) for c in corpus if 0xac00 <= ord(c) <= 0xd7a3}
    latin = set(range(32, 127)) | {ord(c) for c in corpus if ord(c) < 0x3000} | set(map(ord, 'Σᴄ⅕≈▶'))
    faces = [('hand', CHALK / 'Kalam-Regular.ttf', latin),
             ('hand-kr', TTF / 'NanumBarunpenB.ttf', korean),
             ('type', TTF / 'Pretendard-Regular.ttf', korean | latin),
             ('type-strong', TTF / 'Pretendard-SemiBold.ttf', korean | latin),
             ('digits', TTF / 'JetBrainsMono-Medium.ttf', latin)]
    notices = []
    scratch = Path.home() / 'ai_tmp/interactive-fonts'
    scratch.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=scratch) as folder:
        for name, path, chars in faces:
            font = TTFont(path)
            notices.append(font['name'].getDebugName(0))
            options = subset.Options()
            options.layout_features.append('tnum')
            sub = subset.Subsetter(options)
            sub.populate(unicodes=chars)
            sub.subset(font)
            for record in font['name'].names:
                if record.nameID in (1, 3, 4, 6, 16):
                    record.string = ('AxectLesson-' + name).encode(record.getEncoding())
            dest = Path(folder) / (name + '.ttf')
            font.save(dest)
            subprocess.run(['woff2_compress', dest], check=True)
            dest.with_suffix('.woff2').replace(OUT / (name + '.woff2'))
    licenses = Path('/usr/share/licenses')
    ofl = (licenses / 'ttf-pretendard/LICENSE').read_text()
    nanum = (licenses / 'ttf-nanum/LICENSE').read_text().splitlines()[1]
    (OUT / 'OFL.txt').write_text('AxectLesson subsets of Kalam, NanumBarunpen, Pretendard and JetBrains Mono.\n'
                                 + '\n'.join(dict.fromkeys(notices)) + '\n' + nanum + '\n\n' + ofl)


if __name__ == '__main__':
    build()
