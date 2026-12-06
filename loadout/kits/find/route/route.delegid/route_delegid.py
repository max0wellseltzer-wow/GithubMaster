"""route.delegid: stamps each Task spawn with an id, writes a row for it, and puts [d:<id>] at the end of its brief.

    PreToolUse hook (matcher Task):  python -S -B .claude/hooks/route_delegid.py --hook
    python route_delegid.py --selftest

Card 168, bred from approval-under-delegation-gap x route.dispatch (symbiogenesis): dispatch sends the work but leaves
no id; the gap skill lists delegation ids only after the fact; this child stamps each spawn at the moment. The row goes
to scratch/route/delegations.tsv in the git folder, tab-separated: id, time, the first 80 bytes of the brief, model, and
the file paths the brief names (comma-separated). The brief gets " [d:<id>]" (13 bytes) through updatedInput; no
permission decision is set, so the permission rules stay as they were. Silent for any tool but Task. Stdlib only; never
calls a model or the network. Cost every session: one hook run per spawn; 13 bytes in each brief; 0 at start.
Measured: not measured.
"""

from __future__ import annotations

import datetime
import re
import secrets
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

ROWS = Path("scratch") / "route" / "delegations.tsv"
PATHS = re.compile(r"[\w./-]+\.[A-Za-z0-9]{1,6}\b")


def delegation_rows(top: Path) -> list:
    try:
        return (kit.home(top) / ROWS).read_text(encoding="utf-8").splitlines()
    except OSError:
        return []


def fresh_id(rows: list) -> str:
    taken = {row.split("\t")[0] for row in rows}
    spawn = secrets.token_hex(4)
    while spawn in taken:
        spawn = secrets.token_hex(4)
    return spawn


def stamp(top: Path, ask: dict) -> dict:
    brief = str(ask.get("prompt") or "")
    spawn = fresh_id(delegation_rows(top))
    head = " ".join(brief.split()).encode("utf-8")[:80].decode("utf-8", "ignore")
    paths = ",".join(sorted(set(PATHS.findall(brief))))
    row = "\t".join([spawn, datetime.datetime.now().isoformat(timespec="seconds"), head,
                     str(ask.get("model") or "inherit"), paths])
    target = kit.home(top) / ROWS
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("a", encoding="utf-8") as out:
        out.write(row + "\n")
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse",
                                   "updatedInput": {**ask, "prompt": brief + f" [d:{spawn}]"}}}


def reply(ev: dict) -> dict | None:
    if ev.get("tool_name") != "Task":
        return None
    ask = ev.get("tool_input") if isinstance(ev.get("tool_input"), dict) else {}
    return stamp(kit.root(ev), dict(ask))


def selftest() -> int:
    top = kit.sandbox()
    ev = lambda tool, **ask: {"hook_event_name": "PreToolUse", "cwd": str(top), "tool_name": tool, "tool_input": ask}
    tag = lambda out: str(out["hookSpecificOutput"]["updatedInput"]["prompt"]) if out else ""
    bad = []
    one = reply(ev("Task", prompt="Read src/a.py and say what it does."))
    two = reply(ev("Task", prompt="Read src/b.py."))
    ids = [tag(one)[-9:-1], tag(two)[-9:-1]]
    bad += ["a spawn was not stamped"] * (not (one and tag(one).endswith("]") and "[d:" in tag(one)))
    bad += ["two spawns got the same id"] * (ids[0] == ids[1])
    bad += ["the stamp is not eight hex digits"] * (not all(re.fullmatch(r"[0-9a-f]{8}", x) for x in ids))
    bad += ["a row was not written for each spawn"] * (len(delegation_rows(top)) != 2)
    bad += ["a spawn's row does not hold its id"] * (not delegation_rows(top)[0].startswith(ids[0]))
    bad += ["a non-Task tool was stamped"] * (reply(ev("Bash", command="ls")) is not None)
    return kit.report("route.delegid", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
