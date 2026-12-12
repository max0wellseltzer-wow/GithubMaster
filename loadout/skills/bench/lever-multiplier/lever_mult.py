"""lever_mult.py - what several cost levers add up to, and the ceiling they cannot pass. Levers multiply, they do
not add: each one cuts the same tokens, so a second lever finds less to cut (23-the-80-playbook.md).

    python3 -B lever_mult.py --lever NAME:SAVE:ON[:SOURCE] ... [--target 0.8] [--measured]
    python3 -B lever_mult.py --register
    python3 -B lever_mult.py --selftest

SAVE  the fraction a lever saves on the part of the bill it touches (0.30 means 30 percent).
ON    that part's share of the whole bill (0.476 means 47.6 percent).
SOURCE  the file the saving was measured in. Required with --measured; a lever without one is refused.
        A relative SOURCE is read from this skill's folder, so the answer does not depend on where you run the command.

Prints: the product (the bill left and the cut), the plain sum (what the paper says, which overstates), and the
ceiling, the most any set of non-overlapping parts can cut (the sum of the ON shares). Standard library only.
It also says how many levers have a SOURCE, so a figure with no measurement behind it is named as one.

--register counts the levers the folders show. Each file in lever-multiplier.measured/ is a measured lever with that
file as its SOURCE; each file in lever-multiplier.paper/ with no measured file of the same name is a paper-only lever.
Hidden files (.gitkeep, .DS_Store), README and SKILL.md files, subfolders and empty files are not levers; they are
listed as "not counted". A missing folder is refused, so a misspelled folder cannot read as zero levers.
SAVE and ON are not read from anything: a person types them.
"""

from __future__ import annotations

import argparse
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
MEASURED_DIR = "lever-multiplier.measured"
PAPER_DIR = "lever-multiplier.paper"
SKILL_DOC = "SKILL.md"


def resolve_source(source: str) -> str:
    """A relative SOURCE is read from the skill folder, not the folder the command is run from."""
    if not source:
        return ""
    path = Path(source)
    return str(path if path.is_absolute() else HERE / path)


def parse(specs: list[str]) -> list[dict]:
    levers = []
    for spec in specs:
        parts = spec.split(":")
        if len(parts) not in (3, 4):
            raise SystemExit(f"REFUSED: --lever takes NAME:SAVE:ON[:SOURCE], got {spec!r}")
        if not parts[0]:
            raise SystemExit(f"REFUSED: --lever needs a NAME before the first colon: {spec!r}")
        try:
            save, on = float(parts[1]), float(parts[2])
        except ValueError:
            raise SystemExit(f"REFUSED: SAVE and ON must be numbers between 0 and 1: {spec!r}") from None
        if not (0 <= save <= 1 and 0 <= on <= 1):
            raise SystemExit(f"REFUSED: SAVE and ON must be between 0 and 1: {spec!r}")
        source = resolve_source(parts[3]) if len(parts) == 4 else ""
        levers.append({"name": parts[0], "save": save, "on": on, "source": source})
    return levers


def arithmetic(levers: list[dict], target: float) -> dict:
    left, paper, ceiling = 1.0, 0.0, 0.0
    for lever in levers:
        left *= 1 - lever["save"] * lever["on"]
        paper += lever["save"] * lever["on"]
        ceiling += lever["on"]
    cut = 1 - left
    return {"left": left, "cut": cut, "paper": min(paper, 1.0), "ceiling": min(ceiling, 1.0),
            "target": target, "short": max(0.0, target - cut), "reachable": min(ceiling, 1.0) >= target}


