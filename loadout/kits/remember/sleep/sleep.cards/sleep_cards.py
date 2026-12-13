"""sleep.cards: a night job that counts the questions kept transcripts asked of each folder and puts the top three on its card.

    python -S -B .claude/hooks/sleep_cards.py [transcript.jsonl]    the job sleep.runner runs (GHM_TRANSCRIPT otherwise)
    python sleep_cards.py check                                     lists card lines whose range changed or is gone
    python sleep_cards.py --selftest

A question is a line of a user message that ends in `?`. The folder it is asked of is the first two path parts of the
files the session touched (Read, Grep, Glob, Edit, Write) before the next question. An answer is a Read with offset and
limit in that stretch: `path:first-last`. A question asked in two or more of the transcripts beside the given one counts;
each folder's top three go to <git folder>/ghm-night/cards/<folder>.md as `N x question` and `  -> path:a-b sha`, the sha
being 8 hex of the range's text. A range is written only when the file has those lines now; `check` lists each card line
whose range is gone or whose text changed since (card 024's test, as a hash of the range). Silent with no transcripts.
"""

from __future__ import annotations

import collections
import hashlib
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402


def walk(transcript: Path, top: Path):
    """(question, folder, range or None) for each file touch after a question."""
    question = ""
    for raw in transcript.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            msg = json.loads(raw).get("message") or {}
        except (ValueError, AttributeError):
            continue
        body = msg.get("content")
        if msg.get("role") == "user" and isinstance(body, str):
            ask = [x.strip() for x in body.splitlines() if x.strip().endswith("?")]
            question = " ".join(ask[0].lower().split())[:120] if ask else question
        for block in body if isinstance(body, list) else []:
            args = block.get("input") or {} if isinstance(block, dict) and block.get("type") == "tool_use" else {}
            target = args.get("file_path") or args.get("path")
            if not question or not target:
                continue
            try:
                rel = Path(target).resolve().relative_to(top).as_posix() if os.path.isabs(target) else target
            except ValueError:
                continue
            parts = rel.split("/")
            span = f"{rel}:{args['offset']}-{args['offset'] + args['limit'] - 1}" if block.get("name") == "Read" and args.get("offset") and args.get("limit") else None
            yield question, "/".join(parts[:2]) if len(parts) > 2 else (parts[0] if len(parts) == 2 else "."), span


def stamp(top: Path, span: str) -> str | None:
    """8 hex of the text of path:a-b, or None when the file lacks those lines."""
    rel, _, rng = span.rpartition(":")
    a, _, b = rng.partition("-")
    try:
        lines = (top / rel).read_text(encoding="utf-8", errors="replace").splitlines()
        first, last = int(a), int(b)
    except (OSError, ValueError):
        return None
    return hashlib.sha1("\n".join(lines[first - 1:last]).encode()).hexdigest()[:8] if 1 <= first <= last <= len(lines) else None


def night(top: Path, transcript: str) -> int:
    path = Path(transcript) if transcript else None
    sessions = sorted(path.parent.glob("*.jsonl"), key=lambda p: p.stat().st_mtime)[-30:] if path and path.is_file() else []
    asked, spans = collections.defaultdict(collections.Counter), collections.defaultdict(collections.Counter)
    for s in sessions:
        seen = set()
        for q, folder, span in walk(s, top):
            if (folder, q) not in seen:
                asked[folder][q] += 1
                seen.add((folder, q))
            if span:
                spans[(folder, q)][span] += 1
    cards = kit.home(top) / "ghm-night" / "cards"
    made = 0
    for folder, counts in asked.items():
        rows = []
        for q, n in sorted(counts.items(), key=lambda x: (-x[1], x[0]))[:3]:
            if n < 2:
                break
            rows.append(f"{n} x {q}")
            rows += [f"  -> {s} {h}" for s, _ in spans[(folder, q)].most_common(2) if (h := stamp(top, s))]
        if rows:
            cards.mkdir(parents=True, exist_ok=True)
            (cards / (folder.replace("/", "_") + ".md")).write_text("\n".join(rows) + "\n", encoding="utf-8")
            made += 1
    return made


def check(top: Path) -> list:
    bad = []
    for card in sorted((kit.home(top) / "ghm-night" / "cards").glob("*.md")):
        for line in card.read_text(encoding="utf-8").splitlines():
            if line.startswith("  -> "):
                span, _, sha = line[5:].partition(" ")
                bad += [f"{card.name}: {span} changed or gone"] * (stamp(top, span) != sha)
    return bad


def selftest() -> int:
    import tempfile
    top = kit.sandbox().resolve()
    (top / "src").mkdir()
    (top / "src" / "m.py").write_text("".join(f"line {n}\n" for n in range(1, 41)), encoding="utf-8")
    folder = Path(tempfile.mkdtemp())
    say = lambda role, c: json.dumps({"message": {"role": role, "content": c}})
    use = lambda p, **kw: say("assistant", [{"type": "tool_use", "name": "Read", "input": {"file_path": str(top / p), **kw}}])
    asking = "\n".join([say("user", "Where is the parser?"), use("src/m.py", offset=10, limit=5), use("src/m.py", offset=100, limit=5)])
    for k in range(3):
        (folder / f"s{k}.jsonl").write_text(asking, encoding="utf-8")
    (folder / "once.jsonl").write_text(say("user", "A one-off question?") + "\n" + use("src/m.py", offset=1, limit=2), encoding="utf-8")
    bad = ["wrote with no transcript"] * (night(top, "") != 0)
    bad += ["cards made != 1"] * (night(top, str(folder / "s0.jsonl")) != 1)
    card = kit.home(top) / "ghm-night" / "cards" / "src.md"
    text = card.read_text(encoding="utf-8") if card.is_file() else ""
    bad += [f"card wrong: {text!r}"] * (not text.startswith("3 x where is the parser?\n  -> src/m.py:10-14 ") or "100-104" in text or "one-off" in text)
    bad += ["fresh card fails check"] * bool(check(top))
    (top / "src" / "m.py").write_text("changed\n" * 40, encoding="utf-8")
    bad += ["change not caught"] * (len(check(top)) != 1)
    return kit.report("sleep.cards", bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    top = kit.root({"cwd": os.getcwd()})
    if sys.argv[1:2] == ["check"]:
        print("\n".join(check(top)) or "sleep.cards: every range still holds")
    else:
        print(f"sleep.cards: {night(top, sys.argv[1] if len(sys.argv) > 1 else os.environ.get('GHM_TRANSCRIPT', ''))} cards")
