"""handoff.census: counts the paths and sha tokens a handoff names, and says which do not exist on disk now.

    Stop hook:              python -S -B .claude/hooks/handoff_census.py --hook
    a person:               python -S -B .claude/hooks/handoff_census.py HANDOFF.md
    python handoff_census.py --selftest

Card 241, bred from `handoff-link-census` x `packet.receipts` (crossover: it counts the parts a handoff names and
checks each one on disk; each parent does half). The census pulls every path ending in a known extension and every
`sha:<hex>` token from the handoff, tests each path with os.path.exists under the checkout, and each sha with
`git cat-file -t`. A name that is the end of a file in the checkout (`benchGHM.py` for workshop/bench/benchGHM.py)
is there. A full path (/x/y.md, C:/x/y.md) is looked up as written, and one that lives in a temp folder is
named on its own: it is gone at the next restart. It prints `named N, reachable M` and lists up to 10 misses. The Stop hook runs it on HANDOFF.md at
the checkout's root when that file was written in the last 15 minutes, and says the misses through systemMessage; it
is silent when nothing is missing. Floor (card): never calls a live path missing; under 1 second.
Cost every session: 0 at start; one run when a handoff is written.
Measured: not measured. Standard library only; helpers in loadout/kits/hookkit.py.
"""

from __future__ import annotations

import os
import re
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

FILE = Path("HANDOFF.md")
FRESH = 15 * 60
KINDS = r"\.(?:py|md|json|jsonl|txt|toml|yml|yaml|sh|js|ts|fzm|cfg|ini))(?![\w/-])"
PATH = re.compile(r"(?<![\w/.-])((?:[\w.-]+/)*[\w.-]+" + KINDS)
FULL = re.compile(r"(?<![\w/\\.:~$>}*-])((?:[A-Za-z]:[\\/]|/)(?:[\w.@+-]+[\\/])*[\w.@+-]+" + KINDS)       # never part of a web address
QUOTED = re.compile(r"([`\"])((?:[A-Za-z]:[\\/]|/)[^`\"\n]*?" + KINDS + r"\1")       # `/home/a b/x.md`: spaces and all
TEMP = re.compile(r"^(?:/private)?/(?:tmp|var/tmp|var/folders)/|[\\/]AppData[\\/]Local[\\/]Temp[\\/]|[\\/]scratchpad[\\/]", re.I)
PRODUCT = re.compile(r"(?:node|next|vue|nuxt|express|three|chart|d3|socket)\.js", re.I)      # a name, not a file
SHA = re.compile(r"\bsha:([0-9a-f]{7,40})\b")


def named_in(text: str) -> tuple[set[str], set[str], set[str]]:
    full, rest = {path for _, path in QUOTED.findall(text)}, QUOTED.sub(" ", text)
    return set(PATH.findall(FULL.sub(" ", rest))), full | set(FULL.findall(rest)), set(SHA.findall(text))


def in_temp(top: Path, path: str) -> bool:
    """A full path in a temp folder, but not in this checkout (which may itself stand in one)."""
    here = [os.path.normcase(os.path.realpath(p)) + os.sep for p in (path, top, tempfile.gettempdir())]
    return not here[0].startswith(here[1]) and (bool(TEMP.search(path)) or here[0].startswith(here[2]))


