# Arcade test kit

The tests and tools every dirtMXflight game shares. There is one copy, here. Game repos keep only the tests that are about their own gameplay and their own database paths.

| File | What it is |
|---|---|
| `release.py` | The one-command release check. Run from a game repo: `python3 ../arcade-online/kit/release.py`. See `RELEASE.md` at the top of this repo |
| `arcadetest.py` | Shared Python helpers: Chrome flags, `Checks`, `device()`, mock helpers, phone and tablet sizes, `layout_js()` (overlap, off-screen and vehicle-covered checks) and `keys_run()` (keyboard-unchanged checks) |
| `mockfb.js` | Local stand-in for Firebase Auth and Firestore. It mirrors `sky-spangled/src/firestore.rules.in` in JavaScript and counts document lookups. Keep it in step with the rules |
| `t_redteam_shared.py` | Hacked-client checks on the shared paths (pilots, names, keys, links, pairing, private records, memberships, boards, config). Uses only `online_core.js`, so it runs against any game |
| `t_playnow.py` | Play now is the first button on My pilot / My rider / My agent (core 1.2) |
| `t_launchlink.py` | Launch Pad's `?map=` links and the More games link |
| `t_shell.py`, `t_shell_layout.py`, `t_shell_online.py`, `t_shell_redteam.py` | Everything around the gameplay in a game made from the starter template: menu, saves, screen sizes, leaderboards and hacked clients. `shelltest.py` holds their helpers |
| `rules_game.py` | Writes a template game's database rules. Prints them, or adds them to a rules file |

## release.json (one per game, at the repo root)

```json
{
  "name": "Dust Devil MX",                 // shown in the report
  "slug": "dust-devil-mx",                 // the repo and web path
  "version_file": "src/g1_core.js",        // holds GAME_VERSION = 'vN' and const CHANGELOG = [
  "offline": "Dust Devil MX {v}.html",     // offline file name, built into build/
  "build": ["python3 {root}/src/build.py {offline}", "..."],   // run in build/; must make the offline file,
                                           // build/index.html (test web copy) and {web} (the repo's index.html)
  "rules_built": "src/firestore.rules",    // where the build leaves the filled-in rules (moved to build/)
  "boards": { "prefix": "tk", "min": 15000 },   // template games only: their leaderboard names and limit (see rules_game.py)
  "prepare": ["..."],                      // optional extra steps, e.g. Sky builds Dust Devil into build/dd/
  "launchlink": { "ids": [...], "cur": "...", "save_key": "...", "remembers_map": false, "foreign_query": "?map=canyon" },
  "playnow": { "started": "cardKind === 'brief'" },   // optional: how to tell that Start worked, for a game without a race countdown
  "tests": [ {"id": "race", "group": "Game", "label": "...", "cmd": "python3 tests/t_race.py"}, ... ]
}
```

Placeholders in commands: `{root}` game repo, `{build}` its build folder, `{repos}` the folder holding all the repos, `{kit}` this folder, `{offline}` the offline file, `{web}` the repo's index.html, `{web_url}` the test web copy's address, `{game_json}` release.json, `{rules_in}` the shared rules source, `{old}` / `{new}` the previous and new web copies (keyboard check). A test with `"needs_baseline": true` is skipped when there is no previous release to compare with.

A test passes when it exits 0. Print one `PASS name` or `FAIL name` line per check (the `Checks` class does this) so the table can count them.

## Environment

- Chrome: `/usr/bin/google-chrome` when it exists (Claude workspace, GitHub Actions), else set `CHROME`, else Playwright's own browser. Never run `playwright install` in the Claude workspace.
- Ports: mockfb.js on 9150, the web server for `build/` on 9160. Both games use them, so run one game's check at a time. The runner stops its servers by PID.
- Python: `pip install playwright pillow`.
