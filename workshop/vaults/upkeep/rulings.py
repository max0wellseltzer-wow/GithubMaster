"""Max's rulings and open asks, pulled by code from the handoff notes: proposed practice rows, and every quote of his checked against a note.

    python -B workshop/vaults/upkeep/rulings.py                    proposed rows for loadout/practices/README.md, then the asks
    python -B workshop/vaults/upkeep/rulings.py quotes             every 'Max, <date>: "..."' in code and docs, flagged when no note holds it
    ... [--notes <dir>]... [--transcripts <dir>]                    other note folders (default: perm handoffs and handoffs/); transcripts too
    python -B workshop/vaults/upkeep/rulings.py --selftest

Rows: his words are taken only from a note's sections that say they hold them ('Everything Max typed', 'Max's words',
'What Max said', 'What Max asked', 'Max's last order', 'Goal, in Max's words'), and from the prompts in a transcript, read
by cache.handoff's session_facts. Each comes out verbatim, with the note's date and session id; one already in
practices is marked so. A row is a proposal: Max accepts each by hand. This writes nothing into practices.
Asks: each quote is 'done' when a commit message in any branch holds it, 'closed' when a note's Closed section holds it,
else 'open'. A commit that did the ask without quoting it is not seen, so 'open' means 'no commit quotes it', no more.
Quotes: a quote counts as found when its first line, letters and digits only, is in a note or a transcript prompt; a
first line under SHORT words is reported as too short to check. Not
caught: a quote of his in a form other than 'Max, <date>: "' or 'Max's word, <date>: "'.
Standard library only.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "loadout" / "kits" / "limit" / "cache" / "cache.handoff"))
import idle_handoff  # noqa: E402  (session_facts: the prompts Max typed, from a transcript)

NOTES = ("workshop/vaults/perm handoffs", "handoffs")
PRACTICES = "loadout/practices/README.md"
HIS = re.compile(r"Everything Max typed|Max's words|What Max (said|asked)|Max's last order|Max's standing rules", re.I)
CITED = re.compile(r"Max(?:'s word)?, (\d{4}-\d\d-\d\d)[^\"\n]{0,3}:\s*(\\?)\"(.*)")
SHORT = 4       # words: a cited first line shorter than this matches too much to count as found
LONG = 600      # characters: a prompt this long is most likely pasted text, not a ruling; it is still shown


def plain(text: str) -> str:
    """Letters and digits only, lower case, one space between words: the form two quotes are compared in."""
    return " ".join(re.findall(r"[a-z0-9]+", text.lower()))


def holds(text: str, key: str) -> bool:
    """True when plain text holds the plain key as whole words ('yes' is not in 'yesterday')."""
    return bool(key) and f" {key} " in f" {text} "


def note_sections(text: str) -> list[tuple[str, str]]:
    """A note's sections: (heading, body) for every '#' heading."""
    out, head, body = [], "", []
    for line in text.splitlines():
        if line.startswith("#"):
            out.append((head, "\n".join(body)))
            head, body = line.lstrip("#").strip(), []
        else:
            body.append(line)
    return out + [(head, "\n".join(body))]


def front(path: Path, text: str) -> tuple[str, str]:
    """A note's date and session: from its front matter, else from its file name."""
    date = re.search(r"^date: *(\S+)", text, re.M)
    session = re.search(r"^session: *(\S+)", text, re.M)
    parts = path.stem.split("_")
    return (date.group(1) if date else parts[0][:10],
            (session.group(1)[:8] if session else (parts[2] if len(parts) > 2 else "")))


def typed_items(body: str) -> list[str]:
    """The numbered prompts of an 'Everything Max typed' block, each without its outer quotes.

    A prompt starts only at the next number in order followed by a quote, so a pasted prompt holding its own
    numbered list stays one prompt."""
    items, at, number = [], None, 1
    for match in re.finditer(r'(?m)^(\d+)\. (?=")', body):
        if int(match.group(1)) != number:
            continue
        if at is not None:
            items.append(body[at:match.start()])
        at, number = match.end(), number + 1
    items += [body[at:]] if at is not None else []
    out = []
    for item in items:
        item = item.strip()
        if item.startswith('"') and item.endswith('"') and len(item) > 1:
            out.append(item[1:-1])
    return out


def quoted(body: str) -> list[str]:
    """Every "..." span in a section, across line breaks; HTML comments left out."""
    body = re.sub(r"<!--.*?-->", "", body, flags=re.S)
    return [" ".join(found.split()) for found in re.findall(r'"([^"]{3,}?)"', body, re.S)]


