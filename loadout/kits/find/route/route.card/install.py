"""A helper's work that outlives its session: a patch to the fractal cards, checked before it is applied (card 28).

    python <GithubMaster>/loadout/kits/find/route/route.card/install.py <repo>
    python install.py --selftest

Copies card_patch.py to <repo>/.claude/hooks/. Its docstring says what a patch is and when it is refused. It writes
only .claude/fractal-says.json, the file fractal.base already reads, so it needs fractal.base for the patch to show
on a card; without it the patch is kept and unread. Only adds; safe to run again.
Cost every session: nothing at start, no hook. Quality floor (the card's): a patch naming a file that does not
exist is refused, and writes nothing. Kill test (the card's): the lead re-reads a file the patch covered; it needs
a paid helper pair and is not run here (ticket 33).
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

TOOL = ".claude/hooks/card_patch.py"


def install(repo: Path) -> Path:
    dest = settings_merge.repo_folder(repo).resolve() / TOOL
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "card_patch.py", dest)
    return dest


def selftest() -> int:
    os.environ.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")   # fixtures answer to no machine's git config (2026-12-05)
    bad, repo = [], Path(tempfile.mkdtemp())
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    subprocess.run(["git", "-C", str(repo), "config", "core.autocrlf", "false"], check=True)  # 2026-12-04: not the machine's line-ending config
    subprocess.run(["git", "-C", str(repo), "config", "core.safecrlf", "false"], check=True)
    for rel in ("src/a.py", "src/deep/b.py", "src/deep/__init__.py", "docs/note.md"):
        (repo / rel).parent.mkdir(parents=True, exist_ok=True)
        (repo / rel).write_text("x = 1\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(repo), "add", "."], check=True)
    tool = install(repo)
    install(repo)
    run = lambda patch, *args: subprocess.run([sys.executable, "-S", "-B", str(tool), "apply", "-", "--repo", str(repo), *args],  # noqa: E731
                                              input=json.dumps(patch), capture_output=True, encoding="utf-8")
    kept = lambda: json.loads((repo / ".claude/fractal-says.json").read_text(encoding="utf-8")) if (repo / ".claude/fractal-says.json").is_file() else None  # noqa: E731
    nothing = subprocess.run([sys.executable, "-S", "-B", str(tool), "show", "--repo", str(repo)], capture_output=True, encoding="utf-8")
    bad += ["show with nothing kept did not print nothing and exit 1, quietly"] * ((nothing.returncode, nothing.stdout, nothing.stderr) != (1, "", ""))
    loose = Path(tempfile.mkdtemp())
    ran = subprocess.run([sys.executable, "-S", "-B", str(tool), "apply", "-", "--repo", str(loose)], input='{"a": "b"}', capture_output=True, encoding="utf-8")
    bad += ["a folder that is not a git repository was accepted or wrote something"] * (ran.returncode != 2 or any(loose.iterdir()))
    bad += ["a folder that is not a git repository was not named as the reason"] * ("not a git repository" not in ran.stderr)
    good = run({"src/": "the code; see src/a.py and src/deep/", "docs/note.md": "the note"})
    bad += [f"a good patch did not say what it did: {good.stdout!r}"] * ("2 card(s) patched; 2 kept" not in good.stdout)
    bad += ["a patch that is not JSON was not refused with exit 2"] * (subprocess.run(
        [sys.executable, "-S", "-B", str(tool), "apply", "-", "--repo", str(repo)], input="{not json", capture_output=True,
        encoding="utf-8").returncode != 2)
    bad += [f"a good patch was not applied: {good.stderr.strip()}"] * (good.returncode != 0 or kept() != {"src/": "the code; see src/a.py and src/deep/", "docs/note.md": "the note"})
    for why, patch in (("an id that is no file", {"src/nope.py": "x"}), ("a text naming a missing file", {"src/a.py": "calls src/gone.py"}),
                       ("a bare missing file name", {"src/a.py": "see missing.py"}), ("a missing folder named", {"src/a.py": "see lib/"}),
                       ("a missing file of a real folder", {"src/a.py": "see src/gone"}),
                       ("a symbol id", {"src/a.py::f": "x"}), ("a text with a line break", {"src/a.py": "one\ntwo"}),
                       ("a text over 200 characters", {"src/a.py": "w" * 201}), ("an empty text", {"src/a.py": " "}), ("a file written as a folder", {"src/a.py/": "x"}),
                       ("a patch that is a list", ["src/a.py"])):
        before, ran = kept(), run(patch)
        bad += [f"{why} was not refused with exit 2"] * (ran.returncode != 2)
        bad += [f"{why} wrote something"] * (kept() != before)
    (repo / ".claude/fractal-says.json").write_text("{not json", encoding="utf-8")
    ran = run({"src/": "x"})
    bad += ["a kept file that is not JSON was overwritten"] * (ran.returncode != 2 or (repo / ".claude/fractal-says.json").read_text(encoding="utf-8") != "{not json")
    (repo / ".claude/fractal-says.json").write_text(json.dumps({"src/": "the code; see src/a.py and src/deep/", "docs/note.md": "the note"}), encoding="utf-8")
    mixed = run({"src/a.py": "fine", "src/ghost.py": "not fine"})
    bad += ["a patch with one bad card wrote its good card (all or none)"] * (mixed.returncode != 2 or "src/a.py" in (kept() or {}) and kept()["src/a.py"] == "fine")
    edge = run({"docs/note.md": "n" * 200})
    bad += ["a text of exactly 200 characters was refused"] * (edge.returncode != 0)
    for words in ("reads and/or writes; the client/server split, 1/2 done", "the package's __init__.py is empty", "b.py holds x.", "see src/a.py."):
        plain = run({"docs/note.md": words})
        bad += [f"honest words were refused as a missing file: {words!r}: {plain.stderr.strip()[-80:]}"] * (plain.returncode != 0)
    run({"docs/note.md": "the note"})
    again = run({"src/": "the code, replaced"})
    bad += ["a second patch did not replace its card and keep the rest"] * (kept() != {"src/": "the code, replaced", "docs/note.md": "the note"})
    other = Path(tempfile.mkdtemp())                        # a repo with no .claude yet, the patch given as a file
    subprocess.run(["git", "init", "-q", str(other)], check=True)
    (other / "a.py").write_text("x = 1\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(other), "add", "."], check=True)
    (other / "p.json").write_text(json.dumps({"a.py": "the only file"}), encoding="utf-8")
    filed = subprocess.run([sys.executable, "-S", "-B", str(tool), "apply", str(other / "p.json"), "--repo", str(other)],
                           input="{}", capture_output=True, encoding="utf-8")
    bad += [f"a patch file into a repo with no .claude was not applied: {filed.stderr.strip()[-80:]!r}"] * (
        filed.returncode != 0 or not (other / ".claude/fractal-says.json").is_file())
    shown = subprocess.run([sys.executable, "-S", "-B", str(tool), "show", "--repo", str(repo)], capture_output=True, encoding="utf-8")
    bad += ["show did not list the kept cards"] * ("src/\tthe code, replaced" not in shown.stdout or again.returncode != 0)
    bad += ["show's last line has no line end"] * (not shown.stdout.endswith("\n"))
    run({"docs/note.md": "caf\u00e9 \u2192 note"})                # a console that cannot print it must not crash show
    narrow = subprocess.run([sys.executable, "-S", "-B", str(tool), "show", "--repo", str(repo)], capture_output=True,
                            env={**os.environ, "PYTHONIOENCODING": "ascii"})
    bad += ["show crashed on a console that cannot print the text"] * (narrow.returncode != 0 or "caf\u00e9".encode("utf-8") not in narrow.stdout)
    run({"docs/note.md": "the note"})
    lie = run({"src/a.py": 'the line is `src/a.py:1` says "never written"', "docs/note.md": "fine"})
    bad += ["a false claim was applied or not named"] * (lie.returncode != 2 or "does not say" not in lie.stderr
                                                         or "fine" in json.dumps(kept() or {}))
    truth = run({"docs/note.md": 'the file `docs/note.md:1` says "x = 1"'})
    bad += ["a true claim was refused"] * (truth.returncode != 0)
    sys.path.insert(0, str(settings_merge.find_piece("fractal.base")))
    import fractal  # noqa: E402
    bad += ["fractal.base's says did not read the patch"] * (fractal.says(repo).get("src/") != "the code, replaced")
    sys.path.insert(0, str(HERE))
    import card_patch  # noqa: E402
    try:
        tracked = card_patch.tracked_paths(G.parent)       # this repo's own file list, not made up
    except SystemExit:                                     # a copy of the piece outside a git repo: no real list here
        tracked = None
    if tracked:
        yes = card_patch.refusals({"README.md": "see loadout/kits/ and workshop/bench/benchGHM.py", "loadout/kits/find/": "the finders"}, tracked)
        no = card_patch.refusals({"README.md": "see loadout/kits/find/route/zzz-not-here.py"}, tracked)
        bad += [f"this repo's real files and folders were refused: {yes}"] * bool(yes)
        bad += ["a made-up file in this repo's folder was accepted"] * (len(no) != 1)
    bad += settings_merge.unmade_repo(Path(__file__))    # no repo, a flag or no folder: refused, nothing written
    for item in bad:
        print("  " + item)
    print("ROUTE CARD FAILED" if bad else "ROUTE CARD OK (all-or-none refusals, replace, and this repo's own file list)")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    if len(sys.argv) > 2:
        raise SystemExit(__doc__)
    print(install(settings_merge.repo_arg(sys.argv[1:], __doc__)))
