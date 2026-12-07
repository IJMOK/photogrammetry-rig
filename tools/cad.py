"""Build the CAD headless: python tools/cad.py [module ...]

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
    env = dict(os.environ, CAD_ROOT=str(ROOT / "cad"), CAD_RUN_MAIN="1",
               CAD_MODULES=",".join(argv))
    r = subprocess.run([exe, str(ROOT / "cad" / "build.py")], env=env)
    return r.returncode


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
