/* ======================================================================
   Part 3: the game. This is the blank part: replace everything in it.

   What's here is a tiny stand-in so the menu, leaderboards and tests have
   something to run: press Space or tap, %%DEMO_SAY%%
   It draws in 3D with three.js (r128, the same copy our other games use).
   Keep the names in PLAY, since the shell calls them (see the list at the
   top of g2_shell.js).
   ====================================================================== */
const view = $('view');
const renderer = new THREE.WebGLRenderer({ canvas: view, antialias: true });
const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(60, 1, 0.1, 500);
const themeColor = n => new THREE.Color(getComputedStyle(document.documentElement).getPropertyValue(n).trim());
scene.background = themeColor('--dark'); camera.position.z = 5;
scene.add(new THREE.HemisphereLight(0xffffff, 0x445066, 1.1));
const cube = new THREE.Mesh(new THREE.BoxGeometry(1.6, 1.6, 1.6), new THREE.MeshLambertMaterial({ color: themeColor('--accent') })); scene.add(cube);
let taps = 0, pop = 0;

const PLAY = {
  // a new round on this map and level: put everything back to the beginning
  start(map, level) { taps = 0; pop = 0; cube.rotation.set(0.5, 0, 0); },
  // move the world forward by dt seconds. Never draw here
  update(dt) {
    pop = Math.max(0, pop - dt * 4); cube.rotation.y += dt;
    %%DEMO_END%%
  },
  // draw what's happening now. Also runs behind the menu. Never move anything here
  draw(dt) {
    cube.scale.setScalar(1 + pop * 0.25); renderer.render(scene, camera);
    $('hudL').textContent = 'Your game goes here'; $('hudC').textContent = taps + ' taps, ' + roundT.toFixed(1);
  },
  resize(w, h, scale) { renderer.setPixelRatio(scale); renderer.setSize(w, h, false); camera.aspect = w / h; camera.updateProjectionMatrix(); },
  release() {},                     // forget any keys or thumbs being held
  stop() {},                        // the round ended or was left
  // for the keyboard-unchanged test (tests/t_keys.py): the numbers that say where everything is
  snapshot() { return [taps, +pop.toFixed(3), +cube.rotation.y.toFixed(3)]; }
};

function tap() { taps++; pop = 1; tone('triangle', 400 + taps * 12, 700 + taps * 12, 0.08, 0.25); }
addEventListener('keydown', e => { if (state === 'play' && e.code === 'Space') { e.preventDefault(); if (!e.repeat) tap(); } });
view.addEventListener('pointerdown', () => { if (state === 'play') tap(); });
