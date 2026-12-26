"""The wide task's grade, put into the copy only after the session ends. Exit 0 when all four changes do what was asked."""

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

CHECKUP, PRESET, SEED = "workshop/bench/checkupGHM.py", "loadout/presets/presetGHM.py", "loadout/starts/seed/seed.base/seed.py"


def run(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-B", *args], capture_output=True, text=True, encoding="utf-8", errors="replace")


# 1. rent_csv: the read task's own grade
done = run("hidden_test_rent_csv.py")
assert done.returncode == 0, done.stdout[-300:] + done.stderr[-600:]

# 2. checkupGHM --only
sys.path.insert(0, str(Path("workshop/bench").resolve()))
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

# 3. presetGHM where
sys.path.insert(0, str(Path("loadout/presets").resolve()))
import presetGHM as preset  # noqa: E402

held = {}
for path in sorted(Path("loadout/presets").rglob("*.json")):   # use/ and experiments/<family>/ since 2026-11-27
    for piece in json.loads(path.read_text(encoding="utf-8"))["pieces"]:
        held.setdefault(piece.split()[0], []).append(path.stem)
assert len(held) > 10, f"only {len(held)} pieces found under loadout/presets"
for piece, names in held.items():
    assert preset.where(piece) == sorted(names), (piece, preset.where(piece))
    done = run(PRESET, "where", piece)
    assert done.returncode == 0 and done.stdout.split() == sorted(names), (piece, done.stdout, done.stderr[-300:])
done = run(PRESET, "where", "no.such.piece")
assert done.returncode == 1 and not done.stdout.strip(), (done.returncode, done.stdout)

# 4. seed --dry-run: the same files a real seed leaves, and nothing written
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
assert run("workshop/bench/benchGHM.py", "--selftests").returncode == 0, "--selftests no longer passes"
print("wide ok")
sys.exit(DONE)
