#!/usr/bin/env python3
"""Database rules for a game made from the starter template: prints the addition, or adds it to a rules file.

    python3 kit/rules_game.py GAME_REPO                      print the two pieces, to show before anything changes
    python3 kit/rules_game.py GAME_REPO --apply RULES_FILE   add them to a rules file (safe to run twice)

Every template game has the same shape of leaderboard, so one text fits them all. It is the Operation Bot Nap
block with the names changed: twelve map slots, three level slots, keyboard and touch kept apart. The game's
release.json says what is its own:

    "boards": { "prefix": "tk", "min": 15000 }

    prefix   two to four lowercase letters nobody else uses (t, dd and bn are taken)
    min      the smallest stored number the database accepts. A time game: its fastest believable time in
             milliseconds. A points game: 3600000 minus its highest believable score, because points are stored
             upside down (see "Points" in the game's src/online.js), so high scores sort first and one rule fits both

release.py adds the same text to the TEST database's rules, so a new game's boards can be tested before the
live rules change. Changing the live rules is always Zach's call: see "Database rules" in NEW-GAME.md.
Existing games have no "boards" entry in release.json, so nothing changes for them."""
import argparse, json, os, re, sys

TOP = 3600000                       # the largest stored number, the same in every game's rules
TAKEN = {'t', 'dd', 'bn', 'ch', 'chd'}
HELPERS_BEFORE = '    // ---------- app settings (minimum version) ----------\n'
BOARDS_END = '    }\n  }\n}\n'       # the end of match /boards/{b}, then of the documents and service blocks


def check(boards):
    prefix, low = boards.get('prefix'), boards.get('min')
    if not isinstance(prefix, str) or not re.fullmatch(r'[a-z]{2,4}', prefix) or prefix in TAKEN:
        raise ValueError(f'"boards.prefix" must be 2 to 4 lowercase letters and not one of {sorted(TAKEN)}: {prefix!r}')
    if type(low) is not int or not 0 < low < TOP:
        raise ValueError(f'"boards.min" must be a whole number from 1 to {TOP - 1}: {low!r}')
    return prefix, low


def pieces(name, boards):
    """The helper functions and the match block, as text."""
    p, low = check(boards)
    c = p.capitalize()
    name = re.sub(r'[^A-Za-z0-9 ]', '', name)      # it goes into a comment
    helpers = f"""    // ---------- {name} helpers (starter template) ----------
    // Twelve map slots and three level slots, so a new map or level needs no rules change.
    function is{c}Times(coll) {{ return coll.matches('^{p}_m([1-9]|1[0-2])_l[1-3]_(keys|touch)$'); }}
    // the smallest number allowed: keep in step with "boards" in the game's release.json
    function {p}TimeOk(d, pilot, member) {{
      return d.keys().hasOnly(['n', 'g', 't', 'd', 'v'])
        && d.n == pilot.data.name && d.g == pilot.data.gid && member.data.g == pilot.data.gid
        && d.t is int && d.t >= {low} && d.t <= {TOP}
        && isDate(d.d) && d.v is int;
    }}

"""
    match = f"""
      // {name} leaderboards: one document per pilot in each {p}_m<map>_l<level>_<keys|touch> collection.
      // A separate match, like the other games', so the blocks above stay exactly as they were.
      match /{{{p}Coll}}/{{{p}P}} {{
        allow get, list: if is{c}Times({p}Coll) && (boardOk(b) || isMod());
        allow create: if is{c}Times({p}Coll) && boardOk(b) && linked({p}P)
          && {p}TimeOk(request.resource.data, get(pilotPath({p}P)), get(memberPath(b, {p}P)));
        // an update must beat the old one, unless the old one belonged to an earlier pilot with the same name
        allow update: if is{c}Times({p}Coll) && boardOk(b) && linked({p}P)
          && {p}TimeOk(request.resource.data, get(pilotPath({p}P)), get(memberPath(b, {p}P)))
          && (request.resource.data.t < resource.data.t || resource.data.g != request.resource.data.g);
        allow delete: if is{c}Times({p}Coll) && (isMod() || (signedIn() && linked({p}P)));
      }}
"""
    return helpers, match


def add_game(rules, name, boards):
    """The rules text with this game added. Unchanged if it is already there with the same limit."""
    p, low = check(boards)
    if f'function is{p.capitalize()}Times(' in rules:
        if f'function {p}TimeOk(' not in rules or not re.search(rf'function {p}TimeOk\(.*?d\.t >= {low} ', rules, re.S):
            raise ValueError(f'The rules already have {p}_ boards, but not with "min" {low} from release.json. One of them is out of date.')
        return rules
    if rules.count(HELPERS_BEFORE) != 1 or not rules.endswith(BOARDS_END):
        raise ValueError('The rules file changed shape, so rules_game.py no longer knows where to add a game. Update its two markers.')
    helpers, match = pieces(name, boards)
    rules = rules.replace(HELPERS_BEFORE, helpers + HELPERS_BEFORE)
    return rules[:-len(BOARDS_END)] + match + BOARDS_END


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('game')
    ap.add_argument('--apply', metavar='RULES_FILE')
    a = ap.parse_args()
    cfg = json.load(open(os.path.join(a.game, 'release.json')))
    if 'boards' not in cfg: sys.exit('This game has no "boards" in its release.json.')
    try:
        if not a.apply:
            helpers, match = pieces(cfg['name'], cfg['boards'])
            print('PIECE 1, above "app settings (minimum version)":\n\n' + helpers + 'PIECE 2, at the end of match /boards/{b}:\n' + match)
            return
        old = open(a.apply, encoding='utf-8').read()
        new = add_game(old, cfg['name'], cfg['boards'])
    except ValueError as e: sys.exit(str(e))
    if new == old: print('Already there. Nothing changed.'); return
    open(a.apply, 'w', encoding='utf-8').write(new)
    print(f'Added {len(new.splitlines()) - len(old.splitlines())} lines to {a.apply}. No existing line changed.')


if __name__ == '__main__':
    main()
