/* ======================================================================
   Part 2: the shell every game needs and no game should notice. Saves, the
   menu, pause, results, sound and the main loop.

   There is no gameplay, camera or control code here on purpose, so it fits
   a sports game, a platformer or anything else. The game itself is PLAY in
   g3_game.js. What the two parts call:

     the shell calls                     the game calls
     PLAY.start(map, level)              finishRound({ score, won, title, say, rows })
     PLAY.update(dt)   60 times a sec    pause()
     PLAY.draw(dt)     once a frame      toast('Nice!')
     PLAY.resize(w, h, scale)            tone('sine', 400, 800, 0.1, 0.2)
     PLAY.release()    let go of keys    player().extra   anything to remember
     PLAY.stop()       round is over
   ====================================================================== */
const $ = id => document.getElementById(id);
const clamp = (v, a, b) => v < a ? a : v > b ? b : v;
const escapeHtml = s => String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const has = (o, k) => Object.prototype.hasOwnProperty.call(o, k);

/* ---------- scores ---------- */
const byPoints = INFO.score === 'points';
const better = (a, b) => byPoints ? a > b : a < b;
const believable = s => Number.isInteger(s) && s >= 0 && !better(s, INFO.limit);
function scoreText(s) {
  if (byPoints) return s.toLocaleString('en-US') + (s === 1 ? ' point' : ' points');
  const tenths = Math.floor(s / 100), m = Math.floor(tenths / 600), r = tenths - m * 600;
  return m + ':' + String(Math.floor(r / 10)).padStart(2, '0') + '.' + r % 10;
}

/* ---------- saves on this device ----------
   players: each player's own records, by name. cur: who is playing now.
     best    best scores by map and level, one for keys and one for touch
     extra   the game's own things to remember (unlocks, coins). Plain data only, up to 20,000 letters
   A save can be edited by anyone, so everything read back is checked. */
const SAVE_KEY = INFO.id + '.v1';
const STARTER = 'Player 1';         // holds the records until someone picks an online name
const newPlayer = () => ({ best: {}, extra: {} });
const save = { map: INFO.maps[0].id, level: Object.keys(INFO.levels)[0], mute: false, players: { [STARTER]: newPlayer() }, cur: STARTER };
const player = () => save.players[save.cur];
const slotName = (map, level) => map + '.' + level;
const mapOf = id => INFO.maps.find(m => m.id === id);
function cleanPlayer(p) {
  const out = newPlayer(); if (!p || typeof p !== 'object') return out;
  for (const m of INFO.maps) for (const l in INFO.levels) {
    const k = slotName(m.id, l), b = p.best && typeof p.best === 'object' && has(p.best, k) ? p.best[k] : null;
    if (b && typeof b === 'object') for (const c of ['keys', 'touch']) if (believable(b[c])) (out.best[k] = out.best[k] || {})[c] = b[c];
  }
  if (p.extra && typeof p.extra === 'object' && !Array.isArray(p.extra) && JSON.stringify(p.extra).length <= 20000) out.extra = p.extra;
  return out;
}
try {
  const s = JSON.parse(localStorage.getItem(SAVE_KEY) || '{}');
  if (s && typeof s === 'object') {
    if (mapOf(s.map)) save.map = s.map;
    if (typeof s.level === 'string' && has(INFO.levels, s.level)) save.level = s.level;
    save.mute = s.mute === true;
    const all = {};
    if (s.players && typeof s.players === 'object') for (const n of Object.keys(s.players).slice(0, 50)) if (/^[A-Z][A-Za-z0-9 ]{0,39}$/.test(n)) all[n] = cleanPlayer(s.players[n]);
    if (Object.keys(all).length) { save.players = all; save.cur = typeof s.cur === 'string' && has(all, s.cur) ? s.cur : Object.keys(all)[0]; }
  }
} catch (_) {}
const writeSave = () => { try { localStorage.setItem(SAVE_KEY, JSON.stringify(save)); } catch (_) {} };

