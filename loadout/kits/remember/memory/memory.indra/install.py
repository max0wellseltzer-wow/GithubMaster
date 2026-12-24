"""Hold a memory file to indra form by code: a session cannot end with a memory that grew a second value for a fact.

    python <GithubMaster>/loadout/kits/remember/memory/memory.indra/install.py <repo> [--file <memory file> ...] [--load <memory file>]
    python install.py --selftest

Copies indra_check.py to <repo>/.claude/hooks/. Each --file (a path inside the repo) becomes one line of the
repo's check list, so the gate runs the check at session end and before a commit; with no --file the checker is
only copied, to be run by hand. The form is the indra page's (workshop/vaults/languages/indra.md): L0 one line;
L1 one [id] a line, no id twice, no two ids one character apart, no relative date; an old value kept as
`was ... until DATE because WHY`; `index:` naming every L2 section, each once; no L2 line before the first section;
every @id resolving; no L2 section past 40 lines. A file that is missing is refused before anything is written.
Why: a memory that is appended to, not updated, holds two values for one fact and the reader picks one (the indra
page: "Update, don't append").
--load <file> (off by default) also adds one SessionStart hook that prints that file's L0 and L1 at every start, and
a line saying how to page an L2 section by id (`indra_check.py page`). It is refused, before anything is written, when
the file fails the form. Cost every session: with --load, one hook run at start and the file's L0 and L1 (about 1k
tokens for this repo's TESTS.md) in every session's context; without it, nothing read at start.
Otherwise: one check run at session end, a few milliseconds a file.
Quality floor: the indra page's own example passes, and each of 16 planted faults fails (the selftest); the selftest
also pages and loads the sample by code. Kill test: a planted fault passes. Seen on real data, 2026-11-24: this repo's
TESTS.md had one line that kept an old value with no `until` ([next]); it was put in form. Measured: not measured on
the bench.
Safe to run again.
"""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
sys.path.insert(0, str(HERE))
import settings_merge  # noqa: E402
import indra_check  # noqa: E402

COMMAND = "python -S -B .claude/hooks/indra_check.py "
HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/indra_check.py" load "$CLAUDE_PROJECT_DIR/{file}"'


def install(repo: Path, files: list[str] | None = None, load: str = "") -> list[str]:
    repo = settings_merge.repo_folder(repo).resolve()
    missing = [name for name in (files or []) + ([load] if load else []) if not (repo / name).is_file()]
    if missing:
        raise SystemExit(f"REFUSED: not a file in {repo}: {', '.join(missing)}. Nothing was written.")
    if load:
        faults = indra_check.faults((repo / load).read_text(encoding="utf-8"))
        if faults:
            raise SystemExit(f"REFUSED: {load} fails the indra form ({len(faults)} faults, first: {faults[0]}). Nothing was written.")
    dest = repo / ".claude" / "hooks" / "indra_check.py"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "indra_check.py", dest)
    commands = [COMMAND + '"' + Path(name).as_posix() + '"' for name in files or []]
    added = settings_merge.check(repo, commands, "memory.indra") if commands else []
    if load:
        settings_merge.merge(repo, {"SessionStart": [{"hooks": [{"type": "command", "command": HOOK.format(file=Path(load).as_posix())}]}]})
    return added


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
    "a section named twice in the index": GOOD.replace("index: ", "index: acts ", 1),
    "no L0": GOOD.replace('L0 bindu: documentary "Tidewater" for Northlight, 52 min\n', ""),
    "L0 of two lines": GOOD.replace("L1 sutra", "a second line\nL1 sutra"),
    "an L1 line with no id": GOOD.replace("[voice] no", "no"),
    "an id twice": GOOD.replace("index:", "[runtime] 60 min\nindex:"),
    "two ids one character apart": GOOD.replace("index: acts team", "index: acts team runtimes") + "[runtimes] 2 pages\n",
    "a relative date in L1": GOOD.replace("see @acts", "see @acts from next week"),
    "an old value with no until": GOOD.replace("until Sep 3 ", ""),
    "an old value with no because": GOOD.replace(" because Northlight requires a 52 min slot", ""),
    "no index": GOOD.replace("index: acts team\n", ""),
    "an index name with no section": GOOD.replace("index: acts team", "index: acts team money"),
    "a section the index does not name": GOOD + "[money] 40k\n",
    "a section named twice": GOOD + "[team] Amara again\n",
    "a stray line before the first L2 section": GOOD.replace("L2 bhashya\n", "L2 bhashya\nstray words\n"),
    "an @id that points nowhere": GOOD.replace("@acts", "@nobody"),
    "an L2 section of 41 lines": GOOD + "more\n" * 41,
}


