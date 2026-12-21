# arcade-online

The shared online layer for the dirtMXflight games: pilot names, the public Everyone board and special boards, leaderboards, device pairing and recovery codes, the offline queue, sharing, tips and the moderator page.

| Game | Repo | Adapter |
|---|---|---|
| Sky Spangled (v16 and later) | [sky-spangled](https://github.com/dirtMXflight/sky-spangled) | `src/sky_online.js` |
| Dust Devil MX (v10 and later; v9 shipped its own 1.0 copy) | [dust-devil-mx](https://github.com/dirtMXflight/dust-devil-mx) | `src/dd_online.js` |

## How a game uses it

`online_core.js` never names a game. Each game ships one adapter file that fills in a `GAME` object and calls `olInit(GAME)`. The adapter holds the game's time collections, minimum times, challenge links and ghost replays, race hooks, wording (`pilot` or `rider`), and its own self-test checks. Each game's `build.py` concatenates the game code, then `online_core.js`, then the adapter, into one HTML file. The offline file still runs with no network.

Clone this repo next to the game repo, so the default path `../../arcade-online/online_core.js` (from the game's `src/`) resolves. You can also pass `--core PATH` to the game's `build.py`. The build prints the core version and a short SHA-256, and stamps both into the HTML, so you can always tell which core a release shipped with.

Both games ship core 1.1 (sha256 `9486441aa4d4`) as of Sky Spangled v16 and Dust Devil MX v10.

## The rules for changing the core

1. **One copy.** Change `online_core.js` here, never in a game repo.
2. **Both games' test suites must pass** against the change before either game ships it. Sky Spangled: `tests/t_online14.py`, `t_redteam14.py`, `t_shared15.py`. Dust Devil MX: `tests/t_online.py`, `t_redteam.py`.
3. **Add, don't rename.** A new `GAME` field needs a sensible default, so an older adapter keeps working.
4. **Bump the version** in the header (`core version X.Y`) and add a line to `CHANGELOG.md`.
5. **The word lists, SHA-256 and the board and key salts never change.** The shared database rules accept only names built from these word lists, and every existing pilot's recovery key depends on the salts.

## Where the rest of the shared backend lives (for now)

- Database rules: `src/firestore.rules.in` in the sky-spangled repo. Both games' builds read it from there.
- Firebase mock for tests: `tests/mockfb.js` in sky-spangled. It mirrors those rules.
- Playbook: [`docs/ONLINE-PLAYBOOK.md`](https://github.com/dirtMXflight/sky-spangled/blob/main/docs/ONLINE-PLAYBOOK.md) in sky-spangled.

Moving the rules, mock and playbook here is a later, coordinated step, because Dust Devil's build script points at the sky-spangled path today.
