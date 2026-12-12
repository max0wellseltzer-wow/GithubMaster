"""Scaffold a prompt-exam folder. Usage: new.py DIR KEYS [PER] | new.py selftest"""
import json, pathlib, sys, tempfile
def new(d, keys, per=3):
    d = pathlib.Path(d)
    if (d / "exam.json").exists():
        raise SystemExit("exam already exists")
    d.mkdir(parents=True, exist_ok=True)
    (d / "exam.json").write_text(json.dumps(dict(spec="Choose one verdict: " + ", ".join(keys) + ". Define each here.", danger=None, danger_cost=0), indent=1), encoding="utf8")
    cases = [dict(id=f"{k[:3]}{i}", split=("dev" if i % 2 else "holdout"), key=k, text="WRITE THE CASE") for k in keys for i in range(1, 2 * per + 1)]
    (d / "cases.json").write_text(json.dumps(cases, indent=1), encoding="utf8")
    (d / "arms.json").write_text(json.dumps(dict(control=[]), indent=1), encoding="utf8")
    return len(cases)
a = sys.argv[1:]
if a == ["selftest"]:
    d = pathlib.Path(tempfile.mkdtemp()) / "e"
    assert new(d, ["A", "B"], 2) == 8
    try:
        new(d, ["A"])
        raise AssertionError
    except SystemExit:
        pass
    print("selftest passed")
else:
    print(new(a[0], a[1].split(","), int(a[2]) if len(a) > 2 else 3), "cases to write in", a[0])
