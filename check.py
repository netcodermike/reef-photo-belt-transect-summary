"""Check the bundled demo and edge cases."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent


def invoke(*arguments, success=True):
    result = subprocess.run(
        [sys.executable, "-X", "utf8", "app.py", *arguments, "--json"], cwd=ROOT,
        text=True, encoding="utf-8", capture_output=True, timeout=30,
    )
    if success:
        assert result.returncode == 0, result.stderr
        return json.loads(result.stdout)
    assert result.returncode == 2 and "error:" in result.stderr.lower(), result


def rejects(payload):
    with TemporaryDirectory() as directory:
        path = Path(directory) / "invalid.json"
        path.write_text(json.dumps(payload), encoding="utf-8")
        invoke(str(path), success=False)


report = invoke("sample.json")

overall = report["overall"]
assert overall["quadrats"] == 4 and overall["coverage_pct"] == 11.67
assert overall["sampled_m2"] == 3.5 and overall["count_per_m2"] == 7.429
assert overall["species"]["limpet"] == {"count": 13, "relative_pct": 50.0}
assert overall["species"]["urchin"]["count"] == 6
assert report["zones"]["Ridge"]["coverage_pct"] == 15
assert report["zones"]["Deep"]["count_per_m2"] is None
from app import summarize

empty = summarize({"zones": {"Shore": 1}, "quadrats": [
    {"id": "X", "zone": "Shore", "area_m2": "1.0000", "counts": {"limpet": 0}}
]})
assert empty["overall"]["count_per_m2"] == 0
assert empty["overall"]["species"]["limpet"]["relative_pct"] is None
bad = {"id": "X", "zone": "Shore", "area_m2": 0.4, "counts": {}}
rejects({"zones": {"Shore": 1}, "quadrats": [bad, bad]})
rejects({"zones": {"Shore": 1}, "quadrats": [{**bad, "area_m2": 1.01}]})
rejects({"zones": {"Shore": "0.00100000000000000000000000001"}, "quadrats": []})

print("Sample and edge cases passed.")

root = Path(__file__).resolve().parent
with TemporaryDirectory() as directory:
    path = Path(directory) / "case.json"
    data = json.loads((root / "sample.json").read_text(encoding="utf-8"))
    data.update({'zones': {'A': 1}, 'quadrats': [{'id': 'x', 'zone': 'A', 'area_m2': 1, 'counts': {'fish': 2, 'ray': 0}}]})
    path.write_text(json.dumps(data), encoding="utf-8-sig")
    args = [sys.executable, "app.py"] + [str(path)]
    text = subprocess.check_output(args, cwd=root, timeout=30)
    assert b"Observed species: 1" in text
    args.append("--json")
    actual = json.loads(subprocess.check_output(args, cwd=root, timeout=30))
    assert actual["observed_species"] == 1, actual

    data.update({'zones': {'A': 0.5}})
    path.write_text(json.dumps(data), encoding="utf-8")
    bad = subprocess.run(args, cwd=root, capture_output=True, timeout=30)
    assert bad.returncode == 2 and bad.stderr and not bad.stdout, bad
print("observed_species and input validation passed.")
