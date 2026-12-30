"""sleep.cards: counts the questions kept transcripts asked of each folder and prints each folder's top three.

    python -S -B .claude/hooks/sleep_cards.py [transcripts]    a folder of transcripts, or one transcript in it; without
                                                               it, this checkout's own folder under ~/.claude/projects
    python sleep_cards.py --selftest

A question is a line of a user message that ends in `?`. The folder it is asked of is the first two path parts of the
files the session touched (Read, Grep, Glob, Edit, Write) before the next question. An answer is a Read with offset and
limit in that stretch: `path:first-last`. A question asked in two or more of the newest 30 transcripts counts; each
folder's top three are printed as `N x question` and `  -> path:a-b`. A range is printed only when the file has those
lines now. It saves nothing: until 2026-12-23 it ran as a night job and kept a card a folder in ghm-night/cards/, which
only its own check opened (metabolismGHM).
"""

from __future__ import annotations

import collections
import json
import os
import re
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


def there(top: Path, span: str) -> bool:
    """The file has the lines of path:a-b now."""
    rel, _, rng = span.rpartition(":")
    a, _, b = rng.partition("-")
    try:
        return 1 <= int(a) <= int(b) <= len((top / rel).read_text(encoding="utf-8", errors="replace").splitlines())
    except (OSError, ValueError):
        return False


def cards(top: Path, where: Path) -> dict:
    """{folder: its card's lines}, from the newest 30 transcripts of the folder `where` (or beside the transcript it names)."""
    folder = where.parent if where.is_file() else where
    sessions = sorted(folder.glob("*.jsonl"), key=lambda p: p.stat().st_mtime)[-30:] if folder.is_dir() else []
    asked, spans = collections.defaultdict(collections.Counter), collections.defaultdict(collections.Counter)
    for s in sessions:
        seen = set()
        for q, folder, span in walk(s, top):
            if (folder, q) not in seen:
                asked[folder][q] += 1
                seen.add((folder, q))
            if span:
                spans[(folder, q)][span] += 1
    out = {}
    for folder, counts in sorted(asked.items()):
        rows = []
        for q, n in sorted(counts.items(), key=lambda x: (-x[1], x[0]))[:3]:
            if n < 2:
                break
            rows.append(f"{n} x {q}")
            rows += [f"  -> {s}" for s, _ in spans[(folder, q)].most_common(2) if there(top, s)]
        if rows:
            out[folder] = rows
    return out


def own_transcripts(top: Path) -> Path:
    """Where Claude Code keeps this checkout's transcripts: its path with every other sign as a dash."""
    base = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude") / "projects"
    return base / re.sub(r"[^A-Za-z0-9]", "-", str(top))


def selftest() -> int:
    import subprocess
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
    bad = ["a folder that is not there gave cards"] * bool(cards(top, folder / "none"))
    want = {"src": ["3 x where is the parser?", "  -> src/m.py:10-14"]}
    bad += [f"cards wrong: {cards(top, folder)}"] * (cards(top, folder) != want or cards(top, folder / "s0.jsonl") != want)
    (top / "src" / "m.py").write_text("short now\n", encoding="utf-8")
    bad += ["a range the file no longer has was printed"] * (cards(top, folder) != {"src": want["src"][:1]})
    said = subprocess.run([sys.executable, "-S", "-B", str(Path(__file__).resolve()), str(folder)], cwd=top, capture_output=True, text=True).stdout
    bad += [f"run by hand it printed {said!r}"] * (said.splitlines() != ["src", *want["src"][:1]])
    bad += ["it saved something"] * (kit.home(top) / "ghm-night").exists()
    return kit.report("sleep.cards", bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    top = kit.root({"cwd": os.getcwd()})
    where = Path(sys.argv[1]) if len(sys.argv) > 1 else own_transcripts(top)
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    print("\n".join(line for folder, rows in cards(top, where).items() for line in [folder, *rows])
          or f"sleep.cards: no question asked twice in the transcripts of {where}")
