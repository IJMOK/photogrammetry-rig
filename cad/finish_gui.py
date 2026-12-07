"""Run inside the FreeCAD GUI (or through the MCP) after a headless build:
opens each cad/parts/*.FCStd, shows and colours its Bodies, and saves, so
the files open looking right. freecadcmd can't store display state.

    exec(open(r"<repo>/cad/finish_gui.py").read())

Set CAD_MODULES (comma list) to limit it; default is every file.
"""
import os
import sys

import FreeCAD as App
import FreeCADGui as Gui

_CAD = os.environ.get("CAD_ROOT") or os.path.dirname(os.path.abspath(
    globals().get("__file__", r"C:\Users\User\Documents\photogrammetry-rig\cad\finish_gui.py")))
sys.path.insert(0, os.path.join(_CAD, "scripts"))
from lib.body import show_bodies  # noqa: E402

_parts = os.path.join(_CAD, "parts")
_only = [m for m in os.environ.get("CAD_MODULES", "").split(",") if m]
for _f in sorted(os.listdir(_parts)):
    if not _f.endswith(".FCStd") or (_only and _f[:-6] not in _only):
        continue
    _name = _f[:-6]
    if _name in App.listDocuments():
        App.closeDocument(_name)
    _doc = App.openDocument(os.path.join(_parts, _f))
    _doc.recompute()
    show_bodies(_doc)
    Gui.getDocument(_doc.Name).activeView().viewIsometric()
    Gui.getDocument(_doc.Name).activeView().fitAll()
    _doc.save()
    print("finished", _f)
