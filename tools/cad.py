r"""Build the CAD headless: python tools/cad.py [module ...]

Finds freecadcmd (FREECADCMD, then %LOCALAPPDATA%\Programs\FreeCAD 1.1\bin,
then the PATH) and runs cad/build.py with the chosen modules.
"""
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def freecadcmd():
    for c in [os.environ.get("FREECADCMD"),
              str(Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "FreeCAD 1.1" / "bin" / "freecadcmd.exe"),
              shutil.which("freecadcmd"), shutil.which("FreeCADCmd")]:
        if c and Path(c).exists():
            return c
    return None


def main(argv):
    exe = freecadcmd()
    if not exe:
        sys.exit("freecadcmd not found: install FreeCAD 1.1 or set FREECADCMD")
    script = ROOT / "cad" / "build.py"
    if argv[:1] == ["clash"]:                 # python tools/cad.py clash <module>
        script, argv = ROOT / "cad" / "scripts" / "check_clash.py", argv[1:]
    elif argv[:1] == ["balance"]:           # python tools/cad.py balance  (pitch CoG / torque)
        script, argv = ROOT / "cad" / "scripts" / "check_balance.py", []
    elif argv[:1] == ["template"]:          # python tools/cad.py template  (base-board drilling)
        script, argv = ROOT / "cad" / "scripts" / "base_template.py", []
    elif argv[:1] == ["assembly"]:          # python tools/cad.py assembly  (whole rig + base footprints)
        script, argv = ROOT / "cad" / "scripts" / "assembly.py", []
    elif argv[:1] == ["review"]:            # python tools/cad.py review [module ...]  (print + strength review)
        script, argv = ROOT / "cad" / "scripts" / "check_print.py", argv[1:]
    elif argv[:1] == ["sweep"]:             # python tools/cad.py sweep  (pitch sweep)
        script, argv = ROOT / "cad" / "scripts" / "check_sweep.py", []
    elif argv[:1] == ["rail"]:              # python tools/cad.py rail  (camera along the rail vs the lights)
        script, argv = ROOT / "cad" / "scripts" / "check_rail.py", []
    env = dict(os.environ, CAD_ROOT=str(ROOT / "cad"), CAD_RUN_MAIN="1",
               CAD_MODULES=",".join(argv))
    r = subprocess.run([exe, str(script)], env=env)
    return r.returncode


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
