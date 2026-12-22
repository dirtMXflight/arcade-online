"""Shared test helpers for every dirtMXflight game (the arcade test kit).

Import it from a game's tests/common.py:

    sys.path.insert(0, os.environ.get('ARCADE_KIT') or os.path.join(HERE, '..', '..', 'arcade-online', 'kit'))
    from arcadetest import *

What's here, so no game keeps its own copy:
  - CHROME / ARGS / browser(): headless Chrome with software GL, the same flags in every test
  - Checks: PASS/FAIL lines plus a summary, and the exit code the release runner reads
  - device(): open a page in a fresh profile with every outside request blocked and logged
  - mock_dump / mock_stats / mock_reset: talk to kit/mockfb.js (the Firebase stand-in)
  - PHONE_SIZES, TABLETS, user agents and layout_js(): the shared phone and tablet layout checks
  - keys_run(): drive a build with scripted keys and a seeded Math.random (keyboard-unchanged checks)

Addresses come from the environment so the release runner, CI and a person all agree:
  ARCADE_SITE  web copy under test   (default http://127.0.0.1:9160/index.html)
  ARCADE_MOCK  mockfb.js             (default http://127.0.0.1:9150)
  CHROME       Chrome binary         (default /usr/bin/google-chrome if it exists, else Playwright's)"""
import json, os, sys, urllib.request

KIT = os.path.dirname(os.path.abspath(__file__))
SITE = os.environ.get('ARCADE_SITE', 'http://127.0.0.1:9160/index.html')
MOCK = os.environ.get('ARCADE_MOCK', 'http://127.0.0.1:9150')


def _chrome():
    c = os.environ.get('CHROME')
    if c: return c
    for c in ('/usr/bin/google-chrome', '/opt/pw-browsers/chromium/chrome-linux/chrome'):
        if os.path.exists(c): return c
    return None   # let Playwright use its own browser


CHROME = _chrome()
ARGS = ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist',
        '--autoplay-policy=no-user-gesture-required', '--no-first-run', '--disable-background-networking', '--disable-sync',
        '--disable-component-update']

IPAD_UA = 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Safari/605.1.15'
IPHONE_UA = 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1'
ANDROID_TAB_UA = 'Mozilla/5.0 (Linux; Android 14; SM-X710) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36'

# The real sizes the games are played at: the claude.ai viewer (iPhone, about 852x260 sideways),
# Safari, a Home Screen app and Android, in both orientations.
PHONE_SIZES = [('iphone_claude_p', 395, 613), ('iphone_safari_p', 393, 660), ('iphone_home_p', 393, 852), ('iphoneSE_p', 375, 553), ('android_p', 412, 780),
               ('iphone_claude_l', 852, 260), ('iphone_safari_l', 852, 340), ('iphone_home_l', 852, 393), ('iphoneSE_l', 667, 300), ('android_l', 780, 380)]
# iPad reports itself as a Mac, so touch must be detected with (pointer:coarse).
TABLETS = [('ipad10_p', 820, 1180, IPAD_UA), ('ipad10_l', 1180, 820, IPAD_UA), ('ipadmini_p', 744, 1133, IPAD_UA), ('ipadpro13_l', 1366, 1024, IPAD_UA),
           ('galaxytab_p', 800, 1280, ANDROID_TAB_UA), ('firetab_l', 1280, 800, ANDROID_TAB_UA)]


class Checks:
    """Collects PASS/FAIL lines. The release runner counts the lines and reads the exit code."""
    def __init__(self):
        self.fails, self.passes = [], 0

    def __call__(self, name, cond, extra=''):
        print(('PASS ' if cond else 'FAIL ') + name, ('' if cond else str(extra))[:600], flush=True)
        if cond: self.passes += 1
        else: self.fails.append(name)
        return cond

    def summary(self, label):
        print(f'\n{label}: {self.passes} passed, {len(self.fails)} failed', self.fails if self.fails else '', flush=True)
        return not self.fails

    def exit(self, label):
        sys.exit(0 if self.summary(label) else 1)


