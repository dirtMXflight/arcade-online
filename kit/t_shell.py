"""The parts every template game shares: the game's settings make sense, the menu works with keys, pause and results,
best scores, saves (tampered ones too) and sound. Runs on the offline file, which must never touch the network.
Usage: python3 t_shell.py GAME_RELEASE_JSON OFFLINE_FILE"""
import asyncio, json, re, sys
from playwright.async_api import async_playwright
from shelltest import *   # noqa: F401,F403

URL = 'file://' + sys.argv[2]


async def main():
    ck = Checks()
    async with async_playwright() as p:
        br = await browser(p)
        ctx, q, logs = await device(br, url=URL)
        ev = q.evaluate

        # ---- the game's settings agree with each other and with release.json ----
        i = await ev("() => ({ INFO, low: MIN_STORED, key: SAVE_KEY, left: /%%[A-Z_]+%%/.test(document.documentElement.outerHTML), title: document.title, ver: GAME_VERSION })")
        I = i['INFO']; slots = [m['slot'] for m in I['maps']]; lslots = [l['slot'] for l in I['levels'].values()]
        ck('every blank in the template was filled in', not i['left'])
        ck('the page title has the name and version', i['title'] == f"{GAME['name']} {i['ver']}" and I['name'] == GAME['name'], i['title'])
        ck('prefix and limit match "boards" in release.json (and so the database rules)', I['prefix'] == GAME['boards']['prefix'] and i['low'] == GAME['boards']['min'], (I['prefix'], i['low'], GAME['boards']))
        ck('map slots are 1 to 12 with no repeats, level slots 1 to 3', len(set(slots)) == len(slots) and all(s in range(1, 13) for s in slots) and len(set(lslots)) == len(lslots) and all(s in (1, 2, 3) for s in lslots), (slots, lslots))
        ck('map ids work in Launch Pad links and are listed in release.json', all(re.fullmatch('[a-z0-9-]{1,30}', m['id']) for m in I['maps']) and [m['id'] for m in I['maps']] == GAME['launchlink']['ids'] and i['key'] == GAME['launchlink']['save_key'], GAME['launchlink'])
        missing = await ev("() => ['start', 'update', 'draw', 'resize', 'release', 'stop', 'snapshot'].filter(k => typeof PLAY[k] !== 'function')")
        ck('the game has every part the shell calls', not missing, missing)

        # ---- menu ----
        await ev("() => { window.calls = []; for (const k of ['start', 'release', 'stop']) { const f = PLAY[k]; PLAY[k] = (...a) => { calls.push(k); return f.apply(PLAY, a); }; } }")
        maps, levels = [m['id'] for m in I['maps']], list(I['levels'])
        for k in ['ArrowDown'] * 12 + ['ArrowRight'] * 3: await q.keyboard.press(k)
        ck('arrows pick the last map and level, and stop there', await ev("() => [save.map, curMap, save.level]") == [maps[-1], maps[-1], levels[-1]])
        ck('rows with one choice are hidden', await ev("() => [$('mapRow').hidden, $('levelRow').hidden]") == [len(maps) < 2, len(levels) < 2])
        for k in ['ArrowUp'] * 12 + ['ArrowLeft'] * 3: await q.keyboard.press(k)
        ck('and back to the first', await ev("() => [save.map, save.level]") == [maps[0], levels[0]])
        await q.keyboard.press('Enter')
        ck('Enter starts a round', await ev("() => state === 'play' && $('card').hidden && calls.includes('start')"))

        # ---- pause ----
        await ev("() => { for (let i = 0; i < 6; i++) update(1 / 60); }"); t = await ev("() => roundT"); await q.keyboard.press('p')
        ck('P pauses and lets go of the keys', await ev("() => { const n = calls.lastIndexOf('release'); return state === 'pause' && n > calls.lastIndexOf('start') && !$('card').hidden; }"))
        await ev("() => { for (let i = 0; i < 60; i++) update(1 / 60); }")
        ck('nothing moves while paused', t > 0.09 and await ev("() => roundT") == t, t)
        await q.keyboard.press('Escape'); ck('Esc keeps going', await ev("() => state === 'play' && $('card').hidden"))
        await q.click('#bPause'); await q.click('#again'); ck('Start over begins again', await ev("() => state === 'play' && roundT === 0"))
        await ev("() => { dispatchEvent(new Event('blur')); }"); ck('switching to another window pauses', await ev("() => state") == 'pause')
        await q.click('#home'); ck('Menu leaves the round', await ev("() => state === 'menu' && calls[calls.length - 1] === 'stop' && !$('moreGames').hidden"))

        # ---- results and best scores ----
        best = "() => (player().best[slotName(INFO.maps[0].id, Object.keys(INFO.levels)[0])] || {})"
        ck('no best score yet', await ev(best) == {})
        await finish(q, MID); first = await ev(best); ck('a finished round shows results and saves the best', await ev("() => document.body.dataset.card") == 'done' and 'keys' in first, first)
        ck('the score is on the card', await ev("t => $('results').textContent.includes(scoreText(fromStored(t)))", MID))
        await finish(q, MID + 1 * D); ck('a worse score changes nothing', await ev(best) == first)
        await finish(q, MID - 1 * D); second = await ev(best); ck('a better one does, and says so', second != first and 'new best' in await q.inner_text('#results'), second)
        await finish(q, MID - 5 * D, touch=True); ck('touch has its own best', await ev(best) == dict(second, touch=await ev("t => fromStored(t)", MID - 5 * D)))
        await finish(q, MID - 9 * D, won=False); ck("a lost round doesn't count", (await ev(best))['keys'] == second['keys'])
        await finish(q, LOW - 1); ck('a score too good to be real is not kept', (await ev(best))['keys'] == second['keys'])
        await ev("() => finishRound({ score: 1 })"); ck('ending a round twice does nothing', await ev("() => state") == 'done' and (await ev(best))['keys'] == second['keys'])
        await q.click('#start'); ck('Play again starts a new round', await ev("() => state === 'play' && roundT === 0"))

        # ---- sound, and everything is remembered ----
        await q.keyboard.press('m'); ck('M turns sound off', await ev("() => save.mute && !$('sSound').checked"))
        await ev("() => { player().extra.coins = 7; writeSave(); }"); await q.reload(); await q.wait_for_timeout(900)
        ck('best scores, sound and extras survive a reload', await ev("() => save.mute && player().extra.coins === 7") and (await ev(best))['keys'] == second['keys'])

        # ---- a save anyone could have edited ----
        for label, s in [('not JSON', '{{{'), ('a list', '[]'), ('null', 'null'), ('wrong types', '{"map":5,"level":{},"players":7,"cur":[]}'), ('__proto__', '{"map":"__proto__","level":"__proto__","cur":"__proto__","players":{"__proto__":{}}}'),
                         ('constructor', '{"level":"constructor","cur":"constructor","players":{"Abc":{"best":"x","extra":[1]}}}'), ('script name', '{"players":{"<img src=x onerror=alert(1)>":{}}}'),
                         ('silly scores', json.dumps({'players': {'Abc': {'best': {f'{maps[0]}.{levels[0]}': {'keys': -5, 'touch': '9'}}}}})), ('huge extra', json.dumps({'players': {'Abc': {'extra': {'a': 'x' * 30000}}}}))]:
            await ev("([k, s]) => localStorage.setItem(k, s)", [i['key'], s]); n = len(logs); await q.reload(); await q.wait_for_timeout(500)
            ok = await ev("() => { const r = !!mapOf(save.map) && has(INFO.levels, save.level) && has(save.players, save.cur) && !Object.keys(player().best).length && !Object.keys(player().extra).length && !document.querySelector('#card img'); startRound(); return r && state === 'play'; }")
            ck('tampered save ignored: ' + label, ok and len(logs) == n, logs[n:])
        ck('no page errors, and the offline file never uses the network', not bad_logs(logs), bad_logs(logs)[:3])
        await br.close()
    ck.exit('shell')

asyncio.run(main())
