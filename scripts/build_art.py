#!/usr/bin/env python3
"""
Draws every pixel-art SVG used by the profile README into assets/rpg/.

    python scripts/build_art.py            # fetch live GitHub data, then draw
    python scripts/build_art.py --offline  # reuse scripts/.cache.json

Live data needs a token in GITHUB_TOKEN (the Action provides one; locally:
GITHUB_TOKEN=$(gh auth token) python scripts/build_art.py).
Standard library only.
"""
import datetime as dt
import json
import math
import os
import random
import sys
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pixel import P, rect, sprite, svg, text, text_width, window  # noqa: E402
import sprites as S  # noqa: E402

USER = 'ReihanHS'
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'assets', 'rpg')
CACHE = os.path.join(ROOT, 'scripts', '.cache.json')
GAME_TOPICS = {'game', 'games', '2d-game', 'browser-game', 'text-based-game', 'word-game',
               'arcade-game', 'snake-game', 'game-development'}


# ================================================================ data
def _req(url, token, body=None):
    headers = {'Accept': 'application/vnd.github+json', 'User-Agent': 'profile-readme-art'}
    if token:
        headers['Authorization'] = f'Bearer {token}'
    data = json.dumps(body).encode() if body is not None else None
    with urllib.request.urlopen(urllib.request.Request(url, data=data, headers=headers), timeout=30) as r:
        return json.load(r)


def fetch():
    token = os.environ.get('GITHUB_TOKEN') or os.environ.get('GH_TOKEN')
    repos = _req(f'https://api.github.com/users/{USER}/repos?per_page=100&type=owner', token)
    repos = [r for r in repos if not r['fork'] and r['name'].lower() != USER.lower()]
    langs = {}
    for r in repos:
        for k, v in _req(r['languages_url'], token).items():
            langs[k] = langs.get(k, 0) + v
    games = [r for r in repos if GAME_TOPICS & set(r.get('topics') or [])]
    q = ('query($u:String!){user(login:$u){createdAt contributionsCollection{contributionCalendar{'
         'totalContributions weeks{contributionDays{date contributionCount contributionLevel}}}}}}')
    user = _req('https://api.github.com/graphql', token, {'query': q, 'variables': {'u': USER}})['data']['user']
    cal = user['contributionsCollection']['contributionCalendar']
    lv = {'NONE': 0, 'FIRST_QUARTILE': 1, 'SECOND_QUARTILE': 2, 'THIRD_QUARTILE': 3, 'FOURTH_QUARTILE': 4}
    return {
        'updated': dt.date.today().isoformat(),
        'since': user['createdAt'][:4],
        'quests': len(repos),
        'games': len(games),
        'online': sum(1 for r in games if r.get('has_pages')),
        'langs': langs,
        'total_contrib': cal['totalContributions'],
        'weeks': [[(d['date'], d['contributionCount'], lv[d['contributionLevel']]) for d in w['contributionDays']]
                  for w in cal['weeks']],
    }


def load_data(offline):
    if offline and os.path.exists(CACHE):
        with open(CACHE, encoding='utf-8') as f:
            return json.load(f)
    try:
        data = fetch()
    except Exception as e:  # keep the art we already have rather than failing loudly
        print(f'::warning::Could not fetch GitHub data ({e}); keeping the existing art.')
        sys.exit(0)
    with open(CACHE, 'w', encoding='utf-8') as f:
        json.dump(data, f)
    return data


# ================================================================ helpers
def keyframes_window(name, start, end, on='opacity:1', off='opacity:0'):
    """Visible only between start..end (percent of the loop). Use with steps(1,end)."""
    frames = []
    if start > 0:
        frames.append(f'0%{{{off}}}')
    frames.append(f'{start:.3f}%{{{on}}}')
    if end < 100:
        frames.append(f'{end:.3f}%{{{off}}}')
    frames.append(f'100%{{{off if end < 100 else on}}}')
    return f'@keyframes {name}{{{"".join(frames)}}}'


def pixel_disc(cx, cy, r, keep=lambda x, y: True):
    """Rows of a filled pixel circle as path data."""
    d = []
    for y in range(cy - r, cy + r + 1):
        xs = [x for x in range(cx - r, cx + r + 1)
              if (x - cx) ** 2 + (y - cy) ** 2 <= r * r + r and keep(x, y)]
        if xs:
            # split into runs
            a = xs[0]
            prev = a
            for x in xs[1:] + [None]:
                if x is None or x != prev + 1:
                    d.append(f'M{a} {y}h{prev - a + 1}v1h{-(prev - a + 1)}z')
                    if x is not None:
                        a = x
                if x is not None:
                    prev = x
    return ''.join(d)


def heights_path(x0, x1, fn, bottom):
    """Stepped silhouette polygon from a height function."""
    d = [f'M{x0} {bottom}']
    for x in range(x0, x1):
        d.append(f'V{fn(x)}h1')
    d.append(f'V{bottom}Z')
    return ''.join(d)


