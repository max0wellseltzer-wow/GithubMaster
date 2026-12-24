"""Where did this session see that line, N turns ago? A trigram index over kept transcripts. Standard library only.

    python .claude/hooks/sessions.py build <transcript.jsonl> [...] [--db S]    index the lines of each transcript
    python .claude/hooks/sessions.py find  <words> [-n N] [--db S]              the lines that hold every word; with no --db,
                                                                             this project's transcripts not in the index too
    python .claude/hooks/sessions.py check <transcript.jsonl> [--gap 30]       20 lines seen --gap turns before the end

A transcript is the .jsonl Claude Code keeps under ~/.claude/projects/<folder>/. A turn is one assistant message (the
Nth one in the file); a user prompt or a tool result is filed under the turn that came before it. Every line of
text in a prompt, an answer, a tool call or a tool result is indexed once by content: a line seen again is not
stored again, and its first sight (session, turn, kind) is the one `find` prints, with how many times it was seen.
`find` looks the query's rarest trigrams up in one SQLite file, then OPENS each candidate line and keeps only
those that hold every word, so a decoy that holds a word's trigrams apart is never printed (exact, never fuzzy).
Without --db it needs no index: this project's transcripts that are newer than the index (all of them when there is
none) are read as they are, newest first, for LIVE seconds at most, and it says on stderr when some were left out.
The running session is left out (its question holds the words), and so are the words of the question itself ("what did
we say last session about X"), while others are left. It writes nothing.
Output: `<session id first 8> turn <n> <kind> x<seen>: <line cut at 160 characters>`; nothing found exits 1.
`check` is the card's floor on a real transcript: it takes 20 distinct lines of 25 to 160 characters and four or
more words from turns at least --gap turns before the last, asks `find` for each by a slice of its words, and
counts the lines found with the right turn. A line is not a candidate when its text was already seen at an earlier
turn (it would be named at that turn). Fewer than 20 such lines: prints what it found and exits 1, never a pass.
Why: a session that cannot find a line 30 turns back re-reads the file; this answers from a few result lines.
Cost every session: nothing at start, no hook. Not measured on the bench: no token saving is claimed.
"""

import argparse
import array
import hashlib
import json
import os
import re
import sqlite3
import sys
import time
import zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
if not (HERE / "trigram_index.py").is_file():   # in GithubMaster. Installed, it is beside this file, and what is BESIDE decides: a
    sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))   # folder named loadout above a checkout is a person's own
    import settings_merge  # noqa: E402                                              # (the tool failed there on every run; attack round 10)
    sys.path.insert(0, str(settings_merge.find_piece("index.trigram")))
sys.path.insert(0, str(HERE))
import trigram_index  # noqa: E402  its trigrams() and flat(): one definition of what a trigram is

DB = ".claude/sessions.sqlite"
LIVE = 2.0                             # seconds `find` may read transcripts that are in no index
ASKING = set("""a an the i we you it me my our us is was were are do did does have has had can could what which where when who why how that this about
in on at of for to from with and or say said says saying tell told talk talked spoke speak mention mentioned discuss discussed ask asked see saw seen find
found search look show remember recall last earlier previous past old older before ago session sessions chat chats conversation conversations
transcript transcripts""".split())
SHORT, LONG, RAREST = 4, 2000, 12      # characters: a line under SHORT is not indexed; over LONG is cut; trigrams looked up


def block_texts(event: dict):
    """(kind, text) for each piece of text in one transcript event."""
    message = event.get("message")
    body = message.get("content") if isinstance(message, dict) else None
    if isinstance(body, str):
        yield "prompt" if event.get("type") == "user" else "answer", body
    for block in body if isinstance(body, list) else []:
        if not isinstance(block, dict):
            continue
        kind = block.get("type")
        if kind == "text":
            yield "prompt" if event.get("type") == "user" else "answer", str(block.get("text", ""))
        elif kind == "tool_use":
            yield "call", json.dumps(block.get("input", {}), ensure_ascii=False)
        elif kind == "tool_result":
            inner = block.get("content")
            for part in inner if isinstance(inner, list) else [{"text": inner}]:
                yield "result", str(part.get("text", "")) if isinstance(part, dict) else str(part)


