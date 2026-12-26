"""Run with Python and ms-toollib==1.6.6 to rebuild the profile animation.

The custom 49x11 layout follows the timing of a 23-click beginner NF run.
Game coordinates are (row, column). SVG drawing uses (x, y).
"""
from pathlib import Path

from classic import CELL, bevel, cell_defs, display_defs, path, rect, use
import ms_toollib as ms

REPO = Path(__file__).resolve().parents[1]

GLYPHS = {
    'C': [14,17,16,16,16,17,14],
    'O': [14,17,17,17,17,17,14],
    'R': [30,17,17,30,20,18,18],
    'D': [30,17,17,17,17,17,30],
    'A': [14,17,17,31,17,17,17],
    'Y': [17,17,10,4,4,4,4]
}
# Down/up timings relative to first release, in ms. Only timings and the
# opening pattern transfer from an 8x8 NF run. All board coordinates are new.
# The AVF clamps the first press to t=0. Give that press a 42 ms visual lead.
ROUTE = [
    (0, 0, 4, 12),       (40, 120, 4, 28),   (180, 250, 6, 16),
    (300, 370, 4, 23),   # empty click on an open 2
    (450, 550, 3, 21),   (580, 670, 4, 21),  (740, 820, 3, 20),
    (870, 950, 4, 20),   (1010,1090, 3, 19), (1140,1230, 4, 19),
    (1330,1440, 6, 21),  (1500,1600, 8, 19), (1630,1690, 7, 19),
    (1770,1860, 6, 19),  (1900,1980, 7, 20), (2050,2130, 8, 20),
    (2170,2250, 3, 35),  (2320,2400, 4, 35), (2450,2530, 3, 36),
    (2580,2660, 4, 36),  (2750,2840, 3, 37), (2870,2960, 4, 37),
    (3010,3080, 4, 44),
]
FIRST = 330
CLICKS = [(FIRST+up, y, x) for down,up,y,x in ROUTE]
DOWNS = [FIRST-42] + [FIRST+down for down,_,_,_ in ROUTE[1:]]
END, DURATION = CLICKS[-1][0], 9100
COLS, ROWS = 49, 11
X, Y = 12, 58
WIDTH, HEIGHT = COLS*CELL + 2*X, Y + ROWS*CELL + 12

def solve():
    b = [[0]*COLS for _ in range(ROWS)]
    for i,letter in enumerate('CORDAY'):
        for y,n in enumerate(GLYPHS[letter]):
            for x in range(5):
                b[y+2][8*i+2+x] = -int(bool(n & (16 >> x)))
    b = ms.cal_board_numbers(b)
    mines = sum(n == -1 for row in b for n in row)
    bv = ms.cal_bbbv(b)
    assert mines == 93 and bv == 22 and len(CLICKS) == 23 and ms.cal_op(b) == 3
    assert ms.is_solvable(b,0,0)
    assert END - FIRST == 3080 and f'{1000*bv/(END-FIRST):.3f}' == '7.143'
    assert f'{bv/len(CLICKS):.3f}' == '0.957'
    v = [[10]*COLS for _ in range(ROWS)]
    frames = []
    for k,(t,y,x) in enumerate(CLICKS):
        assert DOWNS[k] < t and (not k or CLICKS[k-1][0] < DOWNS[k])
        if k < 3:
            assert b[y][x] == 0 and v[y][x] == 10  # fixed opening targets
        elif k == 3:
            assert v[y][x] == 2 and t-FIRST == 370
        else:
            _,safe,_ = ms.get_all_not_and_is_mine_on_board(v)
            assert (y,x) in safe and v[y][x] == 10
        nxt = ms.refresh_board(b,v,[(y,x)]) if k != 3 else v
        frame = [(i,j,n) for j,row in enumerate(nxt) for i,n in enumerate(row) if n!=v[j][i]]
        assert all(n==b[j][i] and 0<=n<=8 for i,j,n in frame)
        frames.append((t,frame))
        v=nxt
    assert [len(f) for _,f in frames] == [15,15,397,0]+[1]*19
    assert all((n==10)==(b[j][i]==-1) for j,row in enumerate(v) for i,n in enumerate(row))
    print('SOLVED · NF · 49 x 11 · 93 mines · 22 3BV · 3.080 s · 7.143 3BV/s · 23 clicks · 22 CE · IOE 0.957')
    print('New cells per release:',[len(f) for t,f in frames])
    return b,frames


def pc(ms):
    return f'{100*ms/DURATION:.5f}%'


