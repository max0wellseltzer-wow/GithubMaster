"""A wipe the owner asked for by name goes through; any other wipe is still put to them, with what would be lost.

    UserPromptSubmit and PreToolUse (Bash|PowerShell|Monitor) hook:  python -S -B .claude/hooks/cut_named.py
    python cut_named.py --selftest

cut.ask asks git what a wipe would lose and asks the owner every time, also when they have just typed "discard my
changes to app.py". A guard that reads only the prompt lets "clean up the imports" permit `git reset --hard`.
This one needs both: git lists the files that would be lost, and the owner's last prompt has to cover every one.

A file is covered when a sentence of that prompt, opening with the verb (only words such as "please" or "ok" before it):
    tells to discard, revert, restore, reset, undo or throw away, and names it ("revert app.py and b.py"), or names
    a folder holding it with its slash ("discard build/"); delete, remove, drop, wipe and erase count for an
    untracked file by name, and for a tracked one only as "... changes in app.py";
    or speaks of all of it ("discard all my local changes", "throw away everything uncommitted"): tracked changes
    only, unless the sentence also says untracked.
Never covered: a sentence with a question mark, a condition or a "don't", "keep", "except", "but"; a file some such
sentence names; quoted or fenced text; a file that was not yet changed when the prompt was typed; ignored files; a
wipe that is not the whole command (`a && git reset --hard`); a reset to another commit; a folder below the
checkout's top; `rm`, `stash drop` and `branch -D`. All of those go to cut.ask as before.

It wraps cut.ask: install.py puts both files in .claude/hooks/ and wires this one in cut_ask.py's place, so the big
cuts, weak tests and the rest are judged as ever. Should cut.ask be installed again beside it, its question comes
back for named wipes too: the failure is on the side of asking.

Half from GithubMaster's cut.ask (ask git what is lost), half from the user-consent check in Qwen Code's
destructive-commands.ts (Apache-2.0; the idea, none of its code). Not seen: consent given in an earlier prompt, in
words the tables below lack, or by a pronoun ("discard them"): each of those is asked, never let through.
"""

from __future__ import annotations

import re
import shlex
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
if not (HERE / "cut_ask.py").is_file():         # in GithubMaster the guard lies in its own folder; its import finds hookkit
    sys.path.append(str(HERE.parent / "cut.ask"))
import cut_ask  # noqa: E402
kit = cut_ask.kit

STATE = "cut-named.json"
SESSIONS = 20
STRONG = r"discard|revert|restore|reset|undo|throw away|throw out|get rid of|blow away"
WEAK = r"delete|remove|drop|wipe|erase|nuke"                    # also how one speaks of editing code
VERB = re.compile(rf"\b(?:({STRONG})|({WEAK}))\b")
HOLD = re.compile(r"\?|\b(?:not|no|never|without|keep|except|but|unless|if|until|before|after|how|why|whether|should|would|"
                  r"leave|save|stash|commit|later)\b|n't\b|\b(?:dont|cant|wont)\b")
FILLER = set("the my all our your these those this that local uncommitted unstaged staged untracked old temporary temp "
             "scratch changes change edits edit work in to of from on i made did and also file files folder directory "
             "just please both".split())
CHANGES = {"changes", "change", "edits", "edit", "work"}
EVERY = re.compile(rf"\b(?:{STRONG}|{WEAK})\s+(?:(?:all|every|everything)\b(?:\s+(?:of|the|my|these|those|our|local|"
                   r"uncommitted|unstaged|staged|untracked|and))*\s+(?:changes|edits|work)\b(?!\s+(?:in|to|of|from|on)\b)"
                   r"|everything\s+(?:uncommitted|unstaged|local)\b"
                   r"|(?:my|the|these)\s+(?:local|uncommitted|unstaged)\s+(?:changes|edits|work)\b(?!\s+(?:in|to|of|from|on)\b))")
LEAD = set("please pls just now then and also ok okay yes so first go ahead can could you i want need to let's lets".split())
SHELLISH = re.compile(r"[;&|<>`$(){}*?\[\]\\\n]")


