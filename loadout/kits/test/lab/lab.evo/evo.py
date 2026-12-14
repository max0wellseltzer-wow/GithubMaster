"""Breeds presets by code: crossover, mutation, a count of every genome, a holdout that opens once, a noise gate.

    python evo.py cross <presetA> <presetB> [--seed S] [--pool <preset> ...]   child genome as JSON; counted
    python evo.py holdout                                                      opens the holdout sheet; a second time exits 1
    python evo.py crown --real a=1200,b=1100 --noise a=900,b=950               exit 1 and no winner if the noise run crowns one
    python evo.py --selftest

A genome is a preset's piece names (first word of each `pieces` entry of loadout/presets/use/<name>.json, or a path);
a gene is one piece. Fitness is a billed total, lower is better. State (genome count, holdout opened) lives in the
git folder's evo_state.json. Builds the core only: running the bench for fitness is the caller's, with its budget
written first; `crown` judges numbers it is given. The noise run scores the same genomes on a sheet of noise; if the
noise best leads by as much as the real best, the gate is broken and no winner ships.
"""

import json
import random
import subprocess
import sys
import tempfile
from pathlib import Path


def genome(ref: str, top: Path) -> list:
    path = Path(ref) if Path(ref).is_file() else top / "loadout" / "presets" / "use" / f"{ref}.json"
    return [p.split()[0] for p in json.loads(path.read_text(encoding="utf-8"))["pieces"]]


def cross(a: list, b: list, rng: random.Random, pool: list = (), rate: float = 0.05) -> list:
    child = [g for g in dict.fromkeys(a + b) if rng.random() < (0.9 if g in a and g in b else 0.5)]
    child += [g for g in pool if g not in child and rng.random() < rate]
    return child


def state_file(top: Path) -> Path:
    git = subprocess.run(["git", "-C", str(top), "rev-parse", "--absolute-git-dir"], capture_output=True, text=True).stdout.strip()
    return Path(git or top) / "evo_state.json"


def load(top: Path) -> dict:
    try:
        return json.loads(state_file(top).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"genomes": [], "holdout_opened": False}


def count(top: Path, child: list) -> int:
    st = load(top)
    if sorted(child) not in st["genomes"]:
        st["genomes"].append(sorted(child))
    state_file(top).write_text(json.dumps(st), encoding="utf-8")
    return len(st["genomes"])


def open_holdout(top: Path) -> bool:
    st = load(top)
    first, st["holdout_opened"] = not st["holdout_opened"], True
    state_file(top).write_text(json.dumps(st), encoding="utf-8")
    return first


def crown(real: dict, noise: dict) -> str | None:
    margin = lambda s: (lambda v: v[1] - v[0] if len(v) > 1 else 0)(sorted(s.values()))
    if len(real) < 2 or margin(noise) >= margin(real):
        return None
    return min(real, key=real.get)


def selftest() -> int:
    top, bad = Path(tempfile.mkdtemp()), []
    subprocess.run(["git", "init", "-q", str(top)])
    a, b = ["x.one", "x.two", "x.three"], ["x.two", "x.four", "x.five"]
    c1, c2 = cross(a, b, random.Random(3), ["x.six"], 1.0), cross(a, b, random.Random(3), ["x.six"], 1.0)
    bad += ["cross not repeatable"] * (c1 != c2)
    bad += ["child holds a stranger"] * (not set(c1) <= set(a + b + ["x.six"]))
    bad += ["mutation ignored"] * ("x.six" not in c1)
    bad += ["genome count wrong"] * ((count(top, c1), count(top, c1), count(top, a)) != (1, 1, 2))
    bad += ["holdout did not open once"] * ((open_holdout(top), open_holdout(top)) != (True, False))
    bad += ["a real lead was not crowned"] * (crown({"a": 1100, "b": 1300}, {"a": 900, "b": 905}) != "a")
    bad += ["noise crowned a winner"] * (crown({"a": 1100, "b": 1150}, {"a": 100, "b": 500}) is not None)
    for item in bad:
        print("  " + item)
    print("LAB EVO FAILED" if bad else "LAB EVO OK")
    return 1 if bad else 0


def numbers(text: str) -> dict:
    return {k: float(v) for k, v in (p.split("=") for p in text.split(","))}


if __name__ == "__main__":
    a = sys.argv[1:]
    opt = lambda k, d=None: a[a.index(k) + 1] if k in a else d
    top = Path(subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True).stdout.strip() or ".")
    try:
        if a[:1] == ["--selftest"]:
            sys.exit(selftest())
        if a[:1] == ["cross"] and len(a) >= 3:
            pool = [g for r in a[a.index("--pool") + 1:] for g in genome(r, top)] if "--pool" in a else []
            child = cross(genome(a[1], top), genome(a[2], top), random.Random(int(opt("--seed", 1))), pool)
            print(json.dumps(child), f"# genome {count(top, child)} counted", sep="\n")
        elif a[:1] == ["holdout"]:
            first = open_holdout(top)
            print("holdout opened" if first else "REFUSED: the holdout sheet was opened already")
            sys.exit(0 if first else 1)
        elif a[:1] == ["crown"]:
            win = crown(numbers(opt("--real")), numbers(opt("--noise")))
            print(f"winner: {win}" if win else "no winner: the noise run leads as far as the real one, fix the gate")
            sys.exit(0 if win else 1)
        else:
            sys.exit("usage: evo.py cross|holdout|crown|--selftest")
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as err:
        sys.exit(f"REFUSED: {err}")
