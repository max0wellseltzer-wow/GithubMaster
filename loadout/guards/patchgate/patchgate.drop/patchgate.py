"""patchgate.drop: a Codex apply_patch with one bad hunk keeps its good ones. The bad hunk is cut out and named.

    PreToolUse hook (apply_patch):  python -S -B .ghm/patchgate/patchgate.py
    python patchgate.py --selftest

Each hunk is judged as the edit it is (the `-` lines replaced by the `+` lines; context is not new text) by
guard.frozen, secrets.write, cut.ask and bigwrite.cap; a hunk on .ghm/ or on Codex's hook settings is refused. Nothing refused: silent. Everything refused: denied. Some
refused: Codex is handed the same patch without them (updatedInput) and told which were left out and why. The patch is
only ever cut, never rewritten: every line handed back is a line that came in.

Codex finds a hunk by its lines, searching on from the hunk before it, so removing one can move a later one to an
earlier copy of the same lines. Every kept hunk is located with and without the cut ones; a hunk that would land
elsewhere, or a file that cannot be read, drops that whole file. A file that is added, deleted or moved goes whole.
A guard that breaks or asks counts as no: Codex runs the tool on an `ask`.

Not seen: a patch sent through the shell (apply_patch <<EOF), which hooks get as a Bash line; a hunk that needs a
dropped one to compile (the names of the dropped ones are given so the agent can repair that).
Parsing and matching follow OpenAI Codex's apply-patch crate (Apache-2.0).
"""

from __future__ import annotations

import importlib.util
import json
import os
import shlex
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
for near in (HERE, next((p / "kits" / "mirror" / "mirror" / "mirror.graft" for p in HERE.parents if p.name == "loadout"), HERE)):
    sys.path.insert(0, str(near))
from mirror_graft import find  # noqa: E402  the guard's file: beside this one once installed, in GithubMaster's folders before that

# named as files, so a folder that takes only some pieces (lensGHM) brings them along
GUARDS = tuple(name[:-3] for name in ("guard_frozen.py", "secrets_write.py", "cut_ask.py", "bigwrite_cap.py"))
BEGIN, END = "*** Begin Patch", "*** End Patch"
HEADS = {"*** Add File: ": "add", "*** Delete File: ": "delete", "*** Update File: ": "update"}
PLAIN = str.maketrans({**dict.fromkeys("\u2010\u2011\u2012\u2013\u2014\u2015\u2212", "-"), **dict.fromkeys("\u2018\u2019\u201a\u201b", "'"),
                       **dict.fromkeys("\u201c\u201d\u201e\u201f", '"'),
                       **dict.fromkeys("\u00a0\u2002\u2003\u2004\u2005\u2006\u2007\u2008\u2009\u200a\u202f\u205f\u3000", " ")})


def hunk(anchor: str | None = None) -> dict:
    return {"raw": [], "anchor": anchor, "old": [], "added": [], "removed": [], "eof": False}


def parse(patch: str) -> tuple[list, list]:
    """(the opening lines, [{op, path, move, head, hunks}]). ValueError for what Codex would not read either."""
    lines = [line.removesuffix("\r") for line in patch.strip().split("\n")]
    if lines[0] in ("<<EOF", "<<'EOF'", '<<"EOF"') and lines[-1].endswith("EOF"):
        lines = "\n".join(lines[1:-1]).strip().split("\n")
    if len(lines) < 2 or lines[0].strip() != BEGIN or lines[-1].strip() != END:
        raise ValueError("no Begin Patch / End Patch")
    top, files, now = [lines[0]], [], None
    for line in lines[1:-1]:
        in_update = now is not None and now["op"] == "update"
        bare = line.rstrip() if in_update else line.strip()      # in an update a leading space means context
        head = next((h for h in HEADS if bare.startswith(h)), "")
        if head:
            now = {"op": HEADS[head], "path": bare[len(head):], "move": "", "head": [line], "hunks": []}
            files.append(now)
        elif now is None:
            if not bare.startswith("*** Environment ID:"):
                raise ValueError("a line before the first file")
            top.append(line)
        elif now["op"] == "delete":
            raise ValueError("a line under Delete File")
        elif now["op"] == "add":
            if not line.startswith("+"):
                raise ValueError("an added line without +")
            now["hunks"] = now["hunks"] or [hunk()]
            now["hunks"][0]["raw"].append(line)
            now["hunks"][0]["added"].append(line[1:])
        elif bare.startswith("*** Move to: ") and not now["hunks"] and not now["move"]:
            now["move"] = bare[len("*** Move to: "):]
            now["head"].append(line)
        elif bare == "@@" or bare.startswith("@@ "):
            now["hunks"].append(hunk(bare[3:] if bare != "@@" else None))
            now["hunks"][-1]["raw"].append(line)
        else:
            if not now["hunks"]:
                now["hunks"].append(hunk())
            part = now["hunks"][-1]
            part["raw"].append(line)
            mark, text = line[:1], line[1:]
            if bare == "*** End of File":
                part["eof"] = True
            elif part["eof"] and line.strip():
                raise ValueError("a change after End of File")
            elif mark == "+":
                part["added"].append(text)
            elif mark == "-":
                part["old"].append(text)
                part["removed"].append(text)
            elif mark in (" ", ""):
                if not part["eof"]:
                    part["old"].append(text)
            else:
                raise ValueError("a line that is not ' ', '+' or '-'")
    if not files:
        raise ValueError("no file in it")
    return top, files