def mock_dump(): return json.load(urllib.request.urlopen(MOCK + '/__dump'))
def mock_stats(): return json.load(urllib.request.urlopen(MOCK + '/__stats'))
def mock_reset(): urllib.request.urlopen(MOCK + '/__reset')


async def browser(p, args=None):
    return await p.chromium.launch(executable_path=CHROME, headless=True, args=args or ARGS)


async def device(br, url=SITE, w=1280, h=800, mobile=False, ua=None, wait=1500, stop_loop=True):
    """Open a game in a fresh browser profile. Only the local test servers, file:// and data: may load;
    everything else is blocked and logged as 'BLOCKED <url>'. Page errors are logged as 'PAGEERROR: ...'.
    The draw loop is stopped (loopOn = false) so tests step update(1/60) themselves."""
    opts = dict(viewport={'width': w, 'height': h})
    if mobile: opts.update(is_mobile=True, has_touch=True, device_scale_factor=2)
    if ua: opts['user_agent'] = ua
    ctx = await br.new_context(**opts)
    page = await ctx.new_page()
    logs = []
    async def route(r):
        u = r.request.url
        if u.startswith('http://127.0.0.1:91') or u.startswith('file://') or u.startswith('data:'): await r.continue_()
        else: logs.append('BLOCKED ' + u); await r.abort()
    await page.route('**/*', route)
    page.on('console', lambda m: logs.append(m.type + ': ' + m.text) if m.type == 'error' else None)
    page.on('pageerror', lambda e: logs.append('PAGEERROR: ' + str(e)))
    await page.goto(url)
    await page.wait_for_timeout(wait)
    if stop_loop: await page.evaluate("() => { if (typeof loopOn !== 'undefined') loopOn = false; }")
    return ctx, page, logs


def bad_logs(logs):
    return [l for l in logs if 'PAGEERROR' in l or 'BLOCKED' in l]


def layout_js(selectors, pad=2, off_tol=None, skip=(), skip_same=False, skip_pairs_with=(), vehicle=None, vehicle_pad=(20, 14), extra=''):
    """JavaScript (for page.evaluate) that measures every visible box matching `selectors` and returns
      hits   pairs of boxes overlapping by more than `pad` px both ways
      off    boxes running more than `off_tol` px off screen (default pad / 2)
      cover  boxes on top of the player's vehicle (when `vehicle` is a JS expression giving a THREE.Vector3)
      onScreen, at   whether / where the vehicle is on screen
    skip: selectors that may overlap anything (a countdown number). skip_same: ignore pairs of the same selector.
    skip_pairs_with: selectors whose overlaps are ignored (a container drawn around its own buttons).
    extra: more `name: value` pairs for the returned object, e.g. "phone: document.body.classList.contains('phone')"."""
    vx, vy = vehicle_pad
    tol = pad / 2 if off_tol is None else off_tol
    vehicle_js = (f"""const v = ({vehicle}).project(camera); const px = (v.x + 1) / 2 * innerWidth, py = (1 - v.y) / 2 * innerHeight;
      const cover = R.filter(r => !SKIP.includes(r.base) && px > r.l - {vx} && px < r.r + {vx} && py > r.t - {vy} && py < r.b + {vy}).map(r => r.s);
      const onScreen = px > 0 && px < innerWidth && py > 0 && py < innerHeight;""" if vehicle else
                  "const cover = [], onScreen = true, px = 0, py = 0;")
    return f"""() => {{ document.getAnimations().forEach(a => {{ try {{ a.finish(); }} catch (_) {{}} }});
  const SELS = {json.dumps(list(selectors))}, SKIP = {json.dumps(list(skip))}, LOOSE = {json.dumps(list(skip_pairs_with))};
  const R = [];
  for (const s of SELS) document.querySelectorAll(s).forEach(e => {{ const r = e.getBoundingClientRect(), cs = getComputedStyle(e);
    if (r.width > 0 && r.height > 0 && cs.visibility !== 'hidden' && cs.display !== 'none' && !e.closest('[hidden]'))
      R.push({{ s: s + (s === '.tb' ? ':' + e.textContent : ''), base: s, l: r.left, t: r.top, r: r.right, b: r.bottom }}); }});
  const hits = [];
  for (let i = 0; i < R.length; i++) for (let j = i + 1; j < R.length; j++) {{ const a = R[i], b = R[j];
    if (SKIP.includes(a.base) || SKIP.includes(b.base) || LOOSE.includes(a.base) || LOOSE.includes(b.base)) continue;
    if ({'true' if skip_same else 'false'} && a.base === b.base) continue;
    const ox = Math.min(a.r, b.r) - Math.max(a.l, b.l), oy = Math.min(a.b, b.b) - Math.max(a.t, b.t);
    if (ox > {pad} && oy > {pad}) hits.push(a.s + ' x ' + b.s); }}
  const off = R.filter(r => r.l < -{tol} || r.t < -{tol} || r.r > innerWidth + {tol} || r.b > innerHeight + {tol}).map(r => r.s);
  {vehicle_js}
  return {{ hits: [...new Set(hits)], off, cover, onScreen, at: [Math.round(px), Math.round(py)],
    hscroll: document.documentElement.scrollWidth > innerWidth + 1{', ' + extra if extra else ''} }};
}}"""


