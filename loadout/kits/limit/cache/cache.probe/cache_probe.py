"""How much of a session's start was read from a cache an earlier session wrote? Request 1 of each transcript.

    python cache_probe.py [<transcript or folder> ...]  one line a session, oldest first, then the share over all;
                                                        nothing given: this project's six newest sessions
    python cache_probe.py --by-folder <folder> ...      start size by project: sessions, median / min / max tokens of
                                                        request 1, share read from cache. Helpers (subagents/) left out.
                                                        On ~/.claude/projects it is every repo's start, measured by code
                                                        (12 session cards measured it by hand, one "ok" turn each)
    python cache_probe.py --drift <request_a.json> <request_b.json>   two API request bodies (from a logging proxy):
                                                        where their cached prefix first differs and how much follows
    python cache_probe.py --rows <usage.txt>            the bench's rows that name a transcript still on disk: request
                                                        1 of each, the share by arm, and whether the transcript's input
                                                        side (read, written, fresh) equals the row's (exit 1 if not)

Request 1 is the first request of a transcript, a helper's too (a helper's transcript is a session of its own).
Its share is what it read from cache over all it sent (read, written and fresh input). A share near 1 means an
earlier session, in any folder, had written the same start within the cache's life; 0 means this one
paid to write it all. Request 1 and the sums are bill.py's (budget.bill), so the probe and the bill cannot disagree
on a transcript; ledger.warm takes request 1 from here.
Output is not compared: a bench transcript is `stream-json`, whose assistant events carry the output count of a
message's start, not its end.
Standard library only.
"""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOADOUT = None if HERE.parent.name == ".claude" else next((p for p in HERE.parents if p.name == "loadout"), None)   # in GithubMaster; installed (in .claude/hooks), None: all sits beside HERE and no folder above is asked
if LOADOUT:
    sys.path.append(str(LOADOUT))
    import settings_merge                                         # the one lookup: a piece by its name, at any depth
sys.path[:0] = [str(HERE)] + ([str(settings_merge.find_piece(n)) for n in ('budget.bill',)] if LOADOUT else [])   # installed: beside it. Here: its piece
import bill  # noqa: E402

def project_folder() -> Path:
    """Where Claude Code keeps the transcripts of the project this is run in: every sign of its path but letters and
    digits becomes `-` in the folder's name."""
    top = Path(os.environ.get("CLAUDE_PROJECT_DIR") or ".").resolve()
    return Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude") / "projects" / re.sub(r"[^A-Za-z0-9]", "-", str(top))


def newest(last: int = 1) -> list:
    """The project's `last` newest transcripts: the first is the session that is running, or ran last."""
    return sorted(project_folder().glob("*.jsonl"), key=lambda p: p.stat().st_mtime, reverse=True)[:last]


def started(path: Path) -> str:
    """The transcript's first timestamp, which orders sessions; "" when it has none."""
    with Path(path).open(encoding="utf-8", errors="replace") as lines:
        for line in lines:
            try:
                when = json.loads(line).get("timestamp") if '"timestamp"' in line else None
            except (ValueError, AttributeError):
                continue
            if when:
                return str(when)
    return ""


def opening(path: Path) -> tuple[str, dict] | None:
    """(when, request 1 as budget.bill counts it), or None when it holds none or cannot be read. Request 1 is the
    bill's first request; in a helper's own transcript, whose requests are all the helper's, its first of those."""
    try:
        got = bill.read(Path(path), nested=True)
        first = (got["turns"] or got.get("sides") or [None])[0]
        return (started(path), first) if first else None
    except OSError:
        return None


def share(turn: dict) -> float:
    return turn["read"] / max(1, bill.held(turn))


def probe(paths: list[Path]) -> list[str]:
    found = sorted((got[0], str(path), got[1]) for path in dict.fromkeys(Path(p).resolve() for p in paths)
                   if (got := opening(path)))       # a file named twice (itself and through its folder) counts once
    lines = [f"{when[:19] or '?':19} {share(c):6.1%} read  {c['read']:>9,} read {c['write_1h'] + c['write_5m']:>9,} "
             f"written  {path}" for when, path, c in found]
    read, sent = sum(c["read"] for *_, c in found), sum(bill.held(c) for *_, c in found)
    lines.append(f"{len(found)} starts: {read:,} of {sent:,} tokens read from cache ({read / max(1, sent):.1%})")
    return lines


def project(path: Path) -> str:
    """The project a transcript belongs to: the folder under ~/.claude/projects (its name), else its own folder."""
    for folder in Path(path).parents:
        if folder.parent.name == "projects":
            return folder.name
    return Path(path).parent.name


def by_folder(paths: list[Path]) -> list[str]:
    """Start size per project: request 1 of each session (helpers left out), as sent: read, written and fresh."""
    groups: dict = {}
    for path in dict.fromkeys(Path(p).resolve() for p in paths):
        if "subagents" in path.parts or not (got := opening(path)):
            continue
        groups.setdefault(project(path), []).append(got[1])
    lines = []
    for name, turns in sorted(groups.items(), key=lambda kv: -len(kv[1])):
        sizes = sorted(bill.held(t) for t in turns)
        read = sum(t["read"] for t in turns) / max(1, sum(sizes))
        lines.append(f"{name}: {len(sizes)} sessions, start median {sizes[len(sizes) // 2]:,} tokens "
                     f"(min {sizes[0]:,}, max {sizes[-1]:,}), {read:.1%} read from cache")
    return lines or ["no session transcripts found"]