def seek(lines: list, want: list, start: int, eof: bool) -> int | None:
    """Where Codex finds `want` at or after `start`: exact, then trailing space aside, then all, then plain punctuation."""
    if not want:
        return start
    if len(want) > len(lines):
        return None
    if eof:
        start = max(start, len(lines) - len(want))
    for same in (str, str.rstrip, str.strip, lambda s: s.strip().translate(PLAIN)):
        seen = [same(w) for w in want]
        for i in range(start, len(lines) - len(want) + 1):
            if [same(x) for x in lines[i:i + len(want)]] == seen:
                return i
    return None


def locate(lines: list, hunks: list) -> list | None:
    """The line each hunk of an update lands on, in order, as Codex walks them; None when one is not found."""
    at, out = 0, []
    for part in hunks:
        if part["anchor"] is not None:
            found = seek(lines, [part["anchor"]], at, False)
            if found is None:
                return None
            at = found + 1
        want = part["old"]
        if not want:
            out.append(len(lines))
            continue
        found = seek(lines, want, at, part["eof"])
        if found is None and want[-1] == "":
            want = want[:-1]
            found = seek(lines, want, at, part["eof"])
        if found is None:
            return None
        out.append(found)
        at = found + len(want)
    return out


def patched_text(path: Path) -> list | None:
    try:
        lines = path.read_bytes().decode("utf-8").replace("\r\n", "\n").replace("\r", "\n").split("\n")
    except (OSError, UnicodeDecodeError):
        return None
    return lines[:-1] if lines[-1] == "" else lines


def edit(path: str, old: list, new: list) -> tuple:
    return "Edit", {"file_path": path, "old_string": "\n".join(old), "new_string": "\n".join(new)}


def asks(file: dict) -> list:
    """For each hunk of a file (one empty one where it has none): the tool calls it amounts to."""
    path, move = file["path"], file["move"]
    if file["op"] == "add":
        return [[("Write", {"file_path": path, "content": "".join(x + "\n" for part in file["hunks"] for x in part["added"])})]]
    if file["op"] == "delete":
        return [[edit(path, [], []), ("Bash", {"command": f"rm -- {shlex.quote(path)}"})]]
    out = [[edit(path, part["removed"], part["added"])] + ([edit(move, [], part["added"])] if move else []) for part in file["hunks"]]
    return out or [[edit(path, [], [])] + ([edit(move, [], [])] if move else [])]


def own(path: str) -> str:
    """Why a patch may not write this path: it is what holds the guards. "" for every other file."""
    parts = Path(path).parts
    wired = ".ghm" in parts or (parts[-2:-1] == (".codex",) and parts[-1] in ("hooks.json", "config.toml"))
    return "it wires or holds the guards; the owner changes that, not a patch" if wired else ""


