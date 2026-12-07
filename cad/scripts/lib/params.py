"""Master parameters: cad/params.csv -> a simple namespace, and into a
FreeCAD Spreadsheet called "params" so every .FCStd carries the values it
was built with.

params.csv is the single source of truth. Edit it, then rebuild.
"""
import csv
import os
from types import SimpleNamespace

CAD_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
CSV_PATH = os.path.join(CAD_DIR, "params.csv")


def _convert(v):
    try:
        f = float(v)
        return int(f) if f.is_integer() and "." not in v else f
    except ValueError:
        return v


def load_rows(path=CSV_PATH):
    rows = []
    with open(path, newline="", encoding="utf-8") as f:
        lines = [l for l in f if l.strip() and not l.lstrip().startswith("#")]
    for r in csv.DictReader(lines):
        r["value"] = _convert(r["value"].strip())
        rows.append(r)
    return rows


def load(path=CSV_PATH, overrides=None):
    """Return the parameters as attributes: P.bed_x, P.yaw_mod ..."""
    d = {r["name"]: r["value"] for r in load_rows(path)}
    if overrides:
        d.update(overrides)
    return SimpleNamespace(**d)


def to_sheet(doc, path=CSV_PATH, name="params"):
    """Write the parameters into a Spreadsheet with an alias per value."""
    sheet = doc.getObject(name) or doc.addObject("Spreadsheet::Sheet", name)
    sheet.set("A1", "name")
    sheet.set("B1", "value")
    sheet.set("C1", "unit")
    sheet.set("D1", "description")
    for i, r in enumerate(load_rows(path), start=2):
        sheet.set(f"A{i}", r["name"])
        v = r["value"]
        sheet.set(f"B{i}", str(v) if not isinstance(v, str) else "'" + v)
        sheet.set(f"C{i}", r.get("unit") or "")
        sheet.set(f"D{i}", "'" + (r.get("description") or ""))
        try:
            sheet.setAlias(f"B{i}", r["name"])
        except Exception:
            pass
    return sheet
