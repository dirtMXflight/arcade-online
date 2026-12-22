"""A hacked client writing straight to the test database, aimed at one template game's leaderboards, plus odd addresses.
The shared paths (names, keys, links, boards) are covered by t_redteam_shared.py.
Usage: python3 t_shell_redteam.py GAME_RELEASE_JSON"""
import asyncio
from playwright.async_api import async_playwright
from shelltest import *   # noqa: F401,F403

BOARD = 'Shell Test Board 2026'
ALLOWED = {'claim', 'join', 'realScore', 'betterScore', 'atTheLimit', 'lastSlot', 'joinBoard', 'boardScore'}
HACKS = r"""async ([BOARD, X, LOW, TOP, MID]) => {
  const out = {}, fam = boardIdOf(BOARD), E = 'everyone', S = await signUpAnon(), T = await signUpAnon(), d = today();
  const go = async (s, w) => { try { await fsCommit(s, w); return 'ALLOWED'; } catch (e) { return 'denied ' + e.status; } };
  const nm = 'Rusty Pickle ' + (10 + randInt(80)), pid = pilotId(nm), gid = randId(16), h = keyHashOf(genCode());
  out.claim = await go(S, [wCreate(P.pilot(pid), { name: nm, gid, n: 1, lu: S.uid, created: d, seen: d }), wCreate(P.link(pid, S.uid), { k: h, g: gid, d, dv: 'computer' }), wCreate(P.key(h), { p: pid, g: gid }), wSet(P.priv(pid), { h })]);
  const K = X + '_m1_l1_keys', K2 = X + '_m2_l2_touch', row = x => Object.assign({ n: nm, g: gid, t: MID, d, v: 1 }, x || {}), put = (c, x, s) => go(s || S, [wCreate(P.time(E, c, pid), row(x))]), over = x => go(S, [wSet(P.time(E, K, pid), row(x))]);
  out.notOnTheBoard = await put(K);
  out.join = await go(S, [wSet(P.member(E, pid), { n: nm, g: gid, d })]);
  out.realScore = await put(K); out.betterScore = await over({ t: MID - 10 }); out.worseScore = await over({ t: MID }); out.sameScore = await over({ t: MID - 10 });
  out.tooGood = await over({ t: LOW - 1 }); out.zero = await over({ t: 0 }); out.negative = await over({ t: -5 });
  const good = MID - 20;
  out.extraField = await over({ t: good, admin: true }); out.wrongName = await over({ t: good, n: 'Captain Cool' }); out.wrongGen = await over({ t: good, g: randId(16) }); out.htmlName = await over({ t: good, n: '<img src=x>' });
  out.missingDate = await go(S, [wSet(P.time(E, K, pid), (() => { const x = row({ t: good }); delete x.d; return x; })())]);
  out.overTheTop = await put(K2, { t: TOP + 1 }); out.decimal = await put(K2, { t: MID + 0.5 }); out.text = await put(K2, { t: String(MID) }); out.badDate = await put(K2, { d: 'yesterday' }); out.textVersion = await put(K2, { v: 'v1' });
  out.atTheLimit = await put(K2, { t: LOW }); out.lastSlot = await put(X + '_m12_l3_touch');
  for (const c of ['_m0_l1_keys', '_m13_l1_keys', '_m01_l1_keys', '_m1_l0_keys', '_m1_l4_keys', '_m1_l1_mouse', '_m1_l1_keys_x', '_one_easy_keys', '_', '']) out['board ' + X + c] = await put(X + c);
  out['board in capitals'] = await put(X.toUpperCase() + '_m1_l1_keys'); out['board with a letter in front'] = await put('x' + X + '_m1_l1_keys'); out['another game nobody made'] = await put('zzzz_m1_l1_keys');
  out.thisGameInSky = await put('t_canyon_regular_keys', { t: 100000 }); out.thisGameInDustDevil = await put('dd_pine_regular_keys', { t: 100000 });
  out.skyShaped = await put(X + '_m3_l1_keys', { pen: 0, pl: 'racer' }); out.dustDevilShaped = await put(X + '_m3_l1_keys', { pl: 'bike' });
  out.otherPersonsScore = await go(T, [wSet(P.time(E, K, pid), row({ t: good }))]); out.someoneElsesId = await go(S, [wCreate(P.time(E, K, 'captain-golden-falcon'), row())]);
  out.deleteOthers = await go(T, [wDel(P.time(E, K, pid))]);
  out.boardNotJoined = await go(S, [wCreate(P.time(fam, K, pid), row())]); out.joinBoard = await go(S, [wCreate(P.member(fam, pid), { n: nm, g: gid, d })]); out.boardScore = await go(S, [wCreate(P.time(fam, K, pid), row())]);
  out.minVersion = await go(S, [wSet(P.config(), { minVer: 0 })]);
  return out; }"""


async def main():
    ck = Checks()
    async with async_playwright() as p:
        br = await browser(p); mock_reset()
        await moderator(br, BOARD)
        ctx, A, _ = await device(br)
        r = await A.evaluate(HACKS, [BOARD, GAME['boards']['prefix'], LOW, TOP, MID])
        for k, v in r.items():
            ck(('legit: ' if k in ALLOWED else 'hacked client refused: ') + k, (v == 'ALLOWED') == (k in ALLOWED), v)
        # a queue edited by hand can't smuggle a score onto another game's board
        await A.evaluate("() => { ol.queue = [{ pid: 'golden-falcon', coll: 't_canyon_regular_keys', t: 50000, d: today() }]; return flushQueue(); }")
        ck('an edited queue is thrown away', await A.evaluate("() => ol.queue.length") == 0 and not [k for k in mock_dump() if 'golden-falcon' in k])
        for h in ('#admin%3Cscript%3E', '#ch=AAAA~x', '?map=__proto__', '?map=%3Cimg%20src%3Dx%3E', '#' + 'A' * 5000):
            c, q, logs = await device(br, url=SITE + h, wait=900)
            r = await q.evaluate("() => [!!mapOf(curMap), document.querySelectorAll('img').length, !!GAME]")
            ck('odd address handled: ' + h[:30], r == [True, 0, True] and not [x for x in logs if 'PAGEERROR' in x], (r, logs[:2])); await c.close()
        await br.close()
    ck.exit('red team')

asyncio.run(main())