def sentences(prompt: str) -> list:
    """The owner's own sentences, lower case: fenced blocks, quoted lines and quoted strings are someone's words, not orders."""
    said = re.sub(r"```.*?(?:```|\Z)|^\s*>.*$|\"[^\"\n]*\"|“[^”]*”", " . ", prompt, flags=re.S | re.M)
    return [s.strip() for s in re.split(r"(?<=[.!?;])\s+|\n+", said.lower().replace("’", "'")) if s.strip()]


def tokens(sentence: str) -> list:
    return [t for t in (w.strip("`'.,:;!()") for w in re.split(r"[\s,]+", sentence)) if t]


def names(path: str, everyone: list) -> set:
    """The ways a sentence can name `path`: itself, its bare name when no other changed file has it, a folder with its slash."""
    low, bare = path.lower(), path.rsplit("/", 1)[-1].lower()
    parts = low.split("/")[:-1]
    folders = {"/".join(parts[:i + 1]) + "/" for i in range(len(parts))}
    unique = sum(p.rsplit("/", 1)[-1].lower() == bare for p in everyone) == 1
    return {low, "./" + low} | folders | ({bare} if unique else set())


def ordered(sentence: str, known: set) -> dict:
    """{name: (verb was strong, the word "changes" or "edits" was passed)} for the names that follow a verb, with only
    filler and other names between."""
    got, words = {}, tokens(sentence)
    for i in range(len(words)):
        found = next((m for n in (3, 2, 1) if (m := VERB.fullmatch(" ".join(words[i:i + n])))), None)
        if not found or not all(w in LEAD for w in words[:i]):
            continue
        changes = False
        for word in words[i + len(found.group(0).split()):]:
            if word in known:
                got[word] = (bool(found.group(1)), changes)
            elif word in FILLER:
                changes = changes or word in CHANGES
            else:
                break
    return got


def uncovered(prompt: str, lost: dict, everyone: list) -> list:
    """The paths of `lost` ({path: is untracked}) that the owner's words do not cover."""
    said = sentences(prompt)
    free = [s for s in said if not HOLD.search(s)]
    held = {w for s in said if HOLD.search(s) for w in tokens(s)}
    known = {n for p in lost for n in names(p, everyone)}          # "revert a.py and b.py": one verb, both names
    out = []
    for path, untracked in lost.items():
        mine = names(path, everyone)
        if mine & held:
            out.append(path)
            continue
        named = any(name in mine and (strong or untracked or changes)
                    for s in free for name, (strong, changes) in ordered(s, known).items())
        blanket = any((m := EVERY.search(s)) and all(w in LEAD for w in tokens(s[:m.start()])) and (not untracked or "untracked" in s)
                      for s in free)
        if not (named or blanket):
            out.append(path)
    return out


def listed(top: Path, *args: str) -> list:
    return [p for p in kit.git(top, *args).split("\0") if p]


def dirty(top: Path) -> list:
    return sorted(set(listed(top, "diff", "HEAD", "--name-only", "--no-renames", "-z")
                      + listed(top, "ls-files", "--others", "--exclude-standard", "-z")))


