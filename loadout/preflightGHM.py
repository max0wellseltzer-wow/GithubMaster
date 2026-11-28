"""preflightGHM: ask the guards about files and names before anything is written.

    python -B <GithubMaster>/loadout/preflightGHM.py <file> [<file> ...] [--name <name> ...]

A refusal costs a turn, and a block of new files that fails the gate costs up to eight. Each answer below is
the guard's own: this file imports dupes_guard, guard (the layout), island_check and dupes_check and asks
them. It holds no rule of its own, writes nothing, and changes nothing. Run it from the checkout the files
will be in (a worktree), since the layout refuses every file of the main folder.

    <file>   a path in this repo, then what is planned for it, each part after a comma:
                 loadout/kits/memo/memo.base/memory.py,lines=200,defs=recall_note+main
                 loadout/kits/memo/memo.base/install.py,lines=60,uses=settings_merge+memory.py
             lines=N    how long it will be. A planned file with no lines= is left out of the island
                        question, and that is said: under MIN_ISLAND lines nothing is an island
             defs=a+b   functions and classes it will define
             uses=a+b   what it will import or name: a module, a name of two words or more, or a file
                        name such as memory.py
             draft=F    a draft of it somewhere outside the repo: then lines, defs and uses are read from
                        the draft, and its function bodies are compared with every one in the repo
             A file that is already there is read as it is; defs= then are names about to be added to it.
    --name   names with no file yet: free, exists (in which file), version of, or reorder of

    layout     may a new file be there (the layout guard's answer to a Write)
    name       the file's name, its folder's name and each of defs (the dupes guard's answer to a Write)
    clone      draft only: a function body the repo already has (dupes_check's fingerprints)
    island     would the files given, with the new files git already sees, fail island_check --strict
    selftest   a .py under loadout/ must define selftest() and take --selftest: the bench runs it at every gate

Exit 1 when an answer is NO. What it cannot say, stated: a planned file is only as true as its uses= and
defs=; and no guard here knows whether new code with new names does a job existing code already does.
"""

from __future__ import annotations

import contextlib
import io
import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE / "guards/dupes/dupes.graph"), str(HERE / "guards/layout"),
                str(HERE / "checks/rebuild/rebuild.island"), str(HERE / "checks/dupes/dupes.clones")]
import dupes_check  # noqa: E402
import dupes_guard  # noqa: E402
import guard as layout  # noqa: E402
import island_check  # noqa: E402

PROBE = "loadout/zzpreflight.py"      # where a --name is tried: a file that is not there, with a name no file is a version of


def bind(root: Path) -> None:
    """Every guard judges the checkout `root`, whatever checkout this file lies in."""
    dupes_guard.ROOT = layout.ROOT = Path(root).resolve()


def parts(spec: str) -> dict:
    """One <file> argument as {path, lines, defs, uses, text, planned}. `text` is what the guards are shown."""
    rel, *rest = spec.split(",")
    given = dict(item.split("=", 1) for item in rest if "=" in item)
    path = Path(rel) if Path(rel).is_absolute() else dupes_guard.ROOT / rel
    out = {"path": path.resolve(), "defs": [name for name in given.get("defs", "").split("+") if name],
           "uses": [name for name in given.get("uses", "").split("+") if name], "planned": False}
    out["rel"] = out["path"].relative_to(dupes_guard.ROOT).as_posix()
    added = "".join(f"def {name}():\n    pass\n" for name in out["defs"])
    if "draft" in given:
        out["text"] = dupes_guard.read(Path(given["draft"]))
    elif out["path"].is_file():
        out["text"] = dupes_guard.read(out["path"]) + added
    else:
        size = int(given.get("lines") or 0)
        words = [name for name in out["uses"] if name.isidentifier()]
        head = (f"import {', '.join(words)}\n" if words else "") + f"'{' '.join(out['uses'])}'\n" + added
        out["text"] = head + "pass\n" * max(0, size - head.count("\n"))
        out["planned"], out["sized"] = True, "lines" in given
    return out


def quiet(call, *args, **more) -> tuple:
    """(what `call` returned, what it printed, what it said on stderr)."""
    with contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()) as err:
        code = call(*args, **more)
    return code, out.getvalue().strip(), err.getvalue().strip()


def placed(file: dict) -> str:
    """The layout guard's refusal of a Write to this path, or ''."""
    said = quiet(layout.guard_edit, "Write", {"file_path": str(file["path"]), "content": file["text"]}, file["path"],
                 file["rel"], copy=(layout.ROOT / ".git").is_file())[1]
    try:
        return json.loads(said)["hookSpecificOutput"]["permissionDecisionReason"] if said else ""
    except (ValueError, KeyError, TypeError):
        return said


