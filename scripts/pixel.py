"""
Tiny pixel-art toolkit: a 5x7 bitmap font, sprite rendering and RPG
window frames, all emitted as crisp SVG paths. Standard library only.
"""

# ---------------------------------------------------------------- palette
P = dict(
    ink='#1a1c2c', plum='#5d275d', red='#b13e53', orange='#ef7d57',
    gold='#ffcd75', lime='#a7f070', green='#38b764', teal='#257179',
    navy='#29366f', blue='#3b5dc9', sky='#41a6f6', cyan='#73eff7',
    white='#f4f4f4', silver='#94b0c2', slate='#566c86', dusk='#333c57',
    brown='#8f563b', bark='#5c3a2e', skin='#e8a870', skin2='#c27c4f',
)

# ---------------------------------------------------------------- font
# 5x7 glyphs ('#' = lit). Narrow punctuation has its own width.
_G = {
    'A': '.###. #...# #...# ##### #...# #...# #...#',
    'B': '####. #...# #...# ####. #...# #...# ####.',
    'C': '.###. #...# #.... #.... #.... #...# .###.',
    'D': '####. #...# #...# #...# #...# #...# ####.',
    'E': '##### #.... #.... ####. #.... #.... #####',
    'F': '##### #.... #.... ####. #.... #.... #....',
    'G': '.###. #...# #.... #.### #...# #...# .####',
    'H': '#...# #...# #...# ##### #...# #...# #...#',
    'I': '.###. ..#.. ..#.. ..#.. ..#.. ..#.. .###.',
    'J': '..### ...#. ...#. ...#. ...#. #..#. .##..',
    'K': '#...# #..#. #.#.. ##... #.#.. #..#. #...#',
    'L': '#.... #.... #.... #.... #.... #.... #####',
    'M': '#...# ##.## #.#.# #.#.# #...# #...# #...#',
    'N': '#...# #...# ##..# #.#.# #..## #...# #...#',
    'O': '.###. #...# #...# #...# #...# #...# .###.',
    'P': '####. #...# #...# ####. #.... #.... #....',
    'Q': '.###. #...# #...# #...# #.#.# #..#. .##.#',
    'R': '####. #...# #...# ####. #.#.. #..#. #...#',
    'S': '.#### #.... #.... .###. ....# ....# ####.',
    'T': '##### ..#.. ..#.. ..#.. ..#.. ..#.. ..#..',
    'U': '#...# #...# #...# #...# #...# #...# .###.',
    'V': '#...# #...# #...# #...# #...# .#.#. ..#..',
    'W': '#...# #...# #...# #.#.# #.#.# #.#.# .#.#.',
    'X': '#...# #...# .#.#. ..#.. .#.#. #...# #...#',
    'Y': '#...# #...# .#.#. ..#.. ..#.. ..#.. ..#..',
    'Z': '##### ....# ...#. ..#.. .#... #.... #####',
    '0': '.###. #...# #..## #.#.# ##..# #...# .###.',
    '1': '..#.. .##.. ..#.. ..#.. ..#.. ..#.. .###.',
    '2': '.###. #...# ....# ...#. ..#.. .#... #####',
    '3': '##### ...#. ..#.. ...#. ....# #...# .###.',
    '4': '...#. ..##. .#.#. #..#. ##### ...#. ...#.',
    '5': '##### #.... ####. ....# ....# #...# .###.',
    '6': '..##. .#... #.... ####. #...# #...# .###.',
    '7': '##### ....# ...#. ..#.. .#... .#... .#...',
    '8': '.###. #...# #...# .###. #...# #...# .###.',
    '9': '.###. #...# #...# .#### ....# ...#. .##..',
    ' ': '... ... ... ... ... ... ...',
    '.': '. . . . . . #',
    ',': '.. .. .. .. ## .# #.',
    '!': '# # # # # . #',
    '?': '.###. #...# ....# ...#. ..#.. ..... ..#..',
    ':': '. . # . . # .',
    ';': '.. .. .# .. .. .# #.',
    "'": '# # . . . . .',
    '"': '#.# #.# ... ... ... ... ...',
    '-': '.... .... .... #### .... .... ....',
    '_': '..... ..... ..... ..... ..... ..... #####',
    '/': '....# ....# ...#. ..#.. .#... #.... #....',
    '+': '..... ..#.. ..#.. ##### ..#.. ..#.. .....',
    '=': '.... .... #### .... #### .... ....',
    '(': '..# .#. #.. #.. #.. .#. ..#',
    ')': '#.. .#. ..# ..# ..# .#. #..',
    '[': '### #.. #.. #.. #.. #.. ###',
    ']': '### ..# ..# ..# ..# ..# ###',
    '%': '##..# ##..# ...#. ..#.. .#... #..## #..##',
    '#': '.#.#. .#.#. ##### .#.#. ##### .#.#. .#.#.',
    '&': '.##.. #..#. #.#.. .#... #.#.# #..#. .##.#',
    '>': '#... .#.. ..#. ...# ..#. .#.. #...',
    '<': '...# ..#. .#.. #... .#.. ..#. ...#',
    '*': '..... #.#.# .###. ##### .###. #.#.# .....',
    '@': '.###. #...# #.### #.#.# #.### #.... .###.',
    '|': '# # # # # # #',
    '▶': '#... ##.. ###. #### ###. ##.. #...',      # play
    '▼': '..... ..... ##### .###. ..#.. ..... .....',  # next
    '♥': '..... .#.#. ##### ##### .###. ..#.. .....',  # heart
    '★': '..#.. ..#.. ##### .###. .#.#. #...# .....',  # star
    '·': '. . . # . . .',                              # middle dot
    '→': '..... ...#. ....# ##### ....# ...#. .....',  # arrow
}
FONT = {ch: rows.split(' ') for ch, rows in _G.items()}
GLYPH_H = 7