def turn_lines(transcript: Path):
    """(turn, kind, line) in file order. A cut or foreign line of the file is skipped."""
    turn = 0
    for raw in transcript.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            event = json.loads(raw)
        except ValueError:
            continue
        if not isinstance(event, dict):
            continue
        turn += event.get("type") == "assistant"
        for kind, text in block_texts(event):
            for line in text.splitlines():
                if len(line.strip()) >= SHORT:
                    yield turn, kind, line.strip()[:LONG]


def index_transcripts(transcripts: list, db_path: Path) -> tuple:
    """Index the transcripts; returns (lines seen, distinct lines kept). The index is rebuilt whole, then swapped in."""
    held, rows, seen = {}, {}, 0
    for transcript in transcripts:
        sid = Path(transcript).stem
        for turn, kind, line in turn_lines(Path(transcript)):
            seen += 1
            ident = hashlib.blake2b(line.encode("utf-8"), digest_size=8).hexdigest()
            if ident in rows:
                rows[ident][4] += 1
                continue
            rows[ident] = [len(rows), sid, turn, kind, 1, line]
            for t in trigram_index.trigrams(line):
                held.setdefault(t, array.array("I")).append(rows[ident][0])
    db_path.parent.mkdir(parents=True, exist_ok=True)
    new = db_path.with_suffix(".new")
    new.unlink(missing_ok=True)
    db = sqlite3.connect(new)
    db.execute("CREATE TABLE line (id INTEGER PRIMARY KEY, session TEXT, turn INTEGER, kind TEXT, seen INTEGER, text TEXT)")
    db.execute("CREATE TABLE tri (t TEXT PRIMARY KEY, n INTEGER, ids BLOB) WITHOUT ROWID")
    db.executemany("INSERT INTO line VALUES (?, ?, ?, ?, ?, ?)", rows.values())
    db.executemany("INSERT INTO tri VALUES (?, ?, ?)", ((t, len(i), zlib.compress(i.tobytes())) for t, i in held.items()))
    db.commit()
    db.close()
    try:
        new.chmod(0o600)      # it holds every line of the transcripts, secrets too: the owner alone reads it
    except OSError:
        pass
    new.replace(db_path)
    return seen, len(rows)


def lines_holding(db_path: Path, words: list, top: int = 10) -> list:
    """Lines that hold every word, earliest turn first: (session, turn, kind, seen, text)."""
    if not db_path.is_file():
        raise SystemExit("sessions: no index here; run: sessions.py build <transcript.jsonl>")
    db = sqlite3.connect(db_path)
    wanted = [trigram_index.flat(w) for w in words if trigram_index.flat(w)]
    maybe = None
    for word in (w for w in wanted if trigram_index.trigrams(w)):       # a word under 3 characters has no trigram: opened, not looked up
        rows = sorted(db.execute("SELECT n, ids FROM tri WHERE t = ?", (t,)).fetchone() or (0, b"") for t in trigram_index.trigrams(word))[:RAREST]
        ids = set(array.array("I", b"")) if not rows or not rows[0][0] else set.intersection(*(set(array.array("I", zlib.decompress(b))) for _, b in rows))
        maybe = ids if maybe is None else maybe & ids
    out = []
    for i in sorted(maybe or ()):
        row = db.execute("SELECT session, turn, kind, seen, text FROM line WHERE id = ?", (i,)).fetchone()
        if all(w in trigram_index.flat(row[4]) for w in wanted):          # open the line: the decoy is dropped here
            out.append(row)
    db.close()
    if maybe is None:
        raise SystemExit("sessions: a query needs a word of three characters or more")
    return sorted(out, key=lambda r: r[1])[:top]


def transcripts_here(since: float = 0.0) -> list:
    """This project's kept transcripts changed after `since`, newest first, the running session's left out."""
    top = Path(os.environ.get("CLAUDE_PROJECT_DIR") or ".").resolve()
    folder = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude") / "projects" / re.sub(r"[^A-Za-z0-9]", "-", str(top))
    found = [(p.stat().st_mtime, p) for p in folder.glob("*.jsonl") if p.stem != os.environ.get("CLAUDE_CODE_SESSION_ID")]
    return [p for when, p in sorted(found, reverse=True) if when > since]


