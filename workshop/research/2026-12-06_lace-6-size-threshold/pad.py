"""Grow a lace-4 fixture to a target size with unrelated or misleading modules, the real bug untouched.

    python -I -B pad.py --out <dir outside the repo> [--sizes 20,30,40,60,90,120,240,480] [--styles pad,lure]
    ln -s <that dir> fixtures

Write them outside the repo and link them in: the commit gate's twin check walks every folder (it does not read
.gitignore, and it skips links), and 64 copies of the same tests are twins by design.
    python -I -B pad.py --selftest

Writes fixtures/<fx>-<style>-<KB>k for every lace-4 fixture, size and style, and reference/<same>.patch (the lace-4
reference fix, unchanged: the files to fix are the same).

The padding is a subpackage `<pkg>/extras/` that nothing imports. Its modules handle money too (fees, rates, totals),
so a search for those words also finds them, as it would in a real project. Two styles:
- pad:  only such helper modules.
- lure: first, 3 stale copies of every file the reference fix changes ("legacy_<name>_<k>"), each still holding the
        bug and marked as kept for old batch jobs, then helper modules. A searcher meets the bug's wording in several
        places; a whole-project reader gets more near-duplicates to weigh.
Seeded: the same call makes the same bytes.
"""
from __future__ import annotations

import random
import re
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parent / "2026-12-04_lace-4-driver-limits"
STYLES = ("pad", "lure")
NOUNS = ["fee", "rate", "total", "balance", "invoice", "refund", "payout", "ledger", "batch", "tax", "discount", "credit",
         "parcel", "weight", "surcharge", "transfer"]
VERBS = ["apply", "compute", "round", "merge", "split", "scale", "check", "collect", "settle", "adjust"]


def package(fixture: Path) -> Path:
    """The fixture's one top-level package (ledger, parcel)."""
    pkgs = [p for p in fixture.iterdir() if p.is_dir() and (p / "__init__.py").exists() and p.name != "tests"]
    assert len(pkgs) == 1, pkgs
    return pkgs[0]


def targets(name: str) -> list[str]:
    """Files the lace-4 reference fix changes, relative to the fixture."""
    text = (SOURCE / "reference" / f"{name}.patch").read_text(encoding="utf-8")
    return [m.split("\t")[0][2:] for m in re.findall(r"^\+\+\+ (\S+)", text, re.M)]


def module(rng: random.Random, n: int) -> str:
    """One helper module: 3 to 5 small functions and a class, about 1.5 to 3 KB."""
    a, b = rng.sample(NOUNS, 2)
    out = [f'"""Helpers for {a} and {b} handling in batch jobs (extras {n})."""', "from decimal import Decimal, ROUND_HALF_UP", ""]
    for i in range(rng.randint(3, 5)):
        v, x = rng.choice(VERBS), rng.choice(NOUNS)
        k = rng.randint(2, 9)
        out += ["", f"def {v}_{x}_{n}_{i}(rows, factor=Decimal(\"{rng.randint(1, 99)}.{rng.randint(0, 99):02d}\")):",
                f'    """{v.capitalize()} the {x} of each row by factor, keeping {k} groups."""',
                "    groups = {}",
                "    for row in rows:",
                f"        key = row.get(\"{rng.choice(NOUNS)}\", 0) % {k}",
                "        amount = Decimal(str(row.get(\"amount\", 0))) * factor",
                "        groups[key] = groups.get(key, Decimal(0)) + amount.quantize(Decimal(\"0.01\"), ROUND_HALF_UP)",
                "    return {key: value for key, value in sorted(groups.items()) if value}"]
    cls = f"{a.capitalize()}{b.capitalize()}Book{n}"
    out += ["", "", f"class {cls}:", f'    """Keeps {a} entries and reports a {b} summary."""', "",
            "    def __init__(self):", "        self.entries = []", "",
            "    def add(self, name, amount):", "        self.entries.append((name, Decimal(str(amount))))", "",
            "    def summary(self):", "        total = sum((amount for _, amount in self.entries), Decimal(0))",
            f"        return {{\"count\": len(self.entries), \"{b}\": total, \"mean\": total / len(self.entries) if self.entries else 0}}"]
    return "\n".join(out) + "\n"