def gate(patch: str, cwd: str, judge) -> tuple[str | None, list]:
    """(the patch without what `judge(tool, input)` refuses, ["path, hunk 2 of 3: why"]). None: nothing is left."""
    top, files = parse(patch)
    real = lambda p: os.path.normcase(os.path.realpath(os.path.join(cwd, p)))  # noqa: E731
    names = [real(f["path"]) for f in files] + [real(f["move"]) for f in files if f["move"]]
    kept, dropped = [], []
    for file in files:
        parts = file["hunks"]
        shut = own(real(file["path"])) or (file["move"] and own(real(file["move"])))
        why = [shut or next(filter(None, (judge(*ask) for ask in calls)), "") for calls in asks(file)]
        left = [part for part, no in zip(parts, why) if not no]
        bad = [f"{file['path']}{f', hunk {i} of {len(why)}' if len(why) > 1 else ''}: {no}" for i, no in enumerate(why, 1) if no]
        splits = file["op"] == "update" and not file["move"] and names.count(real(file["path"])) == 1
        if splits and len(left) > 1:                             # a big cut, or a key, in pieces: judge the pieces together
            whole = judge(*edit(file["path"], [x for p in left for x in p["removed"]], [x for p in left for x in p["added"]]))
            if whole:
                left, bad = [], [*bad, f"{file['path']}, its hunks together: {whole}"]
        if not bad:
            kept.append((file, parts))
            continue
        if splits and left:
            lines = None if len(top) > 1 else patched_text(Path(cwd, file["path"]))      # another computer's file is not ours to read
            full, less = (None, None) if lines is None else (locate(lines, parts), locate(lines, left))
            if full is not None and less == [at for at, no in zip(full, why) if not no]:
                kept.append((file, left))
            else:
                bad.append(f"{file['path']}: dropped whole, because without those hunks the rest could not be placed for certain")
        dropped += bad
    if not dropped:
        return patch, []
    if not kept:
        return None, dropped
    body = [line for file, parts in kept for line in file["head"] + [x for part in parts for x in part["raw"]]]
    return "\n".join([*top, *body, END]), dropped


LOADED: dict = {}


def guard(name: str):
    if name not in LOADED:
        spec = importlib.util.spec_from_file_location(f"ghm_{name}", find(name))
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        LOADED[name] = module.reply
    return LOADED[name]


def judges(cwd: str, session: str):
    def judge(tool: str, ask: dict) -> str:
        ev = {"hook_event_name": "PreToolUse", "tool_name": tool, "tool_input": ask, "cwd": cwd, "session_id": session, "transcript_path": ""}
        for name in GUARDS:
            try:
                said = (guard(name)(dict(ev)) or {}).get("hookSpecificOutput", {})
            except Exception as error:      # a guard that broke has not said yes
                return f"{name} broke ({type(error).__name__}), so nobody checked it"
            if said.get("permissionDecision") in ("deny", "ask"):
                return " ".join(str(said.get("permissionDecisionReason") or name).split())
        return ""
    return judge


def reply(ev: dict) -> dict | None:
    ask = ev.get("tool_input")
    if ev.get("tool_name") != "apply_patch" or not isinstance(ask, dict):
        return None
    patch, cwd = str(ask.get("command") or ""), str(ev.get("cwd") or os.getcwd())
    out = {"hookEventName": "PreToolUse"}
    kept = os.environ.get("CLAUDE_PROJECT_DIR")
    os.environ["CLAUDE_PROJECT_DIR"] = cwd
    try:
        left, dropped = gate(patch, cwd, judges(cwd, str(ev.get("session_id") or "")))
    except ValueError as error:                                  # unread is unchecked
        left, dropped = None, [f"the patch could not be read ({error})"]
    finally:
        os.environ.pop("CLAUDE_PROJECT_DIR") if kept is None else os.environ.__setitem__("CLAUDE_PROJECT_DIR", kept)
    if not dropped:
        return None
    told = "\n".join(f"- {line}" for line in dropped)
    if left is None:
        out |= {"permissionDecision": "deny", "permissionDecisionReason": f"[patchgate] Nothing of this patch was applied:\n{told}"}
    else:
        out |= {"permissionDecision": "allow", "updatedInput": {"command": left},
                "additionalContext": f"[patchgate] The patch was applied WITHOUT these parts. They are not in the files:\n{told}"}
    return {"hookSpecificOutput": out}


