"""handoff.pins: a summary block that copies a repo file becomes a pointer, `see path:first-last`, to those lines.

    python -S -B .claude/hooks/pins.py SUMMARY [REPO]   prints the summary with each copied block replaced
    python pins.py --selftest

A block is 3 or more consecutive lines that occur verbatim and in order in a text file of REPO. Files under .git or
.claude and files over 1 MB are skipped; the first file that holds the block wins. Each pointer names the lines it
replaces, so it resolves to the same text (exact). A summary with no copied block comes back unchanged.
Card 248. Bred from [found] x compact.drop (grafting): the handoff skill points at artifacts instead of copying; the
drop piece removes text; the child drops the text an artifact already holds. Why: a copied file in a handoff goes
stale and is paid for twice. Cost every session: 0 at start; one script run. Floor: the pointer resolves to the same
lines (exact). Dies if: under 5 percent of a summary is a copy of a file. Measured: not measured.
"""

from __future__ import annotations

import sys
from pathlib import Path

SUFFIXES, WIDTH, LIMIT = {".md", ".py", ".txt", ".json", ".sh", ".toml", ".yml", ".yaml"}, 3, 1024 * 1024


def repo_texts(base: Path) -> dict:
    found = {}
    for path in sorted(base.rglob("*")):
        rel = path.relative_to(base)
        if {".git", ".claude"} & set(rel.parts) or path.suffix not in SUFFIXES or not path.is_file():
            continue
        if path.stat().st_size <= LIMIT:
            found[rel.as_posix()] = path.read_text(encoding="utf-8", errors="replace").splitlines()
    return found


def block_index(texts: dict) -> dict:
    index = {}
    for rel, lines in texts.items():
        for start in range(len(lines) - WIDTH + 1):
            block = tuple(lines[start:start + WIDTH])
            if all(x.strip() for x in block) and block not in index:
                index[block] = (rel, start)
    return index


def pointed(summary: list, index: dict, texts: dict) -> list:
    out, at = [], 0
    while at < len(summary):
        hit = index.get(tuple(summary[at:at + WIDTH]))
        if hit is None:
            out.append(summary[at])
            at += 1
            continue
        rel, start = hit
        run = 0
        while at + run < len(summary) and start + run < len(texts[rel]) and summary[at + run] == texts[rel][start + run]:
            run += 1
        out.append(f"see {rel}:{start + 1}-{start + run}")
        at += run
    return out


def selftest() -> int:
    import tempfile
    base, bad = Path(tempfile.mkdtemp()), []
    body = ["def alpha():", "    return 1", "    # kept", "def beta():", "    return 2"]
    (base / "code.py").write_text("\n".join(body) + "\n", encoding="utf-8")
    texts = repo_texts(base)
    index = block_index(texts)
    summary = ["Decided the plan."] + body[:4] + ["Next: test it."]
    out = pointed(summary, index, texts)
    bad += ["a copied block was not replaced by a pointer"] * ("see code.py:1-4" not in out)
    bad += ["the pointer does not resolve to the copied lines"] * (texts["code.py"][0:4] != body[:4])
    bad += ["text that is not a copy was dropped"] * ("Next: test it." not in out or "Decided the plan." not in out)
    plain = ["one line only", "and another"]
    bad += ["a summary with no copy was changed"] * (pointed(plain, index, texts) != plain)
    for item in bad:
        print("  " + item)
    print("handoff.pins FAILED" if bad else "handoff.pins OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    if len(sys.argv) < 2:
        sys.exit("usage: pins.py SUMMARY [REPO] | --selftest")
    repo = Path(sys.argv[2]) if len(sys.argv) > 2 else Path.cwd()
    texts = repo_texts(repo)
    summary = Path(sys.argv[1]).read_text(encoding="utf-8").splitlines()
    print("\n".join(pointed(summary, block_index(texts), texts)))
