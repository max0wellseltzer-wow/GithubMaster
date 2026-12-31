"""Stop and SessionStart hook: files that hooks write under .claude/ (logs, memories, state) are kept out of
`git status` with the clone's own ignore file, so they stop showing as untracked work.

    Stop and SessionStart hook:  python -S -B .claude/hooks/sweep_hookfiles.py
    python sweep_hookfiles.py keep PATH...       leave these files uncommitted on purpose: git status stops showing them
    python sweep_hookfiles.py unkeep PATH...     undo: they show again
    python sweep_hookfiles.py kept               the list
    python sweep_hookfiles.py --selftest

A hook that learns writes a file in the repo: error-atlas.jsonl, absent.jsonl, memory-reads.json. Untracked, it
shows in every `git status`, a session takes it for unfinished work, and a "commit everything" check sends the
session back for it (twice on 2026-11-30). This hook adds each such file to `.git/info/exclude`: git's ignore list
for this clone only, never committed, so no shared file changes and another clone decides for itself. Only files
directly in `.claude/` that git does not track, ending .json, .jsonl or .log, and named in KNOWN, matching
`*-state.json`, or listed in GHM_HOOKFILES (comma-separated names) are taken. A tracked file is never touched: a
team that commits its error atlas keeps committing it. Said once per file:
"[sweep.hookfiles] kept out of git status (local ignore, .git/info/exclude): ... Commit one on purpose with
`git add -f`."

Kept on purpose (`keep`): a session that leaves a file uncommitted on purpose (a cloud-only settings.json it judged
unsafe, a preset changed as a side effect; cards 2026-11-28_iWSfHQq3, 2026-11-30_wPJZPK8L) was sent back by every
Stop check, every turn. `keep PATH` lists the path in <git dir>/info/keep-uncommitted (this clone only, never
committed) and hides it from git itself, so every check that asks git respects it, the cloud's own Stop check
included: an untracked path goes into .git/info/exclude; a tracked one is unstaged (`git reset`) and marked
`git update-index --skip-worktree`, so `git diff`, `git status` and `git add -A` pass it by. The change stays on
disk. The hook re-applies the list at Stop and SessionStart (a file kept before it existed, or staged again), and
SessionStart says what is kept. savepoint.autosave never commits a kept path. `unkeep PATH` clears both.
Standard library only.
"""

from __future__ import annotations

