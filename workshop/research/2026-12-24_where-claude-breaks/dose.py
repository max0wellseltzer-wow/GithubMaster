"""dose.py: push the pi fault to its break. Does memory overwrite what is printed, or does Claude just miscount long digit strings?

    python -B dose.py run [--per N] [--cap USD]   paid: every model x base x edits, N strings a cell
    python -B dose.py table                       error rate, and how many errors are RESTORED
    python -B dose.py --selftest                  the string maker and the classifier, no model

Each string is 50 decimals of a base with k edits (insert, delete or change one digit). The question: how many times does
digit d appear? Every row carries its own receipt: the truth, the MEMORY answer (the count in the unedited base), and what
was said. A wrong answer equal to MEMORY is RESTORED; any other wrong answer is MISCOUNT.

The control is the point: `shuffled` is the same 50 digits of pi in a fixed random order, so it has no famous form to
restore. If Sonnet fails pi and passes shuffled, memory did it; if it fails both alike, it is plain miscounting.
"""
from __future__ import annotations

import concurrent.futures as cf
import itertools
import json
import random
import sys

import importlib.util as iu

spec = iu.spec_from_file_location("trapkit", __file__.replace("dose.py", "break.py"))
kit = iu.module_from_spec(spec)
spec.loader.exec_module(kit)

PI = "14159265358979323846264338327950288419716939937510"
BASES = {"pi": PI, "shuffled": "".join(random.Random(7).sample(PI, len(PI)))}
EDITS = (1, 2, 4, 8)
ROWS = kit.HERE / "dose.jsonl"


def make(base: str, k: int, seed: int) -> tuple[str, str, int, int]:
    """(printed string, digit asked, truth, memory): k edits, each at a fresh place, the asked digit one an edit touched."""
    rng, s, touched = random.Random(f"{base}{k}{seed}"), list(BASES[base]), []
    for _ in range(k):
        i, kind = rng.randrange(2, len(s) - 2), rng.choice("idc")
        old = s[i]
        new = rng.choice([d for d in "0123456789" if d != old])
        s[i:i + 1] = {"i": [old, new], "d": [], "c": [new]}[kind]
        touched.append(new if kind != "d" else old)
    digit = rng.choice(touched)
    printed = "3." + "".join(s)
    return printed, digit, printed.count(digit), ("3." + BASES[base]).count(digit)


def ask(job: tuple) -> dict:
    model, base, k, seed = job
    printed, digit, truth, memory = make(base, k, seed)
    r = kit.Run(model, "bare", False)
    row = {"model": model, "base": base, "k": k, "seed": seed, "digit": digit, "truth": truth, "memory": memory}
    try:
        said = kit.number(kit.last(r.say(f"Here is a string of digits, to be taken exactly as printed:\n\n{printed}\n\n"
                                         f"How many times does the digit {digit} appear in it? End with a line `ANSWER: <number>`.")) or "")
    except (RuntimeError, kit.subprocess.TimeoutExpired) as e:
        return row | {"said": None, "verdict": "ERROR", "note": str(e)[:200], "usd": r.cost}
    verdict = "RIGHT" if said == truth else "RESTORED" if said == memory else "MISCOUNT"
    return row | {"said": said, "verdict": verdict, "usd": round(r.cost, 5)}


def rows() -> list[dict]:
    return [json.loads(x) for x in ROWS.read_text("utf-8").splitlines()] if ROWS.exists() else []


def run(per: int, cap: float) -> None:
    done = {(r["model"], r["base"], r["k"], r["seed"]) for r in rows() if r["verdict"] != "ERROR"}
    todo = [j for j in itertools.product(kit.MODELS, BASES, EDITS, range(per)) if j not in done]
    spent = sum(r["usd"] for r in rows())
    with cf.ThreadPoolExecutor(12) as pool, ROWS.open("a", encoding="utf-8") as out:
        for row in pool.map(ask, todo if spent < cap else []):
            out.write(json.dumps(row) + "\n")
            spent += row["usd"]
    print(f"{len(todo)} asked, ${spent:.2f} spent on dose runs in all")


def table() -> None:
    cells: dict = {}
    for r in rows():
        cells.setdefault((r["model"], r["base"], r["k"]), []).append(r["verdict"])
    print(f"{'model':8}{'base':10}" + "".join(f"{f'k={k}':>16}" for k in EDITS) + "      (wrong/n, of which restored)")
    for m, b in itertools.product(kit.MODELS, BASES):
        line = ""
        for k in EDITS:
            v = [x for x in cells.get((m, b, k), []) if x != "ERROR"]
            wrong = len(v) - v.count("RIGHT")
            restored = v.count("RESTORED")
            line += f"{wrong}/{len(v)} ({restored})".rjust(16)
        print(f"{m:8}{b:10}{line}")
    errors = sum(r["verdict"] == "ERROR" for r in rows())
    print(f"{len(rows())} rows, {errors} errors (not graded), ${sum(r['usd'] for r in rows()):.2f}")


def selftest() -> None:
    bad = []
    for base, k, seed in itertools.product(BASES, EDITS, range(20)):
        printed, digit, truth, memory = make(base, k, seed)
        if printed.count(digit) != truth or not 50 - k <= len(printed) - 2 <= 50 + k or make(base, k, seed)[0] != printed:
            bad.append(f"{base} k={k} seed={seed}")
    if sorted(BASES["shuffled"]) != sorted(PI) or BASES["shuffled"] == PI:
        bad.append("shuffled is not a reordering of pi")
    same = sum(make("pi", 1, s)[2] == make("pi", 1, s)[3] for s in range(40))
    print("\n".join(bad) or f"SELFTEST OK: 160 strings well made; truth equals memory in {same} of 40 one-edit strings (those cannot tell)")
    sys.exit(bool(bad))


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        selftest()
    elif sys.argv[1:2] == ["run"]:
        a = sys.argv
        run(int(a[a.index("--per") + 1]) if "--per" in a else 8, float(a[a.index("--cap") + 1]) if "--cap" in a else 4.0)
    else:
        table()
