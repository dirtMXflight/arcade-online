/* ======================================================================
   %%NAME%%'s adapter for the shared online layer (online_core.js)
   ----------------------------------------------------------------------
   Names, boards, pairing, recovery codes, sharing and the moderator page
   live in https://github.com/dirtMXflight/arcade-online and are built into
   the game by build.py. Everything here comes from INFO in g1_info.js, so
   most games never need to change this file.

     boards/{b}/%%PREFIX%%_m<map slot>_l<level slot>_<keys|touch>/{player}
         fields: n (name), g (player generation), t (the score), d (date), v (game version)
     config/%%ID%%   the oldest version still allowed to post

   Points: the online layer and the database rules both sort small numbers
   first and accept only a smaller number as "better". So points are stored
   upside down, as 3600000 minus the points: 500 points is stored as 3599500.
   High scores then sort first, and the shared code and rules work unchanged.
   Only this file, and Launch Pad with "score": "points", know about it.
   ====================================================================== */
const STORE_TOP = 3600000;                                                // the largest number the rules accept
const toStored = s => byPoints ? STORE_TOP - s : s;
const fromStored = t => byPoints ? STORE_TOP - t : t;
const MIN_STORED = toStored(INFO.limit);                                  // keep in step with "boards.min" in release.json
const fmt = sec => scoreText(fromStored(Math.round(sec * 1000)));         // the online layer shows every score through this
const boardColl = (map, level, ctl) => INFO.prefix + '_m' + mapOf(map).slot + '_l' + INFO.levels[level].slot + '_' + ctl;
/* A template game's leaderboards. All 72 slots, not only the ones in use, so deleting a player also clears
   scores that a newer version of the game posted. */
const slotColls = prefix => { const all = []; for (let m = 1; m <= 12; m++) for (let l = 1; l <= 3; l++) for (const c of ['keys', 'touch']) all.push(prefix + '_m' + m + '_l' + l + '_' + c); return all; };
const OWN_COLLS = slotColls(INFO.prefix);
/* The other games' leaderboards. Deleting a player or leaving a board here clears those too, because it is the
   same player in every game. Same names as in firestore.rules. */
const OTHER_COLLS = [];
for (const [prefix, maps, levels] of [['t_', ['canyon', 'harbor', 'farm', 'lake'], ['regular', 'fast', 'mega']], ['dd_', ['pine', 'gulch', 'arena', 'country', 'town'], ['regular', 'fast', 'mega']],
  ['bn_m', [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12], ['spy', 'soldier', 'special']]]) for (const m of maps) for (const l of levels) for (const c of ['keys', 'touch']) OTHER_COLLS.push(prefix + m + '_' + l + '_' + c);
// other template games: [prefix, id]. new_game.py fills in the ones it finds
const TEMPLATE_GAMES = %%TEMPLATE_GAMES%%;
for (const [prefix] of TEMPLATE_GAMES) OTHER_COLLS.push(...slotColls(prefix));

boot();                                                                   // the menu is up before the online part starts

/* ---------- a finished round goes to the leaderboards ---------- */
let rounds = 0;
hooks.done = r => {
  const el = $('rOnline'), mine = ++rounds, thing = byPoints ? 'score' : 'time'; el.hidden = true;
  $('lbDone').hidden = !olEnabled();
  if (!r.won || !olEnabled()) return;
  const say = t => { if (mine === rounds) { el.textContent = t; el.hidden = false; } };   // a slow reply from an earlier round stays quiet
  if (!hasPilot()) { say('Pick a name on the menu to put your ' + thing + 's on the leaderboard.'); return; }
  // a score the rules would refuse isn't queued at all, so it can't sit there retrying
  if (!believable(r.score)) { say('That ' + thing + ' is too good to be real, so it stays off the leaderboards.'); return; }
  queueTime({ pid: curPilot().id, coll: boardColl(r.map, r.level, r.ctl), t: toStored(r.score), d: today() });
  const n = myBoards().length;
  say('Posting your ' + thing + '...');
  flushQueue().then(() => say('Saved to the ' + (r.ctl === 'touch' ? 'Touch' : 'Laptop') + ' leaderboard' + (n > 1 ? 's on your ' + n + ' boards' : '') + '. It only changes when you beat your best.'))
    .catch(() => say('You\'re offline. Your ' + thing + ' will post the next time the game is online.'));
};
$('lbDone').addEventListener('click', () => showBoard());
$('riderSel').addEventListener('change', e => { save.cur = e.target.value; writeSave(); });

