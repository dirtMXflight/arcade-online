# How to release a game

Read this first for any release. It's the whole checklist. Open `sky-spangled/docs/ONLINE-PLAYBOOK.md` only when you need the background on a specific part (database rules, phone layout, live checks).

## Required in the next release of each game

Zach asked for this (Dec 21, 2026). Delete each line once that game has shipped it.

- [ ] **Sky Spangled:** the moderator page's "New board name" placeholder (`#admName` in `src/body.html`) uses a real family's name as its example. Replace the example with a made-up one, such as "Lake Street Racers". Check the built `index.html` no longer has the old text.
- [ ] **Dust Devil MX:** the same fix in its `src/body.html`.

## 0. Setup (once per session, about a minute)

```sh
cd ~   # any folder: the repos must sit side by side
for r in arcade-online sky-spangled dust-devil-mx operation-bot-nap; do git clone https://github.com/dirtMXflight/$r.git || git -C $r pull --ff-only; done
pip install playwright pillow    # uses /usr/bin/google-chrome; never run "playwright install" in the Claude workspace
```

Work on the branch the session names (`claude/...`), never on `main` until the deploy step.

## 1. Make the change

- Game code lives in the game's `src/`. Keyboard play must not change unless Zach asked for it; the keyboard test catches it.
- `online_core.js` changes happen only in arcade-online, and only land once its **all games** check is green (GitHub Actions on the arcade-online pull request runs every game's full checks against the change).
- Database rules (`sky-spangled/src/firestore.rules.in`) don't change unless the task needs it. If it does, **stop and tell Zach why first**. Keep `kit/mockfb.js` in step with any rule change. Operation Bot Nap's missions 1 to 12 are already allowed, so a new mission needs no change.

## 2. Run the release check (one command)

```sh
cd dust-devil-mx      # or sky-spangled, or operation-bot-nap
python3 ../arcade-online/kit/release.py --bump "New: a short line a kid would understand."
```

It bumps the version, adds the changelog line, builds the offline file (`build/<Game> vNN.html`) and the web copy (`index.html`), runs every test in `release.json`, and prints the pass/fail table (also saved to `build/release-report.md`). A full run takes about 15 to 20 minutes. While fixing something, rerun only what failed: `--only phone,tablet`. Leave out `--bump` to recheck without bumping again. A failing test's log is in `build/logs/<id>.log`.

To check two games at once, give each its own network so their test servers don't clash (`unshare -n`, then bring up `lo`).

The keyboard test compares with `origin/main` (the live release). Run `git fetch origin` first.

## 3. Show Zach the table and wait for the go-ahead

Paste `build/release-report.md`. Deploying is his call.

## 4. Deploy (after the go-ahead)

1. Commit `src/`, `index.html` and any test changes on the branch, then merge to `main` and push. GitHub Pages updates in about a minute. The repo's **tests** workflow reruns the same check on `main`.
2. Republish the offline file to the game's existing claude.ai artifact (ids are in project memory, `releases.md`). Copy it to a real path first: artifact publishing can't read symlinks. Also copy it to project files `releases/`.

## 5. Live checks

1. Open `https://dirtmxflight.github.io/<game>/?v=<NN>` in the built-in browser (the workspace's own network can't reach it). Check the title shows the new version, the core stamp, the Everyone board loads, and a pilot list read is refused.
2. Ask Zach to sign in on the `#admin` page himself. Never type passwords or codes.
3. Run the moderator self-test (it takes about a minute; start it, then poll) and set that game's minVer to the new version.

## 6. Wrap up

- Add only new lessons to the playbook. Keep this file current if a step changed.
- Update project memory (`releases.md`) with the new version and live results.
- Post a 3-line status: done, next, blockers.

## Adding a new game

Copy the shape of an existing game: `src/build.py` that reads `../../arcade-online/online_core.js`, an adapter that fills in `GAME` and calls `olInit(GAME)`, a `release.json`, `tests/common.py`, and `.github/workflows/tests.yml`. The shared checks (Play now, Launch Pad links, shared red team) come from `kit/` for free; write only the game's own race, phone, tablet, online and red-team tests. Then add one entry to Launch Pad's `games.json`. Field reference: `kit/README.md`.

## Safety rules (always)

- Never type passwords or verification codes. Zach signs in himself.
- Ask before creating accounts or repos, accepting terms, or anything that can't be undone.
- Keep special-board codes out of repos, public pages and project files.
- No personal or family names on public pages. The players are kids.
