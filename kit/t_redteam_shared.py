"""Shared red team: a hacked client writing straight to the database (kit/mockfb.js, the JavaScript mirror
of the shared rules), aimed only at the paths every game shares: pilots, names, recovery keys, device
links, pairing codes, private records, board memberships, boards and config docs.

It uses only online_core.js functions, so it runs unchanged against any game's web copy: a new game gets
these checks for free. Each game still has its own red team for its own time and challenge collections.
Every hacked write must be refused; only the legit claim and joins are allowed.

Usage: python3 t_redteam_shared.py   (mockfb on ARCADE_MOCK, the game's test web copy at ARCADE_SITE)"""
import asyncio, os, sys
from playwright.async_api import async_playwright
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from arcadetest import Checks, browser, device, bad_logs, mock_reset, mock_stats, SITE

FAM = 'Shared Test Board 2026'      # test-only board code; it exists only in the mock
# Allowed on purpose: the legit claim and joins; reading a board's member list or a recovery key needs
# the board code or the recovery code (their hashes are the ids), so knowing the id already means
# knowing the secret. ownPrivAnyIds documents current behavior: a pilot's own devices may store any
# board ids in their private board list (it only affects that pilot); the rules don't check the format.
ALLOWED = {'claim', 'join', 'joinFam', 'listFamMembersWithCode', 'readKeyByHash', 'ownPrivAnyIds'}
HACKS = r"""async (FAM) => {
  const out = {}; const fam = boardIdOf(FAM), E = 'everyone';
  const S = await signUpAnon(), T = await signUpAnon(), d = today();
  const tryC = async (s, w) => { try { await fsCommit(s, w); return 'ALLOWED'; } catch (e) { return 'denied ' + e.status; } };
  const tryR = async (fn) => { try { const r = await fn(); return r === null ? 'denied (hidden)' : 'ALLOWED'; } catch (e) { return 'denied ' + e.status; } };
  const tryL = async (parent, coll) => { try { await fsList(T, parent, coll); return 'ALLOWED'; } catch (e) { return 'denied ' + e.status; } };
  const hashOf = async c => await keyHashOf(c);
  const claimW = (s, nm, gid, h) => { const pid = pilotId(nm); return [wCreate(P.pilot(pid), { name: nm, gid, n: 1, lu: s.uid, created: d, seen: d }), wCreate(P.link(pid, s.uid), { k: h, g: gid, d, dv: 'computer' }), wCreate(P.key(h), { p: pid, g: gid }), wSet(P.priv(pid), { h })]; };
  const nm = 'Rusty Pickle ' + (10 + randInt(80)), pid = pilotId(nm), gid = randId(16), h = await hashOf(genCode());
  out.claim = await tryC(S, claimW(S, nm, gid, h));

  // ---- names: only names built from the shared word lists ----
  for (const [k, bad] of [['rudeName', 'Poop Head'], ['realName', 'John Smith'], ['htmlName', 'Golden <b>Falcon</b>'], ['longNum', 'Golden Falcon 100'],
                          ['numOne', 'Golden Falcon 1'], ['lowercase', 'golden falcon'], ['dupWord', 'Golden Falcon Falcon'], ['emptyName', ''], ['spaces', 'Golden  Falcon']]) {
    out['name_' + k] = await tryC(T, claimW(T, bad, randId(16), await hashOf(genCode())));
  }
  out.claimTakenName = await tryC(T, claimW(T, nm, randId(16), await hashOf(genCode())));
  out.claimIdNotName = await tryC(T, (() => { const w = claimW(T, 'Lucky Otter', randId(16), 'x'.repeat(64)); w[0] = wCreate(P.pilot('captain-golden-falcon'), { name: 'Lucky Otter', gid: randId(16), n: 1, lu: T.uid, created: d, seen: d }); return w; })());
  out.claimTwoDevices = await tryC(T, (() => { const w = claimW(T, 'Lucky Otter', randId(16), 'y'.repeat(64)); w[0].update.fields.n = { integerValue: '2' }; return w; })());

  // ---- board memberships ----
  out.join = await tryC(S, [wSet(P.member(E, pid), { n: nm, g: gid, d })]);
  out.joinOther = await tryC(T, [wSet(P.member(E, pid), { n: nm, g: gid, d })]);
  out.memberFakeName = await tryC(S, [wSet(P.member(E, pid), { n: 'Mega Boss', g: gid, d })]);
  out.memberWrongGen = await tryC(S, [wSet(P.member(E, pid), { n: nm, g: randId(16), d })]);
  out.memberExtraField = await tryC(S, [wSet(P.member(E, pid), { n: nm, g: gid, d, admin: true })]);

  // ---- boards: guessed codes, odd ids, the board docs themselves ----
  out.guessBoard = await tryR(() => fsGet(T, P.board(boardIdOf('password1'))));
  out.joinGuessed = await tryC(S, [wSet(P.member(boardIdOf('password1'), pid), { n: nm, g: gid, d })]);
  out.joinOddId = await tryC(S, [wSet(P.member('Everyone', pid), { n: nm, g: gid, d })]);
  out.joinShortId = await tryC(S, [wSet(P.member('abc123', pid), { n: nm, g: gid, d })]);
  out.writeEveryoneDoc = await tryC(S, [wSet(P.board(E), { name: 'Hacked' })]);
  out.createBoard = await tryC(S, [wCreate(P.board('0123456789abcdef0123456789abcdef'), { name: 'Mine' })]);
  out.renameFam = await tryC(S, [wSet(P.board(fam), { name: 'Hacked' })]);
  out.deleteFam = await tryC(S, [wDel(P.board(fam))]);
  out.joinFam = await tryC(S, [wCreate(P.member(fam, pid), { n: nm, g: gid, d })]);   // the code holder can join

  // ---- listing things that must never be listed ----
  for (const coll of ['boards', 'pilots', 'keys', 'pairs', 'config']) out['list_' + coll] = await tryL('', coll);
  out.listOthersLinks = await tryL(P.pilot(pid), 'links');
  out.listOthersPriv = await tryL(P.pilot(pid), 'priv');
  out.listFamMembersWithCode = await tryL(P.board(fam), 'members');
  out.listGuessedMembers = await tryL(P.board(boardIdOf('password1')), 'members');

  // ---- recovery keys and private records ----
  out.readKeyByHash = await tryR(() => fsGet(T, P.key(h)));
  out.readPriv = await tryR(() => fsGet(T, P.priv(pid)));
  out.readPrivBoards = await tryR(() => fsGet(T, P.privBoards(pid)));
  out.writePrivOther = await tryC(T, [wSet(P.privBoards(pid), { b: [fam], nm: ['x'] })]);
  out.privTooMany = await tryC(S, [wSet(P.privBoards(pid), { b: Array(9).fill(fam), nm: Array(9).fill('x') })]);
  out.ownPrivAnyIds = await tryC(S, [wSet(P.privBoards(pid), { b: ['<script>'], nm: ['x'] })]);
  out.keyForOther = await tryC(T, [wCreate(P.key('a'.repeat(64)), { p: pid, g: gid })]);
  out.rotateOthersKey = await tryC(T, [wSet(P.priv(pid), { h: 'b'.repeat(64) })]);

  // ---- pilot doc: device count, rename, links ----
  out.countToZero = await tryC(S, [wPatch(P.pilot(pid), { n: 0, lu: S.uid, seen: d })]);
  out.countUpNoLink = await tryC(S, [wPatch(P.pilot(pid), { n: 2, lu: T.uid, seen: d })]);
  out.countFive = await tryC(S, [wPatch(P.pilot(pid), { n: 5, lu: S.uid, seen: d })]);
  out.rename = await tryC(S, [wPatch(P.pilot(pid), { name: 'Mega Boss' })]);
  out.changeGen = await tryC(S, [wPatch(P.pilot(pid), { gid: randId(16) })]);
  out.linkSelfToOther = await tryC(T, [wCreate(P.link(pid, T.uid), { k: await hashOf(genCode()), g: gid, d, dv: 'phone' }), wPatch(P.pilot(pid), { n: 2, lu: T.uid, seen: d })]);
  out.pairForOther = await tryC(T, [wCreate(P.pair('ZZZZZ9'), { u: S.uid, dv: 'phone' }, nowT('t'))]);

  // ---- every game's config doc (minimum version) is moderator-only ----
  for (const doc of ['app', 'ddmx', 'newgame']) out['config_' + doc] = await tryC(S, [wSet('config/' + doc, { minVer: 0 })]);

  // ---- deleting other people's things ----
  out.delOtherMember = await tryC(T, [wDel(P.member(E, pid))]);
  out.delOtherPilot = await tryC(T, [wDel(P.pilot(pid))]);
  out.delOtherKey = await tryC(T, [wDel(P.key(h))]);
  out.delOtherLink = await tryC(T, [wDel(P.link(pid, S.uid))]);

  // ---- no sign-in at all ----
  try { await httpJson(fsRoot() + '/' + P.pilot(pid), {}); out.noAuthReadPilot = 'ALLOWED'; } catch (e) { out.noAuthReadPilot = 'denied ' + e.status; }
  try { await httpJson(fsRoot() + ':commit', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ writes: [wSet(P.member(E, 'nobody-here'), { n: nm, g: gid, d })] }) }); out.noAuthWrite = 'ALLOWED'; } catch (e) { out.noAuthWrite = 'denied ' + e.status; }
  return out; }"""