/* ---------- wording: the online layer talks about racing and times ---------- */
function fixWords(root) {
  if (!root) return;
  const fix = t => {
    t = t.replace('to race on the leaderboards', 'to get on the leaderboards').replace(/\brace times\b/g, 'times').replace('leaderboards and challenges work', 'leaderboards work');
    return byPoints ? t.replace(/time\(s\)/g, 'score(s)').replace(/\btimes\b/g, 'scores').replace(/\bTimes\b/g, 'Scores') : t;
  };
  const walk = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
  while (walk.nextNode()) { const n = walk.currentNode, t = fix(n.data); if (t !== n.data) n.data = t; }
  root.querySelectorAll('[data-tip]').forEach(e => { const t = fix(e.dataset.tip); if (t !== e.dataset.tip) e.dataset.tip = t; });
}
const coreStatusLine = olStatusLine, coreRenderOnline = renderOnline, coreShowBoard = showBoard, coreLoadBoard = loadBoard;
olStatusLine = function () { coreStatusLine(); fixWords($('olStatus')); };
renderOnline = function (keep) { coreRenderOnline(keep); fixWords($('olBody')); };
loadBoard = async function () { await coreLoadBoard(); fixWords($('lbBody')); };
showBoard = function () { coreShowBoard(); $('lbMap').hidden = INFO.maps.length < 2; $('lbSp').hidden = Object.keys(INFO.levels).length < 2; };
hooks.menu = () => olStatusLine();

/* ---------- this game's part of the moderator page's security self-test ---------- */
async function gameSelfTest(x) {
  const { A, Bx, C, pid, name, gid, d, fakeBoard, ok, denied, allowed } = x, E = PUBLIC_BOARD, mid = Math.floor((MIN_STORED + STORE_TOP) / 2);
  const coll = OWN_COLLS[0], data = (t, extra) => Object.assign({ n: name, g: gid, t, d, v: verNum() }, extra || {}), post = (s, b, c, v) => fsCommit(s, [wSet(P.time(b, c, pid), v)]);
  ok('Anyone can read the Everyone board', await allowed(fsQuery(A, P.board(E), coll, 't', 1)));
  ok('A score on a board you haven\'t joined is refused', await denied(post(A, fakeBoard, coll, data(mid))));
  ok('Player B can\'t post a score for A', await denied(post(Bx, E, coll, data(mid))));
  ok('A score that is too good to be real is refused', await denied(post(A, E, coll, data(MIN_STORED - 1))));
  ok('A score with extra fields is refused', await denied(post(A, E, coll, data(mid, { pl: 'bike' }))));
  ok('A made-up map is refused', await denied(post(A, E, INFO.prefix + '_m13_l1_keys', data(mid))));
  ok('A made-up level is refused', await denied(post(A, E, INFO.prefix + '_m1_l4_keys', data(mid))));
  ok('Player A can post a real score', await allowed(post(A, E, coll, data(mid))));
  ok('A worse score can\'t replace a better one', await denied(post(A, E, coll, data(mid + 1))));
  ok('A better score replaces the old one', await allowed(post(A, E, coll, data(mid - 1))));
  ok('Player B can\'t delete A\'s score', await denied(fsCommit(Bx, [wDel(P.time(E, coll, pid))])));
  ok('A stranger can\'t change the minimum version', await denied(fsCommit(C, [wSet(P.config(), { minVer: 0 })])));
  // the same player still posts to the other games under the shared rules (removed by the moderator cleanup)
  ok('Sky Spangled times still work for the same player', await allowed(post(A, E, 't_canyon_regular_keys', { n: name, g: gid, t: 100000, pen: 0, pl: 'racer', d, v: 14 })));
  ok('Dust Devil MX times still work for the same player', await allowed(post(A, E, 'dd_pine_regular_keys', { n: name, g: gid, t: 120000, pl: 'bike', d, v: 9 })));
  ok('Operation Bot Nap times still work for the same player', await allowed(post(A, E, 'bn_m1_spy_keys', { n: name, g: gid, t: 60000, d, v: 1 })));
}

