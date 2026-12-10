"""Write cad/targets.json (ArUco layout on the platters) without FreeCAD:
python tools/gen_targets.py   (same layout code turntable.py cuts into the discs)"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "cad" / "scripts" / "lib"))
import targets  # noqa: E402
import params   # noqa: E402


def main():
    P = params.load()
    out = ROOT / "cad" / "targets.json"
    out.write_text(json.dumps(targets.targets_json(P.scale_mm), indent=1) + "\n", encoding="utf-8")
    for d, v in json.loads(out.read_text())["discs"].items():
        print(d, len(v["markers"]), "markers")
    print("wrote", out)


if __name__ == "__main__":
    main()
