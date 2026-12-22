#!/usr/bin/env python3
"""One-command release check for any dirtMXflight game.

Run it from the game repo (with arcade-online and sky-spangled cloned next to it):

    python3 ../arcade-online/kit/release.py                      # build both copies, run every test, print the table
    python3 ../arcade-online/kit/release.py --bump "New: ..."    # same, after bumping the version and adding the changelog line
    python3 ../arcade-online/kit/release.py --only race,phone    # just some tests (ids from release.json)
    python3 ../arcade-online/kit/release.py --serve              # build and start the test servers, then wait (for debugging)

What it does, in order:
  1. --bump: GAME_VERSION vN -> vN+1 and a new first CHANGELOG entry (the note you pass, written for kids)
  2. builds the offline single file and the web copy (the repo's index.html), plus a test web copy in build/
     that talks to kit/mockfb.js instead of Firebase, and the shared rules with the name pattern filled in
  3. saves the previous release's web copy (git show <baseline>:index.html) for the keyboard-unchanged check
  4. starts mockfb.js on :9150 and a web server for build/ on :9160
  5. runs every test in release.json, one at a time, logging each to build/logs/<id>.log
  6. prints a pass/fail table, writes it to build/release-report.md (and the GitHub Actions summary),
     and exits 1 if anything failed

It never commits, pushes, deploys or touches Firebase. Deploying stays a person's call: see RELEASE.md.

The game describes itself in release.json at its repo root (see kit/README.md for the fields)."""
import argparse, hashlib, json, os, re, shlex, shutil, signal, socket, subprocess, sys, time, urllib.request

KIT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, KIT)
from rules_game import add_game
ARCADE = os.path.dirname(KIT)
MOCK_PORT, WEB_PORT = 9150, 9160
# one check per line: 'PASS name' / 'FAIL name', or 'PASS: ...' from a game's own self-test (not 'FAILS: [...]' summaries)
CHECK_PASS, CHECK_FAIL = re.compile(r'PASS[ :]'), re.compile(r'FAIL[ :]')
TEST_CONFIG = """/* test copy written by arcade-online/kit/release.py: points the game at kit/mockfb.js instead of Firebase */
window.SKY_ONLINE = { apiKey: 'test-key', projectId: 'demo-sky', siteUrl: 'https://example.github.io/%s/',
  emulator: { auth: 'http://127.0.0.1:%d', fs: 'http://127.0.0.1:%d' } };
"""