def note_quotes(path: Path) -> list[dict]:
    """Max's words in one note, each with the note's date, session id, file and the heading it sat under."""
    text = path.read_text(encoding="utf-8", errors="replace")
    date, session = front(path, text)
    out = []
    for head, body in note_sections(text):
        if not (HIS.search(head) or head.startswith("Goal, in Max's words")):
            continue
        found = typed_items(body) if head.startswith("Everything Max typed") else quoted(body)
        out += [{"text": said, "date": date, "session": session, "note": path.name, "heading": head} for said in found]
    for match in CITED.finditer(text):                        # 'Max, <date>: "..."' anywhere in the note, at its own date
        said = re.split(r'(?<!\\)"', match.group(3))[0].strip()
        if said and re.search(r'(?<!\\)"', match.group(3)):        # whole on its line; a quote cut by a line break is left out
            out.append({"text": said, "date": match.group(1), "session": session, "note": path.name, "heading": "cited"})
    return out


def note_files(dirs: list[Path]) -> list[Path]:
    """The notes in the given folders and their subfolders: dated .md files only."""
    found = []
    for folder in dirs:
        if folder.is_dir():
            found += sorted(p for p in folder.rglob("*.md") if re.match(r"\d{4}-\d\d-\d\d_", p.name))
    return found


def transcript_quotes(folder: Path | None) -> list[dict]:
    """Every prompt typed in the transcripts of a folder, read by idle_handoff.session_facts.

    A subagent's transcript is left out: its prompts were written by a session or a workflow, not typed by Max."""
    out = []
    for log in sorted(folder.rglob("*.jsonl")) if folder and folder.is_dir() else []:
        if "subagents" in log.relative_to(folder).parts:
            continue
        typed, _edited, began = idle_handoff.session_facts(str(log))
        out += [{"text": said, "date": began[:10], "session": log.stem[:8], "note": log.name, "heading": "transcript"}
                for said in typed]
    return out


def harvest(dirs: list[Path], transcripts: Path | None = None) -> list[dict]:
    """Max's words from every note and transcript, one entry per quote, kept at its earliest date, with how often it was seen."""
    kept: dict[str, dict] = {}
    for one in [q for path in note_files(dirs) for q in note_quotes(path)] + transcript_quotes(transcripts):
        key = plain(one["text"])
        if len(key) < 3:
            continue
        if key not in kept or one["date"] < kept[key]["date"]:
            one["seen"] = kept.get(key, {}).get("seen", 0)
            kept[key] = one
        kept[key]["seen"] = kept[key].get("seen", 0) + 1
    return sorted(kept.values(), key=lambda q: (q["date"], q["note"]))


def closed_text(dirs: list[Path]) -> str:
    """The Closed sections of every note, in plain form."""
    return " | ".join(plain(body) for path in note_files(dirs)
                      for head, body in note_sections(path.read_text(encoding="utf-8", errors="replace")) if "closed" in head.lower())


def commit_text(repo: Path) -> str:
    """Every commit message on every branch, in plain form; '' where git fails."""
    try:
        done = subprocess.run(["git", "log", "--all", "--format=%B"], cwd=repo, capture_output=True, text=True,
                              encoding="utf-8", errors="replace", timeout=60)
        return plain(done.stdout) if done.returncode == 0 else ""
    except (OSError, subprocess.TimeoutExpired):
        return ""


def standing(quote: dict, commits: str, closed: str) -> str:
    """done / closed / open for one ask: by its words in a commit message, then in a note's Closed section."""
    key = " ".join(plain(quote["text"]).split()[:40])
    return "done" if holds(commits, key) else "closed" if holds(closed, key) else "open"


def ruled(practices: Path) -> str:
    """The practice rows already there, in plain form."""
    return plain(practices.read_text(encoding="utf-8", errors="replace")) if practices.is_file() else ""


def rows_report(quotes: list[dict], commits: str, closed: str, have: str) -> str:
    """The proposed practice rows, then the roll-up of asks."""
    lines = ["Proposed rows for loadout/practices/README.md (proposals: Max accepts each by hand; nothing is written).",
             "| About | Max's words | Date | Session | From |", "|---|---|---|---|---|"]
    tally = {"done": 0, "open": 0, "closed": 0}
    asks = []
    for q in quotes:
        mark = " (already a row)" if holds(have, plain(q["text"])) else ""
        mark += " (long: likely pasted text)" if len(q["text"]) > LONG else ""
        words = q["text"].replace("|", "\\|").replace("\n", " ")
        lines.append(f"| (Max to name) | \"{words}\"{mark} | {q['date']} | {q['session']} | {q['note']} |")
        state = standing(q, commits, closed)
        tally[state] += 1
        asks.append(f"{state:6} {q['date']} {q['session']:8} \"{words[:100]}{'…' if len(words) > 100 else ''}\"")
    lines += ["", f"Asks: {len(quotes)} quotes; done {tally['done']} (a commit message quotes it), "
                  f"closed {tally['closed']} (a note's Closed section quotes it), open {tally['open']} (neither)."] + asks
    return "\n".join(lines)


