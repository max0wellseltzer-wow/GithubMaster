"""handoff.census: counts the paths and sha tokens a handoff names, and says which do not exist on disk now.

    Stop hook:              python -S -B .claude/hooks/handoff_census.py --hook
    a person:               python -S -B .claude/hooks/handoff_census.py HANDOFF.md
    python handoff_census.py --selftest

Card 241, bred from `handoff-link-census` x `packet.receipts` (crossover: it counts the parts a handoff names and
checks each one on disk; each parent does half). The census pulls every path ending in a known extension and every
`sha:<hex>` token from the handoff, tests each path with os.path.exists under the checkout, and each sha with
`git cat-file -t`. It prints `named N, reachable M` and lists up to 10 misses. The Stop hook runs it on HANDOFF.md at
the checkout's root when that file was written in the last 15 minutes, and says the misses through systemMessage; it
is silent when nothing is missing. Floor (card): never calls a live path missing; under 1 second.
Cost every session: 0 at start; one run when a handoff is written.
Measured: not measured. Standard library only; helpers in loadout/kits/hookkit.py.
"""

from __future__ import annotations

import os
import re
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

FILE = Path("HANDOFF.md")
FRESH = 15 * 60
PATH = re.compile(r"(?<![\w/.-])((?:[\w.-]+/)*[\w.-]+\.(?:py|md|json|jsonl|txt|toml|yml|yaml|sh|js|ts|fzm|cfg|ini))(?![\w/-])")
SHA = re.compile(r"\bsha:([0-9a-f]{7,40})\b")


def named_in(text: str) -> tuple[set[str], set[str]]:
    return set(PATH.findall(text)), set(SHA.findall(text))


def census_of(top: Path, text: str) -> tuple[int, int, list[str]]:
    paths, shas = named_in(text)
    misses = sorted(p for p in paths if not os.path.exists(top / p))
    for sha in sorted(shas):
        if kit.git(top, "cat-file", "-t", sha).strip() != "commit":
            misses.append(f"sha:{sha}")
    named = len(paths) + len(shas)
    return named, named - len(misses), misses


def census_line(named: int, reachable: int, misses: list[str]) -> str:
    tail = (" missing: " + ", ".join(misses[:10]) + (" ..." if len(misses) > 10 else "")) if misses else ""
    return f"named {named}, reachable {reachable}{tail}"


def reply(ev: dict) -> dict | None:
    if ev.get("hook_event_name") != "Stop":
        return None
    top = kit.root(ev)
    where = top / FILE
    if not where.is_file() or time.time() - where.stat().st_mtime > FRESH:
        return None
    named, reachable, misses = census_of(top, where.read_text(encoding="utf-8", errors="replace"))
    if not misses:
        return None
    return {"systemMessage": f"[handoff.census] {FILE.as_posix()} {census_line(named, reachable, misses)}"}


def cli(path: Path) -> int:
    top = kit.root({"cwd": str(path.resolve().parent)})
    named, reachable, misses = census_of(top, path.read_text(encoding="utf-8", errors="replace"))
    print(census_line(named, reachable, misses))
    return 1 if misses else 0


def selftest() -> int:
    top = kit.sandbox()
    (top / "present.py").write_text("print(1)\n", encoding="utf-8")
    head = kit.git(top, "rev-parse", "HEAD").strip()
    text = f"Read present.py and gone/missing.md. Head is sha:{head}. Old one sha:abcdef1 is gone.\n"
    (top / FILE).write_text(text, encoding="utf-8")
    named, reachable, misses = census_of(top, text)
    bad = []
    bad += ["named count is wrong"] * (named != 4)
    bad += ["a live path was called missing or the head sha was"] * (reachable != 2)
    bad += ["the missing path was not listed"] * ("gone/missing.md" not in misses)
    bad += ["a dead sha was not listed"] * ("sha:abcdef1" not in misses)
    bad += ["the Stop hook was not silent with every name live"] * (
        reply({"hook_event_name": "Stop", "cwd": str(top)}) is None)
    (top / FILE).write_text("Read present.py only.\n", encoding="utf-8")
    bad += ["the Stop hook spoke with nothing missing"] * (reply({"hook_event_name": "Stop", "cwd": str(top)}) is not None)
    (top / FILE).write_text("Read gone/missing.md.\n", encoding="utf-8")
    spoke = reply({"hook_event_name": "Stop", "cwd": str(top)}) or {}
    bad += ["the Stop hook did not name the missing path"] * ("gone/missing.md" not in spoke.get("systemMessage", ""))
    bad += ["a handoff that is not there was checked"] * (reply({"hook_event_name": "Stop", "cwd": str(kit.sandbox())}) is not None)
    return kit.report("HANDOFF CENSUS", bad)


if __name__ == "__main__":
    if sys.argv[1:2] in (["-h"], ["--help"]):
        print(__doc__)
        sys.exit(0)
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    if sys.argv[1:2] and sys.argv[1] != "--hook":
        sys.exit(cli(Path(sys.argv[1])))
    kit.run(reply)