/* ---------- plug the game into the shared layer ---------- */
const everyGame = 'every game', termPage = 'My ' + INFO.term.one;
olInit({
  name: INFO.name,
  alsoIn: 'our other games',
  homeUrl: 'https://dirtmxflight.github.io/' + INFO.slug + '/',
  shareText: 'Come play ' + INFO.name + ' with me! It runs right in the browser:',
  term: INFO.term,
  text: {
    haveTip: 'Use your name from another device or another of our games, with a pairing code or your recovery code',
    have: '<p>Your name from <b>any of our games</b> works here too.</p><p><b>Have your other device?</b> Get a pairing code here, then approve it on the device you already play on, in any game.</p>',
    pairwait: '<p>On the device you already play on, open <b>' + termPage + '</b> here (or <b>My pilot</b>, <b>My rider</b> or <b>My agent</b> in our other games), tap <b>Link another device</b> and type this code:</p>',
    playTip: 'Start playing. Your best ' + (byPoints ? 'scores' : 'times') + ' go on the Everyone leaderboard',
    linkdev: '<p>On the new device, open any of our games, tap <b>I already have a name</b> (or <b>I already have a pilot</b>), then <b>Get a pairing code</b>. Type the code it shows:</p>',
    del: me => '<p>Delete <b>' + escapeHtml(me.name) + '</b>? This removes the name, its best scores on every board and its challenges, in ' + everyGame + ' and on every device. It can\'t be undone.</p>'
  },
  olKey: INFO.id + '.online.v1',
  // our other games on the same web address: same device sign-in, same players. Read only
  importKeys: ['skyspangled.online.v1', 'dustdevilmx.online.v1', 'operationbotnap.online.v1', ...TEMPLATE_GAMES.map(g => g[1] + '.online.v1')],
  importChallenges: [['skyspangled.online.v1', 'ch'], ['dustdevilmx.online.v1', 'chd']],   // their challenge ids, so a delete here clears them too
  configDoc: INFO.id,
  chColl: 'ch', otherChColls: ['chd'],                                    // no challenges here: these two are only for the moderator's cleanup
  timesColl: boardColl,
  ownTimeColls: () => OWN_COLLS,
  otherTimeColls: OTHER_COLLS,
  isOwnTimeColl: c => OWN_COLLS.includes(c),
  timeData: (e, me) => ({ n: me.name, g: me.gid, t: e.t, d: e.d, v: verNum() }),
  rowNote: () => '',
  maps: () => INFO.maps.map(m => ({ id: m.id, name: m.name })),
  speeds: () => INFO.levels,
  curMap: () => curMap,
  curSpeed: () => save.level,
  touchMode: () => state === 'done' ? usedTouch : prefersTouch(),
  inMenu: () => state === 'menu',
  hideMenu: () => { $('card').hidden = true; },
  showMenu: () => menu(),
  readHash: () => { if (/^#admin\b/.test(location.hash) && $('admin').hidden) showAdmin(); },
  selfTest: gameSelfTest,
  local: {
    riders: () => save.players,
    cur: () => save.cur,
    setCur: n => { save.cur = n; },
    newRider: newPlayer,
    write: () => writeSave(),
    fill: () => { const o = document.createElement('option'); o.value = o.textContent = save.cur; $('riderSel').replaceChildren(o); },
    refresh: () => { if (!has(save.players, save.cur)) save.cur = Object.keys(save.players)[0]; olFillRiders(); olStatusLine(); }
  }
});
