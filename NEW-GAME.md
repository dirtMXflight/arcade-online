# Make a new game

One command makes a working game with nothing in the middle. The menu, player names, leaderboards, pause, saves, sound, icons, More games button, Launch Pad links and tests are done. You build the part people play.

It fits any kind of game. The template has no camera, controls or rules of play in it, so a soccer game, a side-scroller and a puzzle all start from the same place.

## 1. Decide five things

| Question | Example |
|---|---|
| What's it called? | Turbo Kart |
| Does the fastest time win, or the most points? | `--score time` or `--score points` |
| Two to four letters to start its leaderboard names (not `t`, `dd` or `bn`) | `--prefix tk` |
| What are players called? | `--term driver` |
| Flat drawing or 3D? | add `--3d` for three.js. Leave it out for flat |

Colors are optional: `--accent` for buttons, `--dark` for the background, `--glow` for highlights. The tool refuses colors that would be hard to read.

## 2. Make it

`arcade-online`, `sky-spangled` and `operation-bot-nap` have to be side by side (see RELEASE.md, step 0). From the folder that holds them:

```sh
python3 arcade-online/new_game.py "Turbo Kart" --prefix tk --score time --term driver --3d \
    --tagline "Drift around the kitchen floor in a tiny kart."
cd turbo-kart
python3 src/build.py                       # makes dist/turbo-kart.html. Open it and play
python3 ../arcade-online/kit/release.py    # every test, about 5 minutes
```

This makes one new folder and changes nothing else.

## 3. Build the game

- `src/g1_info.js`: the maps, the levels, the words and the best believable score. Start here.
- `src/g3_game.js`: the game. Replace the stand-in, but keep the names in `PLAY`, because the menu calls them. The list is at the top of `g2_shell.js`.
- `src/body.html`: on-screen buttons (`class="tb"`), the score display and the how-to-play words.
- `tests/t_game.py`: replace the stand-in checks with real ones as the game grows.

When a round ends, call `finishRound({ score: 1200, title: 'You won!' })`. It handles the results card, the best score and the leaderboards. Use `won: false` for a round that shouldn't count.

Things to know:

- **Slots.** Each map has a slot from 1 to 12 and each level a slot from 1 to 3. They name the leaderboards, so never reuse or change one. A new map takes the next slot and needs no database change.
- **Set the limit before going live.** `limit` is the best score a real player could get. Better scores are refused as cheating. Changing it later means changing the database rules.
- **One kind of ranking per game.** Every board in a game is by time, or every board is by points.

## 4. Go live

The game's own README.md has this list with its real names filled in. **Zach's yes is needed for the repo and for the database rules.**

### Database rules

The database refuses any leaderboard it doesn't know, so a new game's scores can't be saved until its boards are added. This is true for every new game, by time or by points. The addition is always the same shape: about 30 new lines, copied from Operation Bot Nap's block with the names changed. No existing line changes.

```sh
python3 arcade-online/kit/rules_game.py turbo-kart                 # show the lines first
python3 arcade-online/kit/rules_game.py turbo-kart --apply sky-spangled/src/firestore.rules.in
```

Then run all the games' tests, show Zach the table, and publish the rules (playbook, section 6).

**Order matters.** Publish the rules first, then add the new boards to the older games. An older game that tries to clear boards the database doesn't know would stop halfway through deleting a player.
