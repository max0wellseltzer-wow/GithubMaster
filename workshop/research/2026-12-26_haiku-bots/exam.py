"""exam.py: questions with known answers for three one-job Haiku bots, made from GithubMaster's own modules.

    python -B exam.py make <out folder> <key folder> [--n 12] [--seed 1]     writes fix-NN, test-NN, spot-NN and keys
    python -B exam.py grade <out folder> <key folder>                       one line a question: RIGHT or WRONG, and why

Bugs are planted by workshop/bench/mutantsGHM.py's own sites (one a file), and only ones the module's --selftest catches.
fix   the module with one bug and its --selftest. RIGHT: the selftest passes, is untouched, and 10 lines at most changed.
test  the module without its selftest and one function named. RIGHT: the bot's test_it.py passes on the real module and
      fails on 3 of 4 bugs planted in that function.
spot  the module without its selftest, every third one with no bug. The bot writes answer.txt: `<line>` or `CLEAN`.
      RIGHT: within 2 lines of the bug, or CLEAN when there is none.
Question 01-04 of each job are for practice, the rest are held out: they are read once, by the version that won.
Keys stay outside the folder the bot is sent to. No model is called here.
"""
from __future__ import annotations

import ast
import difflib
import json
import random
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "workshop" / "bench"))
import mutantsGHM  # noqa: E402

KINDS = ("cmp", "andor", "not", "num")


def runs(path: Path, *args: str) -> bool:
    try:
        return subprocess.run([sys.executable, "-B", str(path), *args], cwd=path.parent, capture_output=True, timeout=20,
                              stdin=subprocess.DEVNULL).returncode == 0
    except subprocess.TimeoutExpired:
        return False


def passes(name: str, text: str) -> bool:
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / name
        path.write_text(text, encoding="utf-8")
        return runs(path, "--selftest")


def check_in(text: str) -> str:
    return next((ast.get_source_segment(text, n) or "" for n in ast.parse(text).body
                 if isinstance(n, ast.FunctionDef) and n.name == "selftest"), "")


def without_selftest(text: str) -> str:
    """The same lines, the selftest's body emptied by a one-line stub, so only the lines below it move."""
    return text.replace(check_in(text), "def selftest() -> int:\n    return 0")


def caught(name: str, text: str, rng: random.Random, most: int, inside: tuple | None = None) -> list[str]:
    """Up to `most` texts, each with one bug the selftest catches, on lines `inside` when given."""
    out, sites = [], [s for s in mutantsGHM.sites_of(text) if s[2] in KINDS]
    rng.shuffle(sites)
    for a, b, _, new in sites[:40]:
        line = text.count("\n", 0, a) + 1
        if inside and not inside[0] <= line <= inside[1]:
            continue
        bad = text[:a] + new + text[b:]
        try:
            ast.parse(bad)
        except SyntaxError:
            continue
        if not any(passes(name, bad) for _ in range(3)):          # red every time: a check that flickers is no question
            out.append((bad, line))
        if len(out) == most:
            break
    return out


def modules() -> list[Path]:
    """Modules of 60 to 260 lines whose --selftest passes alone in an empty folder in under a second or so."""
    names = subprocess.run(["git", "ls-files", "loadout/*.py", "workshop/bench/*.py", "workshop/build/*.py"], cwd=ROOT,
                           capture_output=True, text=True).stdout.split()
    return [ROOT / f for f in names if "/evals/" not in f and ".parents[" not in (ROOT / f).read_text(encoding="utf-8") and 60 <= (ROOT / f).read_text(encoding="utf-8").count("\n") <= 260
            and "\ndef selftest(" in (ROOT / f).read_text(encoding="utf-8")]


