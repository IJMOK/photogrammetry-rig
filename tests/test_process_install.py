"""process.py against the real Windows releases' quirks (COLMAP 4.2.1, OpenMVS 2.4.0), with no tools installed."""

import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools import process as pr  # noqa: E402


def test_mapper_has_no_image_list_in_colmap_4():
    help4 = "  --database_path arg\n  --image_path arg\n  --output_path arg\n  --Mapper.min_num_matches arg"
    c = pr.colmap_mapper_cmd("colmap", "db", "img", "out", "list.txt", help4)
    assert "--image_list_path" not in c
    assert "--image_list_path" in pr.colmap_mapper_cmd("colmap", "db", "img", "out", "list.txt",
                                                       help4 + "\n  --image_list_path arg")
    assert "--image_list_path" in pr.colmap_mapper_cmd("colmap", "db", "img", "out", "list.txt")   # unknown: old behaviour


def test_find_openmvs_in_vc17_release_layout(tmp_path):
    rel = tmp_path / "vc17" / "x64" / "Release"
    rel.mkdir(parents=True)
    for b in pr.OPENMVS_BINS:
        (rel / (b + ".exe")).write_text("")
    found = pr.find_openmvs(str(tmp_path), env={})
    assert all(found[b] and Path(found[b]).parent == rel for b in pr.OPENMVS_BINS)


def test_probe_reads_log_file_when_stdout_is_empty(tmp_path):
    """OpenMVS 2.4 for Windows writes <Tool>-<id>.log and prints nothing."""
    script = tmp_path / "fake.py"
    script.write_text("open('Tool-1.log','w').write('06:33:19 [App     ] OpenMVS x64 v2.4.0\\n  --resolution-level arg\\n')\n"
                      "raise SystemExit(1)\n")
    text = pr.probe([sys.executable, str(script)])
    assert pr.openmvs_version(text) == "2.4.0" and "resolution-level" in text
