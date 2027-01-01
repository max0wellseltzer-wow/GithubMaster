"""fortuneGHM - a fortune cookie from the repo's own hard-won lessons. Read-only.

    python loadout/fortuneGHM.py [--seed N | --today] [--haiku] [--all-sources] [--selftest]

--haiku: a sentence of a commit message that happens to be a haiku (haiku.txt beside this file), and the commit it is from.
"""
from __future__ import annotations

import argparse
import datetime
import json
import random
import re
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MIN, MAX = 25, 220


def clean(t: str) -> str:
    t = re.sub(r"\(\[[^\]]*\]\([^)]*\)\)", "", t)  # ([card](x))
    t = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", t)
    t = re.sub(r"[`*]", "", t)
    return re.sub(r"\s+", " ", t).strip()


def ok(t: str) -> bool:
    return MIN <= len(t) <= MAX and not t.startswith(("#", "|", "---", "http"))


def split_items(body: str) -> list[str]:
    out = []
    for ln in body.splitlines():
        ln = re.sub(r"^\s*(?:[-*]\s+|\d+[.)]\s+)", "", ln)
        for part in re.split(r"\s(?=\d{1,2}\)\s)", ln):
            out.append(clean(re.sub(r"^\d{1,2}\)\s*", "", part)))
    return [x for x in out if ok(x)]


def collect(root: Path) -> dict[str, list[str]]:
    src: dict[str, list[str]] = {}
    f = root / "workshop/vaults/sessions/LESSONS.md"
    if f.is_file():
        lines = [clean(l[2:]) for l in f.read_text(errors="replace").splitlines()
                 if l.startswith("- ") and not l.startswith("- Propose")]
        src[f.relative_to(root).as_posix()] = [x for x in lines if ok(x)]
    for kind in ("failures", "decisions", "procedures"):
        for f in sorted((root / "memory" / kind).rglob("*.md")):
            txt = f.read_text(errors="replace")
            body = txt.split("---", 2)[2] if txt.startswith("---") and txt.count("---") >= 2 else txt
            items = split_items(body)
            if items:
                src[f.relative_to(root).as_posix()] = items
    f = root / ".claude/state/rejected.jsonl"
    if f.is_file():
        items = []
        for ln in f.read_text(errors="replace").splitlines():
            try:
                d = json.loads(ln)
            except ValueError:
                continue
            idea, why = (clean(str(d.get(key) or "")) for key in ("idea", "why")) if isinstance(d, dict) else ("", "")
            both = f"{idea}: no, because {why}" if idea and why else ""     # compact.rejected's row: {"t", "idea", "why"}
            items += [next((text for text in (both, why) if ok(text)), "")]     # too long together: the reason alone
        items = [text for text in items if text]
        if items:
            src[f.relative_to(root).as_posix()] = items
    f = root / "CONSTITUTION.md"
    if f.is_file():
        items = [clean(re.sub(r"^###\s+\d+\.\s*", "", l)) for l in f.read_text(errors="replace").splitlines()
                 if re.match(r"###\s+\d+\.", l)]
        src["CONSTITUTION.md"] = [x for x in items if ok(x)]
    return {k: v for k, v in src.items() if v}


def pick(root, seed=None, today=False):
    pool = [(k, x) for k, v in collect(root).items() for x in v]
    if not pool:
        return None
    if today:
        seed = datetime.date.today().toordinal()
    rng = random.Random(seed)
    k, x = rng.choice(pool)
    return k, x


def selftest() -> int:
    with tempfile.TemporaryDirectory() as t:
        r = Path(t)
        (r / "workshop/vaults/sessions").mkdir(parents=True)
        (r / "workshop/vaults/sessions/LESSONS.md").write_text(
            "# Lessons\n\n- Stop retrying denied operations; use allowed alternatives. ([card](c.md))\n- short\n")
        (r / "memory/failures/2026").mkdir(parents=True)
        (r / "memory/failures/2026/a.md").write_text(
            "---\ntype: failures\n---\n# T\n\n1) Cut first, asked later: never cut without a paired bench run. 2) Committed with --no-verify: never skip the gate.\n")
        (r / ".claude/state").mkdir(parents=True)
        (r / ".claude/state/rejected.jsonl").write_text(
            json.dumps({"t": 1.0, "idea": "Write to the sacred folder", "why": "Max is asked first"}) + "\n"
            + json.dumps({"t": 2.0, "idea": "x" * MAX, "why": "the idea is too long to be told with its reason"}) + "\n")
        (r / "CONSTITUTION.md").write_text("### 1. Claim only what you checked.\n")
        c = collect(r)
        assert sum(map(len, c.values())) == 6, c
        assert c[".claude/state/rejected.jsonl"] == ["Write to the sacred folder: no, because Max is asked first",
                                                     "the idea is too long to be told with its reason"], c
        assert "short" not in sum(c.values(), [])
        assert not any("card" in x for v in c.values() for x in v), c
        a, b = pick(r, seed=3), pick(r, seed=3)
        assert a == b and a[1] in c[a[0]], (a, b)
        assert pick(r, today=True) == pick(r, today=True)
    assert haiku() and all(text.count("\n") == 2 for text, _ in haiku()), "haiku.txt holds a row that is not three lines"
    print("fortuneGHM selftest OK")
    return 0


def haiku() -> list[tuple[str, str]]:
    """(the three lines, the commit and its day) of each row of haiku.txt."""
    rows = [line.split(" | ") for line in (Path(__file__).resolve().parent / "haiku.txt").read_text(encoding="utf-8").splitlines()
            if line.strip() and not line.startswith("#")]
    return [(text.replace(" / ", "\n"), f"commit {commit}, {day}") for text, commit, day in rows]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--seed", type=int)
    ap.add_argument("--today", action="store_true")
    ap.add_argument("--haiku", action="store_true")
    ap.add_argument("--all-sources", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    if a.haiku:
        text, source = random.Random(a.seed if a.seed is not None else datetime.date.today().toordinal() if a.today else None).choice(haiku())
        print(f"{text}\n({source}: nobody meant to write it)")
        return 0
    c = collect(ROOT)
    if a.all_sources:
        tot = 0
        for k, v in sorted(c.items(), key=lambda kv: -len(kv[1])):
            print(f"{len(v):4d}  {k}")
            tot += len(v)
        print(f"{tot:4d}  total in {len(c)} sources")
        return 0
    got = pick(ROOT, a.seed, a.today)
    if not got:
        print("no lessons found")
        return 1
    k, x = got
    print(f'"{x}" ({k})')
    return 0


if __name__ == "__main__":
    sys.exit(main())