def twin(path: Path, text: str, adding: bool = False) -> tuple[str, str]:
    """(the dupes guard's refusal of this write, the existing files it points a new file at). Its line for the
    owner's ledger is not written: nothing was refused, a question was asked."""
    keep, dupes_guard.tell_max = dupes_guard.tell_max, lambda text: None
    try:
        event = {"tool_name": "Edit", "tool_input": {"file_path": str(path), "new_string": text}} if adding else \
            {"tool_name": "Write", "tool_input": {"file_path": str(path), "content": text}}
        _, hint, refusal = quiet(dupes_guard.before_write, event)
    finally:
        dupes_guard.tell_max = keep
    refusal = refusal.replace("REFUSED (dupes.graph): ", "").split(". Use it")[0]
    try:
        hint = json.loads(hint)["hookSpecificOutput"]["additionalContext"].split("share its words: ")[-1].split(". If one")[0]
    except (ValueError, KeyError, TypeError):
        hint = ""
    return refusal, hint


def kind(refusal: str) -> str:
    """The guard's refusal, as the one of the things it can be."""
    return "twin file" if ": this file" in refusal else "twin folder" if ": this folder" in refusal else \
        "reorder of" if "the same words as" in refusal else "version of" if "`: `" in refusal else "exists"


def copied(file: dict) -> list[str]:
    """Functions of a draft whose body the repo already has under any name."""
    mine = dupes_check.bodies(file["text"])
    found = []
    for path in dupes_guard.live() if mine else []:
        rel = path.relative_to(dupes_guard.ROOT).as_posix()
        if path.suffix == ".py" and rel != file["rel"]:
            theirs = {mark: name for name, mark in dupes_check.bodies(dupes_guard.read(path)).items()}
            found += [f"{name} = {theirs[mark]} ({rel})" for name, mark in mine.items() if mark in theirs]
    return found


def alone(files: list) -> list:
    """island_check's islands, were the files given written as planned beside what git already sees as new."""
    texts = {file["rel"]: file["text"] for file in files}
    status, read = island_check.status, dupes_guard.read
    new = {rel for rel in texts if Path(rel).suffix in dupes_guard.CODE and subprocess.run(
        ["git", "ls-files", "--error-unmatch", rel], cwd=dupes_guard.ROOT, capture_output=True).returncode != 0}

    def seen() -> tuple:
        was_new, changed = status()
        return was_new | new, changed | (set(texts) - new)

    def text(path: Path) -> str:
        try:
            rel = Path(path).relative_to(dupes_guard.ROOT).as_posix()
        except ValueError:
            return read(path)
        return texts[rel] if rel in texts else read(path)

    island_check.status, dupes_guard.read = seen, text
    try:
        return island_check.islands()
    finally:
        island_check.status, dupes_guard.read = status, read


def answers(specs: list, names: list) -> list[tuple]:
    """(ok / NO / note, which question, what about, the answer) for every file and name asked."""
    out, files = [], [parts(spec) for spec in specs]
    for file in files:
        rel, there = file["rel"], file["path"].is_file()
        refusal = placed(file)
        out.append(("NO" if refusal else "ok", "layout", rel, refusal))
        refusal, hint = twin(file["path"], file["text"], adding=there and bool(file["defs"]))
        out.append(("NO", "name", rel, f"{kind(refusal)}: {refusal}") if refusal else ("ok", "name", rel, ""))
        if hint:
            out.append(("note", "name", rel, "existing files share its words, read them first: " + hint))
        if not there and not file["planned"]:
            out += [("NO", "clone", rel, same) for same in copied(file)] or [("ok", "clone", rel, "")]
        if rel.startswith("loadout/") and rel.endswith(".py"):
            has = "def selftest(" in file["text"] and (file["planned"] or "--selftest" in file["text"])
            out.append(("ok", "selftest", rel, "") if has else (
                "note" if file["planned"] else "NO", "selftest", rel, "must define selftest() and take --selftest"))
    for name in names:
        refusal = twin(dupes_guard.ROOT / PROBE, f"def {name}():\n    pass\n")[0]
        out.append(("NO", "name", name, f"{kind(refusal)}: {refusal}") if refusal else ("ok", "name", name, "free"))
    unsized = [file["rel"] for file in files if file["planned"] and not file["sized"]]
    files = [file for file in files if file["rel"] not in unsized]
    if unsized:
        out.append(("note", "island", ", ".join(unsized), "not asked: no lines= given"))
    if files:
        found = alone(files)
        out += [("NO", "island", ", ".join(block), f"{size} lines that use nothing this repo had and that nothing here uses: "
                 "import existing code, or have a file of the block name the others") for size, block in found] \
            or [("ok", "island", f"{len(files)} file(s)", "")]
    return out


def report(rows: list) -> int:
    for verdict, what, about, said in rows:
        print(f"{verdict:5}{what:9}{about}" + (": " + said if said else ""))
    bad = sum(1 for row in rows if row[0] == "NO")
    print(f"PREFLIGHT {'NO' if bad else 'OK'} ({len(rows)} answers" + (f", {bad} NO)" if bad else ")"))
    return 1 if bad else 0


