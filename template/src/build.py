#!/usr/bin/env python3
"""Join the pieces into one HTML file.

    python3 src/build.py                        offline file: dist/%%SLUG%%.html, no network requests, online features off
    python3 src/build.py index.html --online    web copy: also loads online-config.js, the icons and the manifest from next to it
    --core PATH      the shared online layer (default: ../../arcade-online/online_core.js, a clone of
                     https://github.com/dirtMXflight/arcade-online next to this repo; or set ARCADE_ONLINE_CORE)
    --rules PATH     also writes src/firestore.rules from the shared rules, with the name pattern
                     filled in, for the test database (arcade-online/kit/mockfb.js)

online_core.js is never edited or copied here. Its version and a short SHA-256 are stamped into the page.
three.js is included only when src/three.js exists.
"""
import argparse, hashlib, html as esc, os, pathlib, re

SRC = pathlib.Path(__file__).resolve().parent
PARTS = ["g1_info.js", "g2_shell.js", "g3_game.js"]          # split the game into more parts as it grows, and list them here
DESCRIPTION = "%%NAME%%: %%TAGLINE%%"


def read(name):
    return (SRC / name).read_text(encoding="utf-8")


def read_core(path):
    path = pathlib.Path(path or os.environ.get("ARCADE_ONLINE_CORE") or SRC / "../../arcade-online/online_core.js")
    if not path.is_file():
        raise SystemExit(f"Missing the shared online layer: clone https://github.com/dirtMXflight/arcade-online next to this repo, or pass --core PATH (looked for {path})")
    code = path.read_text(encoding="utf-8")
    ver = (re.search(r"core version ([0-9.]+)", code) or [None, "?"])[1]
    return code, f"online_core.js {ver} (sha256 {hashlib.sha256(code.encode()).hexdigest()[:12]}) from github.com/dirtMXflight/arcade-online"


def write_rules(rules_in, core):
    """Fill the name pattern into the shared rules, the same way Sky Spangled's build does."""
    words = {k: "|".join(re.findall(r"'([A-Za-z]+)'", re.search(rf"const {k} = \[(.*?)\];", core, re.S)[1])) for k in ("NAME_TITLES", "NAME_ADJ", "NAME_NOUN")}
    pattern = f"^(({words['NAME_TITLES']}) )?({words['NAME_ADJ']}) ({words['NAME_NOUN']})( ([2-9]|[1-9][0-9]))?$"
    (SRC / "firestore.rules").write_text(pathlib.Path(rules_in).read_text(encoding="utf-8").replace("NAME_PATTERN_HERE", pattern), encoding="utf-8")


def check_names(parts):
    """All parts share one scope, and a name declared twice stops the whole page. Catch it here with a clear message."""
    seen = {}
    for part, code in parts:
        for name in re.findall(r"^(?:const|let|class|(?:async )?function\*?) +([A-Za-z_$][\w$]*)", code, re.M):
            if name in seen:
                raise SystemExit(f"'{name}' is declared in both {seen[name]} and {part}. Rename the one in the game.")
            seen[name] = part


def build():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out", nargs="?", default=str(SRC.parent / "dist" / "%%SLUG%%.html"))
    ap.add_argument("--online", action="store_true")
    ap.add_argument("--core")
    ap.add_argument("--rules")
    a = ap.parse_args()
    core, stamp = read_core(a.core)
    parts = [(p, read(p)) for p in PARTS] + [("online_core.js", core), ("online.js", read("online.js"))]
    check_names(parts)
    game = "\n".join(code if name != "online_core.js" else f"/* {stamp} */\n{code}" for name, code in parts)
    lib = read("three.js") if (SRC / "three.js").exists() else ""
    for name, js in (("three.js", lib), ("The game", game)):
        if "</script" in js.lower():
            raise SystemExit(f"{name} contains a closing script tag, which would cut the page short")
    ver = re.search(r"GAME_VERSION = '(v\d+)'", game)[1]
    theme = re.search(r"--dark:(#[0-9a-fA-F]{6})", read("style.css"))[1]
    web_head = '<link rel="manifest" href="manifest.webmanifest">\n<link rel="icon" href="icons/icon-192.png">\n<link rel="apple-touch-icon" href="icons/apple-touch-icon.png">\n' if a.online else ""
    config = '<script src="online-config.js"></script>\n' if a.online else ""
    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>%%NAME%% {ver}</title>
<meta name="description" content="{esc.escape(DESCRIPTION)}">
<meta name="claude:search" content="{esc.escape(DESCRIPTION)}">
<meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1,user-scalable=no,viewport-fit=cover">
<meta name="theme-color" content="{theme}">
<meta name="mobile-web-app-capable" content="yes">
{web_head}<style>
{read('fonts.css')}
{read('style.css')}
</style>
</head>
<body>
{read('body.html')}
{'<script>' + chr(10) + lib + chr(10) + '</script>' + chr(10) if lib else ''}{config}<script>
"use strict";
{game}
</script>
</body>
</html>
"""
    out = pathlib.Path(a.out)
    out.parent.mkdir(exist_ok=True)
    out.write_text(page, encoding="utf-8")
    if a.rules:
        write_rules(a.rules, core)
    print(f"{out.name}  {out.stat().st_size / 1024:.0f} KB  {'web' if a.online else 'offline'}  {stamp}")


if __name__ == "__main__":
    build()
