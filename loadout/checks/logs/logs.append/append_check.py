"""Check: an append-only file never lost a line. Exit 1 names each file and its first lost line.

    python -S -B .claude/hooks/append_check.py PATH...            run from the repo root by the gate
    Stop hook:  python -S -B .claude/hooks/append_check.py --hook [PATH...]
    python append_check.py --selftest

Every distinct line of the committed version (HEAD) must still be in the file on disk. New lines may go anywhere,
so a merge that keeps both sides passes, and so does removing an exact duplicate (GithubMaster's own history has
one: the merge of PR 94 dropped two repeated bench rows). An edited, dropped or overwritten line fails, and so does
deleting the file (until 2026-12-24 that passed). A path that is not in HEAD yet is skipped. The law comes from assay
(native.py, "never lost a line").

--hook needs no list: it looks at the text files that changed since the branch last met its remote (HEAD where there is
none) and judges those that say of themselves, in their first 8 lines, that they are append-only ("# Decisions
(append-only)", "Append-only: ...", "This log is append-only"), and any PATH named. Lost lines send the session back
once, naming the file and the first line. Silent when only lines were added, when the owner's last message asks for
something to be taken out, on a turn already sent back, and for a cut it has named before.
Cost of --hook: 0 bytes at start; two or three git calls at a Stop; one more turn only when a log lost lines.
"""

from __future__ import annotations

