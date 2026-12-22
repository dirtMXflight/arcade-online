"""A template game end to end against the test database: picking a name, posting scores to the Everyone board and a special
board, the best score on top (highest for points, fastest for time), touch and laptop kept apart, the offline queue, the
update banner, names shared with our other games, deleting a player from every game, and the moderator's self-test.
Usage: python3 t_shell_online.py GAME_RELEASE_JSON"""
import asyncio, json
from playwright.async_api import async_playwright
from shelltest import *   # noqa: F401,F403

BOARD = 'Shell Test Board 2026'
K = coll()
ck = Checks()


async def rows(page, c, board='everyone'):
    return await page.evaluate("async ([b, c]) => (await fetchBoard(b, c)).map(r => r.n + '|' + r.t)", [board, c])


async def main():
    async with async_playwright() as p:
        br = await browser(p); mock_reset()
        mctx, mod, mlogs = await moderator(br, BOARD)
        ck('special board created', 'is ready' in await mod.inner_text('#admOut'))
        await mod.fill('#admMinV', '0'); await mod.click('#admMin'); await mod.wait_for_timeout(300)
        doc = 'config/' + await mod.evaluate("() => INFO.id"); d = mock_dump()
        ck("the minimum version goes to this game's own settings", [k for k in d if k.startswith('config/')] == [doc], list(d))

        actx, A, alogs = await device(br)
        points = await A.evaluate("() => byPoints"); word = 'scores' if points else 'times'
        term = await A.evaluate("() => INFO.term.one")
        ck('first launch asks for a name', f'pick your {term} name' in (await A.inner_text('#olTitle')).lower())
        await A.evaluate("() => { $('start').click(); }"); await A.keyboard.press('Escape'); await A.keyboard.press('Enter'); await A.wait_for_timeout(100)
        ck('Start, Escape and Enter wait for a name', await A.is_visible('#online') and await A.evaluate("() => state") == 'menu')
        code = await claim(A, 'Golden Falcon'); d = mock_dump()
        ck('name stored and on the Everyone board', 'pilots/golden-falcon' in d and 'boards/everyone/members/golden-falcon' in d)
        ck('the recovery code is never stored readable', code not in json.dumps(d))
        await A.click('#olJoinB'); await A.fill('#olFam', BOARD.lower()); await A.keyboard.press('Enter'); await A.wait_for_timeout(700)
        ck('special board joined', 'You joined Test Family' in await A.inner_text('#olBody'))
        fam = await A.evaluate("b => boardIdOf(b)", BOARD)

        # ---- scores ----
        await finish(A, MID)
        ck('a round posts and says so', 'Saved to the Laptop leaderboards on your 2 boards' in await A.inner_text('#rOnline'), await A.inner_text('#rOnline'))
        ck('it is on Everyone and the special board', await rows(A, K) == [f'Golden Falcon|{MID}'] == await rows(A, K, fam), await rows(A, K))
        ck('only name, score, date and version are stored', sorted(mock_dump()[f'boards/everyone/{K}/golden-falcon']) == ['d', 'g', 'n', 't', 'v'])
        await finish(A, MID + 1 * D); ck("a worse score doesn't replace it", await rows(A, K) == [f'Golden Falcon|{MID}'])
        await finish(A, MID - 1 * D); ck('a better one does', await rows(A, K) == [f'Golden Falcon|{MID - 1 * D}'])
        await finish(A, MID - 2 * D, touch=True); ck('touch scores go to their own list', await rows(A, coll(ctl='touch')) == [f'Golden Falcon|{MID - 2 * D}'] and await rows(A, K) == [f'Golden Falcon|{MID - 1 * D}'])
        before = len(mock_dump()); await finish(A, MID - 9 * D, won=False); ck('a lost round is not posted', await rows(A, K) == [f'Golden Falcon|{MID - 1 * D}'] and not await A.is_visible('#rOnline'))
        await finish(A, LOW - 1); ck('a score too good to be real is not sent', 'too good' in await A.inner_text('#rOnline') and await A.evaluate("() => ol.queue.length") == 0)
        await finish(A, LOW); ck('the very best believable score is accepted', await rows(A, K) == [f'Golden Falcon|{LOW}'], mock_stats()['denied'][-2:])
        n_maps, n_levels = await A.evaluate("() => [INFO.maps.length, Object.keys(INFO.levels).length]"); bad = []
        for m in range(n_maps):
            for l in range(n_levels):
                if m + l == 0: continue
                c = await A.evaluate("([m, l]) => boardColl(INFO.maps[m].id, Object.keys(INFO.levels)[l], 'keys')", [m, l]); await finish(A, MID - 7 * D, m, l)
                if await rows(A, c) != [f'Golden Falcon|{MID - 7 * D}']: bad.append(c)
        ck(f'all {n_maps * n_levels} map and level boards work', not bad, bad)

        # ---- the leaderboard: a second player with a better score goes on top ----
        bctx, B, blogs = await device(br); await claim(B, 'Rusty Pickle 7'); await finish(A, MID, m=n_maps - 1, l=n_levels - 1); await finish(B, MID - 10 * D, m=n_maps - 1, l=n_levels - 1)
        await B.click('#lbDone'); await B.wait_for_timeout(700)
        lb = await B.evaluate("() => [...$('lbBody').rows].map(r => [r.cells[1].textContent, r.cells[2].textContent])")
        want = await B.evaluate("([a, b]) => [['Rusty Pickle 7', scoreText(fromStored(a))], ['Golden Falcon', scoreText(fromStored(b))]]", [MID - 10 * D, MID - 7 * D if n_maps + n_levels > 2 else LOW])
        if n_maps + n_levels == 2: want.reverse()
        ck('the leaderboard opens on the round just played, best on top, in ' + ('points' if points else 'minutes and seconds'), lb == want, (lb, want))
        nums = [int(re_num(x[1])) for x in lb] if points else [1, 0]
        ck('highest score first' if points else 'fastest time first', nums == sorted(nums, reverse=True), nums)
        await B.keyboard.press('Escape'); ck('Escape closes it and stays on the results', await B.evaluate("() => $('board').hidden && state === 'done'"))
        if n_maps + n_levels > 2:         # a board nobody has played
            await B.evaluate("() => { showBoard(); lb.ctl = 'touch'; loadBoard(); }"); await B.wait_for_timeout(500)
            ck('an empty board says so in the right words', f'No {word} yet' in await B.inner_text('#lbBody'), await B.inner_text('#lbBody'))
        await B.evaluate("() => { $('board').hidden = true; showOnline('pilot'); }"); await B.wait_for_timeout(500); t = await B.evaluate("() => $('olBody').textContent + [...$('olBody').querySelectorAll('[data-tip]')].map(e => e.dataset.tip).join()")
        ck('no racing words on the player page' + (', and no times' if points else ''), 'race' not in t and not (points and 'times' in t), t)

        # ---- offline queue ----
        await actx.set_offline(True); await finish(A, MID - 3 * D, touch=True)
        ck('offline: the score waits', 'offline' in (await A.inner_text('#rOnline')).lower() and await A.evaluate("() => ol.queue.length") == 1)
        await actx.set_offline(False); await A.evaluate("() => { dispatchEvent(new Event('online')); }"); await A.wait_for_timeout(1200)
        ck('back online: it posts', await rows(A, coll(ctl='touch')) == [f'Golden Falcon|{MID - 3 * D}'])

        # ---- a brother or sister on the same device ----
        await A.click('#home'); await A.click('#riderNew'); await A.wait_for_timeout(200); await claim(A, 'Swift Yeti 9'); await A.click('#olClose')
        ck('a second player starts with clean records', await A.evaluate("() => save.cur === 'Swift Yeti 9' && !Object.keys(player().best).length && Object.keys(save.players['Golden Falcon'].best).length > 0"))
        await A.select_option('#riderSel', 'Golden Falcon'); await A.reload(); await A.wait_for_timeout(1500)
        ck('the chosen player is remembered', await A.evaluate("() => save.cur === 'Golden Falcon' && $('online').hidden"))

        # ---- update banner ----
        await mod.fill('#admMinV', '99'); await mod.click('#admMin'); await mod.wait_for_timeout(300)
        octx, old, _ = await device(br); await old.wait_for_timeout(400)
        ck('an old version sees the Refresh banner', await old.evaluate("() => !$('updBanner').hidden")); await octx.close()
        await mod.fill('#admMinV', '0'); await mod.click('#admMin'); await mod.wait_for_timeout(300)

        # ---- a pilot from Sky Spangled on the same web address, then deleted everywhere ----
        ectx, E, elogs = await device(br)
        sky = await E.evaluate("""async () => { const S = await signUpAnon(), nm = 'Swift Narwhal 42', pid = pilotId(nm), code = genCode(), h = keyHashOf(code), gid = randId(16), d = today(), T = c => P.time('everyone', c, pid);
          await fsCommit(S, [wCreate(P.pilot(pid), { name: nm, gid, n: 1, lu: S.uid, created: d, seen: d }), wCreate(P.link(pid, S.uid), { k: h, g: gid, d, dv: 'computer' }), wCreate(P.key(h), { p: pid, g: gid }), wSet(P.priv(pid), { h })]);
          await fsCommit(S, [wCreate(P.member('everyone', pid), { n: nm, g: gid, d })]);
          await fsCommit(S, [wCreate(T('t_canyon_regular_keys'), { n: nm, g: gid, t: 100000, pen: 0, pl: 'racer', d, v: 14 }), wCreate(T('dd_pine_regular_touch'), { n: nm, g: gid, t: 100000, pl: 'bike', d, v: 9 })]);
          await fsCommit(S, [wCreate(T('bn_m4_special_touch'), { n: nm, g: gid, t: 100000, d, v: 3 })]);
          localStorage.setItem('skyspangled.online.v1', JSON.stringify({ v: 2, auth: { uid: S.uid, refresh: S.refresh }, pilots: [{ id: pid, name: nm, gid, code, h, boards: [] }], queue: [], myCh: [] })); localStorage.removeItem(GAME.olKey);
          return { pid, raw: localStorage.getItem('skyspangled.online.v1') }; }""")
        await E.reload(); await E.wait_for_timeout(1700)
        ck('a Sky Spangled pilot is ready here with no code', await E.evaluate("() => hasPilot() && save.cur === 'Swift Narwhal 42' && $('online').hidden"))
        await finish(E, MID - 4 * D, touch=True); ck('it posts here under the same name', f'Swift Narwhal 42|{MID - 4 * D}' in await rows(E, coll(ctl='touch')))
        ck("the other game's save is never written", await E.evaluate("() => localStorage.getItem('skyspangled.online.v1')") == sky['raw'])
        await E.evaluate("() => showOnline('pilot')"); await E.wait_for_timeout(300); await E.click('#olDel'); await E.click('#olDelYes')
        await E.wait_for_function("() => /was deleted/.test($('olBody').textContent)", timeout=30000)
        left = [k for k in mock_dump() if sky['pid'] in k]; ck('deleting a player clears every game', not left, left)

        # ---- moderator ----
        await mod.click('#admUse'); await mod.wait_for_timeout(300); await mod.click('#admTest')
        await mod.wait_for_function("() => /check\\(s\\) failed|All security checks passed/.test($('admOut').textContent)", timeout=60000)
        st = await mod.inner_text('#admOut'); ck('security self-test all pass', 'All security checks passed' in st, [x for x in st.split('\n') if 'FAIL' in x])
        await mod.click('#admPub'); await mod.select_option('#admColl', K); await mod.click('#admTimes'); await mod.wait_for_timeout(500)
        await mod.click("#admOut [data-t='golden-falcon']"); await mod.wait_for_timeout(500)
        ck('the moderator can remove one score', 'golden-falcon' not in str([k for k in mock_dump() if f'everyone/{K}/' in k]))
        await mod.click('#admExit'); ck('leaving the moderator page goes back to the menu', await mod.evaluate("() => !$('card').hidden && state === 'menu'"))

        s = mock_stats(); ck('rule lookups stay within limits (10 a write, 20 a batch)', s['lookupsMaxOp'] <= 10 and s['lookupsMaxBatch'] <= 20, s)
        for nm, lg in (('moderator', mlogs), ('A', alogs), ('B', blogs), ('E', elogs)): ck('no page errors or outside requests: ' + nm, not bad_logs(lg), bad_logs(lg)[:4])
        await br.close()
    ck.exit('online')


def re_num(s): return ''.join(ch for ch in s if ch.isdigit())


asyncio.run(main())
