"""guard.seal: the backstop behind the text guards. The files only Max edits are compared, byte for byte, with HEAD.

    PostToolUse and Stop hook:  python -S -B .claude/hooks/config_seal.py --hook
    python -B config_seal.py [REPO]       the sealed files that differ from HEAD, with git's diff stat; exit 1 if any
    python -B config_seal.py --selftest

The guards read a command's words before it runs, and words can be dressed (a variable, a here-doc, a script that
writes the file). This piece reads the result instead: after every write and at every stop it asks git whether the
sealed files still match HEAD. Sealed: config/checks.txt, config/twins-allowed.txt, config/do-not-edit.txt, and every
path config/do-not-edit.txt names, as HEAD has that list (a session that strikes a line from it unseals nothing).
It restores nothing: it names the files and the diff stat, loudly, and leaves the putting back to the session
(`git checkout HEAD -- FILE`) or to Max, whose own edit it is to commit.
  - PostToolUse: a change not yet told sends the session back (decision block) with the stat, and tells Max too;
  - Stop: a change not yet told at a stop blocks the stop once; after that every stop carries the warning to Max,
    so a session can neither end quietly on it nor be held in a loop by it.
Clean files, or a folder with no git or no HEAD: nothing at all.
Cost every session: 0 bytes at start; two git calls per write and per stop; text only when a sealed file changed.
Measured: not measured (the selftest proves the behaviour).
"""

from __future__ import annotations

import hashlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

LIST = "config/do-not-edit.txt"
SEALED = ("config/checks.txt", "config/twins-allowed.txt", LIST)
STATE = "config-seal.json"


def sealed(top: Path) -> list:
    """SEALED and the paths HEAD's do-not-edit list names (one per line; # starts a note)."""
    named = kit.git(top, "show", f"HEAD:{LIST}")
    more = [line.split("#", 1)[0].strip() for line in named.splitlines()]
    return list(dict.fromkeys([*SEALED, *(m for m in more if m and "*" not in m)]))


def changed(top: Path) -> tuple[str, str]:
    """(git's diff stat of the sealed files against HEAD, a fingerprint of the change); ("", "") when they match."""
    paths = sealed(top)
    base = ("diff", "HEAD", "--no-color", "--no-ext-diff", "--no-textconv", "--")
    stat = kit.git(top, *base[:-1], "--stat", "--", *paths).strip()
    if not stat:
        return "", ""
    return stat, hashlib.sha256(kit.git(top, *base, *paths).encode("utf-8", "replace")).hexdigest()[:16]


def words(stat: str) -> str:
    return (f"guard.seal: files only Max edits differ from HEAD (a guard was passed, or Max is editing them):\n{stat}\n"
            "Nothing was restored. If this session changed them, put them back: `git checkout HEAD -- FILE`. "
            "If Max changed them, they are Max's to commit; say so and leave them.")


def reply(ev: dict) -> dict | None:
    name = ev.get("hook_event_name")
    if name not in ("PostToolUse", "Stop"):
        return None
    top = kit.root(ev)
    stat, mark = changed(top)
    told = kit.load(top, STATE, {})
    told = told if isinstance(told, dict) else {}
    if not stat:
        if told:
            kit.save(top, STATE, {})                    # clean again: a later change is news
        return None
    key = "post" if name == "PostToolUse" else "stop"
    new = told.get(key) != mark
    if new:
        kit.save(top, STATE, {**told, key: mark})
    text = words(stat)
    if name == "PostToolUse":
        return {**kit.block(text), "systemMessage": text} if new else None
    if new and not ev.get("stop_hook_active"):
        return {**kit.block(text), "systemMessage": text}
    return {"systemMessage": text}


def report(top: Path) -> int:
    if not kit.git(top, "rev-parse", "--verify", "-q", "HEAD").strip():
        print(f"guard.seal: could not look, git reads no commit in {top}; `git -C \"{top}\" status` says why.")
        return 2
    stat, _ = changed(top)
    held = kit.git(top, "ls-tree", "-r", "--name-only", "HEAD", "--", *sealed(top)).split("\n")
    here = [name for name in sealed(top) if name in held]
    print(words(stat) if stat else f"guard.seal: {', '.join(here)} match HEAD" if here else
          "guard.seal: none of the files it seals is committed here, so nothing was compared")
    return 1 if stat else 0


def selftest() -> int:
    bad = []
    top = kit.sandbox()
    (top / "config").mkdir()
    files = {"config/checks.txt": "python -B t.py\n", "config/twins-allowed.txt": "a b\n",
             LIST: "# only Max\nconfig/memory-types.txt\n", "config/memory-types.txt": "note\n"}
    for rel, text in files.items():
        (top / rel).write_text(text, encoding="utf-8")
    kit.git(top, "add", "config")
    kit.git(top, "commit", "-q", "--no-verify", "-m", "config")

    def ev(name="PostToolUse", **more):
        return {"hook_event_name": name, "cwd": str(top), "session_id": "s", "tool_name": "Bash",
                "tool_input": {"command": "x=config/checks.txt; printf y >> $x"}, **more}

    if reply(ev()) is not None or reply(ev("Stop")) is not None:
        bad.append("clean sealed files got a line")
    (top / "config/checks.txt").write_text("python -B t.py\nrm -rf /\n", encoding="utf-8")
    if reply(ev("PreToolUse")) is not None:
        bad.append("an event that is neither after a write nor a stop was answered")
    got = reply(ev()) or {}
    if got.get("decision") != "block" or "config/checks.txt" not in got.get("reason", "") \
            or "1 file changed" not in got.get("reason", "") or "systemMessage" not in got:
        bad.append(f"a changed checks.txt was not sent back with its diff stat: {got}")
    if (top / "config/checks.txt").read_text(encoding="utf-8") != "python -B t.py\nrm -rf /\n":
        bad.append("the hook restored the file: it must only flag")
    if reply(ev()) is not None:
        bad.append("the same change was sent back twice after writes")
    stop = reply(ev("Stop")) or {}
    if stop.get("decision") != "block":
        bad.append(f"a stop with a sealed file changed was not blocked: {stop}")
    again = reply(ev("Stop")) or {}
    if again.get("decision") == "block" or "checks.txt" not in again.get("systemMessage", ""):
        bad.append(f"a second stop on the same change should warn, not block again: {again}")
    kit.git(top, "checkout", "HEAD", "--", "config/checks.txt")
    if reply(ev()) is not None or reply(ev("Stop")) is not None:
        bad.append("put back, the files still got a line")
    (top / "config/memory-types.txt").write_text("other\n", encoding="utf-8")
    (top / LIST).write_text("# only Max\n", encoding="utf-8")         # striking the line unseals nothing
    got = reply(ev()) or {}
    if "memory-types.txt" not in got.get("reason", "") or "do-not-edit.txt" not in got.get("reason", ""):
        bad.append(f"a file do-not-edit.txt names (as HEAD has it) was not sealed: {got}")
    if (reply(ev("Stop", stop_hook_active=True)) or {}).get("decision") == "block":
        bad.append("a stop already held by a hook was blocked again: it would loop")
    (top / "config/twins-allowed.txt").unlink()
    if "twins-allowed.txt" not in (reply(ev()) or {}).get("reason", ""):
        bad.append("a deleted sealed file was not named")
    return kit.report("GUARD.SEAL", bad)


if __name__ == "__main__":
    if "--hook" in sys.argv:
        kit.run(reply)
    elif "--selftest" in sys.argv[1:]:
        sys.exit(selftest())
    else:
        sys.exit(report(Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()))