import hashlib
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
if not (HERE / "hookkit.py").is_file() and HERE.parent.name != ".claude":      # beside decides; in GithubMaster the kit's folder, after the standard library
    sys.path += [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402


STATE = "logs-append-told.json"       # the cuts already sent back, in the git folder: each once, whatever the session
LOGS = (".md", ".txt", ".jsonl", ".log", ".csv", ".tsv", ".rst")
# a file that says of itself that it is append-only, in its first lines: "# Decisions (append-only)", "Append-only: ...",
# "This log is append-only". A page about append-only logs does not.
SAYS_SO = re.compile(r"\(append[- ]only\b[^)]*\)|^[>*_\s<!-]*append[- ]only\W*(?:[:.;,\u2014-]|$)"
                     r"|\bthis (?:file|log|list|ledger|table|register|page)\b[^.]{0,40}\bappend[- ]only\b", re.I)
CUTS = re.compile(r"\b(?:remove|delete|cut|trim|drop|shorten|prune|archive|clear|empty|rewrite|move|rename|merge|get rid)\w*\b", re.I)


def lost(before: str, after: str) -> list:
    """Distinct lines of `before` that `after` no longer holds, in `before`'s order; an empty line says nothing."""
    kept = set(after.splitlines())
    return list(dict.fromkeys(line for line in before.splitlines() if line.strip() and line not in kept))


def main(argv: list) -> int:
    top, bad = Path.cwd(), []
    for name in argv:
        path = top / name
        before = kit.git(top, "show", f"HEAD:{name}")
        if not before:
            continue
        gone = lost(before, path.read_text(encoding="utf-8", errors="replace") if path.is_file() else "")
        if gone:
            bad.append(f"{name}: {'' if path.is_file() else 'the whole file is deleted, '}{len(gone)} line(s) gone, first {gone[0][:80]!r}")
    if bad:
        print("logs.append: append-only file lost lines: " + "; ".join(bad) + " ... put them back, only add.")
    return 1 if bad else 0


def base(top: Path) -> str:
    """What the logs are held against at a Stop: the commit this branch shares with its remote, so a cut that was
    committed and not pushed counts; HEAD where there is no remote branch."""
    branch = kit.git(top, "branch", "--show-current").strip()
    for ref in ("@{upstream}", f"refs/remotes/origin/{branch}" if branch else ""):
        shared = kit.git(top, "merge-base", "HEAD", ref).strip() if ref else ""
        if shared:
            return shared
    return "HEAD"


def owner_cut(ev: dict) -> bool:
    """The owner's last message asks for something to be taken out."""
    said = [(row.get("message") or {}).get("content") for row in kit.transcript(ev) if kit.person_row(row)][-1:]
    parts = [str(b.get("text") or "") for b in said[0] if isinstance(b, dict)] if said and isinstance(said[0], list) else [str(x) for x in said]
    return any(CUTS.search(kit.own_words(kit.from_person(part))) for part in parts)


def reply(ev: dict, listed: list) -> dict | None:
    if ev.get("hook_event_name") != "Stop" or ev.get("stop_hook_active"):
        return None
    top = kit.root(ev)
    found = []
    changed = [(since, name) for since in dict.fromkeys((base(top), "HEAD"))       # HEAD too: a log the remote has not seen yet
               for name in kit.git(top, "diff", "--name-only", "--no-renames", "--diff-filter=MD", "-z", since).split("\0")]
    for since, name in changed:
        if not name or not (name in listed or name.lower().endswith(LOGS)) or name in [f[0] for f in found]:
            continue
        before = kit.git(top, "show", f"{since}:{name}")
        if name not in listed and not any(SAYS_SO.search(line) for line in before.splitlines()[:8]):
            continue
        path = top / name
        gone = lost(before, path.read_text(encoding="utf-8", errors="replace") if path.is_file() else "")
        if gone:
            found.append((name, gone, path.is_file(), since))
    told = kit.load(top, STATE, [])
    new = [(name, gone, there, since) for name, gone, there, since in found if hashlib.sha1("\n".join([name, *gone]).encode()).hexdigest() not in told]
    if not new or owner_cut(ev):
        return None
    kit.save(top, STATE, (told + [hashlib.sha1("\n".join([name, *gone]).encode()).hexdigest() for name, gone, *_ in new])[-200:])
    what = "; ".join(f"{name} {'lost' if there else 'is deleted, with'} {len(gone)} line(s), first {gone[0].strip()[:80]!r}" for name, gone, there, _ in new[:3])
    return kit.block(f"[logs.append] An append-only file lost lines: {what}. Put them back and add below them "
                     f"(`git show {new[0][3][:12]}:{new[0][0]}` has the old text). If the owner asked for the cut, say so in one line and leave it.")


def hook_selftest() -> list:
    """The Stop hook on a log that says so itself, a file that only talks of such logs, and a listed one."""
    import json
    top, bad = kit.sandbox(), []
    rows = "\n- one\n- two\n- three\n"
    texts = {"decisions.md": "# Decisions (append-only)\n" + rows, "notes.md": "# Notes\n\nAppend-only: add below, never edit." + rows,
             "design.md": "# Append-only logs\n\nWhy our append-only log is fast." + rows, "plain.txt": "a\nb\nc\n", "log.py": "# append-only\nx = 1\ny = 2\n"}
    for name, text in texts.items():
        (top / name).write_text(text, encoding="utf-8")
    kit.git(top, "add", "-A")
    kit.git(top, "commit", "-q", "-m", "logs")
    talk = top / ".git" / "talk.jsonl"
    asks = lambda text: talk.write_text(json.dumps({"type": "user", "message": {"role": "user", "content": text}}) + "\n", encoding="utf-8")  # noqa: E731
    asks("tidy the decisions up")
    ev = {"hook_event_name": "Stop", "cwd": str(top), "session_id": "s1", "transcript_path": str(talk)}
    said = lambda paths=(), **more: str((reply({**ev, **more}, list(paths)) or {}).get("reason") or "")  # noqa: E731
    write = lambda name, text: (top / name).write_text(text, encoding="utf-8")  # noqa: E731
    bad += ["spoke on a clean tree"] * bool(said())
    write("decisions.md", texts["decisions.md"] + "- four\n")
    bad += ["spoke on an added line"] * bool(said())
    write("design.md", "# Append-only logs\n")
    write("log.py", "# append-only\n")
    write("plain.txt", "a\n")
    bad += [f"spoke of a file that is no log: {said()}"] * bool(said())
    bad += ["a listed file's lost line was not sent back"] * ("plain.txt" not in said(["plain.txt"]))
    write("decisions.md", "# Decisions (append-only)\n- three\n")
    bad += ["spoke on a turn already sent back"] * bool(said(stop_hook_active=True))
    asks("remove the first two decisions")
    bad += ["held back a cut the owner asked for"] * bool(said())
    asks("tidy the decisions up")
    first = said()
    bad += [f"a cut log was not sent back: {first!r}"] * ("decisions.md" not in first or "- one" not in first or "2 " not in first)
    bad += ["the same cut was sent back twice"] * bool(said() or said(session_id="s2"))
    (top / "notes.md").unlink()
    bad += ["a deleted log was not sent back"] * ("notes.md" not in said())
    kit.git(top, "checkout", "-q", "--", ".")
    kit.git(top, "branch", "-q", "upstream")
    kit.git(top, "branch", "-q", "--set-upstream-to=upstream")
    write("notes.md", "# Notes\n\nAppend-only: add below, never edit.\n- two\n")
    kit.git(top, "commit", "-q", "-am", "cut")
    bad += ["a cut that was committed and not pushed was not sent back"] * ("notes.md" not in said())
    write("new.md", "# New (append-only)\n- one\n- two\n")
    kit.git(top, "add", "-A")
    kit.git(top, "commit", "-q", "-m", "a log the remote has never seen")
    write("new.md", "# New (append-only)\n- two\n")
    bad += ["a cut in a log that is not pushed yet was not sent back"] * ("new.md" not in said())
    write("decisions.md", "# Decisions (append-only)\n- one\n")      # behind both the remote and HEAD
    both = said()
    bad += [f"a log behind both the remote and HEAD was not named once: {both!r}"] * (both.count("decisions.md lost") != 1)
    return bad


def selftest() -> int:
    import os
    top, home, bad = kit.sandbox(), Path.cwd(), []
    log = top / "log.txt"
    log.write_text("a\nb\nb\nc\n", encoding="utf-8")
    kit.git(top, "add", "log.txt")
    kit.git(top, "commit", "-q", "-m", "log")
    bad += ["lost a dropped line"] * (lost("a\nb\n", "a\n") != ["b"])
    bad += ["lost an appended file"] * bool(lost("a\nb\n", "a\nb\nc\n"))
    bad += ["refused a both-sides merge"] * bool(lost("a\nb\n", "a\nx\nb\ny\n"))
    bad += ["refused a dropped duplicate"] * bool(lost("b\nb\n", "b\n"))
    os.chdir(top)
    try:
        bad += ["clean file flagged"] * (main(["log.txt", "new.txt"]) != 0)
        log.write_text("a\nc\nd\n", encoding="utf-8")
        import contextlib, io
        said = io.StringIO()
        with contextlib.redirect_stdout(said):
            code = main(["log.txt"])
        bad += ["lost line passed"] * (code != 1)
        bad += ["lost line not named"] * ("log.txt" not in said.getvalue() or "append-only file lost lines" not in said.getvalue())
        log.write_text("a\nb\nb\nC\n", encoding="utf-8")
        bad += ["edited line passed"] * (main(["log.txt"]) != 1)
        log.write_text("z\na\nb\nb\nc\n", encoding="utf-8")
        bad += ["added line refused"] * (main(["log.txt"]) != 0)
        log.unlink()
        said = io.StringIO()
        with contextlib.redirect_stdout(said):
            code = main(["log.txt", "never-was.txt"])
        bad += [f"a deleted log passed: {said.getvalue()}"] * (code != 1 or "log.txt" not in said.getvalue() or "never-was" in said.getvalue())
        kit.git(top, "checkout", "-q", "--", "log.txt")
    finally:
        os.chdir(home)
    bad += hook_selftest()
    if (HERE / "install.py").is_file():     # the installer must leave the gate that runs this check
        import importlib.util
        spec = importlib.util.spec_from_file_location("inst", HERE / "install.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        mod.install(top, ["log.txt"])
        bad += ["install left no gate"] * (not (top / ".claude" / "hooks" / "check_gate.py").is_file())
        bad += ["install left no check script"] * (not (top / ".claude" / "hooks" / Path(__file__).name).is_file())
    return kit.report("LOGS.APPEND", bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--hook"]:
        kit.run(lambda ev: reply(ev, sys.argv[2:]))
    sys.exit(selftest() if sys.argv[1:2] == ["--selftest"] else main(sys.argv[1:]))
