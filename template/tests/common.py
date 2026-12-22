"""Finds the shared arcade test kit (arcade-online/kit). The menu, layout, online and red-team tests all live there:
this folder holds only the tests about this game's own play."""
import os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.environ.get("ARCADE_KIT") or os.path.normpath(os.path.join(HERE, "..", "..", "arcade-online", "kit"))
if not os.path.isfile(os.path.join(KIT, "arcadetest.py")):
    sys.exit("Missing the arcade test kit: clone https://github.com/dirtMXflight/arcade-online next to this repo (looked in " + KIT + ")")
sys.path.insert(0, KIT)
from arcadetest import *   # noqa: E402,F401,F403
