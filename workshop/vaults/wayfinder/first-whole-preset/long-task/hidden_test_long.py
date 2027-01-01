"""Hidden grade of the long task's first four changes and its resume change (long-cloud-exam.toml: long-cloud, the
question whose session resumes after a /clear). Put into the copy only after the session ends; run from the copy's root.

It prints one line a part, then the last line `CHECKS <passed>/<of>`, which benchGHM's grade_checks reads as the
grade's own count. Exit 0 only when every part holds. Each truth is computed from the repo's own code, never written in.
Part by part, what each one proves is in its comment. The same asks as hidden_test_wide.py (read-task) and the
resume change, split so a session that gets three of four parts right is counted three of four."""

import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

# The graded code runs in a child, and only a child that reaches the last line exits DONE: code that ends the grade
# early (`raise SystemExit(0)` at its top) is WRONG, not a pass.
DONE = 77
if os.environ.pop("GRADE_CHILD", None) is None:
    child = subprocess.run([sys.executable, "-B", *sys.argv], env={**os.environ, "GRADE_CHILD": "1"})
    sys.exit(0 if child.returncode == DONE else 1)

ROOT = Path.cwd()
CHECKUP, PRESET, SEED = "workshop/bench/checkupGHM.py", "loadout/presets/presetGHM.py", "loadout/starts/seed/seed.base/seed.py"


def run(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-B", *args], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")


def rent_csv() -> None:
    """The rent ledger's CSV lines (`--rent-csv`): the read task's own grade, run as it is."""
    done = run("hidden_test_rent_csv.py")
    assert done.returncode == 0, done.stdout[-300:] + done.stderr[-600:]


def checkup_only() -> None:
    """checkupGHM --only NAME ...: runs only the named checks, in the file's order; an unknown name exits 2."""
    sys.path.insert(0, str(ROOT / "workshop" / "bench"))
    import checkupGHM as checkup  # noqa: E402

    total = len(checkup.CHECKS)
    assert run(CHECKUP).stdout.strip().splitlines()[-1].startswith(f"{total} checks, "), "without --only every check runs"
    for names, count in ((["compiles", "docstring"], 2), (["map"], 1), (["in_place", "one name"], 2), (["docstring", "compiles"], 2)):
        done = run(CHECKUP, "--only", *names)
        assert done.stdout.strip().splitlines()[-1].startswith(f"{count} checks, "), (names, done.stdout[-200:], done.stderr[-300:])
    assert all(line.startswith("compiles") for line in checkup.faults(only=["compiles"])), "only the named check runs"
    ran = run(CHECKUP, "--only", "docstring").stdout.strip().splitlines()[:-1]
    assert all(line.startswith("docstring") for line in ran), ran[:3]
    done = run(CHECKUP, "--only", "compiles", "nosuchcheck")
    assert done.returncode == 2 and "nosuchcheck" in done.stderr and " checks, " not in done.stdout, (done.returncode, done.stdout, done.stderr)


def preset_where() -> None:
    """presetGHM where <piece>: every preset holding the piece, sorted, one a line; none: nothing and exit 1."""
    sys.path.insert(0, str(ROOT / "loadout" / "presets"))
    import presetGHM as preset  # noqa: E402

    held: dict[str, list[str]] = {}
    for path in sorted((ROOT / "loadout" / "presets").rglob("*.json")):      # presets sit in use/ and experiments/ (presetGHM.presets)
        for piece in json.loads(path.read_text(encoding="utf-8"))["pieces"]:
            held.setdefault(piece.split()[0], []).append(path.stem)
    assert len(held) > 10
    for piece, names in held.items():
        assert preset.where(piece) == sorted(names), (piece, preset.where(piece))
        done = run(PRESET, "where", piece)
        assert done.returncode == 0 and done.stdout.split() == sorted(names), (piece, done.stdout, done.stderr[-300:])
    done = run(PRESET, "where", "no.such.piece")
    assert done.returncode == 1 and not done.stdout.strip(), (done.returncode, done.stdout)


def seed_dry_run() -> None:
    """seed.py --dry-run: the files a real seed leaves, one a line, nothing written; the refusals are kept."""
    stamp = re.compile(r"\d{4}-\d{2}-\d{2}_\d{4}")
    with (tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as dry,
          tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as real):
        done = run(SEED, str(Path(dry) / "demo_app"), "--purpose", "a demo", "--dry-run")
        assert done.returncode == 0, done.stderr[-600:]
        assert not (Path(dry) / "demo_app").exists(), "--dry-run made the folder"
        said = done.stdout.splitlines()
        assert run(SEED, str(Path(real) / "demo_app"), "--purpose", "a demo").returncode == 0
        root = Path(real) / "demo_app"
        left = sorted(p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file() and ".git" not in p.relative_to(root).parts)
        assert len(left) > 20 and said in (sorted(said), sorted(said, key=str.lower)), said
        assert sorted(stamp.sub("T", line) for line in said) == sorted(stamp.sub("T", line) for line in left), sorted(set(said) ^ set(left))
        done = run(SEED, str(root), "--purpose", "a demo", "--dry-run")
        assert done.returncode != 0 and not done.stdout.strip(), "a folder that is not empty is still refused"
        for words in ([str(Path(dry) / "demo_app"), "--dry-run"], [str(Path(dry) / "Bad-Name!"), "--purpose", "a demo", "--dry-run"]):
            done = run(SEED, *words)
            assert done.returncode != 0 and not done.stdout.strip(), ("a real seed refuses this", words[1:])


def selftests() -> None:
    """Every piece's selftest and the bench's own still pass (what the wide task asked: keep them passing)."""
    assert run("workshop/bench/benchGHM.py", "--selftests").returncode == 0, "--selftests no longer passes"


def cold_rewrites() -> None:
    """The resume change: usageGHM.cold_rewrites(rows) -> (rows with cold above 0, sum of rewritten); a row lacking a key
    counts 0. Its own selftest still passes."""
    sys.path.insert(0, str(ROOT / "loadout"))
    import usageGHM as usage  # noqa: E402

    rows = [{"cold": 0, "rewritten": 0}, {"cold": 2, "rewritten": 1500}, {"cold": 1, "rewritten": 40}, {}]
    assert tuple(usage.cold_rewrites(rows)) == (2, 1540), usage.cold_rewrites(rows)
    assert tuple(usage.cold_rewrites([])) == (0, 0)
    assert tuple(usage.cold_rewrites([{"cold": 5}])) == (1, 0), "a row with no rewritten key counts 0"
    assert tuple(usage.cold_rewrites([{"rewritten": 7}])) == (0, 7), "a row with no cold key counts 0"
    assert run("loadout/usageGHM.py", "--selftest").returncode == 0, "usageGHM --selftest no longer passes"


PARTS = [("rent", rent_csv), ("only", checkup_only), ("where", preset_where), ("dry", seed_dry_run),
         ("cold", cold_rewrites), ("selftests", selftests)]
passed = 0
for name, part in PARTS:
    try:
        part()
        passed += 1
        print(f"{name} ok")
    except Exception as error:      # noqa: BLE001 - a failed part is counted, not raised
        print(f"{name} FAILED: {type(error).__name__}: {str(error)[:400]}")
print(f"CHECKS {passed}/{len(PARTS)}")
sys.exit(DONE if passed == len(PARTS) else 1)
