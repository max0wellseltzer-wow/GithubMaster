"""trim.tree: folds a long directory listing into per-directory counts and the rarest names.

    PostToolUse hook (Bash):  python -S -B .claude/hooks/trim_tree.py --hook
    python trim_tree.py --selftest

Card 240, bred from `trim.paths` x `trim.rare` (crossover: trim.paths shortens path strings; the child folds a
listing (`ls -R`, `find`) into directories with counts and shows the rare names). A listing over 3,000 bytes from a
Bash call whose command is `ls`, `find` or `tree` is replaced by: one line per directory with its file count, then
the 5 rarest extensions with their counts. The whole listing is kept in the git folder (trim_tree/), named in the
note, so a later Read of any file it names is one step away. Floor (card): the files a later Read names are in the
folded text or in the stored whole, in 50 of 50 tasks; not re-run here. `tree`'s box-drawing lines are not parsed,
so the hook stays silent on them.
Cost every session: one hook run per listing over 3,000 bytes; nothing otherwise.
Measured: not measured. Standard library only; helpers in loadout/kits/hookkit.py.
"""

from __future__ import annotations

import hashlib
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

BIG, RARE, DIR = 3000, 5, "trim_tree"
LISTER = re.compile(r"(^|[\s;&|])(ls|find)(\s|$)")


def entries_of(text: str) -> list[str]:
    out = []
    for line in text.splitlines():
        name = line.strip()
        if not name or name.endswith(":") or name.startswith("total "):
            continue
        out.append(name[2:] if name.startswith("./") else name)
    return out


def fold_tree(text: str) -> str:
    names = entries_of(text)
    dirs = Counter(str(Path(name).parent.as_posix()) for name in names)
    kinds = Counter((Path(name).suffix or Path(name).name) for name in names)
    rarest = sorted(kinds.items(), key=lambda kv: (kv[1], kv[0]))[:RARE]
    lines = [f"[trim.tree: {len(names)} entries in {len(dirs)} directories]"]
    lines += [f"  {d}/: {n}" for d, n in sorted(dirs.items())]
    lines.append("rarest: " + ", ".join(f"{k} ({n})" for k, n in rarest))
    return "\n".join(lines)


def reply(ev: dict) -> dict | None:
    out, ask = ev.get("tool_response"), ev.get("tool_input") or {}
    if ev.get("tool_name") != "Bash" or not isinstance(out, dict) or not isinstance(out.get("stdout"), str):
        return None
    if not isinstance(ask, dict) or not LISTER.search(str(ask.get("command") or "")):
        return None
    text = out["stdout"]
    if len(text.encode("utf-8")) <= BIG or len(entries_of(text)) < 2:
        return None
    top = kit.root(ev)
    where = kit.home(top) / DIR / (hashlib.sha1(text.encode("utf-8")).hexdigest()[:12] + ".txt")
    where.parent.mkdir(parents=True, exist_ok=True)
    where.write_text(text, encoding="utf-8")
    note = f"whole listing at {where.as_posix()}"
    return kit.replace(out, fold_tree(text) + "\n[trim.tree: " + note + "]")


def selftest() -> int:
    top = kit.sandbox()
    ask = lambda text, cmd="find . -type f": {"hook_event_name": "PostToolUse", "cwd": str(top),  # noqa: E731
                                              "tool_name": "Bash", "tool_input": {"command": cmd},
                                              "tool_response": {"stdout": text, "stderr": ""}}
    listing = "\n".join([f"./src/mod/file-{n:04d}.py" for n in range(300)] + ["./docs/rare.md"])
    bad = []
    got = reply(ask(listing))
    new = got["hookSpecificOutput"]["updatedToolOutput"]["stdout"] if got else ""
    bad += ["the src directory count is missing"] * ("src/mod/: 300" not in new)
    bad += ["the rare file type is not named"] * (".md (1)" not in new)
    bad += ["the listing was not shortened"] * (len(new) >= len(listing))
    bad += ["a short listing was folded"] * (reply(ask("./a.py\n./b.py")) is not None)
    bad += ["a command that is not a listing was folded"] * (
        reply(ask(listing, cmd="python run.py")) is not None)
    return kit.report("TRIM TREE", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