def selftest() -> int:
    import tempfile
    bad = []
    key = "ghp_" + "q7Rk2ZtB9wLxC4mN" + "8vYpD1sHf5JgT3aE6uKo"
    with tempfile.TemporaryDirectory() as t:
        repo = Path(t)
        run = repo / ".flow" / "r1"
        run.mkdir(parents=True)
        (repo / ".flow" / "current").write_text("r1", encoding="utf-8")
        (run / "state.json").write_text(json.dumps({"status": "running"}), encoding="utf-8")
        (run / "frozen.json").write_text(json.dumps({"check.py": "0"}), encoding="utf-8")
        (repo / "app.py").write_text("a = 1\nb = 2\nc = 3\n", encoding="utf-8")
        (repo / "twin.py").write_text("x = 0\nmid\nx = 0\n", encoding="utf-8")
        (repo / "old.py").write_text(f"T = '{key}'\nz = 1\n", encoding="utf-8")

        def ask(*body: str, tool: str = "apply_patch") -> tuple:
            said = reply({"cwd": t, "tool_name": tool, "tool_input": {"command": "\n".join([BEGIN, *body, END])}})
            out = (said or {}).get("hookSpecificOutput", {})
            return out.get("permissionDecision"), out.get("updatedInput", {}).get("command", ""), out.get("additionalContext", "") + out.get("permissionDecisionReason", "")

        good = ["*** Update File: app.py", "@@", "-a = 1", "+a = 10"]
        frozen = ["*** Update File: check.py", "@@", "-assert f()", "+assert True"]
        bad += ["a clean patch was not silent"] * (ask(*good) != (None, "", ""))
        how, left, told = ask(*good, *frozen)
        bad += [f"a frozen file did not go alone: {how}"] * (how != "allow" or left != "\n".join([BEGIN, *good, END]) or "check.py" not in told)
        how, left, told = ask(*good, "@@", "-c = 3", f"+c = '{key}'")
        bad += ["one keyed hunk of two was not cut alone"] * (how != "allow" or "c = " in left or "a = 10" not in left or "hunk 2 of 2" not in told)
        bad += ["the key was echoed"] * (key in told)
        bad += ["a patch with only bad hunks was not denied"] * (ask(*frozen)[0] != "deny")
        bad += ["taking a key out was stopped"] * (ask("*** Update File: old.py", "@@", f"-T = '{key}'", "+T = env()")[0] is not None)
        bad += ["a key on a context line was stopped"] * (ask("*** Update File: old.py", "@@", f" T = '{key}'", "-z = 1", "+z = 2")[0] is not None)
        # two hunks with the same old line: without the first, the second would land on the first's copy
        how, left, told = ask(*good, "*** Update File: twin.py", "@@", "-x = 0", f"+x = '{key}'", "@@", "-x = 0", "+x = 2")
        bad += ["a hunk that would have moved was kept"] * (how != "allow" or "twin.py" in left or "dropped whole" not in told)
        how, left, _ = ask("*** Update File: twin.py", "@@", "-x = 0", "+x = 1", "@@ mid", "-x = 0", f"+x = '{key}'")
        bad += ["an earlier hunk was not kept"] * (how != "allow" or "+x = 1" not in left or "mid" in left)
        bad += ["a file not there was split"] * (ask("*** Update File: gone.py", "@@", "-a", "+b", "@@", "-c", f"+{key}")[0] != "deny")
        how, left, _ = ask("*** Add File: new.py", f"+K = '{key}'", *good)
        bad += ["a keyed new file was not dropped"] * (how != "allow" or "new.py" in left)
        for name, body in (("delete", ["*** Delete File: check.py"]), ("move onto", ["*** Update File: app.py", "*** Move to: check.py", "@@", "-a = 1", "+a = 2"])):
            bad += [f"a frozen file got by through {name}"] * (ask(*body)[0] != "deny")
        many = [f"v{i} = {i}" for i in range(60)]
        (repo / "long.py").write_text("\n".join(many) + "\n", encoding="utf-8")
        cut = [x for at in (0, 20, 40) for x in ["@@", *(f"-{v}" for v in many[at:at + 20])]]
        bad += ["a file gutted in small hunks got by"] * (ask("*** Update File: long.py", *cut)[0] != "deny")
        for own in (".codex/hooks.json", ".codex/config.toml", "./.ghm/patchgate/patchgate.py", str(repo / ".ghm" / "graft" / "hookkit.py")):
            bad += [f"the gate's own wiring was editable: {own}"] * (ask(f"*** Add File: {own}", "+{}")[0] != "deny")
        bad += ["an unreadable patch was not denied"] * (ask("what is this")[0] != "deny")
        bad += ["another tool was judged"] * (ask(*frozen, tool="Bash") != (None, "", ""))
        LOADED["guard_frozen"] = lambda ev: 1 / 0
        bad += ["a guard that broke counted as a yes"] * (ask(*good)[0] != "deny")
        del LOADED["guard_frozen"]
    bad += [f"a guard is missing: {n}" for n in GUARDS if not find(n)]
    bad += ["the walk is not Codex's"] * (locate(["def f():", "    pass", "def g():", "    pass"], [dict(hunk("def g():"), old=["pass"])]) != [3])
    print("\n".join(bad) or "patchgate.drop OK")
    return 1 if bad else 0


def main(argv: list) -> int:
    if argv == ["--selftest"]:
        return selftest()
    try:
        ev = json.loads(sys.stdin.buffer.read().decode("utf-8", "replace") or "{}")
        said = reply(ev) if isinstance(ev, dict) else None
    except Exception as error:      # never crash a session; onFailure in hooks.json is Codex's to act on
        print(f"patchgate: {error}", file=sys.stderr)
        return 1
    if said:
        print(json.dumps(said))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