def pine(x, base, h, body, light, trunk):
    """A tiered pine tree, pixel by pixel."""
    out_b, out_l = [], []
    for i in range(h):
        tier = i % 5
        w = 1 + 2 * (tier + i // 5)
        y = base - 3 - h + i
        out_b.append(f'M{x - w // 2} {y}h{w}v1h{-w}z')
        if w > 2:
            out_l.append(f'M{x - w // 2} {y}h1v1h-1z')
    return (f'<path fill="{body}" d="{"".join(out_b)}"/><path fill="{light}" d="{"".join(out_l)}"/>'
            + rect(x - 1, base - 3, 2, 3, trunk))


# ================================================================ banner
def banner(mode):
    W, H, GROUND = 420, 150, 126
    night = mode == 'dark'
    rnd = random.Random(42)
    if night:
        bands = [(0, P['ink']), (46, P['navy']), (84, P['blue'])]
        far, far_hi, near, tree, tree_hi = P['dusk'], P['slate'], P['ink'], P['teal'], P['green']
        wall, mortar = P['dusk'], P['ink']
    else:
        bands = [(0, P['sky']), (52, P['cyan']), (200, P['cyan'])]
        far, far_hi, near, tree, tree_hi = P['silver'], P['white'], P['green'], P['teal'], P['lime']
        wall, mortar = P['slate'], P['dusk']

    defs, body, css = [], [], []
    # --- sky with dithered band edges
    for i, (y, col) in enumerate(bands):
        nxt = bands[i + 1][0] if i + 1 < len(bands) else H
        body.append(rect(0, y, W, nxt - y, col))
        if i + 1 < len(bands) and bands[i + 1][0] < H:
            pid = f'd{i}'
            defs.append(f'<pattern id="{pid}" width="2" height="2" patternUnits="userSpaceOnUse">'
                        f'{rect(0, 0, 1, 1, bands[i + 1][1])}{rect(1, 1, 1, 1, bands[i + 1][1])}</pattern>')
            body.append(rect(0, nxt - 6, W, 6, f'url(#{pid})'))

    if night:
        # stars, some twinkling
        for _ in range(55):
            x, y = rnd.randrange(0, W), rnd.randrange(0, 96)
            col = rnd.choice([P['white'], P['silver'], P['gold']])
            delay = rnd.random() * 4
            cls = ' class="tw"' if rnd.random() < 0.5 else ''
            if rnd.random() < 0.12:
                body.append(f'<g{cls} style="animation-delay:-{delay:.2f}s">'
                            f'{rect(x - 1, y, 3, 1, col)}{rect(x, y - 1, 1, 3, col)}</g>')
            else:
                body.append(f'<rect{cls} style="animation-delay:-{delay:.2f}s" x="{x}" y="{y}" width="1" height="1" fill="{col}"/>')
        css.append('.tw{animation:tw 3.2s steps(1,end) infinite}@keyframes tw{0%{opacity:1}70%{opacity:.25}85%{opacity:1}}')
        # crescent moon
        body.append(f'<path fill="{P["white"]}" d="{pixel_disc(388, 24, 10, lambda x, y: (x - 393) ** 2 + (y - 20) ** 2 > 90)}"/>')
    else:
        body.append(f'<path fill="{P["orange"]}" d="{pixel_disc(386, 26, 12)}"/>')
        body.append(f'<path fill="{P["gold"]}" d="{pixel_disc(386, 26, 10)}"/>')
        body.append(f'<path fill="{P["white"]}" d="{pixel_disc(382, 22, 3)}"/>')
        # drifting clouds
        for i, (cx, cy, s, dur) in enumerate([(60, 34, 1.0, 70), (230, 22, 0.8, 90), (330, 58, 1.2, 60), (150, 66, 0.7, 80)]):
            blobs = [(0, 4, 7), (8, 0, 9), (18, 3, 8), (26, 6, 6)]
            d_main = ''.join(pixel_disc(int(cx + bx * s), int(cy + by * s), int(br * s)) for bx, by, br in blobs)
            d_shade = ''.join(pixel_disc(int(cx + bx * s), int(cy + by * s) + 2, int(br * s),
                                         keep=lambda x, y, c=cy: y > c + 5 * s) for bx, by, br in blobs)
            body.append(f'<g class="cl" style="animation-duration:{dur}s;animation-delay:-{i * 17}s">'
                        f'<path fill="{P["silver"]}" d="{d_shade}"/><path fill="{P["white"]}" d="{d_main}"/></g>')
        css.append('.cl{animation:cl 70s linear infinite}@keyframes cl{0%{transform:translateX(120px)}100%{transform:translateX(-460px)}}')
        css.append('.cl{animation-name:cl}')

    # --- mountains and hills
    def far_h(x):
        return int(84 + 10 * math.sin(x / 23) + 7 * math.sin(x / 9 + 1) + 4 * math.sin(x / 4.3)) // 2 * 2
    body.append(f'<path fill="{far}" d="{heights_path(0, W, far_h, GROUND)}"/>')
    caps = ''.join(f'M{x} {far_h(x)}h1v2h-1z' for x in range(W) if far_h(x) <= 72)
    body.append(f'<path fill="{far_hi}" d="{caps}"/>')

    def near_h(x):
        return int(108 + 5 * math.sin(x / 31 + 2) + 3 * math.sin(x / 13)) // 2 * 2
    body.append(f'<path fill="{near}" d="{heights_path(0, W, near_h, GROUND)}"/>')

    for x, h in [(18, 22), (44, 30), (70, 18), (120, 26), (150, 20), (250, 28), (280, 20), (306, 24)]:
        body.append(pine(x, GROUND, h, tree, tree_hi, P['bark']))

    # --- castle wall + door
    WX = 334
    defs.append(f'<pattern id="brick" width="16" height="8" patternUnits="userSpaceOnUse">'
                f'{rect(0, 0, 16, 8, wall)}{rect(0, 3, 16, 1, mortar)}{rect(0, 7, 16, 1, mortar)}'
                f'{rect(7, 0, 1, 3, mortar)}{rect(15, 4, 1, 3, mortar)}</pattern>')
    body.append(rect(WX, 78, W - WX, GROUND - 78, 'url(#brick)'))
    for mx in range(WX, W, 12):
        body.append(rect(mx, 70, 7, 8, 'url(#brick)'))
    body.append(rect(WX, 78, W - WX, 1, P['silver'] if not night else P['slate']))
    # pennant on the wall
    body.append(rect(402, 46, 1, 24, P['silver']))
    body.append(f'<g class="fa">{sprite(["rrrrr..", "rrrrrrr", "rrrrr..", "r......"], {"r": P["red"]}, 403, 46)}</g>')
    body.append(f'<g class="fb">{sprite(["rrrr...", "rrrrrr.", "rrrrrrr", "rr....."], {"r": P["red"]}, 403, 46)}</g>')

    DX, DY, DW, DH = 366, GROUND - 34, 24, 34
    arch = [7, 4, 3, 2, 1, 1]

    def arch_rows(x, y, w, h, col, inset_extra=0):
        d = []
        for r in range(h):
            i = (arch[r] if r < len(arch) else 0) + inset_extra
            d.append(f'M{x + i} {y + r}h{w - 2 * i}v1h{-(w - 2 * i)}z')
        return f'<path fill="{col}" d="{"".join(d)}"/>'
    body.append(arch_rows(DX - 3, DY - 3, DW + 6, DH + 3, P['silver']))
    body.append(arch_rows(DX - 2, DY - 2, DW + 4, DH + 2, P['ink']))
    # closed door: planks, bands, keyhole
    closed = [arch_rows(DX, DY, DW, DH, P['brown'])]
    closed.append(''.join(rect(DX + sx, DY + 2, 1, DH - 2, P['bark']) for sx in (6, 12, 18)))
    closed.append(rect(DX + 1, DY + 9, DW - 2, 2, P['slate']) + rect(DX, DY + 24, DW, 2, P['slate']))
    closed.append(rect(DX + 15, DY + 16, 3, 2, P['ink']) + rect(DX + 16, DY + 18, 1, 3, P['ink']))
    opened = [arch_rows(DX, DY, DW, DH, P['ink']),
              rect(DX, DY + 6, 4, DH - 6, P['brown']), rect(DX + 3, DY + 6, 1, DH - 6, P['bark']),
              arch_rows(DX + 6, DY + 4, DW - 8, DH - 4, P['dusk'] if night else P['navy'], 0)]
    body.append(f'<g class="dc">{"".join(closed)}</g><g class="do">{"".join(opened)}</g>')
    # torches
    for tx in (356, 396):
        if night:
            body.append(f'<path class="glow" fill="{P["gold"]}" opacity=".12" d="{pixel_disc(tx + 2, 98, 11)}"/>')
        body.append(rect(tx + 1, 100, 3, 8, P['bark']))
        body.append(f'<g class="fa">{sprite(S.FLAME_A, S.C, tx, 94)}</g><g class="fb">{sprite(S.FLAME_B, S.C, tx, 94)}</g>')

    # --- ground tiles
    defs.append(f'<pattern id="dirt" width="16" height="16" patternUnits="userSpaceOnUse">'
                f'{rect(0, 0, 16, 16, P["brown"])}{rect(2, 3, 2, 1, P["bark"])}{rect(9, 6, 3, 2, P["bark"])}'
                f'{rect(4, 11, 2, 2, P["bark"])}{rect(12, 13, 2, 1, P["bark"])}{rect(10, 7, 1, 1, P["gold"])}'
                f'{rect(15, 0, 1, 16, P["bark"])}{rect(0, 15, 16, 1, P["bark"])}</pattern>')
    body.append(rect(0, GROUND, W, H - GROUND, 'url(#dirt)'))
    body.append(rect(0, GROUND, W, 4, P['green']))
    body.append(''.join(rect(x, GROUND - 1 + (x // 5) % 2, 1, 2, P['lime']) for x in range(1, W, 5)))
    body.append(rect(0, GROUND + 4, W, 1, P['teal']))

    # --- title
    title = 'REIHAN SALIHUDDIN'
    tw = text_width(title, 3)
    tx = (W - tw) // 2
    defs.append(f'<clipPath id="lower"><rect x="0" y="{16 + 12}" width="{W}" height="9"/></clipPath>')
    body.append(text(title, tx, 19, P['plum'], 3))
    body.append(text(title, tx, 16, P['gold'], 3, outline=P['ink']))
    body.append(f'<g clip-path="url(#lower)">{text(title, tx, 16, P["orange"], 3)}</g>')
    sub = 'CS STUDENT · GAME DEV · DAVAO, PH'
    body.append(text(sub, W // 2, 46, P['white'], 1, anchor='middle', outline=P['ink']))
    body.append(f'<g class="blink">{text("▶ PRESS START", W // 2, 62, P["gold"], 1, anchor="middle", outline=P["ink"])}</g>')
    css.append('.blink{animation:blink 1.2s steps(1,end) infinite}@keyframes blink{0%{opacity:1}50%{opacity:0}}')

    # --- the story: walk, grab key, open door (12s loop)
    T = 12
    css.append('.fa{animation:fa .4s steps(1,end) infinite}.fb{animation:fa .4s steps(1,end) infinite reverse}'
               '@keyframes fa{0%{opacity:1}50%{opacity:0}}')
    css.append(f'.hero{{animation:walk {T}s linear infinite}}'
               '@keyframes walk{0%{transform:translateX(-36px);opacity:1}61%{opacity:1}'
               '69.2%{transform:translateX(378px);opacity:0}100%{transform:translateX(378px);opacity:0}}')
    css.append(f'.key{{animation:key {T}s steps(1,end) infinite}}'
               '@keyframes key{0%{opacity:1}34%{opacity:0}93%{opacity:1}100%{opacity:1}}'
               '.bob{animation:bob .8s steps(1,end) infinite}@keyframes bob{0%{transform:translateY(0)}50%{transform:translateY(-2px)}}')
    css.append(f'.pop1{{animation:pop1 {T}s linear infinite;opacity:0}}'
               '@keyframes pop1{0%,33.9%{opacity:0;transform:translateY(0)}34%{opacity:1;transform:translateY(0)}'
               '44%{opacity:1;transform:translateY(-10px)}44.1%,100%{opacity:0;transform:translateY(-10px)}}')
    css.append(f'.pop2{{animation:pop2 {T}s linear infinite;opacity:0}}'
               '@keyframes pop2{0%,60.9%{opacity:0;transform:translateY(0)}61%{opacity:1;transform:translateY(0)}'
               '74%{opacity:1;transform:translateY(-8px)}74.1%,100%{opacity:0;transform:translateY(-8px)}}')
    css.append(f'.dc{{animation:dc {T}s steps(1,end) infinite}}.do{{animation:dc {T}s steps(1,end) infinite;opacity:0}}'
               '@keyframes dc{0%{opacity:1}61%{opacity:0}85%{opacity:1}100%{opacity:1}}'
               '@keyframes dO{0%{opacity:0}61%{opacity:1}85%{opacity:0}100%{opacity:0}}.do{animation-name:dO}')
    body.append(f'<g class="key"><g class="bob">{sprite(S.KEY, S.C, 196, 106, 2)}</g></g>')
    body.append(f'<g class="pop1">{text("+1 KEY", 208, 92, P["gold"], 1, anchor="middle", outline=P["ink"])}</g>')
    body.append(f'<g class="pop2">{text("UNLOCKED!", 378, 80, P["lime"], 1, anchor="middle", outline=P["ink"])}</g>')
    body.append(f'<g class="hero"><g class="fa">{sprite(S.HERO_A, S.C, 0, GROUND - 32, 2)}</g>'
                f'<g class="fb">{sprite(S.HERO_B, S.C, 0, GROUND - 32, 2)}</g></g>')

    if night:  # fireflies
        for i in range(9):
            x, y = rnd.randrange(10, 330), rnd.randrange(100, 124)
            body.append(f'<rect class="ff" style="animation-delay:-{rnd.random() * 5:.2f}s" x="{x}" y="{y}" width="1" height="1" fill="{P["lime"]}"/>')
        css.append('.ff{animation:ff 5s steps(10,end) infinite}'
                   '@keyframes ff{0%{opacity:0;transform:translate(0,0)}30%{opacity:1}60%{opacity:1;transform:translate(4px,-6px)}100%{opacity:0;transform:translate(8px,-2px)}}')

    style = ''.join(css)
    alt = 'Pixel-art title screen: Reihan Salihuddin, CS student and game dev from Davao. A hero walks across a tile map, grabs a key and unlocks a castle door.'
    return svg(W, H, f'<defs>{"".join(defs)}</defs>{"".join(body)}', style, alt)


# ================================================================ dialogue
PAGES = [
    ["HEY THERE, TRAVELER! I'M REIHAN, A CS STUDENT",
     "FROM DAVAO, PH. I BUILD GAMES: TILE-BASED JAVA",
     "RPGS, NEON BROWSER ARCADES AND A WORDLE CLONE",
     "WITH A SECRET HACKER MODE."],
    ["CURRENT QUEST: LEVELING UP IN TYPESCRIPT.",
     "HOUSE RULE: I'LL REWRITE IT IN VANILLA JS BEFORE",
     "I ADD A DEPENDENCY. I LIKE KNOWING WHAT THE",
     "BROWSER IS ACTUALLY DOING."],
    ["PSST... THE GAMES BELOW ARE REAL AND PLAYABLE.",
     "CLICK ANY GAME CARD TO START. HIGH SCORES ARE",
     "BRAGGING RIGHTS. GOOD LUCK, TRAVELER!"],
]


def dialogue():
    W, H = 420, 88
    CPS, HOLD = 38.0, 3.6          # typing speed, pause after each page
    TX, TY, LH = 80, 13, 14
    fill = P['navy']
    durs = [sum(len(l) for l in pg) / CPS + HOLD for pg in PAGES]
    T = sum(durs)
    body, css = [window(0, 0, W, H, fill)], []
    # portrait
    body.append(window(8, 8, 60, 60, P['blue']))
    body.append(rect(12, 54, 52, 10, P['green']) + rect(12, 54, 52, 1, P['lime']))
    body.append(f'<g class="idle">{sprite(S.HERO_B, S.C, 14, 7, 3)}</g>')
    css.append('.idle{animation:idle 1.6s steps(1,end) infinite}@keyframes idle{0%{transform:translateY(0)}50%{transform:translateY(1px)}}')
    body.append(text('REIHAN', 38, 74, P['gold'], 1, anchor='middle'))

    body.append(f'<clipPath id="ta"><rect x="{TX - 2}" y="6" width="{W - TX - 4}" height="{H - 12}"/></clipPath>')
    t0 = 0.0
    for p, pg in enumerate(PAGES):
        start, end = t0 / T * 100, (t0 + durs[p]) / T * 100
        css.append(keyframes_window(f'pg{p}', start, end))
        css.append(f'.pg{p}{{animation:pg{p} {T:.2f}s steps(1,end) infinite}}')
        g = []
        lt = t0
        for i, line in enumerate(pg):
            y = TY + i * LH
            w = text_width(line) + 2
            g.append(text(line, TX, y, P['white'], 1))
            ls, le = lt / T * 100, (lt + len(line) / CPS) / T * 100
            name = f'c{p}_{i}'
            css.append(f'@keyframes {name}{{0%,{ls:.3f}%{{transform:translateX(0);animation-timing-function:steps({len(line)},end)}}'
                       f'{le:.3f}%,100%{{transform:translateX({w}px)}}}}'
                       f'.{name}{{animation:{name} {T:.2f}s infinite}}')
            g.append(f'<rect class="cover {name}" transform="translate({w} 0)" x="{TX - 1}" y="{y - 1}" width="{w}" height="9" fill="{fill}"/>')
            lt += len(line) / CPS
        hidden = ' opacity="0"' if p else ''
        body.append(f'<g class="pg pg{p}"{hidden} clip-path="url(#ta)">{"".join(g)}</g>')
        t0 += durs[p]
    body.append(f'<g class="blink">{text("▼", W - 16, H - 16, P["gold"])}</g>')
    css.append('.blink{animation:blink 1s steps(1,end) infinite}@keyframes blink{0%{opacity:1}50%{opacity:0}}')
    css.append('@media (prefers-reduced-motion: reduce){.cover{display:none}.pg{display:none}.pg0{display:inline}}')
    alt = ' '.join(' '.join(pg) for pg in PAGES)
    return svg(W, H, ''.join(body), ''.join(css), 'REIHAN: ' + alt.capitalize())


# ================================================================ character sheet
ATTR = {  # language -> (attribute, short label, colour)
    'Java': ('STR', 'JAVA', P['red']), 'JavaScript': ('DEX', 'JS', P['gold']),
    'TypeScript': ('INT', 'TS', P['sky']), 'C': ('VIT', 'C', P['lime']),
    'CSS': ('CHA', 'CSS', P['cyan']), 'HTML': ('DEF', 'HTML', P['orange']),
    'PHP': ('LCK', 'PHP', P['silver']),
}


def stats(data):
    W, H = 420, 190
    langs = sorted(data['langs'].items(), key=lambda kv: -kv[1])
    total = sum(v for _, v in langs) or 1
    xp = math.sqrt(total / 1000)
    level, frac = int(xp), xp - int(xp)
    body, css = [window(0, 0, W, H)], []
    # portrait + level
    body.append(window(8, 8, 92, 84, P['blue']))
    body.append(rect(12, 72, 84, 16, P['green']) + rect(12, 72, 84, 1, P['lime']))
    body.append(f'<g class="idle">{sprite(S.HERO_A, S.C, 22, 9, 4)}</g>')
    css.append('.idle{animation:idle 1.6s steps(1,end) infinite}@keyframes idle{0%{transform:translateY(0)}50%{transform:translateY(1px)}}')
    body.append(text(f'LV {level}', 54, 100, P['gold'], 2, anchor='middle', shadow=(P['plum'], 0, 2)))
    segs = 14
    filled = round(frac * segs)
    for i in range(segs):
        col = P['lime'] if i < filled else P['dusk']
        body.append(rect(13 + i * 6, 122, 5, 5, col))
    body.append(text(f'NEXT LV {int(frac * 100)}%', 54, 132, P['silver'], 1, anchor='middle'))
    body.append(text('♥♥♥♥♥', 54, 146, P['red'], 1, anchor='middle'))

    X = 112
    body.append(text('REIHAN SALIHUDDIN', X, 12, P['gold'], 1))
    for i, (k, v) in enumerate([('CLASS', 'CS STUDENT / GAME DEV'), ('HOME', 'DAVAO, PH'),
                                ('SINCE', f"{data['since']} · PLAYER 1")]):
        body.append(text(k, X, 25 + i * 10, P['silver'], 1) + text(v, X + 42, 25 + i * 10, P['white'], 1))
    # counters
    for i, (k, v) in enumerate([('QUESTS', data['quests']), ('GAMES', data['games']), ('LANGS', len(langs))]):
        bx = X + i * 100
        body.append(rect(bx, 58, 94, 16, P['ink']) + rect(bx + 1, 59, 92, 14, P['dusk']))
        body.append(text(k, bx + 6, 63, P['silver'], 1) + text(str(v), bx + 88, 63, P['gold'], 1, anchor='end'))
    # attributes
    body.append(text('ATTRIBUTES', X, 82, P['gold'], 1) + text('XP = BYTES OF CODE', W - 12, 82, P['slate'], 1, anchor='end'))
    top = langs[0][1] if langs else 1
    for r, (lang, v) in enumerate(langs[:7]):
        attr, label, col = ATTR.get(lang, ('XP', lang.upper()[:6], P['silver']))
        y = 94 + r * 11
        body.append(text(attr, X, y, col, 1) + text(label, X + 24, y, P['white'], 1))
        n = max(1, round(v / top * 24))
        for i in range(24):
            body.append(rect(X + 66 + i * 7, y, 6, 7, col if i < n else P['dusk']))
        body.append(f'<clipPath id="bar{r}"><rect x="{X + 66}" y="{y}" width="{n * 7 - 1}" height="7"/></clipPath>'
                    f'<g clip-path="url(#bar{r})"><rect class="glint" opacity="0" style="animation-delay:{r * 0.35:.2f}s" '
                    f'x="{X + 60}" y="{y}" width="3" height="7" fill="{P["white"]}"/></g>')
        body.append(text(f'{v / total * 100:.0f}%', W - 12, y, P['white'], 1, anchor='end'))
    css.append('.glint{animation:glint 5s steps(1,end) infinite}'
               '@keyframes glint{0%{opacity:.7;transform:translateX(0)}'
               + ''.join(f'{k * 1.2:.1f}%{{opacity:.7;transform:translateX({k * 7}px)}}' for k in range(1, 26))
               + '30.1%,100%{opacity:0;transform:translateX(180px)}}')
    body.append(text(f"AUTO-UPDATED {data['updated']}", W - 12, H - 14, P['slate'], 1, anchor='end'))
    alt = (f"Character sheet: level {level}. {data['quests']} public repos, {data['games']} games. "
           + ', '.join(f'{l} {v / total * 100:.0f}%' for l, v in langs[:7]))
    return svg(W, H, ''.join(body), ''.join(css), alt)


# ================================================================ inventory
def inventory():
    W, H = 420, 124
    SLOT, GAP, GX, GY = 34, 4, 12, 12
    per = 2.6
    T = per * len(S.ITEMS)
    body, css = [window(0, 0, W, H)], []
    for i, (spr, label, name, lines) in enumerate(S.ITEMS):
        cx, cy = GX + (i % 6) * (SLOT + GAP), GY + (i // 6) * (SLOT + 18)
        body.append(rect(cx, cy, SLOT, SLOT, P['ink']) + rect(cx + 1, cy + 1, SLOT - 2, SLOT - 2, P['dusk']))
        body.append(rect(cx + 1, cy + 1, SLOT - 2, 1, P['slate']))
        body.append(sprite(spr, S.C, cx + 1, cy + 1, 2))
        body.append(text(label, cx + SLOT // 2, cy + SLOT + 4, P['silver'], 1, anchor='middle'))
        start, end = i * per / T * 100, (i + 1) * per / T * 100
        css.append(keyframes_window(f'i{i}', start, end))
        css.append(f'.i{i}{{animation:i{i} {T:.1f}s steps(1,end) infinite}}')
        cur = (rect(cx - 2, cy - 2, SLOT + 4, 2, P['gold']) + rect(cx - 2, cy + SLOT, SLOT + 4, 2, P['gold'])
               + rect(cx - 2, cy, 2, SLOT, P['gold']) + rect(cx + SLOT, cy, 2, SLOT, P['gold']))
        panel = [sprite(spr, S.C, 268, 16, 2),
                 text(name, 306, 18, P['gold'], 1), text(f'[{label}]', 306, 30, P['cyan'], 1)]
        for j, ln in enumerate(lines):
            panel.append(text(ln, 268, 58 + j * 11, P['white'], 1))
        hidden = ' opacity="0"' if i else ''
        body.append(f'<g class="sel i{i}"{hidden}>{cur}</g><g class="sel i{i}"{hidden}>{"".join(panel)}</g>')
    # description panel frame (drawn under panel contents)
    body.insert(1, rect(258, 8, 154, H - 16, P['ink']) + rect(259, 9, 152, H - 18, P['dusk']))
    body.append(text('▶ AUTO-BROWSING', 268, H - 20, P['slate'], 1))
    css.append('@media (prefers-reduced-motion: reduce){.sel{display:none}.i0{display:inline}}')
    alt = 'Inventory: ' + '; '.join(f'{label} ({name})' for _, label, name, _ in S.ITEMS)
    return svg(W, H, ''.join(body), ''.join(css), alt)


# ================================================================ world map
TILES = {
    1: ([".......", "..yyy..", ".yyoyy.", ".yyyyy.", "..yyy..", ".......", "......."], 'SAND'),
    2: ([".yyyy..", "yeeeyy.", "yeleeey", "yeeeley", ".yeeeey", "..yyyy.", "......."], 'GRASS'),
    3: (["..yyy..", ".yeEey.", "yeEEEey", "yeeneey", "yeeeley", ".yeeey.", "..yyy.."], 'FOREST'),
    4: (["..yGy..", ".yGwGy.", "yGwwGGy", "yGGGGGy", "yeeleey", ".yeeey.", "..yyy.."], 'PEAK'),
}


def worldmap(data):
    weeks = data['weeks']
    TS_ = 7
    W = 420
    gw = len(weeks) * TS_
    X0, Y0 = (W - gw) // 2, 26
    H = Y0 + 7 * TS_ + 46
    body, css, defs = [window(0, 0, W, H)], [], []
    defs.append(f'<pattern id="sea" width="14" height="7" patternUnits="userSpaceOnUse" x="{X0}" y="{Y0}">'
                f'{rect(0, 0, 14, 7, P["blue"])}{rect(1, 2, 3, 1, P["sky"])}{rect(8, 5, 3, 1, P["sky"])}</pattern>')
    defs.append(f'<pattern id="sea2" width="14" height="7" patternUnits="userSpaceOnUse" x="{X0}" y="{Y0}">'
                f'{rect(0, 0, 14, 7, P["blue"])}{rect(3, 2, 3, 1, P["sky"])}{rect(10, 5, 3, 1, P["sky"])}</pattern>')
    for lv, (rows, _) in TILES.items():
        defs.append(f'<g id="t{lv}">{sprite(rows, S.C)}</g>')
    body.append(rect(X0 - 2, Y0 - 2, gw + 4, 7 * TS_ + 4, P['ink']))
    body.append(rect(X0, Y0, gw, 7 * TS_, 'url(#sea)'))
    body.append(f'<rect class="wave" x="{X0}" y="{Y0}" width="{gw}" height="{7 * TS_}" fill="url(#sea2)"/>')
    css.append('.wave{animation:wave 2.4s steps(1,end) infinite}@keyframes wave{0%{opacity:0}50%{opacity:1}}')
    last = None
    islands = 0
    month_seen = set()
    for wi, week in enumerate(weeks):
        for date, count, lv in week:
            d = dt.date.fromisoformat(date)
            row = (d.weekday() + 1) % 7      # Sunday first, like GitHub
            if d.day <= 7 and row == 0 or (wi == 0 and d.month not in month_seen):
                if (d.year, d.month) not in month_seen and wi < len(weeks) - 2:
                    month_seen.add((d.year, d.month))
                    body.append(text(d.strftime('%b').upper(), X0 + wi * TS_, Y0 - 11, P['silver'], 1))
            if lv:
                islands += 1
                last = (X0 + wi * TS_, Y0 + row * TS_)
                body.append(f'<use href="#t{lv}" x="{X0 + wi * TS_}" y="{Y0 + row * TS_}"/>')
    if last:
        fx, fy = last
        flag = ["kk...", "krrr.", "krrrr", "krrr.", "k....", "k....", "k...."]
        body.append(f'<g class="bob">{sprite(flag, S.C, fx + 2, fy - 8)}</g>')
        css.append('.bob{animation:bob 1s steps(1,end) infinite}@keyframes bob{0%{transform:translateY(0)}50%{transform:translateY(-1px)}}')
    # legend + totals
    ly = Y0 + 7 * TS_ + 10
    lx = X0
    body.append(text('LESS', lx, ly, P['silver'], 1))
    lx += text_width('LESS') + 6
    body.append(rect(lx, ly, 7, 7, P['blue']) + rect(lx + 1, ly + 2, 3, 1, P['sky']))
    lx += 10
    for lv in range(1, 5):
        body.append(f'<use href="#t{lv}" x="{lx}" y="{ly}"/>')
        lx += 10
    body.append(text('MORE', lx + 2, ly, P['silver'], 1))
    body.append(text('▶ LATEST ISLAND', X0 + gw, ly, P['red'], 1, anchor='end'))
    body.append(text(f'{islands} ISLANDS DISCOVERED · {data["total_contrib"]} CONTRIBUTIONS IN THE LAST YEAR',
                     W // 2, ly + 14, P['white'], 1, anchor='middle'))
    alt = (f'Contribution map drawn as an archipelago: {islands} days with contributions, '
           f'{data["total_contrib"]} contributions in the last year.')
    return svg(W, H, f'<defs>{"".join(defs)}</defs>{"".join(body)}', ''.join(css), alt)


# ================================================================ achievements
def achievements(data):
    items = [
        (S.TROPHY, 'PYCON DAVAO 2025', 'ATTENDED · PYTHON COMMUNITY'),
        (S.TROPHY, 'DEVFEST DAVAO 2025', 'ATTENDED · DEV COMMUNITY'),
        (S.MEDAL, 'BEADLE ORIENTATION', 'SY 2025-26 · 2ND SEMESTER'),
        (S.SCROLL, 'JAVA PROGRAMMING', 'CERTIFIED · UDEMY'),
        (S.SCROLL, 'C PROGRAMMING', 'CERTIFIED · UDEMY'),
        (S.SCROLL, 'CLEAN CODE', 'CERTIFIED · UDEMY'),
        (S.SCROLL, 'PRE-PROGRAMMING', 'CERTIFIED · UDEMY'),
        (S.MEDAL, 'AWS CLOUD QUEST', 'CLOUD PRACTITIONER · TRAINED'),
        (S.MEDAL, 'FIRST COMMIT', f"{data['since']} · THE QUEST BEGINS"),
        (S.MEDAL, 'GAME DEVELOPER', f"{data['games']} GAMES BUILT"),
        (S.MEDAL, 'ARCADE OWNER', f"{data['online']} GAMES PLAYABLE ONLINE"),
    ]
    W = 420
    BW, BH, GX, GY = 196, 30, 10, 26
    n = len(items)
    H = GY + math.ceil(n / 2) * (BH + 4) + 8
    body, css = [window(0, 0, W, H)], []
    star = text('★', 14, 11, P['gold'], 1)
    body.append(f'<g class="blink">{star}</g>' + text(f'{n}/{n} UNLOCKED', 22, 11, P['gold'], 1))
    css.append('.blink{animation:blink 1.4s steps(1,end) infinite}@keyframes blink{0%{opacity:1}50%{opacity:.2}}')
    body.append(text('MORE QUESTS IN PROGRESS...', W - 14, 11, P['slate'], 1, anchor='end'))
    for i, (icon, title, sub) in enumerate(items):
        x, y = GX + (i % 2) * (BW + 8), GY + (i // 2) * (BH + 4)
        assert text_width(title) <= BW - 34 and text_width(sub) <= BW - 34, (title, sub)
        box = [rect(x, y, BW, BH, P['ink']), rect(x + 1, y + 1, BW - 2, BH - 2, P['dusk']),
               rect(x + 1, y + 1, BW - 2, 1, P['slate']),
               rect(x + 4, y + 4, 22, 22, P['ink']), sprite(icon, S.C, x + 7, y + 7),
               text(title, x + 32, y + 7, P['gold'], 1), text(sub, x + 32, y + 18, P['silver'], 1)]
        body.append(''.join(box))
        body.append(f'<clipPath id="ic{i}"><rect x="{x + 4}" y="{y + 4}" width="22" height="22"/></clipPath>'
                    f'<g clip-path="url(#ic{i})"><path class="shine" opacity="0" style="animation-delay:{i * 0.6:.1f}s" '
                    f'fill="{P["white"]}" d="M{x - 6} {y + 26}l10 -22h3l-10 22z"/></g>')
    css.append('.shine{animation:shine 6s steps(1,end) infinite}'
               '@keyframes shine{0%{opacity:.55;transform:translateX(0)}'
               + ''.join(f'{k * 0.8:.1f}%{{opacity:.55;transform:translateX({k * 4}px)}}' for k in range(1, 9))
               + '7.3%,100%{opacity:0;transform:translateX(36px)}}')
    alt = 'Achievements: ' + '; '.join(f'{t} ({s})' for _, t, s in items)
    return svg(W, H, ''.join(body), ''.join(css), alt)


# ================================================================ footer
def footer():
    W, H = 420, 64
    body, css = [window(0, 0, W, H)], []
    body.append(rect(8, 52, 120, 4, P['green']))
    body.append(sprite(S.HERO_A, S.C, 22, 20, 2))
    body.append(f'<g class="fa">{sprite(S.FIRE_A, S.C, 62, 24, 2)}</g><g class="fb">{sprite(S.FIRE_B, S.C, 62, 24, 2)}</g>')
    css.append('.fa{animation:fa .5s steps(1,end) infinite}.fb{animation:fa .5s steps(1,end) infinite reverse}'
               '@keyframes fa{0%{opacity:1}50%{opacity:0}}')
    cx = 270
    body.append(text('THANKS FOR PLAYING!', cx, 10, P['gold'], 2, anchor='middle', shadow=(P['plum'], 0, 2)))
    body.append(text('YOUR PROGRESS HAS BEEN SAVED.', cx, 32, P['white'], 1, anchor='middle'))
    body.append(text('CONTINUE?', cx - 40, 46, P['silver'], 1, anchor='middle'))
    body.append(f'<g class="blink">{text("▶", cx + 2, 46, P["gold"])}</g>')
    body.append(text('YES', cx + 10, 46, P['white'], 1) + text('NO', cx + 40, 46, P['slate'], 1))
    css.append('.blink{animation:blink 1s steps(1,end) infinite}@keyframes blink{0%{opacity:1}50%{opacity:0}}')
    return svg(W, H, ''.join(body), ''.join(css), 'Thanks for playing! Your progress has been saved.')


# ================================================================ headers + buttons
def header(label, icon):
    tw = text_width(label, 2)
    W, H = tw + 52, 28
    body = [window(0, 0, W, H)]
    body.append(sprite(icon, S.C, 8, (H - len(icon)) // 2))
    body.append(text(label, 32, 7, P['gold'], 2, shadow=(P['plum'], 0, 2)))
    return svg(W, H, ''.join(body), '', label.title())


def button(label, base, hi, lo):
    tw = text_width(label)
    W, H = tw + 18, 17
    body = [rect(1, 0, W - 2, H, P['ink']), rect(0, 1, W, H - 2, P['ink']),
            rect(1, 1, W - 2, H - 2, lo), rect(1, 1, W - 3, H - 3, hi), rect(2, 2, W - 4, H - 4, base),
            text(label, 9, 6, P['ink'], 1), text(label, 9, 5, P['white'], 1)]
    return svg(W, H, ''.join(body), '', label)


# ================================================================ main
def main():
    offline = '--offline' in sys.argv
    data = load_data(offline)
    os.makedirs(OUT, exist_ok=True)
    files = {
        'banner-dark.svg': banner('dark'),
        'banner-light.svg': banner('light'),
        'dialogue.svg': dialogue(),
        'stats.svg': stats(data),
        'inventory.svg': inventory(),
        'worldmap.svg': worldmap(data),
        'achievements.svg': achievements(data),
        'footer.svg': footer(),
        'h-stats.svg': header('PLAYER STATS', S.HERO_A),
        'h-games.svg': header('SELECT A GAME', S.KEY),
        'h-quests.svg': header('SIDE QUESTS', S.SCROLL),
        'h-inventory.svg': header('INVENTORY', S.MYSQL),
        'h-map.svg': header('WORLD MAP', S.PAGES),
        'h-achievements.svg': header('ACHIEVEMENTS', S.TROPHY),
        'h-save.svg': header('SAVE POINT', S.FIRE_A),
        'btn-play.svg': button('▶ PLAY', P['green'], P['lime'], P['teal']),
        'btn-source.svg': button('</> SOURCE', P['blue'], P['sky'], P['navy']),
        'btn-email.svg': button('@ EMAIL', P['red'], P['orange'], P['plum']),
        'btn-linkedin.svg': button('IN LINKEDIN', P['blue'], P['sky'], P['navy']),
        'btn-portfolio.svg': button('★ PORTFOLIO', P['plum'], P['red'], P['ink']),
    }
    for name, content in files.items():
        with open(os.path.join(OUT, name), 'w', encoding='utf-8', newline='\n') as f:
            f.write(content)
    print(f'wrote {len(files)} files to {OUT}')


if __name__ == '__main__':
    main()