SEED = """(() => { let s = 1234567; Math.random = () => { s = (s * 1103515245 + 12345) % 2147483648; return s / 2147483648; }; })()"""


async def keys_run(pw, path, body_js, args=None, timeout=300, tries=2):
    """Load a build with a seeded Math.random and no live frames, then run body_js (a JS function body
    that steps update(1/60) itself and returns rows to compare). Each run gets its own browser: after
    about 800 hand-stepped frames in software GL, the next page load in the same browser can hang.
    A software-GL browser on a CI runner occasionally hangs outright, so a run that takes longer than
    `timeout` seconds is retried once in a fresh browser. The rows are still compared exactly."""
    import asyncio
    for attempt in range(tries):
        try:
            return await asyncio.wait_for(_keys_once(pw, path, body_js, args), timeout)
        except asyncio.TimeoutError:
            print(f'   (keyboard run hung for {timeout} s, attempt {attempt + 1} of {tries})', flush=True)
    raise RuntimeError(f'keyboard run hung {tries} times: {path}')


async def _keys_once(pw, path, body_js, args):
    import asyncio
    br = await pw.chromium.launch(executable_path=CHROME, headless=True, args=args or ARGS)
    ctx = await br.new_context(viewport={'width': 1280, 'height': 800})
    page = await ctx.new_page(); errs = []
    page.on('pageerror', lambda e: errs.append(str(e)))
    # A web copy opened from disk asks for online-config.js next to it; refuse it so the game runs offline.
    await page.route('**/*', lambda r: r.continue_() if r.request.url.startswith('file://') and not r.request.url.endswith('online-config.js') else r.abort())
    await page.add_init_script(SEED)
    await page.add_init_script("window.requestAnimationFrame = () => 0;")
    await page.goto('file://' + os.path.abspath(path)); await page.wait_for_timeout(1500)
    try:
        out = await page.evaluate("() => { if (typeof loopOn !== 'undefined') loopOn = false; " + SEED + ";\n" + body_js + "\n}")
    finally:
        try: await asyncio.wait_for(br.close(), 20)
        except Exception: pass
    return out, errs


def keys_compare(ck, label, a, b, ea, eb, moved):
    """Record one keyboard-equivalence check: identical rows, the vehicle really moved, no errors."""
    same = a == b
    first = next(((x, y) for x, y in zip(a, b) if x != y), None)
    ck(f'{label}: same path and camera ({len(a)} samples), vehicle moved', same and moved and not ea and not eb,
       f'identical={same} moved={moved} errors={ea + eb} first difference old={first[0] if first else None} new={first[1] if first else None}')


async def shot(page, path):
    """Debug screenshot, only when ARCADE_SHOTS=1. Off by default: a screenshot of a big phone-size page in
    software GL can take over 30 s on a CI runner, and the checks never read the pictures."""
    if not os.environ.get('ARCADE_SHOTS'): return
    try: await page.screenshot(path=path, timeout=60000)
    except Exception as e: print('   (screenshot skipped:', str(e).splitlines()[0], ')')
