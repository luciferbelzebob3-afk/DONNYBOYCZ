#!/usr/bin/env python3
"""Render the website gallery of the shipped DONNY BOY animations for one release.

Reads the SD animation manifest, writes one GIF per animation to site/assets/<version>/ and
rewrites the gallery blocks of the README and web templates, so the published gallery always
matches what the release ships. Run it after the animations are final:

    python scripts/donny_site_gallery.py 1.0.7
"""

import re
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
EXTERNAL = ROOT / 'assets/dolphin/external'
TEMPLATES = ROOT / '.donny/templates'
SCALE = 3
# Pixel on, pixel off: the green backlight the earlier galleries used.
INK, BACKLIGHT = (7, 17, 12), (119, 221, 151)

GROUPS = [
    ('DB_DS_', 'DARK SIGNAL'),
    ('DB_Kluk_', 'Kluk v kapuci'),
    ('DB_Auto_', 'Automobilové scény'),
    ('DB_Cinema_', 'Filmové scény'),
]
# name -> (file slug, caption); slugs of earlier releases are kept so old links stay readable.
CAPTIONS = {
    'DB_DS_Kapuce_128x64': ('kapuce', 'Kapuce'),
    'DB_DS_Vysilac_128x64': ('nocni-vysilac', 'Noční vysílač'),
    'DB_DS_Radar_128x64': ('radar', 'Radar'),
    'DB_DS_Logo_128x64': ('donny-boy', 'DONNY BOY'),
    'DB_Kluk_Dech_128x64': ('dech-a-pohled', 'Dech a pohled'),
    'DB_Kluk_Matrix_128x64': ('matrix', 'Matrix'),
    'DB_Kluk_Stin_128x64': ('kluk-ve-stinu', 'Kluk ve stínu'),
    'DB_Kluk_3D_128x64': ('prostorova-kapuce', 'Prostorová kapuce'),
    'DB_Auto_Noc_128x64': ('nocni-auto', 'Noční auto'),
    'DB_Auto_Budiky_128x64': ('pristrojova-deska', 'Přístrojová deska'),
    'DB_Auto_Jizda_128x64': ('nocni-jizda', 'Noční jízda'),
    'DB_Cinema_Tunel_128x64': ('tunel', 'Tunel'),
    'DB_Cinema_Kostka_128x64': ('kostka', 'Kostka'),
    'DB_Cinema_Planeta_128x64': ('planeta', 'Planeta'),
    'DB_Cinema_Mesto_128x64': ('mesto', 'Město'),
}
START, END = '<!-- GALERIE:ZACATEK -->', '<!-- GALERIE:KONEC -->'


def caption(name):
    if name in CAPTIONS:
        return CAPTIONS[name]
    words = re.sub(r'_\d+x\d+$', '', name).split('_')[2:] or [name]
    return '-'.join(w.lower() for w in words), ' '.join(words)


def meta(folder):
    fields = {}
    for line in (folder / 'meta.txt').read_text().splitlines():
        if ': ' in line and not line.startswith('#'):
            key, value = line.split(': ', 1)
            fields[key] = value
    return fields


def render(folder, target):
    fields = meta(folder)
    passive = int(fields['Passive frames'])
    order = [int(x) for x in fields['Frames order'].split()][:passive]
    duration = round(1000 / int(fields['Frame rate']))
    frames = []
    for index in order:
        with Image.open(folder / f'frame_{index}.png') as image:
            mono = image.convert('1')
        rgb = Image.new('RGB', mono.size, BACKLIGHT)
        rgb.paste(INK, mask=mono.point(lambda v: 255 if v == 0 else 0, '1'))
        frames.append(rgb.resize((mono.width * SCALE, mono.height * SCALE), Image.Resampling.NEAREST)
                      .quantize(colors=2, method=Image.Quantize.FASTOCTREE))
    target.parent.mkdir(parents=True, exist_ok=True)
    frames[0].save(target, save_all=True, append_images=frames[1:], duration=duration, loop=0,
                   optimize=False, disposal=1)


def shipped():
    names = re.findall(r'^Name: (DB_[^\r\n]+)$', (EXTERNAL / 'manifest.txt').read_text(), re.M)
    groups = []
    for prefix, title in GROUPS:
        members = [n for n in names if n.startswith(prefix)]
        if members:
            groups.append((title, members))
    grouped = {n for _, members in groups for n in members}
    rest = [n for n in names if n not in grouped]
    if rest:
        groups.append(('Další scény', rest))
    return names, groups


def replace_block(path, block):
    text = path.read_text()
    if text.count(START) != 1 or text.count(END) != 1:
        raise SystemExit(f'{path}: chybi znacky galerie')
    head, rest = text.split(START)
    _, tail = rest.split(END)
    path.write_text(head + START + '\n' + block + END + tail)


def main(version):
    names, groups = shipped()
    html, markdown = [], []
    for title, members in groups:
        items = [(n, *caption(n)) for n in members]
        for name, slug, _ in items:
            render(EXTERNAL / name, ROOT / f'site/assets/{version}/{slug}.gif')
        html.append(f'<h3>{title}</h3>\n<div class="preview-grid">\n' + ''.join(
            f'<figure><img src="assets/{{{{VERSION}}}}/{slug}.gif" width="384" height="192" '
            f'alt="Animace plochy {text}" loading="lazy" decoding="async"><figcaption>{text}</figcaption></figure>\n'
            for _, slug, text in items) + '</div>\n')
        markdown.append(f'### {title}\n\n| ' + ' | '.join(t for _, _, t in items) + ' |\n| '
                        + ' | '.join(':---:' for _ in items) + ' |\n| ' + ' | '.join(
            f'<img src="site/assets/{{{{VERSION}}}}/{slug}.gif" alt="{text}" width="256">'
            for _, slug, text in items) + ' |\n\n')
    replace_block(TEMPLATES / 'index.html.in', ''.join(html))
    replace_block(TEMPLATES / 'README.md.in', ''.join(markdown))
    print(f'Galerie {version}: {len(names)} animaci ve {len(groups)} skupinach.')


if __name__ == '__main__':
    if len(sys.argv) != 2 or not re.fullmatch(r'\d+\.\d+\.\d+a?', sys.argv[1]):
        raise SystemExit('Pouziti: donny_site_gallery.py <verze>')
    main(sys.argv[1])
