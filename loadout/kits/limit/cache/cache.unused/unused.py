"""cache.unused: Lists start-file sections whose heading words never appear in the last N session transcripts.

    python -S -B .claude/hooks/unused.py REPO [--last N] [--projects DIR]
        prints `N hits  ## Heading (FILE:LINE)` for each section, the sections with 0 hits first; exit 0
    python unused.py --selftest

The start files are CLAUDE.md, CLAUDE.local.md and .claude/rules/*.md in REPO. A section is a `## ` heading and its body.
Its words are the heading's words of 4 or more letters, minus a few common ones. Transcripts are the N newest *.jsonl
files in DIR (default ~/.claude/projects/<REPO path with / as ->, the way Claude Code names the folder). A hit is a
transcript line that holds one of the words, case aside. A crude match, said so: a word in a tool call's text or in an
answer both count, and a word that is common in code will hit often. No transcripts: prints that and lists nothing, since
0 hits would then mean nothing.
Why: card 154 (bred from `index.cold` x `context-audit`, pollination): cold finds files that are not read; this child finds
start sections no recent session touched, which could leave the start. A section it calls unused must not be asked for in
the next 10 sessions; this piece cannot know that, so the finding is a lead, not a cut. Core only: the transcript match is
the word match above, not a reading of each session's task.
Cost every session: 0 at start (a command, not a hook). Stdlib only. Measured: not measured.
"""

import argparse
import re
import sys
import tempfile
from pathlib import Path

STOP = {"this", "that", "with", "from", "your", "when", "what", "have", "used", "uses", "only", "each", "them", "they"}
HEAD = re.compile(r"^## (.+)$")


def listed_start_files(repo: Path) -> list:
    found = [repo / "CLAUDE.md", repo / "CLAUDE.local.md"]
    found += sorted((repo / ".claude" / "rules").glob("*.md")) if (repo / ".claude" / "rules").is_dir() else []
    return [path for path in found if path.is_file()]


def sections(path: Path) -> list:
    """(heading, line number, words) for each `## ` heading in one file."""
    rows = []
    for number, line in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
        match = HEAD.match(line)
        if match:
            words = [w.lower() for w in re.findall(r"[A-Za-z]{4,}", match.group(1)) if w.lower() not in STOP]
            rows.append((match.group(1).strip(), number, words))
    return rows


def transcripts(folder: Path, last: int) -> list:
    if not folder.is_dir():
        return []
    return sorted(folder.glob("*.jsonl"), key=lambda p: p.stat().st_mtime, reverse=True)[:last]


def default_projects(repo: Path) -> Path:
    return Path.home() / ".claude" / "projects" / str(repo.resolve()).replace("/", "-")


def report(repo: Path, last: int, projects: Path) -> list:
    """(hits, heading, file:line) for every section; [] when there are no transcripts to read."""
    files = transcripts(projects, last)
    if not files:
        return []
    text = [line.lower() for path in files for line in path.read_text(encoding="utf-8", errors="replace").splitlines()]
    rows = []
    for path in listed_start_files(repo):
        for heading, number, words in sections(path):
            hits = sum(1 for line in text if any(w in line for w in words)) if words else 0
            rows.append((hits, heading, f"{path.relative_to(repo)}:{number}"))
    return sorted(rows)


def main(argv: list) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("repo")
    parser.add_argument("--last", type=int, default=10)
    parser.add_argument("--projects", type=Path)
    got = parser.parse_args(argv)
    repo = Path(got.repo)
    if not repo.is_dir():
        print(f"REFUSED: {repo} is not a folder")
        return 2
    rows = report(repo, got.last, got.projects or default_projects(repo))
    if not rows:
        print("no transcripts to read: nothing listed")
        return 0
    for hits, heading, where in rows:
        print(f"{hits} hits  ## {heading} ({where})")
    return 0


def selftest() -> int:
    bad = []
    with tempfile.TemporaryDirectory() as tmp:
        repo, projects = Path(tmp) / "repo", Path(tmp) / "projects"
        repo.mkdir()
        projects.mkdir()
        (repo / "CLAUDE.md").write_text("# top\n## Commands and tools\nrun the checks\n## Zebra quirks\nstripes\n",
                                        encoding="utf-8")
        (projects / "a.jsonl").write_text('{"text": "ran the commands before the tools"}\n', encoding="utf-8")
        rows = report(repo, 5, projects)
        got = {heading: hits for hits, heading, _ in rows}
        bad += [f"a used section scored {got.get('Commands and tools')}"] * (got.get("Commands and tools", 0) < 1)
        bad += ["an unused section did not score 0"] * (got.get("Zebra quirks") != 0)
        bad += ["the first row was not the least used"] * (not rows or rows[0][1] != "Zebra quirks")
        bad += ["the last N limit was ignored"] * (report(repo, 0, projects) != [])
        bad += ["no transcripts was listed as 0 hits"] * (report(repo, 5, Path(tmp) / "none") != [])
    for item in bad:
        print("  " + item)
    print("cache.unused FAILED" if bad else "cache.unused OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    if len(sys.argv) < 2:
        sys.exit("usage: unused.py REPO [--last N] [--projects DIR]")
    sys.exit(main(sys.argv[1:]))
