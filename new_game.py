#!/usr/bin/env python3
"""Start a new arcade game from the template.

    python3 arcade-online/new_game.py "Turbo Kart" --prefix tk --score time --term driver \\
        --tagline "Drift around the kitchen floor in a tiny kart." --accent "#3a78e0" --dark "#10243f" --glow "#f2c230"

Makes a folder next to this repo (turbo-kart/) with the menu, sign-in, leaderboards, pause, saves, sound, More games
button, Launch Pad links, icons, tests and build all working, and a blank src/g3_game.js where the game goes. It works
for any kind of game: it knows nothing about cameras, controls or rules of play.

  --score points   highest score wins. --score time: fastest wins
  --limit N        the best score a real player could ever get: milliseconds for a time game, points for a points game
  --3d             include three.js and start from a 3D scene instead of a flat canvas

It only writes that one new folder. It makes no repo, changes no other game and touches nothing online. See NEW-GAME.md."""
import argparse, base64, io, json, os, pathlib, re, shutil, sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / 'kit'))
from rules_game import TOP, check   # noqa: E402

DEFAULT_LIMIT = {'time': 5000, 'points': 100000}
LIVE_GAMES = ('sky-spangled', 'dust-devil-mx', 'operation-bot-nap', 'arcade-online', 'dirtmxflight.github.io')
DEMO = {
    'points': ('as many times as you can in ten seconds.', "if (roundT >= 10) finishRound({ score: taps, say: 'That was ten seconds.' });"),
    'time': ('40 times, as fast as you can.', "if (taps >= 40) finishRound({ say: 'That was 40 taps.' });"),
}


# ---------- colors: work out the in-between shades, and refuse a set nobody could read ----------
def rgb(h): return [int(h[i:i + 2], 16) for i in (1, 3, 5)]
def mix(a, b, k): return '#' + ''.join(f'{round(x + (y - x) * k):02x}' for x, y in zip(rgb(a), rgb(b)))


def contrast(a, b):
    def lum(h):
        v = [c / 255 for c in rgb(h)]
        v = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in v]
        return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]
    x, y = sorted((lum(a), lum(b)))
    return (y + 0.05) / (x + 0.05)


def colors(accent, dark, glow):
    for n, c in (('accent', accent), ('dark', dark), ('glow', glow)):
        if not re.fullmatch(r'#[0-9a-fA-F]{6}', c): sys.exit(f'--{n} must look like #3a78e0, not {c}')
    ink = max(('#ffffff', '#10131f'), key=lambda c: contrast(c, accent))
    for what, a, b, need in (('white words on --dark', '#f3f5ff', dark, 9), ('--glow words on --dark', glow, dark, 4.5), ('button words on --accent', ink, accent, 4)):
        if contrast(a, b) < need: sys.exit(f'These colors are hard to read: {what} has contrast {contrast(a, b):.1f} and needs {need}. Try a {"darker --dark" if need == 9 else "different color"}.')
    r, g, b = rgb(dark)
    return {'ACCENT': accent, 'DARK': dark, 'GLOW': glow, 'INK': ink, 'PANEL': mix(dark, '#ffffff', 0.07), 'LINE': mix(dark, '#ffffff', 0.27),
            'PICKED': mix(dark, glow, 0.25), 'SOFT': mix(dark, '#ffffff', 0.74), 'VEIL': f'rgba({r},{g},{b},.84)'}


