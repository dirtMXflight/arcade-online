"""Helpers for testing any game made from the starter template (t_shell*.py). They work through INFO, finishRound and the
other names in src/g2_shell.js, never through gameplay, so they keep passing whatever the game turns into.

Scores are given as stored numbers (what the database holds): smaller is always better, for points games too."""
import json, sys
from arcadetest import *   # noqa: F401,F403

GAME = json.load(open(sys.argv[1]))
LOW, TOP = GAME['boards']['min'], 3600000
MID = (LOW + TOP) // 2                # a score any game accepts, with room on both sides
D = max(1, (MID - LOW) // 20)         # a small step that still fits when the whole range is tiny, like goals in a soccer match


def coll(m=1, l=1, ctl='keys'):
    return f"{GAME['boards']['prefix']}_m{m}_l{l}_{ctl}"


async def finish(page, stored, m=0, l=0, touch=False, won=True):
    """Play a round on map number m and level number l (counted from 0) and end it with this score."""
    await page.evaluate("""([t, m, l, touch, won]) => { ['online', 'board', 'share'].forEach(id => { $(id).hidden = true; }); menu(); loopOn = false;
      curMap = INFO.maps[m].id; save.level = Object.keys(INFO.levels)[l]; startRound(); usedTouch = touch; finishRound({ score: fromStored(t), won }); }""", [stored, m, l, touch, won])
    await page.wait_for_timeout(900)


async def moderator(br, board=None):
    """Sign in on the moderator page of the test copy, and make a special board when a code is given."""
    ctx, mod, logs = await device(br, url=SITE + '#admin')
    await mod.fill('#admEmail', 'mod@test.local'); await mod.fill('#admPass', 'modpass123'); await mod.click('#admSign'); await mod.wait_for_timeout(400)
    if board:
        await mod.fill('#admFam', board); await mod.click('#admUse'); await mod.wait_for_timeout(300)
        await mod.fill('#admName', 'Test Family'); await mod.click('#admCreate'); await mod.wait_for_timeout(400)
    return ctx, mod, logs


async def claim(page, name):
    """Claim a name through the picker: 'Rusty Pickle 7'. Returns its recovery code."""
    await page.evaluate("p => { pick.t = ''; pick.a = p[0]; pick.n = p[1]; pick.num = p[2] || ''; renderOnline(); }", name.split(' '))
    await page.click('#olClaim'); await page.wait_for_selector('#olDone', timeout=8000)
    code = (await page.inner_text('.olcode')).strip()
    await page.click('#olDone'); await page.wait_for_selector('#olPlay')
    return code
