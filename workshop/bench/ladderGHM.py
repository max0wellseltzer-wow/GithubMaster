"""ladderGHM.py: every piece graded on a proof ladder from evidence already on disk (idea C4, APEX's P0-P6 ladder), and
the pieces PIECES.md calls "not benched yet" ranked into a to-do list.

    python -B workshop/bench/ladderGHM.py [--top 30]      the rung counts, then the ranked to-do
    python -B workshop/bench/ladderGHM.py --piece NAME    one piece's rungs and the evidence for each
    python -B workshop/bench/ladderGHM.py --selftest

The rungs, each read from a file (nothing is run, so the ladder costs a second, not a bench):
  P0 selftest  a .py of the piece defines selftest()                       (mutantsGHM.has_selftest)
  P1 pinned    a file of the piece is in speed/budget.json (verify runs it every time)
  P2 stacked   a stack in loadout/stacks/*.txt names it (the bench proves every stack holds)
  P3 rowed     workshop/bench/usage.txt has a row whose arm names it (it ran in a paid session)
  P4 benched   its PIECES.md row is not "not benched yet"
  P5 receipt   atlasGHM calls it "receipt" (its arm beat bare, or a holding stack ran it)
A piece's level is the highest rung with every rung below it held (P-1: no selftest). A mutation rung is not here:
mutantsGHM keeps no per-piece result on disk (PROOF.md holds pooled numbers only); the private proofmap repo
(PROOF.md section 5) has a fuller ladder and is not in this checkout. The to-do puts first a not-benched piece that
stacks use (people get it) on the lowest level, and names its next rung's command.
Cost every session: 0 (on demand). Measured: not measured.
"""

from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
GM = HERE.parents[1]
sys.path.insert(0, str(HERE))
import rowsGHM  # noqa: E402  the append-only logs, one file per row
RUNGS = ("selftest", "pinned", "stacked", "rowed", "benched", "receipt")
NEXT = {"selftest": "python -B workshop/build/makeGHM.py steps piece   (add a selftest())",
        "pinned": "python -B workshop/bench/speedGHM.py update",
        "stacked": "name it in a stack (Max's word): loadout/stacks/<stack>.txt",
        "rowed": "python -B workshop/bench/benchGHM.py   (an arm x+<piece> on a sheet)",
        "benched": "python -B workshop/bench/benchGHM.py --map   (after the full bench)",
        "receipt": "3 runs a side of x+<piece> against bare: workshop/bench/nextGHM.py"}


def evidence(repo: Path) -> dict:
    """{piece path under loadout/: {rung: evidence or ''}}."""
    sys.path.insert(0, str(HERE))
    import atlasGHM
    budget = {}
    try:
        b = json.loads((repo / "workshop/bench/speed/budget.json").read_text(encoding="utf-8"))
        budget = {**b.get("selftests", {}), **b.get("hooks", {})}
    except (OSError, ValueError):
        pass
    pinned_names = {k.split("|")[-1].strip().split(" ")[0].split("/")[-1] for k in budget}
    stacks = {f.stem: f.read_text(encoding="utf-8") for f in (repo / "loadout/stacks").glob("*.txt")}
    usage = rowsGHM.text(repo / "workshop/bench/usage.txt", "ignore")      # usage.d/: one file per row
    arms = set()
    for line in usage.splitlines():
        try:
            arms.add(str(json.loads(line).get("arm", "")))
        except ValueError:
            pass
    rows = {p["path"]: p for p in atlasGHM.pieces(repo)}
    rws = atlasGHM.usage(repo)
    comps, proven, lead = atlasGHM.compare(rws, atlasGHM.void_labels(repo)), atlasGHM.holding_stacks(repo), atlasGHM.lead_pieces(rws)
    out = {}
    for inst in sorted(repo.glob("loadout/**/install.py")):
        if "archive" in inst.parts or "archived" in inst.parts:
            continue
        folder = inst.parent
        rel = folder.relative_to(repo / "loadout").as_posix()
        name = folder.name
        pys = [p for p in folder.rglob("*.py") if "__pycache__" not in p.parts]
        test = next((p.name for p in pys if "def selftest(" in p.read_text(encoding="utf-8", errors="ignore")), "")
        pin = next((p.name for p in pys if p.name in pinned_names and p.name != "install.py"), "")
        held = sorted(s for s, text in stacks.items() if any(ln.split("#")[0].strip().split(" ")[0] == rel for ln in text.splitlines()))
        row_arm = next((a for a in sorted(arms) if name in a.replace("+", " ").replace("~", " ").split()
                        or "+" in name and a.endswith("+" + name)), "")     # unsaved.push+ask holds a + itself
        row = rows.get(rel)
        benched = row["refuses"] if row and row["refuses"] and "not benched yet" not in row["refuses"] else ""
        stand = atlasGHM.standing(row, comps, proven, lead)[0] if row and row["group"] else ""
        out[rel] = {"selftest": test, "pinned": pin, "stacked": ", ".join(held), "rowed": row_arm,
                    "benched": benched[:60], "receipt": "receipt" if stand == "receipt" else "",
                    "_listed_unbenched": bool(row and "not benched yet" in row["refuses"])}
    return out


