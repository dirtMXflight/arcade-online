# %%NAME%%

%%TAGLINE%%

**Play:** https://dirtmxflight.github.io/%%SLUG%%/ (once it's live)

Part of the dirtMXflight Arcade, made from the [starter template](https://github.com/dirtMXflight/arcade-online/blob/main/NEW-GAME.md).

## Build and test

Clone [arcade-online](https://github.com/dirtMXflight/arcade-online) and [sky-spangled](https://github.com/dirtMXflight/sky-spangled) next to this repo first.

    python3 src/build.py                        # offline file: dist/%%SLUG%%.html
    python3 ../arcade-online/kit/release.py     # both copies and every test, with a pass/fail table

## Where things are

| File | What it holds |
| --- | --- |
| `src/g1_info.js` | Name, maps, levels, scoring and version |
| `src/g2_shell.js` | Menu, pause, results, saves, sound and the main loop |
| `src/g3_game.js` | The game itself |
| `src/online.js` | Leaderboards and wording for the shared online layer |
| `src/body.html`, `src/style.css` | The page and its colors |
| `tests/` | This game's own tests. The rest come from `arcade-online/kit` |
| `icons/`, `manifest.webmanifest` | The home screen icon. Starter art: replace it any time |

## Before it goes live

1. [ ] The game is fun, `limit` in `g1_info.js` is right, and `boards.min` in `release.json` matches it.
2. [ ] Zach says yes to a new repo. Make `dirtMXflight/%%SLUG%%`, push, then Settings > Pages > `main`, `/ (root)`.
3. [ ] Zach says yes to the database rules. Show him `python3 ../arcade-online/kit/rules_game.py .`, add them with `--apply ../sky-spangled/src/firestore.rules.in`, run every game's tests, then publish.
4. [ ] Run `python3 ../arcade-online/kit/release.py --bump "Our newest game is here!"` and follow RELEASE.md. "Leaderboard rules" has to say PASS, not WARN.
5. [ ] Add this game to the older ones, in their next release and only after step 3, so deleting a player clears these boards too. In `sky_online.js` and `dd_online.js` put this after the `BN_TIME_COLLS` loop. In `bn_online.js` use `OTHER_TIME_COLLS` instead, after its own loop:

       for (let m = 1; m <= 12; m++) for (let l = 1; l <= 3; l++) for (const c of ['keys', 'touch']) BN_TIME_COLLS.push('%%PREFIX%%_m' + m + '_l' + l + '_' + c);

   and add `'%%ID%%.online.v1'` to `importKeys`, so a name made here works there. Any other template game gets `["%%PREFIX%%", "%%ID%%"]` in `TEMPLATE_GAMES` in its `src/online.js`.
6. [ ] Add `%%SLUG%%` to the game list in arcade-online's `all-games.yml`.
7. [ ] Launch Pad: save a 1280x720 screenshot as `img/src/%%SLUG%%.png`, run `tools/make_images.py`, and add this to `games.json`:

```json
{
  "id": "%%SLUG%%",
  "name": "%%NAME%%",
  "tagline": "%%TAGLINE%%",
  "link": "/%%SLUG%%/",
  "picture": "img/%%SLUG%%.jpg",
  "pictureWebp": "img/%%SLUG%%.webp",
  "pictureAlt": "Say what the screenshot shows.",
  "colors": { "accent": "%%ACCENT%%", "dark": "%%DARK%%", "glow": "%%GLOW%%" },
  "status": "live",
  "verb": "Play",
  "saveId": "%%ID%%",
  "leaders": {%%LEADER_SCORE%%
    "title": "Top %%TERM%%s",
    "mapId": "one",
    "mapName": "Map One",
    "speed": "Easy",
    "collections": ["%%PREFIX%%_m1_l1_keys", "%%PREFIX%%_m1_l1_touch"]
  }
}
```