/* ---------- which way are they playing? Touch scores and keyboard or mouse scores have separate leaderboards ---------- */
const prefersTouch = () => {
  try {
    if (matchMedia('(pointer:coarse)').matches) return true;
    return navigator.maxTouchPoints > 1 && /Macintosh/.test(navigator.userAgent);   // an iPad that calls itself a Mac
  } catch (_) { return false; }
};
let usedTouch = false;              // any touch during a round makes it a touch score
// "thumbs", not "touch": the online layer skips its press-and-hold tips inside anything with the class touch
function setThumbs(on) { document.body.classList.toggle('thumbs', on); $('helpTouch').hidden = !on; $('helpKeys').hidden = on; }
addEventListener('pointerdown', e => { if (e.pointerType === 'touch') { if (state === 'play') usedTouch = true; setThumbs(true); } }, true);

/* ---------- sound, made in code so there is nothing to download ---------- */
let ac = null, out = null;
function wakeAudio() {              // browsers allow sound only after a tap or a key
  try {
    if (!ac) { ac = new (window.AudioContext || window.webkitAudioContext)(); out = ac.createGain(); out.gain.value = save.mute ? 0 : 0.5; out.connect(ac.destination); }
    if (ac.state !== 'running') ac.resume().catch(() => {});
  } catch (_) { ac = null; }
}
// one note that slides from f0 to f1 (hertz) over len seconds. type: sine, triangle, square or sawtooth
function tone(type, f0, f1, len, vol, wait = 0) {
  if (!ac || save.mute) return;
  const t = ac.currentTime + wait, o = ac.createOscillator(), g = ac.createGain();
  o.type = type; o.frequency.setValueAtTime(f0, t); o.frequency.exponentialRampToValueAtTime(Math.max(20, f1), t + len);
  g.gain.setValueAtTime(0.0001, t); g.gain.linearRampToValueAtTime(vol, t + 0.008); g.gain.exponentialRampToValueAtTime(0.0001, t + len);
  o.connect(g); g.connect(out); o.start(t); o.stop(t + len + 0.02);
}
function setMute(m) { save.mute = m; writeSave(); if (out) out.gain.value = m ? 0 : 0.5; $('sSound').checked = !m; }

let toastT = 0;
function toast(t) { $('toast').textContent = t; $('toast').classList.add('on'); toastT = 2 + t.length * 0.03; }

/* ---------- menu, pause and results: one card that changes its words ---------- */
let state = 'menu';                 // menu, play, pause, done
let curMap = save.map;              // the map on screen. A Launch Pad link can change it without changing the saved favorite
let roundT = 0;                     // seconds played this round, pauses not counted
let lastRound = null;                   // the round that just ended
const hooks = { menu: null, done: null };                                // the online part fills these in
function card(kind) {
  $('card').hidden = false; document.body.dataset.card = kind;
  $('kicker').textContent = { menu: INFO.kicker, pause: 'Paused', done: roundName() }[kind];
  $('title').textContent = { menu: INFO.name, pause: 'Take a break', done: kind === 'done' ? lastRound.title : '' }[kind];
  $('lead').textContent = { menu: INFO.lead, pause: 'Everything is waiting right where you left it.', done: kind === 'done' ? lastRound.say : '' }[kind];
  $('start').textContent = { menu: 'Start', pause: 'Keep going', done: 'Play again' }[kind];
  $('again').hidden = kind !== 'pause'; $('home').hidden = kind === 'menu';
  $('moreGames').hidden = $('picks').hidden = $('onlineRow').hidden = $('news').hidden = $('foot').hidden = kind !== 'menu';
  $('help').hidden = $('settings').hidden = kind === 'done';
  $('results').hidden = kind !== 'done';
  if (kind !== 'done') $('rOnline').hidden = $('lbDone').hidden = true;
  showPicks(); $('card').scrollTop = 0; $('start').focus({ preventScroll: true });
}
const roundName = () => [INFO.maps.length > 1 && mapOf(curMap).name, Object.keys(INFO.levels).length > 1 && INFO.levels[save.level].name].filter(Boolean).join(', ') || INFO.name;
function play() {
  wakeAudio(); state = 'play'; $('card').hidden = true; document.body.dataset.card = '';
  if (document.activeElement) document.activeElement.blur();
}
function startRound() {
  if (state === 'play' || state === 'pause') PLAY.stop();
  roundT = 0; usedTouch = false; toastT = 0; $('toast').classList.remove('on'); PLAY.release(); PLAY.start(curMap, save.level); play();
}
function pause() { if (state !== 'play') return; state = 'pause'; PLAY.release(); card('pause'); }
function resume() { if (state !== 'pause') return; PLAY.release(); play(); }
function menu() { if (state === 'play' || state === 'pause') PLAY.stop(); state = 'menu'; card('menu'); if (hooks.menu) hooks.menu(); }
function mainButton() { if (state === 'pause') resume(); else if (state !== 'play') startRound(); }