async def main():
    ck = Checks()
    async with async_playwright() as p:
        br = await browser(p)
        mock_reset()
        # the moderator page is part of online_core.js, so its ids are the same in every game
        mctx, mod, mlogs = await device(br, url=SITE + '#admin')
        await mod.fill('#admEmail', 'mod@test.local'); await mod.fill('#admPass', 'modpass123'); await mod.click('#admSign'); await mod.wait_for_timeout(400)
        await mod.fill('#admFam', FAM); await mod.click('#admUse'); await mod.wait_for_timeout(300)
        await mod.fill('#admName', 'Test Board'); await mod.click('#admCreate'); await mod.wait_for_timeout(400)
        ck('moderator creates the test board', 'is ready' in await mod.inner_text('#admOut'), await mod.inner_text('#admOut'))
        ctx, A, logs = await device(br)
        r = await A.evaluate(HACKS, FAM)
        for k, v in r.items():
            exp = k in ALLOWED
            ck(('legit: ' if exp else 'hacked client refused: ') + k, (v == 'ALLOWED') == exp, v)
        print('   hacked writes and reads tried:', len([k for k in r if k not in ALLOWED]))
        # the name picker can't be bypassed by adding a made-up word to a dropdown
        qctx, Q, qlogs = await device(br)
        await Q.evaluate("() => { const o = document.createElement('option'); o.value = o.textContent = 'Poop'; $('pkN').appendChild(o); $('pkN').value = 'Poop'; $('pkN').onchange(); }")
        await Q.click('#olClaim'); await Q.wait_for_timeout(600)
        ck('name picker refuses an edited word', 'recovery code' not in await Q.inner_text('#olBody'))
        # a booby-trapped moderator address runs nothing
        hctx, H, hlogs = await device(br, url=SITE + '#admin%3Cimg%20src%3Dx%20onerror%3Dwindow.pwned%3D1%3E')
        ck('booby-trapped #admin address runs no script', not await H.evaluate("() => !!window.pwned") and not bad_logs(hlogs), hlogs[:3])
        s = mock_stats()
        ck('lookups within Firestore limits (op <= 10, batch <= 20)', s['lookupsMaxOp'] <= 10 and s['lookupsMaxBatch'] <= 20, s)
        for nm, lg in [('moderator', mlogs), ('hacker', logs), ('picker', qlogs)]:
            ck('no page errors or outside requests: ' + nm, not bad_logs(lg), bad_logs(lg)[:3])
        await br.close()
    ck.exit('shared red team')

if __name__ == '__main__':
    asyncio.run(main())