def report(levers: list[dict], target: float, measured: bool) -> list[str]:
    unsourced = [lever["name"] for lever in levers if not (lever["source"] and Path(lever["source"]).is_file())]
    if measured and unsourced:
        raise SystemExit("REFUSED (--measured): no existing SOURCE for: " + ", ".join(unsourced))
    got = arithmetic(levers, target)
    lines = [f"  {lever['name']:<24} saves {lever['save']:.0%} of {lever['on']:.1%} of the bill"
             + (f"  [{lever['source']}]" if lever["source"] else "  [no source]") for lever in levers]
    lines.append(f"MEASURED: {len(levers) - len(unsourced)} of {len(levers)} levers have a SOURCE file"
                 + ("; the figures below count the unsourced levers as paper, not measurement" if unsourced else ""))
    lines += [f"PRODUCT:  bill left {got['left']:.3f}, cut {got['cut']:.1%} (levers multiply)",
              f"PAPER:    plain sum {got['paper']:.1%} (overstates: the levers share tokens)",
              f"CEILING:  {got['ceiling']:.1%} at most (sum of the parts, if none overlap)"]
    if not got["reachable"]:
        lines.append(f"CANNOT REACH {target:.0%}: the parts cannot be cut by that much with these levers")
    elif got["short"] > 0:
        lines.append(f"SHORT by {got['short']:.1%} of the bill to reach {target:.0%}")
    else:
        lines.append(f"REACHES {target:.0%} on paper (product); measured only if every lever has a SOURCE")
    return lines


def why_not_counted(path: Path) -> str:
    """'' if the file is a lever's file; otherwise the reason it is not counted."""
    if path.name.startswith("."):
        return "hidden or placeholder file"
    if path.name == SKILL_DOC or path.name.upper().startswith("README"):
        return "documentation, not a measurement"
    if not path.is_file():
        return "not a file"
    if path.stat().st_size == 0:
        return "empty file, nothing measured in it"
    return ""


def find_levers(root: Path) -> dict:
    """The register: measured levers (one per counted file in the measured folder) and paper-only levers.
    Counts only. Refuses loudly when a folder is missing, so a misspelled folder cannot read as zero levers.
    Every file is either counted or listed in skipped with its reason; none is dropped silently."""
    for folder in (MEASURED_DIR, PAPER_DIR):
        if not (root / folder).is_dir():
            raise SystemExit(f"REFUSED (--register): folder {folder!r} is missing under {root}; "
                             "without it the count would read as zero levers")
    counted = {MEASURED_DIR: [], PAPER_DIR: []}
    skipped = {MEASURED_DIR: [], PAPER_DIR: []}

    def files(folder: str) -> list[Path]:
        kept = []
        for path in sorted((root / folder).iterdir()):
            why = why_not_counted(path)
            if why:
                skipped[folder].append((path.name, why))
            else:
                kept.append(path)
                counted[folder].append(path.name)
        return kept

    measured = files(MEASURED_DIR)
    measured_names = {p.stem for p in measured}
    paper_only = [p.stem for p in files(PAPER_DIR) if p.stem not in measured_names]
    return {"measured": [{"name": p.stem, "source": str(p)} for p in measured], "paper_only": paper_only,
            "counted": counted, "skipped": skipped}


def register_lines(found: dict) -> list[str]:
    lines = [f"REGISTER: {len(found['measured'])} measured (each with a SOURCE file), "
             f"{len(found['paper_only'])} paper-only"]
    if not found["measured"]:
        lines.append(f"  no measured levers: {MEASURED_DIR}/ holds no measurement file")
    lines += [f"  {row['name']:<24} SAVE and ON typed by hand  [{row['source']}]" for row in found["measured"]]
    lines += [f"  {name:<24} paper only, no measurement file" for name in found["paper_only"]]
    for folder, rows in found["skipped"].items():
        lines += [f"  not counted: {folder}/{name} ({why})" for name, why in rows]
    return lines


def refused(action) -> bool:
    try:
        action()
    except SystemExit:
        return True
    return False