/* The game calls this once when a round ends.
     score  whole points, or whole milliseconds. A time game can leave it out to use the round clock
     won    false for a round that shouldn't count (fell in the lava, ran out of time). Default true
     title  big words on the results card      say   the line under them
     rows   extra lines for the results card: [['Coins', '12'], ['Jumps', '40']] */
function finishRound({ score, won = true, title, say = '', rows = [] } = {}) {
  if (state !== 'play') return;
  if (score === undefined && !byPoints) score = Math.round(roundT * 1000);
  score = Math.round(score);
  const counts = won && believable(score), ctl = usedTouch ? 'touch' : 'keys', k = slotName(curMap, save.level), best = player().best, old = best[k] && best[k][ctl];
  const isBest = counts && (old === undefined || better(score, old));
  if (isBest) { (best[k] = best[k] || {})[ctl] = score; writeSave(); }
  lastRound = { map: curMap, level: save.level, score, won, ctl, title: title || (won ? 'Nice one!' : 'So close!'), say };
  state = 'done'; PLAY.release(); PLAY.stop();
  const now = best[k] && best[k][ctl];
  const lines = [[byPoints ? 'Score' : 'Time', Number.isFinite(score) ? scoreText(score) + (isBest && old !== undefined ? ', new best!' : '') : 'none'],
    ['Your best with ' + (ctl === 'touch' ? 'touch' : 'keys or mouse'), now === undefined ? 'none yet' : scoreText(now)], ...rows];
  $('results').replaceChildren(...lines.map(r => { const d = document.createElement('div'); r.forEach((t, i) => { const s = document.createElement(i ? 'b' : 'span'); s.textContent = t; d.append(s); }); return d; }));
  card('done');
  if (hooks.done) hooks.done(lastRound);
}

/* ---------- the map and level buttons ---------- */
function pickRow(id, list, choose) {
  $(id).hidden = list.length < 2;
  for (const [key, name] of list) {
    const b = document.createElement('button'); b.type = 'button'; b.dataset.id = key; b.textContent = name; b.setAttribute('role', 'radio');
    b.addEventListener('click', () => choose(key)); $(id).append(b);
  }
}
function chooseMap(id) { curMap = save.map = id; writeSave(); showPicks(); }
function chooseLevel(id) { save.level = id; writeSave(); showPicks(); }
function showPicks() {
  for (const [row, on] of [['mapRow', curMap], ['levelRow', save.level]]) for (const b of $(row).children) { b.setAttribute('aria-checked', String(b.dataset.id === on)); b.tabIndex = b.dataset.id === on ? 0 : -1; }
  $('levelSay').textContent = INFO.levels[save.level].say || '';
}
function stepPick(list, now, by, choose) { choose(list[clamp(list.indexOf(now) + by, 0, list.length - 1)]); }

/* ---------- keys the shell uses. Everything else belongs to the game ----------
   Menu: arrows pick, Enter starts. Playing: P or Esc pauses, M turns sound on or off. */
