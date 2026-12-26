"""Generate the activity boards from public GitHub data, or --snapshot calendar.json."""
import argparse
import json
import re
from datetime import date, datetime, timedelta, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.request import Request, urlopen

from classic import CELL, bevel, cell_defs, use

URL = "https://github.com/users/Corday-nkusky/contributions"
ASSETS = Path(__file__).resolve().parents[1] / "assets"


class Calendar(HTMLParser):
    """Join each dated grid cell to its contribution tooltip by ID."""

    def __init__(self):
        super().__init__()
        self.days = {}
        self.counts = {}
        self.current = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "td" and "data-date" in attrs:
            self.days[attrs["id"]] = date.fromisoformat(attrs["data-date"])
        if tag == "tool-tip":
            self.current = attrs.get("for")

    def handle_data(self, text):
        if self.current in self.days:
            match = re.match(r"\s*(No|[\d,]+) contributions? on ", text)
            if match:
                count = match[1].replace(",", "")
                self.counts[self.days[self.current]] = 0 if count == "No" else int(count)

    def handle_endtag(self, tag):
        if tag == "tool-tip":
            self.current = None


def public_counts():
    parser = Calendar()
    request = Request(URL, headers={"Accept-Language": "en-US"})
    with urlopen(request, timeout=30) as response:
        parser.feed(response.read().decode("utf-8"))
    parser.close()
    dates = sorted(parser.counts)
    if len(dates) != len(parser.days) or not 364 <= len(dates) <= 372:
        raise ValueError("Expected a year of public daily contribution counts")
    today = datetime.now(timezone.utc).date()
    if not 0 <= (today - dates[-1]).days <= 1:
        raise ValueError("Unexpected end date of GitHub's contribution graph")
    return parser.counts


def board(counts):
    """Columns start on Sunday. Future days in the final column are absent."""
    end = max(counts)
    start = end - timedelta(days=15 * 7 + (end.weekday() + 1) % 7)
    cells = {}
    for i in range((end - start).days + 1):
        count = counts.get(start + timedelta(days=i))
        if type(count) is not int or count < 0:
            raise ValueError("Missing or invalid contribution count")
        cells[divmod(i, 7)] = count
    return start, end, cells


def adjacent(cells, x, y):
    return sum(cells.get((x + dx, y + dy), 0) > 0
               for dx in (-1, 0, 1) for dy in (-1, 0, 1) if dx or dy)


THEMES = {
    "dark": {"text": "#e6edf3", "muted": "#b0b8c1"},
    "light": {"text": "#1f2328", "muted": "#505961"},
}


def render(start, end, cells, theme, narrow=False):
    values = cells.values()
    active = sum(count > 0 for count in values)
    total, peak = sum(values), max(values)
    ink, muted = theme["text"], theme["muted"]
    width, height = (560, 508) if narrow else (1120, 248)
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
        f'width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" '
        'font-family="system-ui, Microsoft YaHei, PingFang SC, sans-serif">',
        f'<title>近 16 周共贡献 {total} 次，活跃 {active} 天，单日最高 {peak} 次</title>',
        f'<desc>{start} 至 {end}。每列从周日开始。未翻开的格子是活跃日，数字表示周围八格中的活跃天数。</desc>',
        '<defs>', *cell_defs(), '</defs>',
        '<g transform="translate(12 0)">' if narrow else '<g>',
        bevel(0, 0, 536, 248, 5),
        bevel(7, 7, 522, 234, 5, '#848484', inset=True),
        '<g transform="translate(12 12) scale(2)">',
    ]
    for (x, y), count in cells.items():
        near = adjacent(cells, x, y)
        tile = 'tile' if count else f'n{near}' if near else 'open'
        svg.append(use(tile, CELL*x, CELL*y))

    svg.append('</g></g>')
    svg.append('<g transform="translate(6 267)">' if narrow else '<g transform="translate(568 5)">')
    svg.append(f'<text x="0" y="34" font-size="28" font-weight="650" fill="{ink}">近 16 周</text>')
    svg.append(f'<text x="548" y="33" text-anchor="end" font-size="22" font-family="Consolas,monospace" '
               f'fill="{muted}">{start:%Y.%m.%d} – {end:%Y.%m.%d}</text>')
    for x, number, label in (
        (0, total, "贡献次数"),
        (198, active, "活跃天数"),
        (398, peak, "单日最高"),
    ):
        size = min(58, 260//len(str(number)))
        svg.append(f'<text x="{x}" y="115" font-size="{size}" font-family="Consolas,monospace" '
                   f'font-weight="700" fill="{ink}">{number}</text>')
        svg.append(f'<text x="{x}" y="154" font-size="23" fill="{muted}">{label}</text>')
    for x, key, text in ((0, 'tile', '活跃日'), (198, 'n2', '相邻的 8 格里有 2 个活跃日')):
        svg.append(f'<g transform="translate({x} 196) scale(2)">{use(key)}</g>')
        svg.append(f'<text x="{x+43}" y="220" font-size="22" fill="{muted}">{text}</text>')
    svg.append("</g></svg>")
    return "\n".join(svg) + "\n"


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--snapshot", type=Path, help='Offline JSON file mapping YYYY-MM-DD to counts')
    args = cli.parse_args()
    if args.snapshot:
        data = json.loads(args.snapshot.read_text(encoding="utf-8"))
        counts = {date.fromisoformat(day): count for day, count in data.items()}
    else:
        counts = public_counts()
    start, end, cells = board(counts)
    ASSETS.mkdir(exist_ok=True)
    for name, theme in THEMES.items():
        for layout in ("", "mobile-"):
            image = render(start, end, cells, theme, narrow=bool(layout))
            (ASSETS / f"activity-{layout}{name}.svg").write_bytes(image.encode("utf-8"))
    print(f"{start} to {end}: {sum(cells.values())} contributions")
