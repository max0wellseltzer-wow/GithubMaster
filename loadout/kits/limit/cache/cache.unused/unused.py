"""cache.unused: Lists start-file sections whose heading words never appear in the last N session transcripts.

    python -S -B .claude/hooks/unused.py REPO [--last N] [--projects DIR]
        prints `N hits  ## Heading (FILE:LINE)` for each section, the sections with 0 hits first; exit 0
    python -S -B .claude/hooks/unused.py REPO --acted [--last N] [--projects DIR] [--names STATE.json] [--tsv FILE]
        the prompt-genome ledger (idea C1, 2026-12-18): `seen acted bytes  block` for each block of start text, the
        blocks never acted on first. A block is a `## ` section of a loaded instruction file, or the text one SessionStart
        hook gave (with --names, cache.startpack's <git-dir>/ghm-startpack.json, a packet is split back into its
        hooks by each hook's first line). A session acted on a block when one of the block's handles (a `backticked`
        span, a path, a .py/.md name) appears in a tool call the session made later. --tsv writes `block<TAB>seen<TAB>
        acted`, which `cache_startpack.py demote --rent FILE` reads. Stronger than the word match above: an answer
        that only mentions a word does not count, a command run does.
    python unused.py --selftest

The start files are CLAUDE.md, CLAUDE.local.md and .claude/rules/*.md in REPO. A section is a `## ` heading and its body.
Its words are the heading's words of 4 or more letters, minus a few common ones. Transcripts are the N newest *.jsonl
files in DIR (default ~/.claude/projects/<REPO path with every sign but a letter or digit as ->, the way Claude Code names the folder). A hit is a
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
import json
import os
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
    base = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude") / "projects"
    return base / re.sub(r"[^A-Za-z0-9]", "-", str(repo.resolve()))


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


HANDLE = re.compile(r"`([^`\n]{4,80})`|((?:[\w.-]+/)+[\w.-]+|[\w-]+\.(?:py|md|txt|json|sh))")


def handles(text: str) -> set:
    """What a session would type if it acted on this text: backticked spans, paths, file names."""
    out = set()
    for tick, path in HANDLE.findall(text):
        item = (tick or path).strip()
        if tick:
            item = item.split()[0] if item.split() and len(item.split()[0]) >= 4 else item
        if len(item) >= 4:
            out.add(item.lower())
    return out


def blocks_of(rows: list, names: dict) -> list:
    """(label, text) for each block of start text in one transcript's rows."""
    out, heads = [], {head: name for name, head in names.items() if head}
    for row in rows:
        att = row.get("attachment") if isinstance(row, dict) else None
        if not isinstance(att, dict):
            continue
        if att.get("type") == "instructions":
            for f in att.get("files") or []:
                label, body = Path(str(f.get("path") or "?")).name, []
                for line in str(f.get("content") or "").splitlines() + ["## "]:
                    if line.startswith("## "):
                        out += [(label, "\n".join(body))] if body else []
                        label, body = f"{Path(str(f.get('path') or '?')).name} {line}", []
                    else:
                        body.append(line)
        elif str(att.get("type", "")).startswith("hook") and str(att.get("hookEvent") or att.get("hookName") or "").startswith("SessionStart"):
            text = str(att.get("content") or "")
            if not text.strip():
                continue
            label, body = None, []
            for para in text.split("\n\n"):
                first = next((l for l in para.splitlines() if l.strip()), "")
                hit = heads.get(" ".join(re.sub(r"^\s*(?:[-*+>]|\d+[.)])\s*", "", first).replace("**", "").replace("`", "").lower().split()))
                if hit or label is None:
                    out += [(label, "\n\n".join(body))] if body and label else []
                    label, body = hit or "hook: " + first[:50], []
                body.append(para)
            out += [(label, "\n\n".join(body))] if body else []
    return out


def acted(files: list, names: dict) -> list:
    """(seen, acted, bytes, label) per block over the transcripts, the blocks never acted on first."""
    tally: dict = {}
    for path in files:
        rows = []
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            try:
                rows.append(json.loads(line))
            except ValueError:
                continue
        calls = " ".join(json.dumps(part.get("input"), ensure_ascii=False).lower()
                         for row in rows if isinstance(row, dict) and isinstance(row.get("message"), dict)
                         and row["message"].get("role") == "assistant" and isinstance(row["message"].get("content"), list)
                         for part in row["message"]["content"] if isinstance(part, dict) and part.get("type") == "tool_use")
        for label, text in blocks_of(rows, names):
            got = tally.setdefault(label, [0, 0, 0])
            got[0] += 1
            got[1] += any(h in calls for h in handles(text))
            got[2] = max(got[2], len(text.encode("utf-8")))
    return sorted(((seen, did, size, label) for label, (seen, did, size) in tally.items()), key=lambda r: (r[1], -r[2]))


def main(argv: list) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("repo")
    parser.add_argument("--last", type=int, default=10)
    parser.add_argument("--projects", type=Path)
    parser.add_argument("--acted", action="store_true")
    parser.add_argument("--names", type=Path)
    parser.add_argument("--tsv", type=Path)
    got = parser.parse_args(argv)
    repo = Path(got.repo)
    if not repo.is_dir():
        print(f"REFUSED: {repo} is not a folder")
        return 2
    if got.acted:
        try:
            names = {k: v.get("head", "") for k, v in json.loads(got.names.read_text(encoding="utf-8")).items()} if got.names else {}
        except (OSError, ValueError, AttributeError):
            names = {}
        rows = acted(transcripts(got.projects or default_projects(repo), got.last), names)
        if not rows:
            print("no transcripts to read: nothing listed")
            return 0
        for seen, did, size, label in rows:
            print(f"{seen} seen {did} acted {size} B  {label}")
        if got.tsv:
            got.tsv.write_text("".join(f"{label}\t{seen}\t{did}\n" for seen, did, _, label in rows), encoding="utf-8")
        return 0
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
        att = lambda kind, **kw: json.dumps({"type": "attachment", "attachment": {"type": kind, **kw}})
        call = lambda text: json.dumps({"message": {"role": "assistant", "content": [
            {"type": "tool_use", "name": "Bash", "input": {"command": text}}]}})
        start = [att("instructions", files=[{"path": "/r/CLAUDE.md", "content":
                     "# top\n## Tools\nrun `fractal.py find` first\n## Idle\nnothing to do with `zebra stripes`\n"}]),
                 att("hook_success", hookName="SessionStart:startup", hookEvent="SessionStart",
                     content="MEMORY: add with `memory.py add`\n\nPRESET x\nrun loadout/x/y.py first")]
        for n in range(3):
            (projects / f"s{n}.jsonl").write_text("\n".join(start + [call("python fractal.py find words"),
                                                  call("python loadout/x/y.py")] * (n > 0)) + "\n", encoding="utf-8")
        got = {label: (seen, did) for seen, did, _, label in acted(transcripts(projects, 10), {"memory.py": "memory: add with memory.py add", "preset": "preset x"})}
        bad += [f"genome: a used section scored {got.get('CLAUDE.md ## Tools')}"] * (got.get("CLAUDE.md ## Tools") != (3, 2))
        bad += [f"genome: an unused section scored {got.get('CLAUDE.md ## Idle')}"] * (got.get("CLAUDE.md ## Idle") != (3, 0))
        bad += [f"genome: hook blocks not split by --names: {sorted(got)}"] * (got.get("memory.py") != (3, 0) or got.get("preset") != (3, 2))
        bad += ["genome: a word in an answer counted as acting"] * ("zebra" in "".join(handles("only `fractal.py find`")))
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