addEventListener('keydown', e => {
  if (e.ctrlKey || e.metaKey || e.altKey) return;                        // leave browser shortcuts alone
  if (state === 'play') { if (!e.repeat && (e.code === 'KeyP' || e.code === 'Escape')) pause(); else if (!e.repeat && e.code === 'KeyM') { setMute(!save.mute); toast(save.mute ? 'Sound off' : 'Sound on'); } return; }
  const tag = e.target && e.target.tagName;
  if (e.code === 'Enter' && !/^(BUTTON|A|SUMMARY|SELECT)$/.test(tag)) { e.preventDefault(); if (!e.repeat) mainButton(); }
  else if (!e.repeat && state === 'pause' && (e.code === 'KeyP' || e.code === 'Escape')) resume();
  else if (state === 'menu' && /^Arrow/.test(e.code) && !/^(INPUT|SELECT)$/.test(tag)) {
    e.preventDefault(); const by = /Left|Up/.test(e.code) ? -1 : 1;
    if (/Left|Right/.test(e.code)) stepPick(Object.keys(INFO.levels), save.level, by, chooseLevel); else stepPick(INFO.maps.map(m => m.id), curMap, by, chooseMap);
  }
});

/* ---------- main loop ---------- */
let loopOn = true, lastFrame = 0, quality = 1, slow = 0, frames = 0;
function resize() { PLAY.resize(innerWidth, innerHeight, Math.min(window.devicePixelRatio || 1, 2) * quality); }
// one small step of the game. Tests call this too
function update(dt) { if (state !== 'play') return; roundT += dt; PLAY.update(dt); }
function frame(now) {
  requestAnimationFrame(frame); if (!loopOn) return;
  const ms = lastFrame ? now - lastFrame : 16; lastFrame = now; const dt = Math.min(ms / 1000, 0.1);
  // equal steps, so slow screens play by the same rules as fast ones
  const n = Math.max(1, Math.ceil(dt * 60 - 0.25)); for (let i = 0; i < n; i++) update(dt / n);
  if (toastT > 0 && (toastT -= dt) <= 0) $('toast').classList.remove('on');
  PLAY.draw(dt);
  // still slow after a second? Draw fewer pixels before it feels slow
  if (state === 'play' && ms < 500) { slow += ms; if (++frames === 60) { if (slow / 60 > 22 && quality > 0.6) { quality = Math.max(0.6, quality - 0.15); resize(); } slow = frames = 0; } }
}

function boot() {                   // called once, after every part has loaded
  $('ver').textContent = GAME_VERSION; $('newsV').textContent = 'New in ' + GAME_VERSION + ':'; $('newsT').textContent = CHANGELOG[0][1];
  $('mapRow').setAttribute('aria-label', INFO.mapWord); $('levelRow').setAttribute('aria-label', INFO.levelWord);
  pickRow('mapRow', INFO.maps.map(m => [m.id, m.name]), chooseMap); pickRow('levelRow', Object.keys(INFO.levels).map(l => [l, INFO.levels[l].name]), chooseLevel);
  $('start').addEventListener('click', mainButton); $('again').addEventListener('click', startRound); $('home').addEventListener('click', menu); $('bPause').addEventListener('click', pause);
  $('sSound').addEventListener('input', () => setMute(!$('sSound').checked)); $('sSound').checked = !save.mute;
  // Launch Pad opens a map with ?map=one. Unknown values are ignored
  try { const want = new URLSearchParams(location.search).get('map'); if (want && mapOf(want)) curMap = want; } catch (_) {}
  // More games goes to Launch Pad; anywhere but the live site it opens a new tab, so nobody loses the game
  if (!(location.hostname === 'dirtmxflight.github.io' && window.top === window)) { $('moreGames').target = '_blank'; $('moreGames').rel = 'noopener'; }
  // held keys get stuck if the game loses focus, so let go of everything and pause
  addEventListener('blur', () => { PLAY.release(); pause(); });
  document.addEventListener('visibilitychange', () => { if (document.hidden) pause(); });
  for (const ev of ['touchstart', 'touchmove']) document.addEventListener(ev, e => { if (state === 'play' && e.cancelable && !e.target.closest('button')) e.preventDefault(); }, { passive: false });
  for (const ev of ['gesturestart', 'dblclick']) document.addEventListener(ev, e => e.preventDefault());
  addEventListener('resize', resize);
  setThumbs(prefersTouch()); resize(); menu(); requestAnimationFrame(frame);
}
