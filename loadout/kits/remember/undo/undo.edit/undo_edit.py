"""Copies a file aside before each Write or Edit, so its previous bytes can be put back.

    PreToolUse hook (Write|Edit|MultiEdit):  python -S -B .claude/hooks/undo_edit.py --hook
    python undo_edit.py list          the ring, newest first: number, time, path, session
    python undo_edit.py last          restore the newest copy
    python undo_edit.py <n>           restore copy number n
    python undo_edit.py --selftest

Files under 2 MB only; the last 50 copies are kept in the git folder (undo-edit/). A restore first saves the
current file into the ring, so an undo can itself be undone.
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
if not (HERE / "hookkit.py").is_file() and HERE.parent.name != ".claude":      # beside decides; in GithubMaster the kit's folder, after the standard library
    sys.path += [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

STATE, KEEP, BIG = "undo-edit.json", 50, 2 * 1024 * 1024


def keep(top, path: Path, sid: str) -> None:
    if not path.is_file() or path.stat().st_size >= BIG:
        return
    data = kit.load(top, STATE)
    n = data.get("next", 1)
    store = kit.own_home(top) / "undo-edit"       # never through a `.claude` that is a link (no git): OSError, no copy
    store.mkdir(parents=True, exist_ok=True)
    (store / f"{n}.bin").write_bytes(path.read_bytes())
    items = data.get("items", []) + [{"n": n, "time": time.strftime("%Y-%m-%d %H:%M:%S"), "path": str(path), "session": sid}]
    for old in items[:-KEEP]:
        (store / f"{old['n']}.bin").unlink(missing_ok=True)
    kit.save(top, STATE, {"next": n + 1, "items": items[-KEEP:]})


def reply(ev: dict) -> dict | None:
    ask = ev.get("tool_input") or {}
    if isinstance(ask, dict) and ask.get("file_path"):
        keep(kit.root(ev), Path(str(ask["file_path"])), str(ev.get("session_id") or ""))
    return None


def restore(top, which: str) -> str:
    items = kit.load(top, STATE).get("items", [])
    pick = items[-1] if which == "last" and items else next((i for i in items if str(i["n"]) == which), None)
    if not pick:
        return f"nothing to restore for '{which}'; run: undo_edit.py list"
    target = Path(pick["path"])
    keep(top, target, "undo")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes((kit.home(top) / "undo-edit" / f"{pick['n']}.bin").read_bytes())
    return f"restored {target} from copy {pick['n']} ({pick['time']})"


def selftest() -> int:
    top = kit.sandbox()
    f = top / "a.txt"
    ev = {"cwd": str(top), "session_id": "s", "tool_input": {"file_path": str(f)}}
    reply(ev)
    bad = ["kept a missing file"] * bool(kit.load(top, STATE))
    f.write_text("one", encoding="utf-8")
    reply(ev)
    f.write_text("two", encoding="utf-8")
    bad += ["restore failed"] * (not restore(top, "last").startswith("restored") or f.read_text() != "one")
    bad += ["undo of undo failed"] * (not restore(top, "last").startswith("restored") or f.read_text() != "two")
    big = top / "big.bin"
    big.write_bytes(b"0" * BIG)
    reply({**ev, "tool_input": {"file_path": str(big)}})
    bad += ["kept big file"] * any(i["path"] == str(big) for i in kit.load(top, STATE)["items"])
    for n in range(60):
        f.write_text(str(n), encoding="utf-8")
        reply(ev)
    bad += ["ring not 50"] * (len(kit.load(top, STATE)["items"]) != KEEP or len(list((kit.home(top) / "undo-edit").iterdir())) != KEEP)
    fresh = kit.sandbox()
    g = fresh / "g.txt"
    g.write_text("v1", encoding="utf-8")
    again = {"cwd": str(fresh), "session_id": "s", "tool_input": {"file_path": str(g)}}
    reply(again)
    g.write_text("v2", encoding="utf-8")
    reply(again)
    bad += [f"copies are not numbered 1, 2: {[i['n'] for i in kit.load(fresh, STATE)['items']]}"] * (
        [i["n"] for i in kit.load(fresh, STATE)["items"]] != [1, 2])
    bad += ["restore by number failed"] * (not restore(fresh, "1").startswith("restored") or g.read_text() != "v1")
    bad += ["an unknown copy did not say nothing to restore"] * (not restore(fresh, "99").startswith("nothing to restore for '99'"))
    bad += ["a tool call with no file path broke the hook"] * (
        reply({"cwd": str(fresh), "tool_input": {"command": "ls"}}) is not None or reply({"cwd": str(fresh), "tool_input": "text"}) is not None)
    empty = kit.sandbox()
    bad += ["last with nothing kept did not say so"] * (restore(empty, "last") != "nothing to restore for 'last'; run: undo_edit.py list")
    wide = empty / "wide.bin"
    wide.write_bytes(b"0" * (2 * 1024 * 1024 - 1))
    reply({"cwd": str(empty), "tool_input": {"file_path": str(wide)}})
    wide.write_bytes(b"0" * (2 * 1024 * 1024))
    reply({"cwd": str(empty), "tool_input": {"file_path": str(wide)}})
    bad += ["the 2 MB limit is not 2 MB"] * (len(kit.load(empty, STATE).get("items", [])) != 1)
    if (HERE / "install.py").is_file():     # the installer copies the hook and wires it (absent once installed)
        import subprocess
        repo = kit.sandbox()
        done = subprocess.run([sys.executable, "-B", str(HERE / "install.py"), str(repo)], capture_output=True, text=True)
        wired = repo / ".claude" / "settings.json"
        bad += ["install.py did not copy and wire undo_edit.py"] * (
            done.returncode != 0 or not (repo / ".claude" / "hooks" / "undo_edit.py").is_file()
            or "undo_edit.py" not in (wired.read_text(encoding="utf-8") if wired.is_file() else ""))
    return kit.report("UNDO EDIT", bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    elif "--hook" in sys.argv:
        kit.run(reply)
    else:
        top, what = kit.root({}), (sys.argv[1] if sys.argv[1:2] else "list")
        if what == "list":
            for i in reversed(kit.load(top, STATE).get("items", [])):
                print(i["n"], i["time"], i["path"], i["session"][:8])
        else:
            print(restore(top, what))