def cited(root: Path, skip: list[Path]) -> list[tuple[str, int, str, str]]:
    """Every 'Max, <date>: "..."' in the repo's code and docs, outside the notes: (file, line, date, first line of the quote)."""
    try:
        listed = subprocess.run(["git", "ls-files", "--cached", "--others", "--exclude-standard"], cwd=root,
                                capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60).stdout.splitlines()
    except (OSError, subprocess.TimeoutExpired):
        listed = []
    skip = [s.resolve() for s in skip] + [Path(__file__).resolve()]
    out = []
    for name in listed:
        path = (root / name).resolve()
        if path.suffix not in (".py", ".md", ".txt", ".json") or any(path == s or s in path.parents for s in skip):
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        for number, line in enumerate(text.splitlines(), 1):
            for match in CITED.finditer(line):
                close = r'\\"' if match.group(2) else r'(?<!\\)"'          # a JSON string escapes its quotes
                words = re.split(close, match.group(3))[0].split("\\n")[0].replace('\\"', '"').rstrip("\\ ")
                out.append((name, number, match.group(1), words))
    return out


def quotes_report(found: list[tuple[str, int, str, str]], corpus: str) -> str:
    """Each cited quote, flagged when no note or transcript holds its first line; then the count."""
    lines, missing, short = [], [], 0
    for name, number, date, words in found:
        key = plain(words)
        state = "SHORT  " if len(key.split()) < SHORT else "found  " if holds(corpus, key) else "NO NOTE"
        short += state == "SHORT  "
        missing += [f"  {name}:{number}"] * (state == "NO NOTE")
        lines.append(f"{state} {name}:{number} Max, {date}: \"{words[:90]}\"")
    return "\n".join(lines + [f"\n{len(found)} quotes cited; {short} too short on their first line to check; "
                               f"{len(missing)} found in no note or transcript:"] + missing)


def corpus_of(dirs: list[Path], transcripts: Path | None) -> str:
    """Every note's whole text and every transcript prompt, in plain form."""
    texts = [p.read_text(encoding="utf-8", errors="replace") for p in note_files(dirs)]
    return " | ".join(plain(t) for t in texts + [q["text"] for q in transcript_quotes(transcripts)])


