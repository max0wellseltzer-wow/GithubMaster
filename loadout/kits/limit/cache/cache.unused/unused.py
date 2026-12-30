"""cache.unused: Lists the blocks of start text no session acted on in the last N transcripts.

    python -S -B .claude/hooks/unused.py [REPO] [--last N] [--projects DIR] [--names STATE.json] [--tsv FILE]
        `seen acted bytes  block` for each block of start text, the blocks never acted on first; exit 0. A block is a
        `## ` section of a loaded instruction file (CLAUDE.md, the rules), or the text one SessionStart hook gave (with
        --names, cache.startpack's <git-dir>/ghm-startpack.json, a packet is split back into its hooks by each hook's
        first line). A session acted on a block when one of the block's handles (a `backticked` span, a path, a .py/.md
        name) appears in a tool call the session made. A block that names no handle leaves no trace when it is followed
        (`Never edit by hand`), so it is listed last as `cannot tell`, never as unused. --tsv writes `block<TAB>seen<TAB>
        acted`, which `cache_startpack.py demote --rent FILE` reads.
    python unused.py --selftest

Transcripts are the N (10) newest *.jsonl files in DIR (default: this repo's folder under ~/.claude/projects, where every
sign of the path but letters and digits is a `-`). No transcripts: prints that and lists nothing.
--acted is still taken and changes nothing: until 2026-12-24 the default counted words of a heading in the transcript
lines, and since Claude Code writes CLAUDE.md's own text into every transcript no section could ever score 0.
Why: card 154 (bred from `index.cold` x `context-audit`, pollination): cold finds files that are not read; this child finds
start sections no recent session touched, which could leave the start. The finding is a lead, not a cut.
Cost every session: 0 at start (a command, not a hook). Stdlib only. Measured: not measured.
"""

import argparse
import json
import os
import re
import sys
import tempfile
from pathlib import Path


def transcripts(folder: Path, last: int) -> list:
    if not folder.is_dir():
        return []
    return sorted(folder.glob("*.jsonl"), key=lambda p: p.stat().st_mtime, reverse=True)[:last]


def default_projects(repo: Path) -> Path:
    home = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")
    return home / "projects" / re.sub(r"[^A-Za-z0-9]", "-", str(repo.resolve()))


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
    """(seen, acted, bytes, label, has a handle) per block over the transcripts: first those never acted on, last those
    with no handle, of which nothing can be said."""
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
            got = tally.setdefault(label, [0, 0, 0, False])
            got[3] = got[3] or bool(handles(text))
            got[0] += 1
            got[1] += any(h in calls for h in handles(text))
            got[2] = max(got[2], len(text.encode("utf-8")))
    return sorted(((seen, did, size, label, told) for label, (seen, did, size, told) in tally.items()), key=lambda r: (not r[4], r[1], -r[2]))


def main(argv: list) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("repo", nargs="?", default=".")
    parser.add_argument("--last", type=int, default=10)
    parser.add_argument("--projects", type=Path)
    parser.add_argument("--acted", action="store_true")          # the only mode now; taken for the notes that name it
    parser.add_argument("--names", type=Path)
    parser.add_argument("--tsv", type=Path)
    got = parser.parse_args(argv)
    repo = Path(got.repo)
    if not repo.is_dir():
        print(f"REFUSED: {repo} is not a folder")
        return 2
    try:
        names = {k: v.get("head", "") for k, v in json.loads(got.names.read_text(encoding="utf-8")).items()} if got.names else {}
    except (OSError, ValueError, AttributeError):
        names = {}
    files = transcripts(got.projects or default_projects(repo), got.last)
    rows = acted(files, names)
    if not rows:
        print("no transcripts to read: nothing listed")
        return 0
    if not got.tsv:
        print(f"start text in the last {len(files)} sessions; acted = a session ran or opened something the block names")
    for seen, did, size, label, told in rows:
        print(f"{seen} seen {did} acted {size} B  {label}" if told else f"{seen} seen, cannot tell, {size} B  {label}")
    if got.tsv:
        got.tsv.write_text("".join(f"{label}\t{seen}\t{did}\n" for seen, did, _, label, _ in rows), encoding="utf-8")
    return 0


def selftest() -> int:
    bad = []
    with tempfile.TemporaryDirectory() as tmp:
        repo, projects = Path(tmp) / "repo", Path(tmp) / "projects"
        repo.mkdir()
        projects.mkdir()
        bad += ["no transcripts was listed as unused"] * (acted(transcripts(Path(tmp) / "none", 5), {}) != [])
        bad += ["a repo path with a dot or an underscore is not named as Claude Code names it"] * (
            not default_projects(Path(tmp) / "my.repo_x").name.endswith("-my-repo-x"))
        att = lambda kind, **kw: json.dumps({"type": "attachment", "attachment": {"type": kind, **kw}})
        call = lambda text: json.dumps({"message": {"role": "assistant", "content": [
            {"type": "tool_use", "name": "Bash", "input": {"command": text}}]}})
        start = [att("instructions", files=[{"path": "/r/CLAUDE.md", "content":
                     "# top\n## Tools\nrun `fractal.py find` first\n## Idle\nnothing to do with `zebra stripes`\n## Tone\nwrite plainly, never shout\n"}]),
                 att("hook_success", hookName="SessionStart:startup", hookEvent="SessionStart",
                     content="MEMORY: add with `memory.py add`\n\nPRESET x\nrun loadout/x/y.py first")]
        for n in range(3):
            (projects / f"s{n}.jsonl").write_text("\n".join(start + [call("python fractal.py find words"),
                                                  call("python loadout/x/y.py")] * (n > 0)) + "\n", encoding="utf-8")
        rows = acted(transcripts(projects, 10), {"memory.py": "memory: add with memory.py add", "preset": "preset x"})
        got = {label: (seen, did) for seen, did, _, label, _ in rows}
        bad += [f"genome: a rule that names nothing was called unused: {rows}"] * ([r[3] for r in rows if not r[4]] != ["CLAUDE.md ## Tone", "CLAUDE.md"] or [r[4] for r in rows] != sorted((r[4] for r in rows), reverse=True))
        bad += ["the last N limit was ignored"] * (acted(transcripts(projects, 0), {}) != [])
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
    sys.exit(main(sys.argv[1:]))