def selftest() -> int:
    import subprocess
    import tempfile
    bad, repo = [], Path(tempfile.mkdtemp())
    bad += [f"the indra page's form was faulted: {indra_check.faults(GOOD)}"] * bool(indra_check.faults(GOOD))
    bad += [f"passed: {name}" for name, text in PLANTED.items() if not indra_check.faults(text)]
    bad += ["`near` is wrong"] * (not indra_check.near("cost", "costs") or not indra_check.near("cast", "cost")
                                   or indra_check.near("cost", "cost") or indra_check.near("cost", "coasts")
                                   or indra_check.near("abcd", "abdc"))
    bad += ["a relative date of 'yesterday' in L1 passed"] * (not indra_check.faults(GOOD.replace("see @acts", "yesterday")))
    loaded = indra_check.load(GOOD)
    bad += ["`load` printed L2 text"] * ("harvest" in loaded or "Amara" in loaded or "[acts]" in loaded)
    bad += ["`load` lacks L0 or an L1 line"] * ("Tidewater" not in loaded or "[voice] no narration" not in loaded or "index:" not in loaded)
    bad += ["`page` did not return the section asked for"] * (indra_check.page(GOOD, "acts") != ["[acts] 1 harvest | 2 die-off"])
    bad += ["`page` of a missing id did not return None"] * (indra_check.page(GOOD, "nosuchid") is not None)

    memory = repo / "memory.md"
    memory.write_text(GOOD, encoding="utf-8")
    tool = HERE / "indra_check.py"              # run as the hook and the gate run it
    run = lambda *args: subprocess.run([sys.executable, "-S", "-B", str(tool), *args], capture_output=True, text=True, encoding="utf-8")  # noqa: E731
    shown = run("load", str(memory))
    bad += ["the `load` command failed or printed L2"] * (shown.returncode != 0 or "Amara" in shown.stdout or "Tidewater" not in shown.stdout)
    paged = run("page", str(memory), "team")
    bad += [f"`page` did not print the section asked for: {paged.stdout[:80]!r}"] * (
        paged.returncode != 0 or "Amara cuts" not in paged.stdout or "harvest" in paged.stdout)
    missing = run("page", str(memory), "nosuchid")
    bad += ["`page` of an id the file lacks did not say `not in memory`"] * (missing.returncode != 1 or "not in memory" not in missing.stdout)
    wrong = repo / "wrong.md"
    wrong.write_text(PLANTED["a relative date in L1"], encoding="utf-8")
    bad += ["`check` passed a broken file"] * (run(str(wrong)).returncode != 1)
    bad += ["`check` failed a sound file"] * (run(str(memory)).returncode != 0)

    for name in ("wrong.md", "nothing.md"):
        try:
            install(repo, load=name)
            bad.append(f"--load {name} was wired in")
        except SystemExit:
            pass
    bad += ["a refused --load still wrote the settings"] * (repo / ".claude" / "settings.json").exists()

    plain = Path(tempfile.mkdtemp())
    (plain / "memory.md").write_text(GOOD, encoding="utf-8")
    install(plain, ["memory.md"])
    bad += ["an install without --load wired a SessionStart hook"] * ("SessionStart" in json.loads(
        (plain / ".claude" / "settings.json").read_text(encoding="utf-8")).get("hooks", {}))

    got = install(plain, ["memory.md"])
    bad += [f"install did not return the check lines it added: {got!r}"] * (got != [] and not any("memory.md" in c for c in got))
    fresh = Path(tempfile.mkdtemp())
    (fresh / "memory.md").write_text(GOOD, encoding="utf-8")
    bad += ["install returned no added check line for a new file"] * (not install(fresh, ["memory.md"]))
    said = run(str(wrong))
    bad += [f"`check` did not name the file and the fault: {said.stdout!r}"] * ("wrong.md: " not in said.stdout or "date" not in said.stdout)
    gone = run("load", str(repo / "gone.md"))
    bad += ["`load` of a missing file did not say REFUSED with exit 2"] * (gone.returncode != 2 or "REFUSED" not in gone.stdout)
    gone = run("page", str(repo / "gone.md"), "x")
    bad += ["`page` of a missing file did not say REFUSED with exit 2"] * (gone.returncode != 2 or "REFUSED" not in gone.stdout)
    lone = run("page", str(memory))
    bad += ["`page` with no id was not checked as a file list"] * (lone.returncode != 1 and lone.returncode != 0 or "Traceback" in lone.stderr)
    lone = run("load")
    bad += ["`load` with no file was not checked as a file name"] * (lone.returncode != 1 or "no such file" not in lone.stdout)
    (repo / "memory.md").write_text(GOOD, encoding="utf-8")
    install(repo, ["memory.md"])
    install(repo, ["memory.md"])
    checks = (repo / "config" / "checks.txt").read_text(encoding="utf-8")
    bad += ["the check line is missing or written twice"] * (checks.count(COMMAND + '"memory.md"') != 1)
    install(repo, load="memory.md")
    install(repo, load="memory.md")
    wired = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))["hooks"]["SessionStart"]
    bad += [f"two --load installs left {sum(len(g['hooks']) for g in wired)} start hooks"] * (sum(len(g["hooks"]) for g in wired) != 1)
    command = wired[0]["hooks"][0]["command"].replace("python", f'"{sys.executable}"', 1).replace("$CLAUDE_PROJECT_DIR", repo.as_posix())
    starts = [subprocess.run(command, shell=True, capture_output=True, text=True, encoding="utf-8").stdout for _ in range(2)]
    bad += ["the start hook did not print L0 and L1 (and not L2)"] * ("Tidewater" not in starts[0] or "Amara" in starts[0])
    bad += ["the start hook's text differs between two starts"] * (starts[0] != starts[1])
    bad += ["the start hook does not say how to page a section"] * ("indra_check.py page" not in starts[0])
    try:
        install(repo, ["no-such.md"])
        bad.append("a memory file that does not exist was accepted")
    except SystemExit:
        pass
    for item in bad:
        print("  " + item)
    print("MEMORY INDRA FAILED" if bad else f"MEMORY INDRA OK (the form passes, {len(PLANTED)} planted faults fail; "
          "near, relative dates, load, page and --load checked)")
    return 1 if bad else 0


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("repo", nargs="?", type=Path)
    ap.add_argument("--file", action="append", metavar="PATH", help="a memory file to hold to the form; again for more")
    ap.add_argument("--load", default="", metavar="PATH", help="a memory file whose L0 and L1 every session start prints (off by default)")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(selftest())
    if a.repo is None:
        ap.error("a repo is required (or --selftest)")
    added = install(a.repo, a.file, a.load)
    print("memory.indra installed" + (f"; {len(added)} check lines added" if added else "")
          + (f"; every start prints L0 and L1 of {a.load}" if a.load else ""))
