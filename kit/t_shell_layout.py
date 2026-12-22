"""Every screen of a template game on every phone, tablet and laptop size: Start, Play again and Claim are reachable
without scrolling, nothing runs off sideways, and the game's display, thumb buttons and Pause never overlap.
Usage: python3 t_shell_layout.py GAME_RELEASE_JSON OFFLINE_FILE WEB_URL"""
import asyncio, sys
from playwright.async_api import async_playwright
from shelltest import *   # noqa: F401,F403

SIZES = [(n, w, h, None, True) for n, w, h in PHONE_SIZES] + [(*t, True) for t in TABLETS] + [('chromebook', 1366, 768, None, False), ('laptop', 1280, 720, None, False)]
FIT = "id => { const e = $(id).getBoundingClientRect(); return e.width > 0 && e.top >= 0 && e.bottom <= innerHeight && e.left >= 0 && e.right <= innerWidth; }"
WIDE = "id => $(id).scrollWidth <= $(id).clientWidth + 1"
HUD = layout_js(['#hud > *', '.tb', '#bPause'])


async def main():
    ck = Checks()
    async with async_playwright() as p:
        br = await browser(p); mock_reset()
        for n, (name, w, h, ua, touch) in enumerate(SIZES):
            bad = []
            ctx, q, logs = await device(br, url='file://' + sys.argv[2], w=w, h=h, mobile=touch, ua=ua, wait=700)
            if not await q.evaluate(FIT, 'start'): bad.append('Start needs a scroll')
            if not await q.evaluate(WIDE, 'card'): bad.append('menu too wide')
            await q.evaluate("() => { startRound(); for (let i = 0; i < 3; i++) update(1 / 60); PLAY.draw(1 / 60); }")
            r = await q.evaluate(HUD)
            if r['hits'] or r['off'] or r['hscroll']: bad.append(r)
            if not await q.evaluate(FIT, 'bPause'): bad.append('no Pause button')
            v = await q.evaluate("() => { const r = $('view').getBoundingClientRect(); return [r.left, r.top, r.width, r.height, innerWidth, innerHeight]; }")
            if v[:2] != [0, 0] or v[2:4] != v[4:]: bad.append(('the game does not fill the screen', v))
            await q.evaluate("() => pause()")
            if not await q.evaluate(FIT, 'start'): bad.append('Keep going needs a scroll')
            await finish(q, MID)
            if not await q.evaluate(FIT, 'start'): bad.append('Play again needs a scroll')
            if not await q.evaluate(WIDE, 'card'): bad.append('results too wide')
            if bad_logs(logs): bad.append(logs[:2])
            ck(f'{name} {w}x{h}: menu, playing, pause and results fit', not bad, bad); await ctx.close()

            bad = []
            ctx, q, logs = await device(br, url=sys.argv[3], w=w, h=h, mobile=touch, ua=ua, wait=700)
            if not await q.evaluate(FIT, 'olClaim'): bad.append('Claim needs a scroll')
            if not await q.evaluate(WIDE, 'online'): bad.append('name picker too wide')
            await claim(q, f'Golden Otter {n + 2}')
            if not await q.evaluate(WIDE, 'online'): bad.append('player page too wide')
            await q.evaluate("() => { $('online').hidden = true; menu(); }")
            if not await q.evaluate(FIT, 'start'): bad.append('Start hidden on the online menu')
            if not await q.evaluate(WIDE, 'card'): bad.append('online menu too wide')
            await q.evaluate("() => showBoard()"); await q.wait_for_timeout(250)
            if not await q.evaluate(WIDE, 'board'): bad.append('leaderboard too wide')
            await q.evaluate("() => { $('board').hidden = true; $('privacy').hidden = false; }")
            if await q.evaluate("() => { const e = $('privacy'); e.scrollTop = 1e5; return [getComputedStyle(e).touchAction, $('privClose').getBoundingClientRect().bottom <= innerHeight + 1]; }") != ['pan-y', True]: bad.append("privacy can't scroll to its button")
            if [x for x in logs if 'PAGEERROR' in x]: bad.append(logs[:2])
            ck(f'{name} {w}x{h}: online screens fit', not bad, bad); await ctx.close()
        await br.close()
    ck.exit('layout')

asyncio.run(main())
