"""Rebuild digits.json using PyQt5. The daily activity refresh does not need Qt.

Adapted on 2026-12-26 from eee555/Metasweeper, see third_party/metasweeper.
Only the supplied SVG and PNG sources are inputs to this conversion.
"""
import json
from pathlib import Path
from xml.etree import ElementTree as ET

from PyQt5.QtGui import QImage, QPainter
from PyQt5.QtSvg import QSvgRenderer

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / 'third_party' / 'metasweeper'


def runs(width, height, ink):
    """Encode the solid horizontal runs in an icon as one integer path."""
    result = []
    for y in range(height):
        start = None
        for x in range(width + 1):
            if x < width and ink(x, y):
                if start is None:
                    start = x
            elif start is not None:
                result.append(f'M{start} {y}h{x-start}v1H{start}Z')
                start = None
    return ''.join(result)


def cell(n):
    source = (ART / f'cell{n}.svg').read_bytes()
    doc = ET.fromstring(source)
    paper, color = doc[1].attrib['fill'], doc[-1].attrib['fill']
    svg = QSvgRenderer(source)
    assert svg.isValid() and paper == '#c0c0c0'
    image = QImage(16, 16, QImage.Format_RGB32)
    image.fill(0)
    painter = QPainter(image)
    svg.render(painter)
    painter.end()
    # Select the nearer of the background and digit colors, excluding the grid.
    ink = tuple(bytes.fromhex(color[1:]))
    back = tuple(bytes.fromhex(paper[1:]))

    def foreground(x, y):
        if not x or not y:
            return False
        rgb = image.pixelColor(x, y).getRgb()[:3]
        return sum((2*v-f-b)*(f-b) for v,f,b in zip(rgb, ink, back)) >= 0

    return [color, runs(16, 16, foreground)]


def led(n):
    source = QImage()
    assert source.loadFromData((ART / f'LED{n}.png').read_bytes())
    assert (source.width(), source.height()) == (13*16, 23*16)
    return [runs(13, 23, lambda x, y: source.pixelColor(x*16+8, y*16+8).name() == color)
            for color in ('#800000', '#ff0000')]


if __name__ == '__main__':
    digits = {'cell': [cell(n) for n in range(1, 9)], 'led': [led(n) for n in range(10)]}
    Path(__file__).with_name('digits.json').write_bytes((json.dumps(digits, indent=2) + '\n').encode())