def running_lines(transcripts: list, words: list) -> tuple:
    """(lines that hold every word, transcripts not reached in LIVE seconds), read from the transcripts themselves."""
    wanted, held, end = [trigram_index.flat(w) for w in words if trigram_index.flat(w)], {}, time.monotonic() + LIVE
    for at, transcript in enumerate(transcripts):
        if time.monotonic() > end:
            return [tuple(row) for row in held.values()], len(transcripts) - at
        for turn, kind, line in turn_lines(transcript):
            if time.monotonic() > end + LIVE:                    # one huge transcript: what it gave so far, and it counts as left out
                return [tuple(row) for row in held.values()], len(transcripts) - at
            if line in held:
                held[line][3] += 1
            elif wanted and all(w in trigram_index.flat(line) for w in wanted):
                held[line] = [transcript.stem, turn, kind, 1, line]
    return [tuple(row) for row in held.values()], 0


def find(words: list, top: int, db_path: Path | None) -> tuple:
    """(lines, transcripts left out): from the index named, or from this project's index and what is newer than it."""
    if db_path is not None:
        return lines_holding(db_path, words, top), 0
    words = [w for w in words if w.lower().strip("?!.,") not in ASKING] or words
    db_path = Path(DB)
    past = transcripts_here(db_path.stat().st_mtime if db_path.is_file() else 0.0)
    if not past or db_path.is_file():
        got = lines_holding(db_path, words, 1000)
    else:
        got = []
    more, left = running_lines(past, words)
    if not got and not more and any(" " in w.strip() for w in words):        # one argument with several words: each by itself
        return find(" ".join(words).split(), top, None)
    known = {row[4] for row in got}
    return sorted(got + [row for row in more if row[4] not in known], key=lambda r: r[1])[:top], left


def floor_check(transcript: Path, gap: int, db_path: Path) -> tuple:
    """(lines asked, lines found at the right turn) for up to 20 lines seen at least `gap` turns before the end."""
    rows = list(turn_lines(transcript))
    last = max((t for t, _, _ in rows), default=0)
    first_turn: dict = {}
    for turn, _kind, line in rows:
        first_turn.setdefault(line, turn)
    picked, step = [], max(1, len(rows) // 400)
    for turn, _kind, line in rows[::step]:
        if (first_turn[line] == turn and last - turn >= gap and 25 <= len(line) <= 160 and line not in picked
                and len(line.split()) >= 4 and sum(1 for r in rows if r[2] == line) == 1):
            picked.append(line)
    picked = picked[:20]
    index_transcripts([transcript], db_path)
    right = 0
    for line in picked:
        words = [w for w in line.split() if len(w) >= 3][:6]
        got = lines_holding(db_path, words, 50)
        right += any(r[4] == line and r[1] == first_turn[line] for r in got)
    return len(picked), right


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="do", required=True)
    b = sub.add_parser("build")
    b.add_argument("transcripts", nargs="+")
    f = sub.add_parser("find")
    f.add_argument("words", nargs="+")
    f.add_argument("-n", type=int, default=10)
    c = sub.add_parser("check")
    c.add_argument("transcript")
    c.add_argument("--gap", type=int, default=30)
    for p in (b, f, c):
        p.add_argument("--db", type=Path, default=None if p is f else Path(DB))
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if a.do == "build":
        seen, kept = index_transcripts([Path(t) for t in a.transcripts], a.db)
        print(f"{seen} lines seen, {kept} kept once each: {a.db}")
        return 0
    if a.do == "check":
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            asked, right = floor_check(Path(a.transcript), a.gap, Path(tmp) / "c.sqlite")
        print(f"{right} of {asked} lines seen at least {a.gap} turns before the end were found at the right turn")
        return 0 if asked == 20 and right == 20 else 1
    got, left = find(a.words, a.n, a.db)
    if left:
        print(f"sessions: {left} older transcripts not looked at; `sessions.py build <transcripts>` indexes them", file=sys.stderr)
    for session, turn, kind, seen, text in got:
        print(f"{session[:8]} turn {turn} {kind} x{seen}: {text[:160]}")
    return 0 if got else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except SystemExit as stop:
        if not isinstance(stop.code, str):
            raise
        print(stop.code, file=sys.stderr)
        sys.exit(2)
