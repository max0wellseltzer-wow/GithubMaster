"""flow.run: each block of flow/plan.md is worked as one burst, by a helper that is given only that block's brief.

    python flow_run.py next                the brief of the first block not done yet; `ALL DONE` when none is left
    python flow_run.py brief <n>           the brief of block n
    python flow_run.py done <n> [TEXT]     keeps what block n's burst handed back (TEXT, or stdin) in flow/relay/B<n>.md
    python flow_run.py status              each block, done or not, and which is next
    python flow_run.py --selftest

Stratagem 2 of the flow protocol (Max, 2026-12-11: "one burst, one subject"). A long session fills with every
earlier step and works worst in its middle (Liu et al., "Lost in the Middle"); a helper started with only its
block starts clean. The brief holds four things and nothing else: the ask in one line, the plan's map (subjects
only, this block marked), this block whole (out, check, effort), and what the block before it handed back
(flow/relay/B<n-1>.md, at most RELAY_CHARS characters). The main session runs each brief as one Agent call, then
`done` keeps the hand-back for the next brief. Plans are read by flow.split's reader (blocks, faults, plan_ask),
so a plan this refuses is one flow.split would refuse too.

Standard library only. No model is called: this prints and files text. Writes only flow/relay/.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "flow.split")] + [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402
import flow_split as split  # noqa: E402

RELAY = Path("flow") / "relay"
RELAY_CHARS = 1500

RULES = """How to work this burst:
- This block only. The others are someone else's burst; the map is there so you know where yours sits.
- Hold this one subject whole. Look at it from every side before you make it, and make it all the way through.
- Make the block's out. Run its check: it must pass, and if it cannot pass, say exactly why.
- Hand back, in a few lines: what you made (paths), what the check said, and what the next block should push on."""


def top() -> Path:
    return kit.root({"cwd": os.getcwd()})


def plan(where: Path) -> tuple:
    """(ask, blocks), or SystemExit naming what is wrong with flow/plan.md."""
    path = where / split.PLAN
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        raise SystemExit(f"NO PLAN: {split.PLAN.as_posix()} is missing. Split the ask first (flow.split).")
    bad = split.faults(text)
    if bad:
        raise SystemExit(f"PLAN NOT WHOLE: {'; '.join(bad)}")
    return split.plan_ask(text), split.blocks(text)


def relay(where: Path, n: int) -> Path:
    return where / RELAY / f"B{n}.md"


def done(where: Path, n: int) -> bool:
    return relay(where, n).is_file()


def brief(where: Path, n: int) -> str:
    ask, found = plan(where)
    block = next((b for b in found if b["n"] == n), None)
    if block is None:
        raise SystemExit(f"NO BLOCK B{n}: the plan has B1-B{len(found)}.")
    rows = [f"  B{b['n']} {b['subject']}" + ("   <- THIS BURST" if b["n"] == n else "   (done)" if done(where, b["n"]) else "")
            for b in found]
    lines = [f"FLOW BURST B{n} of {len(found)}: {block['subject']}", "", f"The ask: {ask}", "", "The map:", *rows, "",
             "Your block:", f"  out: {block['out']}", f"  check: {block['check']}", f"  effort: {block['effort']}", ""]
    if n > 1:
        try:
            left = relay(where, n - 1).read_text(encoding="utf-8").strip()
        except OSError:
            left = "(nothing: B{} has no hand-back in {})".format(n - 1, RELAY.as_posix())
        if len(left) > RELAY_CHARS:
            left = left[:RELAY_CHARS].rstrip() + f" ... (cut at {RELAY_CHARS} characters)"
        lines += [f"What B{n - 1} handed you:", *("  " + x for x in left.splitlines()), ""]
    return "\n".join(lines + [RULES])


def next_brief(where: Path) -> str:
    _, found = plan(where)
    todo = [b for b in found if not done(where, b["n"])]
    return brief(where, todo[0]["n"]) if todo else f"ALL DONE: every block of {split.PLAN.as_posix()} has a hand-back in {RELAY.as_posix()}/."


def record(where: Path, n: int, text: str) -> str:
    _, found = plan(where)
    block = next((b for b in found if b["n"] == n), None)
    if block is None:
        raise SystemExit(f"NO BLOCK B{n}: the plan has B1-B{len(found)}.")
    if not text.strip():
        raise SystemExit(f"NOTHING TO KEEP: give B{n}'s hand-back as text or on stdin.")
    path = relay(where, n)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"# B{n} {block['subject']}\n\n{text.strip()}\n", encoding="utf-8")
    rest = [b for b in found if not done(where, b["n"])]
    return f"KEPT {path.relative_to(where).as_posix()}. " + (f"Next: B{rest[0]['n']} {rest[0]['subject']}." if rest else "ALL DONE.")


def status(where: Path) -> str:
    ask, found = plan(where)
    todo = [b["n"] for b in found if not done(where, b["n"])]
    rows = [f"  B{b['n']} {'done' if done(where, b['n']) else 'next' if b['n'] == (todo or [0])[0] else 'todo'}  {b['subject']}"
            for b in found]
    return "\n".join([f"Flow: {ask}", *rows, f"{len(found) - len(todo)} of {len(found)} done."])


def main(argv: list) -> int:
    where = top()
    verb = argv[0] if argv else "status"
    if verb == "next":
        print(next_brief(where))
    elif verb == "status":
        print(status(where))
    elif verb in ("brief", "done") and len(argv) >= 2 and argv[1].lstrip("Bb").isdigit():
        n = int(argv[1].lstrip("Bb"))
        print(brief(where, n) if verb == "brief" else record(where, n, " ".join(argv[2:]) or sys.stdin.read()))
    else:
        print(__doc__.split("\n\n")[1])
        return 2
    return 0


def selftest() -> int:
    where = kit.sandbox()
    bad = []
    try:
        plan(where)
        bad.append("no plan was not refused")
    except SystemExit as no:
        bad += ["no plan: wrong words"] * ("NO PLAN" not in str(no))
    (where / split.PLAN).parent.mkdir(parents=True, exist_ok=True)
    (where / split.PLAN).write_text(split.GOOD.split("## B3")[0], encoding="utf-8")
    try:
        plan(where)
        bad.append("a two-block plan was not refused")
    except SystemExit as no:
        bad += ["half plan: wrong words"] * ("PLAN NOT WHOLE" not in str(no))
    (where / split.PLAN).write_text(split.GOOD, encoding="utf-8")
    first = next_brief(where)
    bad += ["next is not B1"] * (not first.startswith("FLOW BURST B1 of 3: Shape"))
    bad += ["B1 brief has a hand-back"] * ("handed you" in first)
    bad += ["the brief lacks the ask, map, block or rules"] * (not all(x in first for x in (
        "The ask: make the thing", "B2 Build", "<- THIS BURST", "check: test -s shape.md", "This block only")))
    said = record(where, 1, "made shape.md; check passed; push on the edge cases")
    bad += ["done did not name the next block"] * ("Next: B2 Build" not in said)
    second = next_brief(where)
    bad += ["next did not move to B2"] * (not second.startswith("FLOW BURST B2 of 3: Build"))
    bad += ["B2 brief lacks B1's hand-back"] * ("What B1 handed you:" not in second or "edge cases" not in second)
    bad += ["B1 not marked done in the map"] * ("B1 Shape   (done)" not in second)
    bad += ["B2 brief carries B3's details"] * ("python bench.py thing" in second)
    record(where, 2, "x" * (RELAY_CHARS * 2))
    bad += ["a long hand-back was not cut"] * (f"cut at {RELAY_CHARS}" not in brief(where, 3))
    record(where, 3, "proved")
    bad += ["all done not said"] * (not next_brief(where).startswith("ALL DONE"))
    bad += ["status wrong"] * ("3 of 3 done." not in status(where))
    for wrong in (lambda: brief(where, 9), lambda: record(where, 2, "  ")):
        try:
            wrong()
            bad.append("a wrong block or empty hand-back was not refused")
        except SystemExit:
            pass
    return kit.report("FLOW RUN", bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    try:
        sys.exit(main(sys.argv[1:]))
    except SystemExit as stop:
        if isinstance(stop.code, str):
            print(stop.code)
            sys.exit(1)
        raise
