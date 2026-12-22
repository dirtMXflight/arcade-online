"""Keyboard play must not change between releases by accident: play the last release and the new build with the same
keys and the same dice rolls, and compare PLAY.snapshot() all the way through. Update SCRIPT when the game has real keys.
Usage: python3 t_keys.py OLD.html NEW.html   (release.py passes the last release's web copy and the new one)"""
import asyncio, json, sys
from playwright.async_api import async_playwright
from common import Checks, keys_run, keys_compare

# step -> [(key, down)]
SCRIPT = {10: [("Space", 1)], 20: [("Space", 0)], 40: [("Space", 1)], 45: [("Space", 0)], 200: [("Space", 1)], 210: [("Space", 0)]}


def body(m):
    return f"""menu(); chooseMap(INFO.maps[{m}].id); startRound();
      const S = {json.dumps(SCRIPT)}, rows = [];
      for (let f = 0; f <= 400; f++) {{
        (S[f] || []).forEach(([code, down]) => dispatchEvent(new KeyboardEvent(down ? 'keydown' : 'keyup', {{ code, bubbles: true }})));
        update(1 / 60); if (f % 20 === 0) rows.push([f, state, ...PLAY.snapshot()]);
      }}
      return rows;"""


async def main():
    ck = Checks()
    async with async_playwright() as p:
        for m in range(1):                       # add maps here once they play differently
            a, ea = await keys_run(p, sys.argv[1], body(m))
            b, eb = await keys_run(p, sys.argv[2], body(m))
            keys_compare(ck, f"map {m + 1}", a, b, ea, eb, a[0][2:] != a[-1][2:])
    ck.exit("keyboard")

if __name__ == "__main__":
    asyncio.run(main())