def sh(cmd, cwd, env=None, timeout=None, log=None):
    """Run a shell command; return (exit code, output). Output also goes to `log` when given."""
    t0 = time.time()
    try:
        r = subprocess.run(cmd, shell=True, cwd=cwd, env=env, timeout=timeout, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        code, out = r.returncode, r.stdout
    except subprocess.TimeoutExpired as e:
        code, out = 124, (e.stdout.decode() if isinstance(e.stdout, bytes) else (e.stdout or '')) + f'\nTIMED OUT after {timeout} s\n'
    if log:
        os.makedirs(os.path.dirname(log), exist_ok=True)
        with open(log, 'w') as f: f.write(f'$ {cmd}\n(cwd {cwd}, {time.time() - t0:.0f} s, exit {code})\n\n{out}')
    return code, out


def port_free(port):
    with socket.socket() as s:
        return s.connect_ex(('127.0.0.1', port)) != 0


def wait_url(url, secs=10):
    for _ in range(secs * 10):
        try: urllib.request.urlopen(url, timeout=1); return True
        except Exception: time.sleep(0.1)
    return False


class Servers:
    """mockfb.js and a static web server for build/. Stopped by PID, never by pkill -f
    (a pattern match also kills the shell that started it)."""
    def __init__(self, build, rules):
        self.procs = []
        for port in (MOCK_PORT, WEB_PORT):
            if not port_free(port): sys.exit(f'Port {port} is busy. Stop the old test server first (find it with: ss -ltnp | grep {port}).')
        env = dict(os.environ, RULES=rules)
        self.procs.append(subprocess.Popen(['node', os.path.join(KIT, 'mockfb.js'), str(MOCK_PORT)], env=env,
                                           stdout=open(os.path.join(build, 'logs', 'mockfb.log'), 'w'), stderr=subprocess.STDOUT))
        self.procs.append(subprocess.Popen([sys.executable, '-m', 'http.server', str(WEB_PORT), '--bind', '127.0.0.1', '--directory', build],
                                           stdout=open(os.path.join(build, 'logs', 'http.log'), 'w'), stderr=subprocess.STDOUT))
        if not (wait_url(f'http://127.0.0.1:{MOCK_PORT}/__stats') and wait_url(f'http://127.0.0.1:{WEB_PORT}/')):
            self.stop(); sys.exit('Test servers did not start: see build/logs/mockfb.log and build/logs/http.log')

    def stop(self):
        for p in self.procs:
            if p.poll() is None:
                p.send_signal(signal.SIGTERM)
                try: p.wait(5)
                except subprocess.TimeoutExpired: p.kill()


def bump(root, cfg, note):
    """GAME_VERSION vN -> vN+1, and the note as the new first CHANGELOG entry."""
    path = os.path.join(root, cfg['version_file'])
    src = open(path).read()
    m = re.search(r"GAME_VERSION = 'v(\d+)'", src)
    if not m: sys.exit(f"No GAME_VERSION = 'vN' in {cfg['version_file']}")
    new = f'v{int(m.group(1)) + 1}'
    src = src.replace(m.group(0), f"GAME_VERSION = '{new}'", 1)
    esc = note.replace('\\', '\\\\').replace("'", "\\'")
    src, n = re.subn(r'(const CHANGELOG = \[\n)', lambda mm: mm.group(1) + f"  ['{new}', '{esc}'],\n", src, count=1)
    if not n: sys.exit(f"No 'const CHANGELOG = [' in {cfg['version_file']}")
    open(path, 'w').write(src)
    print(f'Bumped to {new}')
    return new


def read_version(root, cfg):
    src = open(os.path.join(root, cfg['version_file'])).read()
    ver = re.search(r"GAME_VERSION = '(v\d+)'", src).group(1)
    first = re.search(r"const CHANGELOG = \[\s*\['(v\d+)'", src)
    return ver, (first.group(1) if first else None)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--game', default=os.getcwd(), help='game repo (default: current folder)')
    ap.add_argument('--bump', metavar='NOTE', help='bump the version and add this kid-friendly changelog line first')
    ap.add_argument('--only', help='comma-separated test ids to run')
    ap.add_argument('--skip', help='comma-separated test ids to leave out')
    ap.add_argument('--baseline', default='origin/main', help='git ref of the previous release, for the keyboard check (default origin/main)')
    ap.add_argument('--check-committed', action='store_true', help='warn if the committed index.html is not the fresh web build (CI)')
    ap.add_argument('--serve', action='store_true', help='build, start the test servers and wait (Ctrl+C to stop)')
    ap.add_argument('--list', action='store_true', help='list the tests and exit')
    a = ap.parse_args()

    root = os.path.abspath(a.game)
    repos = os.path.dirname(root)
    cfg = json.load(open(os.path.join(root, 'release.json')))
    tests = cfg['tests']
    if a.list:
        for t in tests: print(f"{t['id']:12} {t['label']}")
        return
    if a.only: tests = [t for t in tests if t['id'] in a.only.split(',')]
    if a.skip: tests = [t for t in tests if t['id'] not in a.skip.split(',')]

    build = os.path.join(root, 'build')
    os.makedirs(os.path.join(build, 'logs'), exist_ok=True)
    rules_in = os.environ.get('ARCADE_RULES_IN') or os.path.join(repos, 'sky-spangled', 'src', 'firestore.rules.in')
    core = os.environ.get('ARCADE_ONLINE_CORE') or os.path.join(ARCADE, 'online_core.js')
    for need, what in [(rules_in, 'the shared rules (clone sky-spangled next to this repo, or set ARCADE_RULES_IN)'),
                       (core, 'online_core.js (clone arcade-online next to this repo)')]:
        if not os.path.isfile(need): sys.exit(f'Missing {what}: {need}')
    env = dict(os.environ, ARCADE_ONLINE_CORE=core, ARCADE_KIT=KIT, PYTHONUNBUFFERED='1',
               ARCADE_SITE=f'http://127.0.0.1:{WEB_PORT}/index.html', ARCADE_MOCK=f'http://127.0.0.1:{MOCK_PORT}')
    rows = []   # (group, label, result, passed, failed, seconds, note)

    if a.bump: bump(root, cfg, a.bump)
    ver, logged = read_version(root, cfg)
    rows.append(('Release', f'Version {ver} has a changelog entry', 'PASS' if logged == ver else 'FAIL', '', '', 0,
                 '' if logged == ver else f'first CHANGELOG entry is {logged}; add one for {ver}'))

    # ---- build ----
    offline = os.path.join(build, cfg['offline'].format(v=ver))
    web = os.path.join(root, 'index.html')
    before = hashlib.sha256(open(web, 'rb').read()).hexdigest() if os.path.exists(web) else ''
    ph = dict(root=root, build=build, kit=KIT, repos=repos, rules_in=rules_in, offline=offline, web=web, py=sys.executable,
              web_url=f'http://127.0.0.1:{WEB_PORT}/index.html', game_json=os.path.join(root, 'release.json'),
              old=os.path.join(build, 'keys', 'old.html'), new=os.path.join(build, 'keys', 'new.html'))
    q = {k: shlex.quote(v) for k, v in ph.items()}
    t0 = time.time(); ok = True; notes = []
    for i, step in enumerate(cfg['build']):
        code, out = sh(step.format(**q), build, env, 600, os.path.join(build, 'logs', f'build{i + 1}.log'))
        notes.append(out.strip().splitlines()[-1] if out.strip() else '')
        if code: ok = False; notes[-1] = f'FAILED: {step} (see build/logs)'; break
    stamp = re.search(r'online_core ([0-9.]+) ([0-9a-f]{12})', ' '.join(notes))
    rows.append(('Build', 'Offline file and web copy', 'PASS' if ok and os.path.exists(offline) else 'FAIL', '', '', time.time() - t0,
                 (f'{os.path.basename(offline)}, {os.path.getsize(offline) // 1024} KB, online_core {stamp.group(1)} ({stamp.group(2)})'
                  if ok and os.path.exists(offline) and stamp else '; '.join(notes))))
    env['ARCADE_OFFLINE'] = offline
    if ok:
        rb = os.path.join(root, cfg['rules_built'])
        if os.path.abspath(rb) != os.path.join(build, 'firestore.rules'): shutil.move(rb, os.path.join(build, 'firestore.rules'))
        # a starter-template game: add its boards to the TEST rules, so they can be tested before the live rules change
        if cfg.get('boards'):
            built = os.path.join(build, 'firestore.rules')
            with open(built, encoding='utf-8') as f: before_add = f.read()
            try:
                after_add = add_game(before_add, cfg['name'], cfg['boards'])
                with open(built, 'w', encoding='utf-8') as f: f.write(after_add)
                rows.append(('Build', 'Leaderboard rules', 'PASS' if after_add == before_add else 'WARN', '', '', 0,
                             '' if after_add == before_add else 'tested with rules that are not in sky-spangled yet, so leaderboards will not work live: see NEW-GAME.md, "Database rules"'))
            except ValueError as e:
                ok = False; rows.append(('Build', 'Leaderboard rules', 'FAIL', '', '', 0, str(e)))
        for step in cfg.get('prepare', []):
            code, out = sh(step.format(**q), build, env, 600, os.path.join(build, 'logs', 'prepare.log'))
            if code: ok = False; rows.append(('Build', 'Extra test files', 'FAIL', '', '', 0, f'{step}: see build/logs/prepare.log'))
        # every web copy under build/ talks to the mock
        for d, _, files in os.walk(build):
            if 'index.html' in files and os.path.basename(d) not in ('keys', 'logs'):
                open(os.path.join(d, 'online-config.js'), 'w').write(TEST_CONFIG % (cfg['slug'], MOCK_PORT, MOCK_PORT))
    if a.check_committed and ok:
        after = hashlib.sha256(open(web, 'rb').read()).hexdigest()
        # WARN, not FAIL: after an online_core change the games' committed copies are stale until their next release
        rows.append(('Build', 'Committed index.html is the fresh web build', 'PASS' if after == before else 'WARN', '', '', 0,
                     '' if after == before else 'the committed index.html differs from a fresh build (source or online_core changed since the last release)'))

    # ---- previous release, for the keyboard-unchanged check ----
    have_base = False
    if ok:
        os.makedirs(os.path.join(build, 'keys'), exist_ok=True)
        shutil.copy(web, ph['new'])
        code, out = sh(f'git show {shlex.quote(a.baseline)}:index.html', root)
        if code == 0:
            open(ph['old'], 'w').write(out); have_base = True
            m = re.search(r'<title>[^<]* (v\d+)</title>', out)
            ph['old_ver'] = m.group(1) if m else '?'
        else:
            rows.append(('Keyboard', f'Previous release ({a.baseline})', 'SKIP', '', '', 0, f'git show {a.baseline}:index.html failed; fetch it first'))

    if a.serve and ok:
        s = Servers(build, os.path.join(build, 'firestore.rules'))
        print(f'Serving build/ on http://127.0.0.1:{WEB_PORT}/ with mockfb.js on :{MOCK_PORT}. Ctrl+C stops both.')
        try:
            while True: time.sleep(3600)
        except KeyboardInterrupt: s.stop()
        return

    # ---- tests ----
    if ok and tests:
        srv = Servers(build, os.path.join(build, 'firestore.rules'))
        try:
            for t in tests:
                if t.get('needs_baseline') and not have_base:
                    rows.append((t.get('group', 'Game'), t['label'], 'SKIP', '', '', 0, 'no previous release to compare with')); continue
                try: urllib.request.urlopen(f'http://127.0.0.1:{MOCK_PORT}/__reset')
                except Exception: pass
                print(f"-- {t['id']}: {t['label']}", flush=True)
                t1 = time.time()
                code, out = sh(t['cmd'].format(**q), root, env, t.get('timeout', 1800), os.path.join(build, 'logs', t['id'] + '.log'))
                lines = out.splitlines()
                np_, nf = sum(bool(CHECK_PASS.match(l)) for l in lines), sum(bool(CHECK_FAIL.match(l)) for l in lines)
                note = ''
                if code:
                    # show the end of a failing test's log right here, so CI output has the cause without downloading logs
                    print('   ' + '\n   '.join([l for l in lines if CHECK_FAIL.match(l)][:10] + lines[-25:]), flush=True)
                    first = next((l for l in lines if CHECK_FAIL.match(l)), None) or (lines[-1] if lines else '')
                    note = first[:160] + f'  (build/logs/{t["id"]}.log)'
                elif t.get('needs_baseline'):
                    note = f"{ph.get('old_ver', '?')} vs {ver}"
                rows.append((t.get('group', 'Game'), t['label'], 'PASS' if code == 0 else 'FAIL', np_, nf, time.time() - t1, note))
                print(f"   {'PASS' if code == 0 else 'FAIL'} ({np_} passed, {nf} failed, {time.time() - t1:.0f} s)", flush=True)
        finally:
            srv.stop()

    # ---- report ----
    failed = [r for r in rows if r[2] == 'FAIL']
    md = [f"## {cfg['name']} {ver}: {'all checks passed' if not failed else str(len(failed)) + ' failed'}", '',
          '| Group | Check | Result | Passed | Failed | Time | Note |', '|---|---|---|---|---|---|---|']
    for g, label, res, np_, nf, secs, note in rows:
        md.append(f"| {g} | {label} | {res} | {np_} | {nf} | {f'{secs:.0f} s' if secs else ''} | {note.replace('|', '/')} |")
    report = '\n'.join(md) + '\n'
    open(os.path.join(build, 'release-report.md'), 'w').write(report)
    if os.environ.get('GITHUB_STEP_SUMMARY'):
        with open(os.environ['GITHUB_STEP_SUMMARY'], 'a') as f: f.write(report + '\n')
    print('\n' + report)
    sys.exit(1 if failed else 0)


if __name__ == '__main__':
    main()
