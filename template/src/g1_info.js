/* ======================================================================
   %%NAME%%, part 1: everything the menu, the leaderboards and the
   release tools need to know about this game. Change this file first.
   ====================================================================== */
const GAME_VERSION = 'v0';
const CHANGELOG = [
  ['v0', 'The first test build.']
];

const INFO = {
  name: '%%NAME%%',
  slug: '%%SLUG%%',               // the repo and web address
  id: '%%ID%%',                   // names this game's saves and its settings in the database. Never change it once people play
  prefix: '%%PREFIX%%',           // starts this game's leaderboard names. Never change it once people play
  kicker: 'Ready to play?',
  lead: '%%TAGLINE%%',
  term: { one: '%%TERM%%', One: '%%TERM_CAP%%', Playing: 'Playing' },   // what players are called: pilot, rider, agent...

  /* How a round is ranked.
       'time'    fastest wins. Scores are whole milliseconds.
       'points'  highest wins. Scores are whole points.
     limit: the best score a real player could possibly get. Anything better is refused as cheating:
       a time game   the fastest believable time, in milliseconds
       a points game the highest believable score, up to 3599999
     Changing score or limit also means changing "boards.min" in release.json (a test checks they agree)
     and, once the game is online, the database rules. */
  score: '%%SCORE%%',
  limit: %%LIMIT%%,

  /* Maps: also courses, stadiums, worlds or missions. slot (1 to 12) names the map's leaderboard, so never reuse
     or change one. id is what Launch Pad puts in ?map=. With one map the menu hides this row. */
  maps: [
    { id: 'one', slot: 1, name: 'Map One' },
    { id: 'two', slot: 2, name: 'Map Two' }
  ],
  // Levels: difficulty, speed or class, easiest first. slot is 1, 2 or 3. With one level the menu hides this row.
  levels: {
    easy: { slot: 1, name: 'Easy', say: 'Take it easy and learn the ropes.' },
    medium: { slot: 2, name: 'Medium', say: 'A fair fight.' },
    hard: { slot: 3, name: 'Hard', say: 'For champions only.' }
  },
  mapWord: 'Map', levelWord: 'Level'
};