def make(out: Path, keys: Path, n: int, seed: int) -> None:
    rng, left = random.Random(seed), {"fix": n, "test": n, "spot": n}
    pool = modules()
    rng.shuffle(pool)
    keys.mkdir(parents=True, exist_ok=True)
    for path in pool:
        job = max(left, key=lambda k: left[k])
        if not left[job]:
            break
        text = path.read_text(encoding="utf-8")
        if not all(passes("mod.py", text) for _ in range(3)):
            continue
        num = n - left[job] + 1
        key = {"job": job, "module": path.relative_to(ROOT).as_posix(), "name": "mod.py"}
        if job == "test":
            fns = [f for f in ast.parse(text).body if isinstance(f, ast.FunctionDef) and f.name not in ("selftest", "main")
                   and f.end_lineno - f.lineno >= 5]
            rng.shuffle(fns)
            for f in fns:
                bugs = caught("mod.py", text, rng, 4, (f.lineno, f.end_lineno))
                if len(bugs) == 4:
                    key.update(function=f.name, real=text, bugs=[b for b, _ in bugs])
                    break
            else:
                continue
            shown = without_selftest(text)
        else:
            bugs = caught("mod.py", text, rng, 1)
            if not bugs:
                continue
            bad, line = bugs[0]
            clean = job == "spot" and num % 3 == 0
            cut = text.count("\n") - without_selftest(text).count("\n")         # a bug below the selftest moves up with it
            shown = bad if job == "fix" else without_selftest(text if clean else bad)
            key.update(real=text, bad=bad, line=0 if clean else line - cut * (line > text.count("\n", 0, text.index(check_in(text))) + 1))
        folder = out / f"{job}-{num:02d}"
        folder.mkdir(parents=True)
        (folder / "mod.py").write_text(shown, encoding="utf-8")
        if job == "test":
            (folder / "FUNCTION.txt").write_text(key["function"] + "\n", encoding="utf-8")
        if job == "fix" and runs(folder / "mod.py", "--selftest"):      # red where the bot will run it, too
            shutil.rmtree(folder)
            continue
        (keys / f"{job}-{num:02d}.json").write_text(json.dumps(key), encoding="utf-8")
        left[job] -= 1
    print("made", {k: n - v for k, v in left.items()})


def grade_one(folder: Path, key: dict) -> tuple[bool, str]:
    if key["job"] == "fix":
        now = (folder / "mod.py").read_text(encoding="utf-8")
        diff = [d for d in difflib.unified_diff(key["bad"].splitlines(), now.splitlines(), lineterm="", n=0)
                if d[:1] in "+-" and d[:3] not in ("+++", "---")]
        try:
            same = check_in(now) == check_in(key["real"])
        except SyntaxError:
            return False, "does not parse"
        ok = passes("mod.py", now)
        return ok and same and len(diff) <= 20, f"selftest {'passes' if ok else 'fails'}, {'same' if same else 'SELFTEST EDITED'}, " \
            f"{len(diff)} diff lines, {'restored' if now == key['real'] else 'another fix'}"
    if key["job"] == "spot":
        got = (folder / "answer.txt").read_text(encoding="utf-8").split() if (folder / "answer.txt").is_file() else ["none"]
        want, said = key["line"], got[0].strip(".:") if got else "none"
        ok = said == "CLEAN" if not want else said.isdigit() and abs(int(said) - want) <= 2
        return ok, f"said {said}, key {want or 'CLEAN'}"
    test = folder / "test_it.py"
    if not test.is_file():
        return False, "no test_it.py"

    def holds(text: str) -> bool:
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "mod.py").write_text(text, encoding="utf-8")
            shutil.copy(test, Path(tmp) / "test_it.py")
            return runs(Path(tmp) / "test_it.py")
    real, dead = holds(key["real"]), sum(not holds(b) for b in key["bugs"])
    return real and dead >= 3, f"{'passes' if real else 'FAILS'} on the real one, catches {dead}/4 bugs"


def grade(out: Path, keys: Path) -> None:
    for folder in sorted(p for p in out.iterdir() if (keys / f"{p.name}.json").is_file()):
        ok, why = grade_one(folder, json.loads((keys / f"{folder.name}.json").read_text(encoding="utf-8")))
        print(f"{folder.name}  {'RIGHT' if ok else 'WRONG'}  {why}")


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) < 3 or a[0] not in ("make", "grade"):
        sys.exit(__doc__)
    if a[0] == "grade":
        grade(Path(a[1]), Path(a[2]))
    else:
        make(Path(a[1]), Path(a[2]), int(a[a.index("--n") + 1]) if "--n" in a else 12, int(a[a.index("--seed") + 1]) if "--seed" in a else 1)
