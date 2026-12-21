# online_core.js changelog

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