def selftest() -> int:
    """A made-up repo with two notes, a transcript, a practice and a cited quote; 0 when every reading comes out right."""
    bad, tmp = [], Path(tempfile.mkdtemp())
    notes = tmp / "notes"
    notes.mkdir()
    (notes / "2026-01-02_0900_abcd1234_one.md").write_text(
        "---\ndate: 2026-01-02 09:00\nsession: abcd1234-0000\n---\n# Handoff\n## By code\n"
        "### Everything Max typed this session, in order (2)\n\n1. \"keep the red one\"\n"
        "2. \"@\"C:\\x.md\" read it\nand then build\"\n3. \"the plan:\n1. \"Merge it.\"\n2. Ship it.\nend\"\n### Commits\n- a1 \"not his\"\n"
        "## Waiting on Max\n- \"a question of the session\"\n| a gate | Max, 2026-01-01: \"one more rule.\" kept |\n## Closed: do not reopen unless\n- keep the red one: done\n",
        encoding="utf-8")
    (notes / "2026-01-03_1000_ffff0000_two.md").write_text(
        "# Handoff\n## Max's words this session, verbatim\n- \"keep the red one\"\n- \"yes\"\n- \"paint it blue,\n  not green\" (his)\n"
        "## Goal, in Max's words\n<!-- \"not this\" -->\n\"ship it\"\n", encoding="utf-8")
    (notes / "README.md").write_text("\"not a note\"\n", encoding="utf-8")
    logs = tmp / "logs"
    logs.mkdir()
    (logs / "99998888-x.jsonl").write_text(json.dumps({"type": "user", "uuid": "u", "timestamp": "2026-01-04T00:00:00Z",
                                                       "message": {"content": "only in a transcript"}}) + "\n", encoding="utf-8")
    (logs / "99998888-x" / "subagents").mkdir(parents=True)
    (logs / "99998888-x" / "subagents" / "agent-1.jsonl").write_text(json.dumps({"type": "user", "uuid": "v",
        "timestamp": "2026-01-04T00:00:00Z", "message": {"content": "a workflow wrote this"}}) + "\n", encoding="utf-8")
    quotes = harvest([notes], logs)
    texts = [q["text"] for q in quotes]
    want = ["keep the red one", '@"C:\\x.md" read it\nand then build', "paint it blue, not green", "ship it", "only in a transcript", "one more rule.",
            'the plan:\n1. "Merge it."\n2. Ship it.\nend', "yes"]
    bad += [f"missing: {w!r}" for w in want if w not in texts]
    bad += [f"not his, taken: {t!r}" for t in texts if t in ("not his", "a question of the session", "not this", "not a note", "a workflow wrote this")]
    red = next((q for q in quotes if q["text"] == "keep the red one"), {})
    bad += ["a quote was not kept at its earliest note"] * (red.get("date", "")[:10] != "2026-01-02" or red.get("session") != "abcd1234")
    bad += ["a quote seen twice was not counted twice"] * (red.get("seen") != 2)
    two = next((q for q in quotes if q["text"] == "ship it"), {})
    bad += ["a note with no front matter got no date or session"] * (two.get("date") != "2026-01-03" or two.get("session") != "ffff0000")
    report = rows_report(quotes, plain("paint it blue, not green\nyesterday\nCo-Authored-By"), closed_text([notes]),
                         plain('| x | "ship it" | 2026-01-03 |'))
    bad += ["the ask in a commit is not done"] * ('done   2026-01-03 ffff0000 "paint it blue' not in report)
    bad += ["the ask in a Closed section is not closed"] * ('closed 2026-01-02 abcd1234 "keep the red one"' not in report)
    bad += ["an ask in neither is not open"] * ('open   2026-01-03 ffff0000 "ship it"' not in report)
    bad += ["a quote already in practices is not marked"] * ('"ship it" (already a row)' not in report)
    bad += ["the roll-up count is wrong"] * ("8 quotes; done 1" not in report or "open 6" not in report)
    bad += ["a short ask matched inside a longer word"] * ('open   2026-01-03 ffff0000 "yes"' not in report)
    code = tmp / "code"
    code.mkdir()
    subprocess.run(["git", "init", "-q", str(code)], capture_output=True)
    (code / "a.py").write_text('CAP = 1  # Max, 2026-01-02: "keep the red one"\n'
                               'X = 2  # Max, 2026-01-05: "words he never typed\n#  over two lines"\n', encoding="utf-8")
    (code / "b.json").write_text('{"d": "Max\'s word, 2026-01-03: \\"paint it blue, not\\ngreen\\""}\n', encoding="utf-8")
    found = cited(code, [])
    seen = {(f, n): w for f, n, _d, w in found}
    bad += [f"cited quotes misread: {seen}"] * (seen != {("a.py", 1): "keep the red one", ("a.py", 2): "words he never typed",
                                                         ("b.json", 1): "paint it blue, not"})
    checked = quotes_report(found, corpus_of([notes], logs))
    bad += ["a quote in a note was flagged"] * ("NO NOTE a.py:1" in checked)
    bad += ["a quote in no note was not flagged"] * ("NO NOTE a.py:2" not in checked)
    bad += ["the unmatched count is wrong"] * ("3 quotes cited; 0 too short on their first line to check; 1 found in no note" not in checked)
    for line in bad:
        print("FAIL", line)
    print("rulings selftest:", "ok" if not bad else f"{len(bad)} failed")
    return 1 if bad else 0


def main(argv: list[str]) -> int:
    """The command line: rows and asks by default, 'quotes' for the cited-quote check."""
    if argv[:1] == ["--selftest"]:
        return selftest()
    dirs, transcripts, mode, rest = [], None, "rows", list(argv)
    while rest:
        word = rest.pop(0)
        if word == "--notes" and rest:
            dirs.append(Path(rest.pop(0)))
        elif word == "--transcripts" and rest:
            transcripts = Path(rest.pop(0))
        elif word == "quotes":
            mode = "quotes"
        else:
            print(__doc__.split("\n\n")[1])
            return 2
    dirs = dirs or [ROOT / d for d in NOTES]
    if mode == "quotes":
        print(quotes_report(cited(ROOT, dirs), corpus_of(dirs, transcripts)))
    else:
        print(rows_report(harvest(dirs, transcripts), commit_text(ROOT), closed_text(dirs), ruled(ROOT / PRACTICES)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
