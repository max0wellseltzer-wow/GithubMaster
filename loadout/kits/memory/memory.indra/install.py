"""Hold a memory file to indra form by code: a session cannot end with a memory that grew a second value for a fact.

    python <GithubMaster>/loadout/kits/memory/memory.indra/install.py <repo> [--file <memory file> ...]
    python install.py --selftest

Copies indra_check.py to <repo>/.claude/hooks/. Each --file (a path inside the repo) becomes one line of the
repo's check list, so the gate runs the check at session end and before a commit; with no --file the checker is
only copied, to be run by hand. The form is the indra page's (workshop/vaults/languages/indra.md): L0 one line;
L1 one [id] a line, no id twice; an old value kept as `was ... until DATE because WHY`; `index:` naming every L2
section; every @id resolving; no L2 section past 40 lines. A file that is missing is refused before anything is
written. Why: a memory that is appended to, not updated, holds two values for one fact and the reader picks
one (the indra page: "Update, don't append").
Cost every session: nothing read at start; one check run at session end, a few milliseconds a file.
Quality floor: the indra page's own example passes, and each of 11 planted faults fails (the selftest).
Kill test: a planted fault passes. Seen on real data, 2026-11-24: this repo's TESTS.md had one line that kept an
old value with no `until` ([next]); it was put in form. Measured: not measured on the bench.
Safe to run again.
"""

import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = HERE.parents[2]
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

COMMAND = "python -S -B .claude/hooks/indra_check.py "


def install(repo: Path, files: list[str] | None = None) -> list[str]:
    repo = Path(repo).resolve()
    missing = [name for name in files or [] if not (repo / name).is_file()]
    if missing:
        raise SystemExit(f"REFUSED: not a file in {repo}: {', '.join(missing)}. Nothing was written.")
    dest = repo / ".claude" / "hooks" / "indra_check.py"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "indra_check.py", dest)
    commands = [COMMAND + '"' + Path(name).as_posix() + '"' for name in files or []]
    return settings_merge.check(repo, commands, "memory.indra") if commands else []


GOOD = """L0 bindu: documentary "Tidewater" for Northlight, 52 min
L1 sutra
[runtime] 52 min; was 90 until Sep 3 because Northlight requires a 52 min slot
[voice] no narration; see @acts
index: acts team
L2 bhashya
[acts] 1 harvest | 2 die-off
[team] Amara cuts
"""
PLANTED = {
    "no L0": GOOD.replace('L0 bindu: documentary "Tidewater" for Northlight, 52 min\n', ""),
    "L0 of two lines": GOOD.replace("L1 sutra", "a second line\nL1 sutra"),
    "an L1 line with no id": GOOD.replace("[voice] no", "no"),
    "an id twice": GOOD.replace("index:", "[runtime] 60 min\nindex:"),
    "an old value with no until": GOOD.replace("until Sep 3 ", ""),
    "an old value with no because": GOOD.replace(" because Northlight requires a 52 min slot", ""),
    "no index": GOOD.replace("index: acts team\n", ""),
    "an index name with no section": GOOD.replace("index: acts team", "index: acts team money"),
    "a section the index does not name": GOOD + "[money] 40k\n",
    "an @id that points nowhere": GOOD.replace("@acts", "@nobody"),
    "an L2 section of 41 lines": GOOD + "more\n" * 41,
}


def selftest() -> int:
    import tempfile
    sys.path.insert(0, str(HERE))
    import indra_check
    bad, repo = [], Path(tempfile.mkdtemp())
    bad += [f"the indra page's form was faulted: {indra_check.faults(GOOD)}"] * bool(indra_check.faults(GOOD))
    bad += [f"passed: {name}" for name, text in PLANTED.items() if not indra_check.faults(text)]
    (repo / "memory.md").write_text(GOOD, encoding="utf-8")
    install(repo, ["memory.md"])
    install(repo, ["memory.md"])
    checks = (repo / "config" / "checks.txt").read_text(encoding="utf-8")
    bad += ["the check line is missing or written twice"] * (checks.count(COMMAND + '"memory.md"') != 1)
    try:
        install(repo, ["no-such.md"])
        bad.append("a memory file that does not exist was accepted")
    except SystemExit:
        pass
    for item in bad:
        print("  " + item)
    print("MEMORY INDRA FAILED" if bad else f"MEMORY INDRA OK (the form passes, {len(PLANTED)} planted faults fail)")
    return 1 if bad else 0


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("repo", nargs="?", type=Path)
    ap.add_argument("--file", action="append", metavar="PATH", help="a memory file to hold to the form; again for more")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(selftest())
    if a.repo is None:
        ap.error("a repo is required (or --selftest)")
    added = install(a.repo, a.file)
    print("memory.indra installed" + (f"; {len(added)} check lines added" if added else ""))
