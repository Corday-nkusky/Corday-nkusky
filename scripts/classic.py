"""Small, shared vector primitives for the banner and activity calendar."""

import json
from pathlib import Path

SILVER = "#c0c0c0"
EDGE = "#808080"
WHITE = "#ffffff"
CELL = 16

# Qt-rendered MetaSweeper digits, see third_party/metasweeper/NOTICE.md.
DIGITS = json.loads(Path(__file__).with_name('digits.json').read_text(encoding='utf-8'))


def rect(x, y, w, h, fill):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}"/>'


def path(d, fill):
    return f'<path d="{d}" fill="{fill}"/>'


def use(name, x=0, y=0):
    return f'<use xlink:href="#{name}" x="{x}" y="{y}"/>'


def bevel(x, y, w, h, rim, fill=SILVER, *, inset=False):
    """Square bevel with two continuous facets, including the corners."""
    left, right = (EDGE, WHITE) if inset else (WHITE, EDGE)
    r, b = x + w, y + h
    return (rect(x, y, w, h, right)
            + path(f'M{x} {y}H{r}l-{rim} {rim}H{x+rim}V{b-rim}L{x} {b}Z', left)
            + rect(x+rim, y+rim, w-2*rim, h-2*rim, fill))


def cell_defs():
    yield '<g id="tile">' + bevel(0, 0, CELL, CELL, 2) + '</g>'
    yield ('<g id="open">' + rect(0, 0, CELL, CELL, EDGE)
           + rect(1, 1, CELL-1, CELL-1, SILVER) + '</g>')
    yield '<!-- Digit artwork: eee555/Metasweeper 329eb23, see third_party/metasweeper/NOTICE.md and LICENSE -->'
    for n, (color, outline) in enumerate(DIGITS['cell'], 1):
        yield (f'<g id="n{n}">' + use('open')
               + f'<path fill="{color}" fill-rule="evenodd" d="{outline}"/></g>')


def display_defs():
    """Native 13 by 23 red counter digits."""
    for n, (unlit, lit) in enumerate(DIGITS['led']):
        yield (f'<g id="led{n}">' + path(unlit, '#800000') +
               path(lit, '#ff0000') + '</g>')