def level(ev: dict) -> int:
    n = -1
    for rung in RUNGS:
        if not ev[rung]:
            break
        n += 1
    return n


def todo(evs: dict, top: int) -> list:
    """The not-benched pieces: stacked first (people get them), then the lowest level, then by name."""
    mine = [(p, e) for p, e in evs.items() if e["_listed_unbenched"]]
    mine.sort(key=lambda pe: (not pe[1]["stacked"], level(pe[1]), pe[0]))
    lines = []
    for p, e in mine[:top]:
        nxt = RUNGS[level(e) + 1] if level(e) + 1 < len(RUNGS) else ""
        lines.append(f"P{level(e):<2} {p:<52} {'stacked: ' + e['stacked'][:30] if e['stacked'] else 'in no stack'}; next {nxt}: {NEXT.get(nxt, '')}")
    return lines, len(mine)


def selftest() -> int:
    ev = lambda **k: {**dict.fromkeys(RUNGS, ""), "_listed_unbenched": True, **k}  # noqa: E731
    assert level(ev()) == -1 and level(ev(selftest="a.py")) == 0
    assert level(ev(selftest="a", pinned="a", rowed="x")) == 1, "a rung above a gap does not count"
    evs = {"kits/a/a.low": ev(), "kits/b/b.used": ev(selftest="b.py", stacked="lean"),
           "kits/c/c.top": ev(selftest="c.py", pinned="c.py", stacked="lean", rowed="x+c.top", benched="refuses x", _listed_unbenched=False)}
    lines, n = todo(evs, 10)
    assert n == 2 and lines[0].startswith("P0  kits/b/b.used") and "next pinned" in lines[0], lines   # stacked first
    assert lines[1].startswith("P-1 kits/a/a.low") and "next selftest" in lines[1], lines
    with tempfile.TemporaryDirectory() as t:
        repo = Path(t)
        piece = repo / "loadout/kits/a/a.one"
        piece.mkdir(parents=True)
        (piece / "install.py").write_text("")
        (piece / "one.py").write_text("def selftest():\n    pass\n")
        (repo / "loadout/stacks").mkdir(parents=True)
        (repo / "loadout/stacks/s.txt").write_text("kits/a/a.one\n")
        (repo / "workshop/bench/speed").mkdir(parents=True)
        (repo / "workshop/bench/speed/budget.json").write_text(json.dumps({"selftests": {"loadout/kits/a/a.one/one.py": 1}}))
        (repo / "workshop/maps").mkdir(parents=True)
        (repo / "workshop/maps/PIECES.md").write_text("| `kits/a/a.one` | One. | not benched yet: run the full bench |  |\n")
        got = evidence(repo)["kits/a/a.one"]
    assert got["selftest"] == "one.py" and got["pinned"] == "one.py" and got["stacked"] == "s" and got["_listed_unbenched"], got
    assert level(got) == 2, got
    print("ladderGHM selftest OK")
    return 0


def main(argv: list) -> int:
    if "--selftest" in argv:
        return selftest()
    evs = evidence(GM)
    if "--piece" in argv[:-1]:
        want = argv[argv.index("--piece") + 1]
        for p, e in evs.items():
            if p.endswith(want):
                print(f"{p}: P{level(e)}")
                print("".join(f"  {r:<9} {e[r] or '-'}\n" for r in RUNGS), end="")
        return 0
    counts = {}
    for e in evs.values():
        counts[level(e)] = counts.get(level(e), 0) + 1
    print("LADDER " + ", ".join(f"P{k}: {counts[k]}" for k in sorted(counts)) + f" ({len(evs)} pieces)")
    lines, n = todo(evs, int(argv[argv.index("--top") + 1]) if "--top" in argv[:-1] else 30)
    print(f"TO-DO: {n} pieces PIECES.md calls not benched yet, first {len(lines)}:")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    if sys.argv[1:2] in (["--help"], ["-h"]):
        sys.exit(print(__doc__))
    sys.exit(main(sys.argv[1:]))