def glyph(ch):
    return FONT.get(ch) or FONT.get(ch.upper()) or FONT['?']


def text_width(s, scale=1, spacing=1):
    if not s:
        return 0
    return sum((len(glyph(c)[0]) + spacing) * scale for c in s) - spacing * scale


def text_d(s, x, y, scale=1, spacing=1):
    """SVG path data for a string; horizontal runs are merged."""
    d = []
    cx = x
    for ch in s:
        g = glyph(ch)
        w = len(g[0])
        for r, row in enumerate(g):
            c = 0
            while c < w:
                if row[c] == '#':
                    a = c
                    while c < w and row[c] == '#':
                        c += 1
                    d.append(f'M{cx + a * scale} {y + r * scale}h{(c - a) * scale}v{scale}h{-(c - a) * scale}z')
                else:
                    c += 1
        cx += (w + spacing) * scale
    return ''.join(d)


def text(s, x, y, fill, scale=1, anchor='start', cls='', shadow=None, outline=None, spacing=1):
    """Pixel text as <path>. anchor: start | middle | end. shadow=(color, dx, dy)."""
    w = text_width(s, scale, spacing)
    if anchor == 'middle':
        x = x - w // 2
    elif anchor == 'end':
        x = x - w
    out = []
    if outline:
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (1, -1), (-1, 1), (1, 1)):
            out.append(f'<path fill="{outline}" d="{text_d(s, x + dx, y + dy, scale, spacing)}"/>')
    if shadow:
        col, dx, dy = shadow
        out.append(f'<path fill="{col}" d="{text_d(s, x + dx, y + dy, scale, spacing)}"/>')
    c = f' class="{cls}"' if cls else ''
    out.append(f'<path{c} fill="{fill}" d="{text_d(s, x, y, scale, spacing)}"/>')
    return ''.join(out)


# ---------------------------------------------------------------- shapes
def rect(x, y, w, h, fill, extra=''):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}"{extra}/>'


def sprite(rows, colors, x=0, y=0, scale=1, flip=False):
    """Draw a character-grid sprite; one <path> per colour, runs merged."""
    by_col = {}
    for r, row in enumerate(rows):
        if flip:
            row = row[::-1]
        c, n = 0, len(row)
        while c < n:
            ch = row[c]
            if ch in colors:
                a = c
                while c < n and row[c] == ch:
                    c += 1
                by_col.setdefault(colors[ch], []).append(
                    f'M{x + a * scale} {y + r * scale}h{(c - a) * scale}v{scale}h{-(c - a) * scale}z')
            else:
                c += 1
    return ''.join(f'<path fill="{col}" d="{"".join(d)}"/>' for col, d in by_col.items())


def window(x, y, w, h, fill=None, border=None, line=None):
    """RPG dialogue window: ink outline, light border, inner line, fill. Cut corners."""
    fill = fill or P['navy']
    border = border or P['white']
    line = line or P['ink']
    return ''.join([
        rect(x + 2, y, w - 4, h, line), rect(x, y + 2, w, h - 4, line), rect(x + 1, y + 1, w - 2, h - 2, line),
        rect(x + 2, y + 1, w - 4, h - 2, border), rect(x + 1, y + 2, w - 2, h - 4, border),
        rect(x + 3, y + 3, w - 6, h - 6, line),
        rect(x + 4, y + 4, w - 8, h - 8, fill),
    ])


REDUCED = '@media (prefers-reduced-motion: reduce){*{animation:none!important}}'


def svg(w, h, body, style='', title='', scale=2):
    t = f'<title>{esc(title)}</title>' if title else ''
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w * scale}" height="{h * scale}" '
            f'viewBox="0 0 {w} {h}" shape-rendering="crispEdges" role="img">{t}'
            f'<style>{style}{REDUCED}</style>{body}</svg>\n')


def esc(s):
    return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('"', '&quot;')