def census_of(top: Path, text: str) -> tuple[int, int, list[str], list[str]]:
    """(names, names that exist now, the missing ones, the ones that exist but only in a temp folder)"""
    paths, full, shas = named_in(text)
    misses = sorted(p for p in paths if not os.path.exists(top / p))
    if misses:      # `benchGHM.py`, `read-task/x.toml`, `.../x.md`: a person writes the end of a path, so its end is looked up
        ends = set()
        for file in kit.git(top, "ls-files", "-co", "--exclude-standard").splitlines():
            parts = file.split("/")
            ends.update("/".join(parts[at:]) for at in range(len(parts)))
        misses = [p for p in misses if re.sub(r"^(?:\.\.\./)+", "", p) not in ends and not PRODUCT.fullmatch(p)]
    gone = sorted(p for p in full if not os.path.exists(p) and not os.path.exists(top / p.lstrip("/")))      # /docs/x.md: from the checkout's root
    misses += gone
    temps = sorted(p for p in full - set(gone) if os.path.exists(p) and in_temp(top, p))
    for sha in sorted(shas):
        if kit.git(top, "cat-file", "-t", sha).strip() != "commit":
            misses.append(f"sha:{sha}")
    named = len(paths) + len(full) + len(shas)
    return named, named - len(misses), misses, temps


def census_line(named: int, reachable: int, misses: list[str], temps: list[str]) -> str:
    line = f"named {named}, reachable {reachable}"
    for word, names in ((" missing: ", misses), (" in a temp folder, gone at the next restart: ", temps)):
        line += (word + ", ".join(names[:10]) + (" ..." if len(names) > 10 else "")) if names else ""
    return line


def reply(ev: dict) -> dict | None:
    if ev.get("hook_event_name") != "Stop":
        return None
    top = kit.root(ev)
    where = top / FILE
    if not where.is_file() or time.time() - where.stat().st_mtime > FRESH:
        return None
    found = census_of(top, where.read_text(encoding="utf-8", errors="replace"))
    if not found[2] and not found[3]:
        return None
    return {"systemMessage": f"[handoff.census] {FILE.as_posix()} {census_line(*found)}"}


def cli(path: Path) -> int:
    top = kit.root({"cwd": str(path.resolve().parent)})
    found = census_of(top, path.read_text(encoding="utf-8", errors="replace"))
    print(census_line(*found))
    return 1 if found[2] or found[3] else 0


def selftest() -> int:
    top = kit.sandbox()
    (top / "present.py").write_text("print(1)\n", encoding="utf-8")
    head = kit.git(top, "rev-parse", "HEAD").strip()
    text = f"Read present.py and gone/missing.md. Head is sha:{head}. Old one sha:abcdef1 is gone.\n"
    (top / FILE).write_text(text, encoding="utf-8")
    named, reachable, misses = census_of(top, text)[:3]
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
    (top / "deep" / "er").mkdir(parents=True)
    (top / "deep" / "er" / "tool.py").write_text("1\n", encoding="utf-8")
    kit.git(top, "add", "deep")
    (top / FILE).write_text("Run tool.py, er/tool.py and .../er/tool.py on Node.js.\n", encoding="utf-8")
    bad += ["the end of a live path, or Node.js, was called missing"] * (reply({"hook_event_name": "Stop", "cwd": str(top)}) is not None)
    bad += ["another file's end was taken for it"] * (census_of(top, "see ool.py")[2] != ["ool.py"])
    other = kit.sandbox() / "a plan"                      # a folder beside the checkout, in the machine's temp folder
    other.mkdir()
    (other / "plan.md").write_text("the plan\n", encoding="utf-8")
    plan = (other / "plan.md").as_posix()
    live = f"See /present.py, `{(top / 'present.py').as_posix()}`, https://x.test/a/b.md and ~/c.md.\n"
    (top / FILE).write_text(live, encoding="utf-8")
    bad += ["a web address or a live full path was called missing"] * (reply({"hook_event_name": "Stop", "cwd": str(top)}) is not None)
    (top / FILE).write_text(f"The plan is in `{plan}`; the rest in /no/such/x.md and Q:/x/y.md and Q:\\x\\z.md.\n", encoding="utf-8")
    line = (reply({"hook_event_name": "Stop", "cwd": str(top)}) or {}).get("systemMessage", "")
    bad += [f"full paths were not looked up: {line!r}"] * (
        f"named 4, reachable 1 missing: /no/such/x.md, Q:/x/y.md, Q:\\x\\z.md in a temp folder, gone at the next restart: {plan}" not in line)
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
