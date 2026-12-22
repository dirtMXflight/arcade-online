# online_core.js changelog

## Starter template (Dec 2026), no core change

- **`new_game.py` and `template/`:** one command makes a new game of any type with sign-in, leaderboards, menu, saves and tests working. See NEW-GAME.md.
- **Points leaderboards need no core change.** A points game stores 3600000 minus the points, so the core's smallest-first order puts the highest score on top. The game's own `fmt` turns it back.
- **Test kit:** `mockfb.js` reads template games' boards from the rules file, `release.py` accepts `boards` in release.json, and `t_launchlink.py` works for games with one or two maps. Nothing changes for the existing games.

## 1.3 (Dec 22, 2026): More games, with Sky Spangled v20, Dust Devil MX v14 and Operation Bot Nap v3

- **More games sits right under Play now on the My pilot / My rider / My agent page,** so players can get back to the arcade (Launch Pad) without hunting for it. It copies the menu's own `#moreGames` link: address, tip and whether it opens a new tab. A game without that link doesn't show it.
- Each game also moved its own More games link next to the menu's Start button.
- No database rule change and nothing for an adapter to set. Test: `kit/t_playnow.py` checks it at 6 screen sizes.

## 1.2 (Dec 21, 2026): Play now, with Sky Spangled v18 and Dust Devil MX v12

- **Play now is the first button on the My rider / My pilot page.** A new player lands on that page right after claiming a name and tapping "I wrote it down". Before, the only way back to the game was Back at the very bottom, under eight other buttons, which kids didn't find. Play now is a solid accent button right under the name: it closes the page and presses the menu's Start button, so the race starts with whatever map, vehicle and speed the menu shows. Times go to the Everyone board as always.
- Back stays at the bottom, and Escape still closes the page without starting a race.
- New optional `GAME.text` keys: `playBtn` (the label) and `playTip` (its tip). Neither game sets them.
- Each game adds one CSS rule for spacing: `.go.olplay{margin:10px 0 4px}`.
- No database rule change. Test: `tests/t_playnow.py WEB_URL OFFLINE_FILE` in each game (6 screen sizes, first button, on screen without scrolling, starts a race, Escape and Back unchanged, offline copy has no Play now).

## 1.1 (Dec 21, 2026): first release from this repo, with Sky Spangled v16

Starts from the copy in Dust Devil MX v9 (`src/online_core.js`), with these changes:

- **Hardened cross-game import** (from Sky Spangled v15): another game's save is read as hostile input.
  - Arrays are capped before any work.
  - The sign-in needs `v >= 2` and a string uid and refresh of sane length.
  - Each name must pass the shared word-list check, and its id must match the name.
  - Board ids must be 32 hex characters, and challenge ids must match `^[A-Za-z0-9]{16,24}$`.
  - New helper `olReadOther(key)`, used by `olImportShared()` and `otherGamesChallenges()`.
- **Imported pilots get local records the way an added pilot does:** the first pilot on a device takes over the starter records, and later ones get fresh records. If the selected pilot isn't online yet, the first imported pilot becomes current. Before this, records were made lazily when the list was drawn.
- **No more global `finite` helper.** It clashed with Sky Spangled's own `finite`. The core uses `Number.isFinite`.
- **Moderator cleanup summary** now says the board entries and challenges it removed were "in every game".
- **Per-game screen text** (`GAME.text`): a game can swap in its own wording on the online screens. Each entry is a string of trusted HTML, or a function given the current pilot. Keys: `welcome`, `claimNote`, `claimNoteAdd`, `haveBtn`, `haveTip`, `playAs`, `have`, `pairwait`, `delTip`, `linkdev`, `del`. A game that sets none sees exactly the 1.0 wording. Sky Spangled uses this to keep its v15 screens word for word.

## 1.0 (Dust Devil MX v9)

Game-agnostic port of Sky Spangled v14's `g5_online.js`.