def make_icons(folder, name, c, fonts_css):
    """Simple starter icons: the game's initials on its accent color. Replace them with real art any time."""
    from PIL import Image, ImageDraw, ImageFont
    anton = base64.b64decode(re.search(r"font-family:'Anton'.*?base64,([A-Za-z0-9+/=]+)", fonts_css)[1])
    initials = ''.join(w[0] for w in name.split())[:3].upper()
    folder.mkdir()
    for file, size, pad in (('icon-192.png', 192, 0.14), ('icon-512.png', 512, 0.14), ('icon-maskable-512.png', 512, 0.24), ('apple-touch-icon.png', 180, 0.14)):
        im = Image.new('RGB', (size, size), c['ACCENT']); d = ImageDraw.Draw(im)
        d.rectangle([0, size * 0.86, size, size], fill=c['GLOW'])
        pt = size
        while True:                      # the biggest letters that fit inside the padding
            f = ImageFont.truetype(io.BytesIO(anton), pt); x0, y0, x1, y1 = d.textbbox((0, 0), initials, font=f)
            if x1 - x0 <= size * (1 - 2 * pad) and y1 - y0 <= size * (0.86 - 2 * pad): break
            pt -= max(1, size // 64)
        d.text((size / 2 - (x0 + x1) / 2, size * 0.43 - (y0 + y1) / 2), initials, font=f, fill=c['INK'])
        im.save(folder / file)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('name')
    ap.add_argument('--prefix', required=True, help='2 to 4 lowercase letters that start its leaderboard names')
    ap.add_argument('--score', required=True, choices=['time', 'points'])
    ap.add_argument('--limit', type=int)
    ap.add_argument('--term', default='player', help='what players are called, like driver or runner (default player)')
    ap.add_argument('--tagline', default='A brand new game from the dirtMXflight Arcade.')
    ap.add_argument('--accent', default='#ff8a3c'); ap.add_argument('--dark', default='#141a2e'); ap.add_argument('--glow', default='#ffd45e')
    ap.add_argument('--3d', dest='three', action='store_true')
    ap.add_argument('--into', default=str(HERE.parent), help='the folder that holds all the repos (default: next to arcade-online)')
    a = ap.parse_args()
    repos = pathlib.Path(a.into).resolve()
    if not re.fullmatch(r'[A-Z0-9][A-Za-z0-9]*( [A-Za-z0-9]+)*', a.name) or not re.search('[A-Za-z]', a.name) or len(a.name) > 30:
        sys.exit('The name needs to start with a capital letter or number and use only letters, numbers and single spaces, up to 30.')
    if not re.fullmatch(r'[a-z]{3,12}', a.term): sys.exit('--term is one lowercase word, like driver.')
    tagline = a.tagline.strip().replace("'", '\u2019')
    if re.search(r'["\\<>&{}%\n]', tagline) or not 0 < len(tagline) <= 160: sys.exit('--tagline is one plain sentence, up to 160 letters, without " \\ < > & { } or %.')
    slug = a.name.lower().replace(' ', '-'); gid = slug.replace('-', '')
    limit = DEFAULT_LIMIT[a.score] if a.limit is None else a.limit
    floor = 40 if a.score == 'points' else 1000            # the tests need a little room to try better and worse scores
    if not floor <= limit < TOP: sys.exit(f'--limit must be from {floor} to {TOP - 1} for a {a.score} game.')
    low = limit if a.score == 'time' else TOP - limit
    try: check({'prefix': a.prefix, 'min': low})
    except ValueError as e: sys.exit(str(e))
    target = repos / slug
    if target.exists() and any(p.name != '.git' for p in target.iterdir()): sys.exit(f'{target} already has files in it. Nothing was changed.')
    if slug in LIVE_GAMES: sys.exit('That name is taken.')

    # Other template games already cloned here: no two can share a prefix. The ones whose leaderboards are in the shared
    # rules also go into this game's list, so deleting a player clears those too. The rest have to stay out: the database
    # refuses to touch boards it doesn't know, and that would stop the delete halfway.
    rules_in = repos / 'sky-spangled' / 'src' / 'firestore.rules.in'
    if not rules_in.is_file(): sys.exit('Clone https://github.com/dirtMXflight/sky-spangled next to arcade-online first: the tests need its database rules.')
    rules, others = rules_in.read_text(encoding='utf-8'), []
    for f in sorted(repos.glob('*/release.json')):
        j = json.loads(f.read_text(encoding='utf-8'))
        if f.parent == target or 'boards' not in j: continue
        if j['boards']['prefix'] == a.prefix: sys.exit(f'{j["name"]} already uses the prefix {a.prefix}. Pick another.')
        if f"function is{j['boards']['prefix'].capitalize()}Times(" in rules: others.append([j['boards']['prefix'], j['slug'].replace('-', '')])

    lib = repos / 'operation-bot-nap' / 'src'           # fonts and three.js are the same files in every game, so they are copied from one
    if not (lib / 'fonts.css').is_file(): lib = HERE.parent / 'operation-bot-nap' / 'src'
    if not (lib / 'fonts.css').is_file(): sys.exit('Clone https://github.com/dirtMXflight/operation-bot-nap next to arcade-online first: the fonts and three.js are copied from it.')

    c = colors(a.accent, a.dark, a.glow)
    word = 'score' if a.score == 'points' else 'time'
    fill = dict(c, NAME=a.name, SLUG=slug, ID=gid, PREFIX=a.prefix, TERM=a.term, TERM_CAP=a.term.capitalize(), TAGLINE=tagline, SCORE=a.score, LIMIT=str(limit), MIN=str(low),
                SCORES=word + 's', SCORES_CAP=word.capitalize() + 's', SCORE_WORD=word, DEMO_SAY=DEMO[a.score][0], DEMO_END=DEMO[a.score][1], TEMPLATE_GAMES=json.dumps(others),
                LEADER_SCORE='\n    "score": "points",' if a.score == 'points' else '')
    shutil.copytree(HERE / 'template', target, dirs_exist_ok=True, ignore=shutil.ignore_patterns('__pycache__', 'g3_game*.js'))
    shutil.copy(HERE / 'template' / 'src' / ('g3_game.3d.js' if a.three else 'g3_game.js'), target / 'src' / 'g3_game.js')
    for f in target.rglob('*'):
        if f.is_file() and '.git' not in f.relative_to(target).parts[:1]:
            old = f.read_text(encoding='utf-8'); new = re.sub(r'%%([A-Z_]+)%%', lambda m: fill[m[1]], old)
            if new != old: f.write_text(new, encoding='utf-8')
    shutil.copy(lib / 'fonts.css', target / 'src' / 'fonts.css')
    if a.three: shutil.copy(lib / 'three.js', target / 'src' / 'three.js')
    make_icons(target / 'icons', a.name, c, (target / 'src' / 'fonts.css').read_text(encoding='utf-8'))
    print(f"""{a.name} is ready in {target}

  cd {target}
  python3 src/build.py                       makes dist/{slug}.html: open it in a browser and play
  python3 ../arcade-online/kit/release.py    builds both copies and runs every test

Next: build the game in src/g3_game.js. The steps to go live are in its README.md.""")


if __name__ == '__main__':
    main()