def losses(line: str, top: Path) -> dict:
    """{path: is untracked} that the command would lose; {} when it is not one plain git wipe this can account for."""
    if len(line) > 2000 or not line.lstrip().startswith("git ") or SHELLISH.search(line):    # shlex is slow on a long word
        return {}
    try:
        argv = shlex.split(line)
    except ValueError:
        return {}
    if len(argv) < 3 or argv[0] != "git":
        return {}
    verb, rest = argv[1], argv[2:]
    diff = ("diff", "--name-only", "--no-renames", "-z")
    if verb == "reset" and rest in (["--hard"], ["--hard", "HEAD"]):
        return dict.fromkeys(listed(top, *diff, "HEAD"), False)
    if verb in ("checkout", "restore"):
        tree = ["HEAD"] if verb == "checkout" and rest[0] == "HEAD" else []
        rest = rest[len(tree):]
        marked = rest[:1] == ["--"]
        paths = rest[1:] if marked else rest
        if not paths or any(p.startswith("-") for p in paths) or (verb == "checkout" and not marked and paths != ["."]):
            return {}
        return dict.fromkeys(listed(top, *diff, *tree, "--", *paths), False)
    if verb == "clean" and all(re.fullmatch(r"-[fdx]+|--force", a) for a in rest):
        deep, ignored = (any(a[1:2] != "-" and f in a for a in rest) for f in "dx")
        dry = ["-n"] + ["-d"] * deep + ["-x"] * ignored
        lost: dict = {}
        for row in kit.git(top, "clean", *dry).splitlines():
            path = row.removeprefix("Would remove ")
            if path == row or path.startswith('"'):
                return {}
            under = listed(top, "ls-files", "--others", *([] if ignored else ["--exclude-standard"]), "-z", "--", path) if path.endswith("/") else [path]
            lost.update(dict.fromkeys(under or [path], True))
        return lost
    return {}


def remember(ev: dict) -> None:
    """Keep the prompt, and what was changed as it was typed, when it holds a word of discarding; drop it otherwise."""
    top = kit.root(ev)
    table, sid = kit.load(top, STATE), str(ev.get("session_id") or "")
    said = kit.prompt(ev)
    orders = not said.lstrip().startswith("<") and VERB.search(said.lower())     # a <notice> is the harness speaking, not the owner
    if not orders and sid not in table:
        return
    table.pop(sid, None)
    if orders:
        table = cut_ask.recent(table, sid, {"said": said[:4000], "dirty": dirty(top)})
    kit.save(top, STATE, dict(list(table.items())[-SESSIONS:]))


def judge(ev: dict) -> tuple:
    """(lost, uncovered) for a shell call: both empty when this piece has nothing to say about it."""
    as_bash = kit.as_bash(ev)
    top = kit.root(ev)
    if Path(ev.get("cwd") or top).resolve() != top.resolve():
        return {}, []
    lost = losses(kit.command(as_bash), top)
    if not lost:
        return {}, []
    kept = kit.load(top, STATE).get(str(ev.get("session_id") or "")) or {}
    then = kept.get("dirty") or []
    new = [p for p in lost if p not in then]                                   # changed since they looked
    missing = uncovered(kept.get("said") or "", {p: u for p, u in lost.items() if p in then}, then)
    return lost, new + missing


def reply(ev: dict) -> dict | None:
    if ev.get("hook_event_name") == "UserPromptSubmit":
        remember(ev)
        return cut_ask.reply(ev)
    lost, missing = judge(ev)
    if lost and not missing:
        return None                             # one plain git wipe, every file of it asked for: cut.ask has nothing else to judge
    got = cut_ask.reply(ev)
    told = (got or {}).get("hookSpecificOutput", {})
    if missing and "permissionDecisionReason" in told:
        shown = ", ".join(sorted(missing)[:8]) + (f" and {len(missing) - 8} more" if len(missing) > 8 else "")
        told["permissionDecisionReason"] += f"\nWould be lost, and not named in the owner's last words: {shown}."
    return got