def selftest() -> int:
    import tempfile
    keep = dupes_guard.ROOT, layout.ROOT, layout.MASTER
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        root = Path(tmp).resolve() / "repo"      # the draft lies beside it, inside tmp, so nothing is left behind
        bind(root)
        layout.MASTER = True
        filler = "".join(f"    total_{i} = value + {i}\n" for i in range(170))
        (root / "loadout/kits/price/price.base").mkdir(parents=True)
        (root / "loadout/settings_merge.py").write_text(
            "def guard_edit(value):\n" + filler * 2 + "    return value\n\ndef selftest():\n    return 0  # --selftest\n", encoding="utf-8")
        (root / "loadout/kits/price/price.base/list.txt").write_text("x\n", encoding="utf-8")
        for args in (["init", "-q"], ["add", "."], ["-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "x"]):
            subprocess.run(["git", *args], cwd=root, capture_output=True)
        draft = root.parent / "draft.py"
        draft.write_text("def other_name(item):\n" + filler.replace("value", "item") * 2 + "    return item\n", encoding="utf-8")
        piece = "loadout/kits/memo/memo.base/"

        def got(specs=(), names=()) -> set:
            return {(verdict, what, about) for verdict, what, about, _ in answers(list(specs), list(names))}

        def said(specs=(), names=()) -> str:
            return " | ".join(row[3] for row in answers(list(specs), list(names)))

        main_folder = got([piece + "memory.py,lines=200"])
        subprocess.run(["git", "worktree", "add", "-q", str(root / "tree"), "-b", "tree"], cwd=root, capture_output=True)
        bind(root / "tree")
        pair = got([piece + "memory.py,lines=200,defs=recall+selftest", piece + "install.py,lines=40,uses=settings_merge+memory.py"])
        cases = [
            ("a file in the main folder is the layout's NO", ("NO", "layout", piece + "memory.py") in main_folder, True),
            ("a planned hook and the install.py that names it: every answer ok",
             {row[0] for row in pair} - {"note"}, {"ok"}),
            ("the hook alone, one-word stem, 200 lines: an island",
             ("NO", "island", piece + "memory.py") in got([piece + "memory.py,lines=200,defs=selftest"]), True),
            ("the same at 100 lines is too small to be one",
             ("ok", "island", "1 file(s)") in got([piece + "memory.py,lines=100,defs=selftest"]), True),
            ("no lines=: the island question is not asked, and that is said",
             {row for row in got([piece + "memory.py"]) if row[1] == "island"}, {("note", "island", piece + "memory.py")}),
            ("a page beside a piece: new files may go anywhere in GithubMaster", ("ok", "layout", piece + "README.md") in got([piece + "README.md"]), True),
            ("a version of an existing file", said(["loadout/kits/memo/settings_merge_v2.py,lines=5"]).count("twin file:"), 1),
            ("an existing file's words reordered", said(["loadout/kits/memo/merge_settings.py,lines=5"]).count("twin file:"), 1),
            ("a folder that is a version of the one beside it", said(["loadout/kits/price-new/a/install.py,lines=5"]).count("twin folder:"), 1),
            ("a planned def that exists elsewhere", "exists: `guard_edit`" in said([piece + "memory.py,lines=5,defs=guard_edit"]), True),
            ("--name: free, exists, version of, reorder of",
             [row[3].split(":")[0] for row in answers([], ["write_report", "guard_edit", "guard_edit2", "edit_guard", "load"])],
             ["free", "exists", "version of", "reorder of", "free"]),
            ("a new .py under loadout with no selftest planned is a note",
             ("note", "selftest", piece + "memory.py") in got([piece + "memory.py,lines=5"]), True),
            ("a draft with a body the repo has is a clone, and its missing selftest a NO",
             {("NO", "clone", piece + "memory.py"), ("NO", "selftest", piece + "memory.py")}
             <= got([piece + f"memory.py,draft={draft}"]), True),
            ("nothing was written", [dupes_guard.home() and (dupes_guard.home() / "notice-ledger.jsonl").exists(),
                                     (root / "tree" / piece).exists()], [False, False]),
        ]
        problems = [f"{label}: wanted {want!r}, got {have!r}" for label, have, want in cases if have != want]
    dupes_guard.ROOT, layout.ROOT, layout.MASTER = keep
    for line in problems:
        print("  " + line, file=sys.stderr)
    print("PREFLIGHT " + ("FAILED" if problems else f"OK ({len(cases)} cases)"))
    return 1 if problems else 0


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    if "--selftest" in sys.argv:
        return selftest()
    args = sys.argv[1:]
    cut = args.index("--name") if "--name" in args else len(args)
    specs, names = args[:cut], args[cut + 1:]
    if not specs and not names or any(arg.startswith("--") for arg in specs + names):
        print(__doc__.split("\n\n")[1].strip() + "\n(the whole of it: the top of " + Path(__file__).name + ")")
        return 2
    top = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True).stdout.strip()
    if top and (Path(top) / "loadout").is_dir():
        bind(Path(top))
    outside = [spec.split(",")[0] for spec in specs if not Path(os.path.abspath(dupes_guard.ROOT / spec.split(",")[0])).is_relative_to(dupes_guard.ROOT)]
    if outside:
        print(f"NO   not in this checkout ({dupes_guard.ROOT.as_posix()}): {', '.join(outside)}")
        return 2
    return report(answers(specs, names))


if __name__ == "__main__":
    sys.exit(main())
