/* ======================================================================
   Part 3: the game. This is the blank part: replace everything in it.

   What's here is a tiny stand-in so the menu, leaderboards and tests have
   something to run: press Space or tap, %%DEMO_SAY%%
   It draws on a flat 2D canvas. Keep the names in PLAY, since the shell
   calls them (see the list at the top of g2_shell.js).
   ====================================================================== */
const view = $('view'), pen = view.getContext('2d');
let W = 0, H = 0;                   // screen size in CSS pixels. Always draw in these, whatever the screen's sharpness
let taps = 0, pop = 0;

const PLAY = {
  // a new round on this map and level: put everything back to the beginning
  start(map, level) { taps = 0; pop = 0; },
  // move the world forward by dt seconds. Never draw here
  update(dt) {
    pop = Math.max(0, pop - dt * 4);
    %%DEMO_END%%
  },
  // draw what's happening now. Also runs behind the menu. Never move anything here
  draw(dt) {
    const css = getComputedStyle(document.documentElement), color = n => css.getPropertyValue(n).trim();
    pen.fillStyle = color('--dark'); pen.fillRect(0, 0, W, H);
    pen.fillStyle = color('--accent'); pen.beginPath(); pen.arc(W / 2, H / 2, Math.min(W, H) * (0.18 + pop * 0.04), 0, 7); pen.fill();
    pen.fillStyle = color('--ink'); pen.textAlign = 'center'; pen.textBaseline = 'middle';
    pen.font = Math.round(Math.min(W, H) * 0.16) + 'px Anton, Impact, sans-serif'; pen.fillText(String(taps), W / 2, H / 2);
    $('hudL').textContent = 'Your game goes here'; $('hudC').textContent = roundT.toFixed(1);
  },
  resize(w, h, scale) { W = w; H = h; view.width = Math.round(w * scale); view.height = Math.round(h * scale); pen.setTransform(view.width / w, 0, 0, view.height / h, 0, 0); },
  release() {},                     // forget any keys or thumbs being held
  stop() {},                        // the round ended or was left
  // for the keyboard-unchanged test (tests/t_keys.py): the numbers that say where everything is
  snapshot() { return [taps, +pop.toFixed(3)]; }
};

function tap() { taps++; pop = 1; tone('triangle', 400 + taps * 12, 700 + taps * 12, 0.08, 0.25); }
addEventListener('keydown', e => { if (state === 'play' && e.code === 'Space') { e.preventDefault(); if (!e.repeat) tap(); } });
view.addEventListener('pointerdown', () => { if (state === 'play') tap(); });
