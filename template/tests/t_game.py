"""%%NAME%%'s own rules of play. The stand-in game has almost none, so replace these checks as the real game grows:
can every map be finished on every level, with keys and with touch? Does anything break or get stuck?

The draw loop is stopped, so each test moves time itself with update(1 / 60)."""
import asyncio, os
from playwright.async_api import async_playwright
from common import Checks, bad_logs, browser, device

OFFLINE = "file://" + os.environ["ARCADE_OFFLINE"]


async def main():
    ck = Checks()
    async with async_playwright() as p:
        br = await browser(p)
        ctx, page, logs = await device(br, url=OFFLINE)
        for m in await page.evaluate("() => INFO.maps.map(m => m.id)"):
            for l in await page.evaluate("() => Object.keys(INFO.levels)"):
                r = await page.evaluate("""([m, l]) => { menu(); chooseMap(m); chooseLevel(l); startRound(); let steps = 0;
                  // the stand-in player: press Space every 6 steps until the round ends
                  while (state === 'play' && steps++ < 60 * 120) { if (steps % 6 === 0) dispatchEvent(new KeyboardEvent('keydown', { code: 'Space' })); update(1 / 60); }
                  PLAY.draw(1 / 60); return { state, won: lastRound.won, score: lastRound.score }; }""", [m, l])
                ck(f"{m}, {l}: a whole round can be played and won", r["state"] == "done" and r["won"] and r["score"] > 0, r)
        ck("no page errors", not bad_logs(logs), bad_logs(logs)[:3])
        await br.close()
    ck.exit("game")

asyncio.run(main())