def lure(src: Path, k: int) -> str:
    """A stale copy of a file the fix changes: the bug kept, marked as legacy."""
    body = src.read_text(encoding="utf-8")
    if src.suffix == ".py":
        return f'"""Legacy copy {k} of {src.name}, kept for the 2025 batch jobs. Not imported by current code."""\n' + body
    return body                                  # data file: same content, the name says legacy


def size_of(folder: Path) -> int:
    return sum(p.stat().st_size for p in folder.rglob("*")
               if p.is_file() and "tests" not in p.relative_to(folder).parts and "__pycache__" not in p.parts)


def grow(base: Path, target_kb: int, style: str, dest: Path) -> dict:
    shutil.copytree(base, dest, ignore=shutil.ignore_patterns("__pycache__"))
    extras = package(dest) / "extras"
    extras.mkdir()
    (extras / "__init__.py").write_text('"""Batch-job helpers; not used by the code under test."""\n', encoding="utf-8")
    rng = random.Random(f"{base.name}-{style}-{target_kb}")
    lures = 0
    if style == "lure":
        for rel in targets(base.name):
            src = base / rel
            for k in range(3):
                (extras / f"legacy_{src.stem}_{k}{src.suffix}").write_text(lure(src, k), encoding="utf-8")
                lures += 1
    n = 0
    while size_of(dest) < target_kb * 1024:
        (extras / f"job_{n:03d}.py").write_text(module(rng, n), encoding="utf-8")
        n += 1
    return {"helpers": n, "lures": lures, "bytes": size_of(dest)}


def selftest() -> int:
    bad = []
    fixtures = sorted(p for p in (SOURCE / "fixtures").iterdir() if p.is_dir())
    bad += [f"fixtures {len(fixtures)}"] if len(fixtures) != 4 else []
    with tempfile.TemporaryDirectory() as tmp:
        for base in fixtures:
            for style in STYLES:
                dest = Path(tmp) / f"{base.name}-{style}-30k"
                got = grow(base, 30, style, dest)
                bad += [f"{dest.name} is {got['bytes']}"] if not 30 * 1024 <= got["bytes"] < 30 * 1024 + 4096 else []
                for p in (package(dest) / "extras").glob("*.py"):
                    compile(p.read_text(encoding="utf-8"), str(p), "exec")
                for rel in targets(base.name):
                    bad += [f"{dest.name}: {rel} changed"] if (dest / rel).read_bytes() != (base / rel).read_bytes() else []
                want = 3 * len(targets(base.name)) if style == "lure" else 0
                bad += [f"{dest.name}: {got['lures']} lures"] if got["lures"] != want else []
        again = Path(tmp) / "again"
        grow(fixtures[0], 30, "lure", again)
        first = Path(tmp) / f"{fixtures[0].name}-lure-30k"
        bad += ["not seeded"] if not all((again / p.relative_to(first)).read_bytes() == p.read_bytes()
                                         for p in first.rglob("*") if p.is_file()) else []
        bad += ["targets"] if targets("fx-twostage") != ["parcel/surcharge.py", "parcel/weights.py"] else []
    print("pad selftest:", "PASS" if not bad else f"FAIL {bad}")
    return 1 if bad else 0


def main(argv: list[str]) -> int:
    if "--selftest" in argv:
        return selftest()
    opt = lambda k, d: argv[argv.index(k) + 1] if k in argv else d  # noqa: E731
    out = Path(opt("--out", str(HERE / "fixtures")))
    sizes = [int(s) for s in opt("--sizes", "20,30,40,60,90,120,240,480").split(",")]
    styles = opt("--styles", ",".join(STYLES)).split(",")
    ref = out.parent / "reference"
    out.mkdir(parents=True, exist_ok=True)
    ref.mkdir(exist_ok=True)
    for base in sorted(p for p in (SOURCE / "fixtures").iterdir() if p.is_dir()):
        for style in styles:
            for kb in sizes:
                dest = out / f"{base.name}-{style}-{kb}k"
                if dest.exists():
                    shutil.rmtree(dest)
                got = grow(base, kb, style, dest)
                shutil.copy(SOURCE / "reference" / f"{base.name}.patch", ref / f"{dest.name}.patch")
                print(f"{dest.name}: {got['helpers']} helpers, {got['lures']} lures, {got['bytes']:,} bytes outside tests/")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