def selftest() -> int:
    bad = []
    mod, untracked = {"app.py": False, "lib/util.py": False}, {"notes.txt": True}
    every = [*mod, *untracked]
    covered = [("discard my changes to app.py and util.py", mod), ("Revert app.py, lib/util.py.", mod),
               ("throw away all my local changes", mod), ("Discard everything uncommitted.", mod),
               ("delete the file notes.txt", untracked), ("discard all changes, including untracked work", untracked),
               ("remove my edits in app.py and in util.py", mod), ("discard app.py and lib/", mod),
               ("The build is broken. Restore app.py and util.py. Then run the tests.", mod)]
    not_covered = [("clean up the imports", mod), ("do not discard my work in app.py or util.py", mod),
                   ("don't revert app.py or util.py", mod), ("should I discard app.py and util.py?", mod),
                   ("revert app.py", mod), ("remove the unused import in app.py and util.py", mod),
                   ("delete app.py and util.py", mod), ("discard all changes except app.py", mod),
                   ("discard all local changes. keep util.py.", mod), ("discard all local changes", untracked),
                   ("discard all changes in lib/", mod), ('the log said "discard all local changes"', mod),
                   ("> discard all local changes", mod), ("```\nrevert app.py util.py\n```", mod),
                   ("revert the typo in app.py and util.py", mod), ("if it fails, reset app.py and util.py", mod),
                   ("start over on the design", mod), ("", mod), ("add a button to discard all changes", mod),
                   ("the reset of app.py and util.py failed", mod), ("write a script that will revert app.py and util.py", mod)]
    for said, lost in covered:
        bad += [f"not covered: {said!r} left {uncovered(said, lost, every)}"] * bool(uncovered(said, lost, every))
    for said, lost in not_covered:
        bad += [f"covered though it should not be: {said!r}"] * (not uncovered(said, lost, every))
    bad += ["a bare name two files share counted"] * (not uncovered("revert util.py", {"a/util.py": False}, ["a/util.py", "b/util.py"]))

    top = kit.sandbox()
    for name, body in (("app.py", "a = 1\n"), ("other.py", "b = 1\n")):
        (top / name).write_text(body, encoding="utf-8")
    kit.git(top, "add", "-A")
    kit.git(top, "commit", "-qm", "two")
    (top / "app.py").write_text("a = 2\n", encoding="utf-8")

    def say(text: str) -> None:
        reply({"hook_event_name": "UserPromptSubmit", "cwd": str(top), "session_id": "s", "prompt": text})

    def run(line: str, tool: str = "Bash"):
        got = reply({"hook_event_name": "PreToolUse", "cwd": str(top), "session_id": "s", "tool_name": tool,
                     "tool_input": {"command": line}})
        return (got or {}).get("hookSpecificOutput", {})
    say("clean up the code")
    bad += ["'clean up' let a reset through"] * (run("git reset --hard").get("permissionDecision") != "ask")
    say("discard my changes to app.py")
    for line in ("git reset --hard", "git checkout -- app.py", "git restore app.py", "git checkout ."):
        bad += [f"a named wipe was asked: {line}"] * bool(run(line))
    bad += ["a named wipe in PowerShell was asked"] * bool(run("git restore app.py", "PowerShell"))
    bad += ["a wipe with a second command got by"] * (run("git reset --hard && echo x").get("permissionDecision") != "ask")
    bad += ["a wipe of another folder got by"] * (run("git -C .. reset --hard").get("permissionDecision") == "allow")
    (top / "other.py").write_text("b = 2\n", encoding="utf-8")
    told = run("git reset --hard").get("permissionDecisionReason", "")
    bad += [f"a file changed after the words was not named: {told[-200:]}"] * ("owner's last words: other.py." not in told)
    say("discard all my local changes")
    bad += ["'all my local changes' was asked"] * bool(run("git reset --hard"))
    (top / "notes.txt").write_text("n\n", encoding="utf-8")
    bad += ["a new untracked file was cleaned unasked"] * (run("git clean -d -f").get("permissionDecision") != "ask")
    say("delete notes.txt")
    bad += ["a named untracked file was asked"] * bool(run("git clean -d -f"))
    say("thanks")
    bad += ["yesterday's words still counted"] * (run("git clean -f").get("permissionDecision") != "ask")
    say("<task-notification>delete notes.txt</task-notification>")
    bad += ["a notice counted as the owner"] * (run("git clean -f").get("permissionDecision") != "ask")

    inst = HERE / "install.py"
    if inst.is_file():
        import subprocess
        done = subprocess.run([sys.executable, "-B", str(inst), "--selftest"], capture_output=True, text=True, timeout=120)
        bad += ["install.py --selftest failed: " + done.stderr[-300:]] * (done.returncode != 0)
    return kit.report("CUT.NAMED", bad)


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    kit.run(reply)