def selftest() -> int:
    bad = []
    got = arithmetic(parse(["a:0.3:1.0", "b:0.3:1.0", "c:0.3:1.0"]), 0.8)
    bad += ["product of three 30 percent cuts is not 0.343"] * (abs(got["left"] - 0.343) > 1e-9)
    bad += ["three 30 percent cuts should be short of 80 percent"] * (got["reachable"] and got["short"] <= 0)
    shares = arithmetic(parse(["x:1.0:0.476", "y:1.0:0.35", "z:1.0:0.174"]), 0.8)
    bad += ["shares of 47.6, 35.0 and 17.4 percent should reach a ceiling of 100 percent"] * (abs(shares["ceiling"] - 1.0) > 1e-9)
    bad += ["a lever with no SOURCE was accepted under --measured"] * (
        not refused(lambda: report(parse(["a:0.3:1.0"]), 0.8, measured=True)))
    bad += ["a malformed SAVE was not refused"] * (not refused(lambda: parse(["a:abc:1.0"])))
    bad += ["a lever with no NAME was accepted"] * (not refused(lambda: parse([":0.3:1.0"])))
    unsourced_lines = report(parse(["a:0.3:1.0", "b:0.3:1.0:" + str(HERE / "nope.txt")]), 0.8, measured=False)
    bad += ["the report does not say how many levers have a SOURCE"] * (
        not any(line.startswith("MEASURED: 0 of 2 levers") for line in unsourced_lines))
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / MEASURED_DIR).mkdir()
        (root / PAPER_DIR).mkdir()
        for name in (SKILL_DOC, "alpha.txt", "beta.txt", ".gitkeep", ".DS_Store", "README.md"):
            (root / MEASURED_DIR / name).write_text("x")
        (root / MEASURED_DIR / "empty.txt").write_text("")
        (root / MEASURED_DIR / "subdir").mkdir()
        for name in (SKILL_DOC, "alpha.txt", "gamma.txt", ".gitkeep"):
            (root / PAPER_DIR / name).write_text("x")
        found = find_levers(root)
        bad += ["register did not count two measured files, or counted a placeholder, README, SKILL.md or empty file"] * (
            [row["name"] for row in found["measured"]] != ["alpha", "beta"])
        bad += ["register did not count gamma as the one paper-only lever"] * (found["paper_only"] != ["gamma"])
        bad += ["a register row has a SOURCE that is not a file"] * any(
            not Path(row["source"]).is_file() for row in found["measured"])
        bad += ["a skipped measured file was not listed with a reason"] * (
            {name for name, _ in found["skipped"][MEASURED_DIR]} != {SKILL_DOC, ".gitkeep", ".DS_Store", "README.md", "empty.txt", "subdir"})
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / MEASURED_DIR).mkdir()
        bad += ["a missing paper folder was not refused"] * (not refused(lambda: find_levers(root)))
    real = find_levers(HERE)
    for folder in (MEASURED_DIR, PAPER_DIR):
        raw = sorted(p.name for p in (HERE / folder).iterdir())
        accounted = sorted(real["counted"][folder] + [name for name, _ in real["skipped"][folder]])
        bad += [f"{folder}: a file on disk is neither counted nor listed as not counted"] * (accounted != raw)
    for item in bad:
        print("  " + item)
    print("LEVER MULTIPLIER FAILED" if bad else "LEVER MULTIPLIER OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    ap = argparse.ArgumentParser(description="levers multiply; the ceiling is the sum of their shares")
    ap.add_argument("--lever", action="append", default=[], metavar="NAME:SAVE:ON[:SOURCE]")
    ap.add_argument("--target", type=float, default=0.8, help="the cut asked for, as a fraction (default 0.8)")
    ap.add_argument("--measured", action="store_true", help="refuse any lever with no existing SOURCE file")
    ap.add_argument("--register", action="store_true", help="count the measured and paper-only levers, then stop")
    a = ap.parse_args()
    if a.register:
        print("\n".join(register_lines(find_levers(HERE))))
        sys.exit(0)
    if not a.lever:
        ap.error("give at least one --lever NAME:SAVE:ON, or --register")
    print("\n".join(report(parse(a.lever), a.target, a.measured)))
