"""Counts a pytest log's failing tests into five bins: novel, known, failed, unverifiable, open.

    python -S -B .claude/hooks/bins_five.py < pytest.log          counts and the novel nodes
    python bins_five.py --save < pytest.log                       also records every failure as known
    python bins_five.py --selftest

Why: a red run reads as a wall of failures, and the question is how many are new (card 282, crossed from lift.triage
and five-bin-test-triage: triage sorts by risk, this adds five bins with counts). The log's lines "FAILED <node>" and
"ERROR <node>" are the failures. Each node goes into exactly one bin, by its label in scratch/known_fails.txt
(one "node<TAB>label" per line, label one of: known, failed, unverifiable, open):
  novel         not in the file
  known         label known      (an accepted failure that is still failing)
  failed        label failed     (a confirmed real failure)
  unverifiable  label unverifiable (cannot be proved either way here)
  open          label open       (waiting on a decider)
The output is one counts line, then up to five novel node ids (the rest counted). --save rewrites the file: every
current failure keeps its label, and a new one is recorded as known. Silent: no output when the log has no failures.
Cost every session: 0 at start; run on demand; reads stdin and one small file.
Measured: not measured.
"""

from __future__ import annotations

import sys
from pathlib import Path

KNOWN = Path("scratch/known_fails.txt")
BINS = ("novel", "known", "failed", "unverifiable", "open")
SHOW = 5


def failing_nodes(log: str) -> list:
    """Node ids named on FAILED or ERROR lines, each once, in log order."""
    seen = []
    for line in log.splitlines():
        parts = line.split()
        if len(parts) >= 2 and parts[0] in ("FAILED", "ERROR") and parts[1] not in seen:
            seen.append(parts[1])
    return seen


def labels(path: Path) -> dict:
    """{node: label} from the known file; a missing file is an empty table."""
    try:
        rows = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return {}
    return {row.split("\t")[0]: row.split("\t")[1] for row in rows if "\t" in row}


def sort_bins(nodes: list, table: dict) -> dict:
    """Each node in exactly one bin; a label that is not one of the four becomes novel."""
    out = {name: [] for name in BINS}
    for node in nodes:
        label = table.get(node, "novel")
        out[label if label in BINS else "novel"].append(node)
    return out


def save(nodes: list, table: dict, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    rows = [f"{node}\t{table.get(node, 'known')}" for node in nodes]
    path.write_text("\n".join(rows) + ("\n" if rows else ""), encoding="utf-8")


def summary(bins: dict) -> str:
    counts = " ".join(f"{name} {len(bins[name])}" for name in BINS)
    total = sum(len(v) for v in bins.values())
    lines = [f"failures {total}: {counts}"]
    if bins["novel"]:
        lines += [f"  novel: {node}" for node in bins["novel"][:SHOW]]
        if len(bins["novel"]) > SHOW:
            lines.append(f"  ... {len(bins['novel']) - SHOW} more novel")
    return "\n".join(lines)


def selftest() -> int:
    import tempfile
    bad = []
    top = Path(tempfile.mkdtemp())
    log = "\n".join(["FAILED t/a.py::one - boom", "ERROR t/b.py::two", "FAILED t/a.py::one - boom",
                     "FAILED t/c.py::three", "FAILED t/d.py::four", "2 failed"])
    table = {"t/b.py::two": "known", "t/c.py::three": "open", "t/d.py::four": "unverifiable"}
    nodes = failing_nodes(log)
    bins = sort_bins(nodes, table)
    total = sum(len(v) for v in bins.values())
    bad += [f"bins hold {total}, failures are {len(nodes)}"] * (total != len(nodes) or len(nodes) != 4)
    bad += ["a known node was not counted known"] * (bins["known"] != ["t/b.py::two"])
    bad += ["an unlabelled node was not novel"] * (bins["novel"] != ["t/a.py::one"])
    save(nodes, table, top / "scratch" / "known_fails.txt")
    again = sort_bins(nodes, labels(top / "scratch" / "known_fails.txt"))
    bad += ["after --save a new failure is not known"] * (again["novel"] != [] or len(again["known"]) != 2)
    bad += ["an open label was lost by --save"] * (again["open"] != ["t/c.py::three"])
    bad += ["silent case printed counts"] * (failing_nodes("3 passed\n") != [])
    print(summary(bins))
    for item in bad:
        print("  " + item)
    print("BINS.FIVE FAILED" if bad else "BINS.FIVE OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    nodes = failing_nodes(sys.stdin.read())
    if not nodes:
        sys.exit(0)
    table = labels(KNOWN)
    print(summary(sort_bins(nodes, table)))
    if "--save" in sys.argv[1:]:
        save(nodes, table, KNOWN)