def motion(spans):
    """One synchronized timeline. The static SVG is always the solved word."""
    rules = []

    def animate(name, keys, easing="steps(1,end)"):
        rules.append(f'@keyframes {name}{{{keys}}}'
                     f'.{name}{{animation:{name} {DURATION}ms {easing} infinite}}')

    def between(name, start, stop):
        animate(name, '0%{opacity:0}' + pc(start) + '{opacity:1}'
                + pc(stop) + ',100%{opacity:0}')

    for k, (t, _, _) in enumerate(CLICKS):
        animate(f'cover{k}', '0%{opacity:1}' + pc(t) + ',100%{opacity:0}')
    for k,(start,stop,_,_) in enumerate(spans):
        between(f'push{k}', start, stop)
    opened = ''.join(pc(down)+'{opacity:1}'+pc(t)+'{opacity:0}' for down,(t,_,_) in zip(DOWNS,CLICKS))
    animate('surprise', '0%{opacity:0}'+opened+'100%{opacity:0}')
    animate('victory', '0%{opacity:0}'+pc(END)+',100%{opacity:1}')
    animate('numbers', '0%,'+pc(END+530)+'{opacity:1}'+pc(END+1480)+',100%{opacity:0}', 'ease')
    animate('relief', '0%,'+pc(END+530)+'{opacity:0}'+pc(END+1480)+',100%{opacity:1}', 'ease')

    # Drive each wheel from the time of the first release, down to 0.01s.
    for place, unit in enumerate((1000, 100, 10)):
        keys = ['0%{transform:translateY(0)}']
        for digit in range(1, (END-FIRST)//unit+1):
            keys.append(pc(FIRST+digit*unit)+'{transform:translateY(-'+str(digit%10*24)+'px)}')
        keys.append('100%{transform:translateY(-'+str((END-FIRST)//unit%10*24)+'px)}')
        animate('wheel'+str(place), ''.join(keys))

    corners = []
    for time,x,y,opacity in cursor():
        corners.append(pc(time)+'{opacity:'+str(opacity)+';transform:translate('
                       +str(x)+'px,'+str(y)+'px)}')
    animate('pointer', ''.join(corners), 'linear')
    return '<style>@media (prefers-reduced-motion:no-preference){'+'\n'.join(rules)+'}</style>'


def cursor():
    # Long transfers begin before the button goes down and end on release.
    corners = [(0,153,95,0), (135,191,111,1)]
    for k, (t,row,col) in enumerate(CLICKS):
        x = X + CELL*col + 8 + (0,2,1,-1,-2)[k%5]
        y = Y + CELL*row + 8 + (1,-1,2,-2,0)[k%5]
        if k:
            prev, px, py, _ = corners[-1]
            distance = max(abs(px-x),abs(py-y))
            if distance >= 70:
                corners.append((prev+(t-prev)//2,(px+x)//2,(py+y)//2-7,1))
                corners.append((t-12,x,y,1))
            else:
                corners.append((DOWNS[k],x+1,y-1,1))
        else:
            corners.append((DOWNS[k],x,y,1))
        corners.extend([(t,x,y,1),(t+5,x,y,1)])
    corners.append((END+180,x+22,y+15,0))
    return corners


def depressions(frames):
    """Only cells still hidden under the pointer depress during a drag."""
    points = cursor()
    track = iter(zip(points,points[1:]))
    a,b = next(track)
    opened = set()
    spans = []
    for down,(up,frame) in zip(DOWNS,frames):
        for t in range(down,up,6):
            while t >= b[0]:
                a,b = next(track)
            ratio = (t-a[0]) / (b[0]-a[0])
            x = int((a[1]+(b[1]-a[1])*ratio-X)//CELL)
            y = int((a[2]+(b[2]-a[2])*ratio-Y)//CELL)
            if (x,y) in opened:
                continue
            if spans and spans[-1][1:] == [t,x,y]:
                spans[-1][1] = min(up,t+6)
            else:
                spans.append([t,min(up,t+6),x,y])
        opened.update((x,y) for x,y,_ in frame)
    return spans


def face(mood):
    # Keep this small enough to leave a silver border inside the button.
    outline = 'M6 0h5v1h2v1h1v1h1v1h1v2h1v5h-1v2h-1v1h-1v1h-1v1h-2v1H6v-1H4v-1H3v-1H2v-1H1v-2H0V6h1V4h1V3h1V2h1V1h2Z'
    center = 'M6 1h5v1h2v1h1v1h1v2h1v5h-1v2h-1v1h-1v1h-2v1H6v-1H4v-1H3v-1H2v-2H1V6h1V4h1V3h1V2h2Z'
    eyes = 'M5 5h2v3H5ZM10 5h2v3h-2Z'
    smile = 'M4 10h1v1h1v1h5v-1h1v-1h1v2h-1v1h-2v1H7v-1H5v-1H4Z'
    if mood == 'victory':
        eyes = 'M2 5h13v2h-1v2h-1v1h-3V9H9V7H8v2H7v1H4V9H3V7H2Z'
    if mood == 'surprise':
        smile = 'M7 9h3v1h1v3h-1v1H7v-1H6v-3h1Z M8 10v3h1v-3Z'
    return ('<g>'+path(outline, '#000')+path(center, '#ffff00')
            +path(eyes+smile, '#000')
            +(path('M4 6h2v1H4ZM10 6h2v1h-2Z','#fff') if mood=='victory' else '')
            +'</g>')


def counter(x, clock=False):
    out = [f'<g transform="translate({x} 17)">',
           bevel(0,0,44,25,1,'#000',inset=True)]
    for i, value in enumerate(f'{(END-FIRST)//10:03d}' if clock else '093'):
        dx = (1,17,30)[i] if clock else 2+i*13
        if clock:
            out.append(f'<g transform="translate({dx} 1)" clip-path="url(#window)">'
                       f'<g class="wheel{i}" transform="translate(0 {-24*int(value)})">'
                       + use('reel')+'</g></g>')
        else:
            out.append(use(f'led{value}',dx,1))
    if clock:
        out.append(rect(14,21,2,2,'#ff0000'))
    return ''.join(out)+'</g>'


def header():
    return ''.join((
        bevel(0,0,WIDTH,HEIGHT,3),
        bevel(9,10,WIDTH-18,40,2,inset=True),
        counter(16), counter(WIDTH-60,True),
        rect(391,17,26,26,'#1b1b1b'), bevel(392,18,24,24,2),
        '<g transform="translate(396 22)">', face('smile'),
        '<g class="surprise" opacity="0">',face('surprise'),'</g>',
        '<g class="victory">',face('victory'),'</g></g>',
        bevel(X-3,Y-3,COLS*CELL+6,ROWS*CELL+6,3,'#989898',inset=True),
    ))


def svg(b, frames):
    spans = depressions(frames)
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
        f'width="{WIDTH}" height="{HEIGHT}" viewBox="0 0 {WIDTH} {HEIGHT}" role="img">',
        '<title>3.080 s · 7.143 3BV/s</title>',
        '<desc>49 × 11，93 雷，3BV 22。无旗演示 · 3.080 s · 7.143 3BV/s · 23 次左键 · IOE 0.957。</desc>',
        motion(spans), '<defs>', *cell_defs(), *display_defs(),
        '<clipPath id="window"><rect width="13" height="23"/></clipPath>',
        '<pattern id="grid" patternUnits="userSpaceOnUse" width="16" height="16">'
        '<path d="M0 16V0H16" fill="none" stroke="#898989" stroke-width="2"/></pattern>',
        '<g id="reel">'+''.join(use(f'led{i}',0,24*i) for i in range(10))+'</g>',
        '</defs>', header(), f'<g transform="translate({X} {Y})">',
        rect(0,0,COLS*CELL,ROWS*CELL,'url(#grid)'),
        '<g class="numbers" opacity="0">',
    ]
    for j,row in enumerate(b):
        for i,n in enumerate(row):
            if n>=0:
                out.append(use(f'n{n}' if n else 'open',i*CELL,j*CELL))
    out.append('</g>')
    mines = [(x*CELL,y*CELL) for y,row in enumerate(b) for x,n in enumerate(row) if n<0]
    out.append('<g class="relief">'+path(''.join(
        f'M{x+1} {y+2}h16v16h-16Z' for x,y in mines),'#686868')+'</g>')
    out.extend(use('tile', x, y) for x,y in mines)
    out.append('<g class="relief">'+path(''.join(
        f'M{x+2} {y+2}h12v12h-12Z' for x,y in mines),'#d4d4d4')+'</g>')
    for k, (_,opened) in enumerate(frames):
        if not opened:
            continue
        out.append(f'<g class="cover{k}" opacity="0">')
        out.extend(use('tile',x*CELL,y*CELL) for x,y,n in opened)
        out.append('</g>')
    for k, (_,_,col,row) in enumerate(spans):
        out.append(f'<g class="push{k}" opacity="0">'+use('open',col*CELL,row*CELL)+'</g>')
    out.extend([
        '</g><g class="pointer" opacity="0">',
        pointer_art(),
        '</g></svg>',
    ])
    return '\n'.join(out)+'\n'


def pointer_art():
    return (path('M0 0V19L5 14L8 21L12 19L9 13H15Z','#080808') +
            path('M1 2.3V16.5L5.3 12.3L8.5 19.4L10.4 18.5L7.4 12H12.4Z','#fff'))


if __name__ == '__main__':
    board, history = solve()
    (REPO/'assets'/'corday.svg').write_bytes(svg(board,history).encode('utf-8'))