def rows(usage: Path) -> tuple[list[str], int]:
    """Request 1 of every row whose transcript is on disk, by arm; and each row's counts against its transcript's.
    A blank, damaged or non-object line is no row."""
    lines, arms, differ = [], {}, 0
    for text in Path(usage).read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            row = json.loads(text)
            path = Path(str(row.get("transcript") or ""))
        except (ValueError, AttributeError):
            continue
        got = opening(path) if path.is_file() else None
        if not got:
            continue
        arms.setdefault(row.get("arm"), []).append(share(got[1]))
        kept = bill.read(path)
        total = {kind: sum(turn[kind] for turn in [*kept["turns"], kept["helpers"]]) for kind in bill.KINDS}
        mine = {"cache_read": total["read"], "cache_write": total["write_1h"] + total["write_5m"], "in": total["input"]}
        off = {name: (mine[name], row.get(name)) for name in mine if mine[name] != row.get(name)}
        differ += bool(off)
        lines.append(f"{row.get('arm')} {row.get('q')}: request 1 {share(got[1]):.1%} read; "
                     + (f"DIFFERS from the row (transcript, row): {off}" if off else "its input side equals the row's"))
    lines += [f"arm {arm}: {len(s)} rows, request 1 read {sum(s) / len(s):.1%} on average" for arm, s in arms.items()]
    return lines or ["no row names a transcript that is on disk"], differ


def flat(body: dict) -> list[tuple[str, str]]:
    """A request in the order the cache reads it (tools, then system, then messages), as (where, text) parts."""
    out = [(f"tools[{i}] {t.get('name', '')}", json.dumps(t, sort_keys=True)) for i, t in enumerate(body.get("tools") or [])]
    system = body.get("system") or []
    for i, b in enumerate([{"text": system}] if isinstance(system, str) else system):
        out.append((f"system[{i}]", b.get("text", json.dumps(b, sort_keys=True))))
    for i, m in enumerate(body.get("messages") or []):
        content = m.get("content")
        for j, b in enumerate([{"text": content}] if isinstance(content, str) else content or []):
            out.append((f"messages[{i}].{m.get('role', '')}[{j}]", b.get("text", json.dumps(b, sort_keys=True))))
    return out


def drift(a: dict, b: dict) -> list[str]:
    """First part where two starts differ, the character inside it, and the characters after that point: what a
    second session writes to the cache fresh although it sent the same start (about 4 characters a token)."""
    fa, fb = flat(a), flat(b)
    total = sum(len(t) for _, t in fb)
    seen = 0
    for (wa, ta), (wb, tb) in zip(fa, fb):
        if (wa, ta) != (wb, tb):
            k = next((i for i, (x, y) in enumerate(zip(ta, tb)) if x != y), min(len(ta), len(tb)))
            after = total - seen - k
            return [f"first difference: {wb} at character {k} of {len(tb)} ({wa if wa != wb else 'same part'} in A)",
                    f"  A: ...{ta[max(0, k - 40):k + 40]!r}", f"  B: ...{tb[max(0, k - 40):k + 40]!r}",
                    f"{seen + k:,} characters before it can be read from cache; {after:,} after it are written again "
                    f"(~{after // 4:,} tokens, {after / max(total, 1):.0%} of B)"]
        seen += len(tb)
    if len(fa) != len(fb):
        return [f"one is a prefix of the other: {len(fa)} parts against {len(fb)}; nothing differs inside the shared ones"]
    return ["the two requests are the same in every cached part"]


if __name__ == "__main__":
    if sys.argv[1:2] == ["--drift"]:
        if len(sys.argv) != 4:
            sys.exit(__doc__)
        print("\n".join(drift(*(json.loads(Path(x).read_text(encoding="utf-8")) for x in sys.argv[2:4]))))
        sys.exit(0)
    if sys.argv[1:2] == ["--by-folder"]:
        found = [Path(arg) for arg in sys.argv[2:]]
        if not found or any(not arg.exists() for arg in found):
            sys.exit(__doc__ if not found else "REFUSED: not found: " + ", ".join(str(a) for a in found if not a.exists()))
        print("\n".join(by_folder([p for arg in found for p in (sorted(arg.rglob("*.jsonl")) if arg.is_dir() else [arg])])))
        sys.exit(0)
    rowed = sys.argv[1:2] == ["--rows"]
    given = [Path(arg) for arg in sys.argv[1 + rowed:]] or ([] if rowed else newest(6))
    if not given and not rowed:
        sys.exit("no transcript of this project; give a file or a folder")
    if not given or rowed and len(given) != 1:
        sys.exit(__doc__)
    if any(not arg.exists() for arg in given):
        sys.exit("REFUSED: not found: " + ", ".join(str(arg) for arg in given if not arg.exists()))
    if rowed:
        out, bad = rows(given[0])
        print("\n".join(out))
        sys.exit(1 if bad else 0)
    print("\n".join(probe([p for arg in given for p in (sorted(arg.rglob("*.jsonl")) if arg.is_dir() else [arg])])))