import fnmatch
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
if not (HERE / "hookkit.py").is_file() and HERE.parent.name != ".claude":      # beside decides; in GithubMaster the kit's folder, after the standard library
    sys.path += [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

KNOWN = {"error-atlas.jsonl", "absent.jsonl", "memory-reads.json", "count-fit.json", "cache-lint.last.json",
         "prompts.log", "hookkit-errors.jsonl"}
MARK = "# sweep.hookfiles: written by hooks"


def hookfile(name: str) -> bool:
    extra = {n.strip() for n in (os.environ.get("GHM_HOOKFILES") or "").split(",") if n.strip()}
    return name.endswith((".json", ".jsonl", ".log")) and (
        name in KNOWN or name in extra or fnmatch.fnmatch(name, "*-state.json"))


def reply(ev: dict) -> dict | None:
    name = str(ev.get("hook_event_name") or "")
    if name not in ("Stop", "SessionStart"):
        return None
    top = kit.root(ev)
    exclude = kit.git_path(top, "info/exclude")      # in a linked worktree: the main clone's, the one git reads
    if exclude is None:
        return None
    keeping = apply_keep(top)
    found = []
    for line in kit.git(top, "status", "--porcelain", "-uall", "--", ".claude").splitlines():
        path = line[3:].strip().strip('"')
        if line.startswith("?? ") and path.count("/") == 1 and path.startswith(".claude/") and hookfile(path[8:]):
            found.append(path)
    text = exclude.read_text(encoding="utf-8") if exclude.is_file() else ""
    held = text.split("\n")[:-1] if text.endswith("\n") else text.split("\n") if text else []   # cut where git cuts:
    new = [f"/{p}" for p in found if f"/{p}" not in held]          # splitlines() also cuts at \x85, U+2028, \x0b...
    if new:
        head = [] if MARK in held else ([""] if held and held[-1].strip() else []) + [MARK]
        exclude.parent.mkdir(parents=True, exist_ok=True)
        with exclude.open("a", encoding="utf-8") as out:          # appended: the owner's lines are never rewritten
            out.write(("\n" if text and not text.endswith("\n") else "") + "\n".join(head + new) + "\n")
        held += head + new
    if name == "Stop":                 # Stop takes no context: the next SessionStart says what was kept out
        return None
    said = ("[sweep.hookfiles] left uncommitted on purpose (<git dir>/info/keep-uncommitted), hidden from git status: "
            + ", ".join(keeping) + ". `python .claude/hooks/sweep_hookfiles.py unkeep PATH` to commit one.") if keeping else ""
    mine = [p[1:] for p in held[held.index(MARK) + 1:] if p.startswith("/.claude/")] if MARK in held else []
    told = kit.load(top, "sweep-hookfiles.json").get("told", [])
    fresh = [p for p in mine if p not in told]
    if fresh:
        kit.save(top, "sweep-hookfiles.json", {"told": told + fresh})
        said = "\n".join(x for x in (said, "[sweep.hookfiles] kept out of git status (local ignore, .git/info/exclude): "
                                      + ", ".join(fresh) + ". Commit one on purpose with `git add -f`.") if x)
    return kit.context("SessionStart", said) if said else None


KEEP_MARK = "# sweep.hookfiles: kept uncommitted on purpose"


def rows(path: Path) -> list:
    """A file's lines cut where git cuts them, at \n only (splitlines() also cuts at \x85, U+2028, \x0b...)."""
    text = path.read_text(encoding="utf-8") if path.is_file() else ""
    return text.split("\n")[:-1] if text.endswith("\n") else text.split("\n") if text else []


def keep_file(top) -> Path:
    return kit.git_path(top, kit.KEEP_LIST)


def exclude_file(top) -> Path:
    return kit.git_path(top, "info/exclude")


def tracked(top, rel: str) -> bool:
    return kit.git(top, "ls-files", "--", rel).strip() != ""


def apply_keep(top) -> list:
    """Hide every kept path from git: untracked -> .git/info/exclude; tracked -> unstaged and skip-worktree."""
    paths = kit.kept(top)
    if not paths:
        return []
    ex = exclude_file(top)
    held = rows(ex)
    add = []
    for rel in paths:
        if tracked(top, rel):
            if kit.git(top, "diff", "--cached", "--name-only", "--", rel).strip():
                kit.git(top, "reset", "-q", "--", rel)
            kit.git(top, "update-index", "--skip-worktree", "--", rel)
        elif f"/{rel}" not in held:
            add.append(f"/{rel}")
    if add:
        head = [] if KEEP_MARK in held else ([""] if held and held[-1].strip() else []) + [KEEP_MARK]
        ex.parent.mkdir(parents=True, exist_ok=True)
        text = ex.read_text(encoding="utf-8") if ex.is_file() else ""
        with ex.open("a", encoding="utf-8") as out:                # appended: the owner's lines are never rewritten
            out.write(("\n" if text and not text.endswith("\n") else "") + "\n".join(head + add) + "\n")
    return paths


def rels(top, args: list) -> list:
    out = []
    for a in args:
        p = Path(a)
        try:
            full = (p if p.is_absolute() else Path.cwd() / p).resolve()
            out.append(full.relative_to(Path(top).resolve()).as_posix())
        except UnicodeEncodeError:          # a name the file system encoding cannot hold (an ASCII locale): plain strings
            here = os.path.relpath(os.path.normpath(os.path.join(os.getcwd(), a)), str(top)).replace(os.sep, "/")
            out.append(a.replace(os.sep, "/").lstrip("/") if here.startswith("../") else here)
        except ValueError:                  # outside the checkout: taken as a path in it, as written
            out.append(a.replace(os.sep, "/").lstrip("/"))
    return out


def keep(top, args: list) -> list:
    have = kit.kept(top)
    new = [r for r in rels(top, args) if r not in have]
    if new:
        f = keep_file(top)
        f.parent.mkdir(parents=True, exist_ok=True)
        old = f.read_text(encoding="utf-8") if f.is_file() else "# left uncommitted on purpose (sweep.hookfiles keep)\n"
        f.write_text(old + ("" if old.endswith("\n") else "\n") + "\n".join(new) + "\n", encoding="utf-8")
    return apply_keep(top)


def unkeep(top, args: list) -> list:
    drop = set(rels(top, args))
    f = keep_file(top)
    if f.is_file():
        lines = rows(f)
        f.write_text("\n".join(x for x in lines if x.split("#")[0].strip().lstrip("/") not in drop) + "\n",
                     encoding="utf-8")
    ex = exclude_file(top)
    if ex.is_file():
        lines = rows(ex)                                           # only the unkept lines go; the rest stay byte for byte
        ex.write_text("\n".join(x for x in lines if x.lstrip("/") not in drop) + "\n", encoding="utf-8")
    for rel in drop:
        if tracked(top, rel):
            kit.git(top, "update-index", "--no-skip-worktree", "--", rel)
    return kit.kept(top)


def cli(args: list) -> int:
    top = kit.root({})
    if not kit.git(top, "rev-parse", "--absolute-git-dir").strip():
        print("sweep.hookfiles: not in a git checkout")
        return 1
    verb, rest = args[0], args[1:]
    if verb in ("keep", "unkeep") and not rest:
        print(f"usage: sweep_hookfiles.py {verb} PATH...")
        return 2
    now = keep(top, rest) if verb == "keep" else unkeep(top, rest) if verb == "unkeep" else kit.kept(top)
    print("kept uncommitted on purpose: " + (", ".join(now) if now else "nothing"))
    return 0


def selftest() -> int:
    top = kit.sandbox()
    (top / ".claude").mkdir()
    for name in ("error-atlas.jsonl", "goal-state.json", "notes.json", "prompts.log", "extra.log"):
        (top / ".claude" / name).write_text("{}\n", encoding="utf-8")
    (top / ".claude" / "settings.json").write_text("{}\n", encoding="utf-8")
    (top / ".claude" / "absent.jsonl").write_text("{}\n", encoding="utf-8")
    kit.git(top, "add", ".claude/settings.json", ".claude/absent.jsonl")
    kit.git(top, "commit", "-q", "--no-verify", "-m", "tracked")
    (top / ".claude" / "absent.jsonl").write_text("{}\n{}\n", encoding="utf-8")       # tracked and changed
    (top / ".claude" / "sub").mkdir()
    (top / ".claude" / "sub" / "error-atlas.jsonl").write_text("{}\n", encoding="utf-8")
    (top / "error-atlas.jsonl").write_text("{}\n", encoding="utf-8")
    ev = lambda name: {"hook_event_name": name, "cwd": str(top)}                       # noqa: E731
    bad = ["another event than Stop or SessionStart was acted on"] * (
        reply(ev("PreToolUse")) is not None or ".claude/error-atlas.jsonl" not in kit.git(top, "status", "--porcelain", "-uall"))
    bad += ["Stop said something (it cannot give context)"] * (reply(ev("Stop")) is not None)
    status = kit.git(top, "status", "--porcelain", "-uall")
    for gone in (".claude/error-atlas.jsonl", ".claude/goal-state.json", ".claude/prompts.log"):
        bad += [f"{gone} still shows in git status"] * (gone in status)
    for kept in (".claude/notes.json", ".claude/extra.log", ".claude/sub/error-atlas.jsonl", "error-atlas.jsonl"):
        bad += [f"{kept} was hidden, though no hook is known to write it there"] * (kept not in status)
    bad += ["a tracked file's change was hidden"] * (".claude/absent.jsonl" not in status)
    said = reply(ev("SessionStart"))
    bad += ["the next start did not say what was kept out"] * ("error-atlas.jsonl" not in str(said)
                                                                or "git add -f" not in str(said))
    bad += ["the same files were told twice"] * (reply(ev("SessionStart")) is not None)
    os.environ["GHM_HOOKFILES"] = "extra.log"
    said = reply(ev("SessionStart"))
    os.environ.pop("GHM_HOOKFILES")
    bad += ["a name in GHM_HOOKFILES was not kept out"] * ("extra.log" not in str(said))
    exclude = (top / ".git" / "info" / "exclude").read_text(encoding="utf-8")
    lines = [x for x in exclude.splitlines() if x.strip()]
    bad += ["the exclude file holds a line twice"] * (len(lines) != len(set(lines)))
    bad += ["the exclude file has no mark"] * (exclude.count(MARK) != 1)
    bad += ["a file was committed or the index changed"] * (kit.git(top, "diff", "--cached", "--name-only") != "")
    bad += keeplist_selftest()
    bad += worktree_selftest()
    bad += cli_selftest()
    for cut in ("\N{LINE SEPARATOR}", "\N{PARAGRAPH SEPARATOR}", "\x85", "\x0b", "\x0c", "\x1c", "\x1d", "\x1e"):   # legal in a name; git cuts only at \n
        (top / ".git" / "info" / "exclude").write_text(f"/sub{cut}dir/x\n", encoding="utf-8")
        reply(ev("Stop"))
        rows = (top / ".git" / "info" / "exclude").read_text(encoding="utf-8").split("\n")
        bad += [f"an owner's exclude line with {cut!r} was rewritten cut: {rows[:2]}"] * (rows[0] != f"/sub{cut}dir/x" or "/sub" in rows)
    return kit.report("SWEEP HOOKFILES", bad)


def worktree_selftest() -> list:
    """In a linked worktree (where GithubMaster's sessions work) git reads exclude from the main clone's .git/info/:
    before 2026-12-18 both the sweep and `keep` wrote to the worktree's own git folder and hid nothing."""
    main = kit.sandbox()
    wt = main.parent / (main.name + "-wt")
    kit.git(main, "worktree", "add", "-q", str(wt), "-b", "side")
    (wt / ".claude").mkdir()
    (wt / ".claude" / "error-atlas.jsonl").write_text("{}\n", encoding="utf-8")
    (wt / "scratch.txt").write_text("x\n", encoding="utf-8")
    keep(wt, [str(wt / "scratch.txt")])
    reply({"hook_event_name": "Stop", "cwd": str(wt)})
    status = kit.git(wt, "status", "--porcelain", "-uall")
    return ([f"in a worktree, {p} still shows" for p in ("scratch.txt", ".claude/error-atlas.jsonl") if p in status]
            + ["in a worktree, kept() does not see what keep wrote"] * ("scratch.txt" not in kit.kept(wt)))


def cli_selftest() -> list:
    """keep, kept and unkeep as a person types them, and an owner's exclude file that does not end in a newline."""
    import contextlib
    import io

    top = kit.sandbox()
    (top / "mine.txt").write_text("m\n", encoding="utf-8")
    ex = top / ".git" / "info" / "exclude"
    ex.write_text(f"{KEEP_MARK}\n/own", encoding="utf-8")            # marked before, then edited by hand
    here, home = Path.cwd(), os.environ.get("CLAUDE_PROJECT_DIR")
    os.chdir(top)
    os.environ["CLAUDE_PROJECT_DIR"] = str(top)

    def typed(*args):
        said = io.StringIO()
        with contextlib.redirect_stdout(said):
            code = cli(list(args))
        return code, said.getvalue()

    try:
        first = typed("keep", "mine.txt")
        after = rows(ex)
        listed, undone = typed("kept"), typed("unkeep", "mine.txt")
        usage = typed("keep")
    finally:
        os.chdir(here)
        os.environ.pop("CLAUDE_PROJECT_DIR") if home is None else os.environ.update(CLAUDE_PROJECT_DIR=home)
    return (["`keep` did not keep the file"] * (first[0] != 0 or "mine.txt" not in first[1])
            + ["`kept` did not list it"] * ("mine.txt" not in listed[1])
            + ["`unkeep` did not let it go"] * ("nothing" not in undone[1])
            + ["`keep` with no path did not say how to use it"] * (usage[0] != 2)
            + [f"the owner's last exclude line was glued to the new one: {after}"] * ("/own" not in after or "/mine.txt" not in after))


def keeplist_selftest() -> list:
    top = kit.sandbox()
    (top / "settings.json").write_text("{}\n", encoding="utf-8")
    (top / "other.txt").write_text("x\n", encoding="utf-8")
    kit.git(top, "add", "settings.json", "other.txt")
    kit.git(top, "commit", "-q", "--no-verify", "-m", "tracked")
    (top / "settings.json").write_text('{"cloud": 1}\n', encoding="utf-8")       # tracked, changed and staged
    kit.git(top, "add", "settings.json")
    (top / "other.txt").write_text("y\n", encoding="utf-8")                      # tracked, changed, not kept
    (top / "preset.txt").write_text("p\n", encoding="utf-8")                     # untracked
    here = Path.cwd()
    os.chdir(top)
    try:
        keep(top, ["settings.json", str(top / "preset.txt"), "later.txt"])
    finally:
        os.chdir(here)
    status = kit.git(top, "status", "--porcelain", "-uall")
    bad = [f"kept {p} still shows in git status" for p in ("settings.json", "preset.txt") if p in status]
    bad += ["a file not kept was hidden"] * ("other.txt" not in status)
    bad += ["the kept change was lost from disk"] * ("cloud" not in (top / "settings.json").read_text(encoding="utf-8"))
    bad += ["git add -A staged a kept file"] * ("settings.json" in (kit.git(top, "add", "-A") + kit.git(
        top, "diff", "--cached", "--name-only")))
    kit.git(top, "reset", "-q")
    (top / "later.txt").write_text("l\n", encoding="utf-8")                      # kept before it existed
    reply({"hook_event_name": "Stop", "cwd": str(top)})
    bad += ["a path kept before it existed shows after Stop"] * ("later.txt" in kit.git(top, "status", "--porcelain"))
    said = str(reply({"hook_event_name": "SessionStart", "cwd": str(top)}))
    bad += ["SessionStart did not say what is kept"] * ("settings.json" not in said or "unkeep" not in said)
    odd = "a\N{LINE SEPARATOR}b.txt"                                           # legal in a name; git cuts only at \n
    ex = top / ".git" / "info" / "exclude"                                     # no file made: a bench may run with an
    ex.write_text(ex.read_text(encoding="utf-8") + "/own\x85er\n", encoding="utf-8")   # ASCII file system encoding
    keep(top, [odd])
    bad += ["kept() cut a name holding U+2028"] * (odd not in kit.kept(top))
    bad += ["a kept name holding U+2028 went into the exclude file cut"] * (f"/{odd}" not in rows(ex))
    bad += ["an owner's exclude line holding \\x85 was cut"] * ("/own\x85er" not in rows(ex))
    unkeep(top, [odd])
    bad += ["unkeep cut an owner's exclude line"] * ("/own\x85er" not in rows(ex))
    unkeep(top, ["settings.json", "preset.txt"])
    status = kit.git(top, "status", "--porcelain", "-uall")
    bad += [f"unkept {p} does not show again" for p in ("settings.json", "preset.txt") if p not in status]
    bad += ["unkeep dropped a path it was not given"] * (kit.kept(top) != ["later.txt"])
    return bad


if __name__ == "__main__":
    verb = sys.argv[1:2]
    if verb == ["--selftest"]:
        sys.exit(selftest())
    sys.exit(cli(sys.argv[1:])) if verb and verb[0] in ("keep", "unkeep", "kept") else kit.run(reply)
