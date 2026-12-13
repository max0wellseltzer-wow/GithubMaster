"""cache.blame: which start-loaded source changed since the last start, as a line diff, with the old bytes kept.

    SessionStart hook:  python -S -B .claude/hooks/cache_blame.py --hook     silent; writes scratch/cache/blame.txt
    python cache_blame.py --selftest

Card 141, bred from cache.lint (says a source changed) x content-store (keep old bytes by hash). At each start it hashes
each start source (CLAUDE.md, CLAUDE.local.md, .claude/CLAUDE.md, .claude/rules/*.md), stores new bytes as
scratch/cache/blobs/<sha256>, and appends to scratch/cache/blame.txt a block `## <time>` then, per changed source,
`@@ <path> +added -removed` and up to 40 diff lines. Prints nothing, so the start costs 0 tokens: one hook run per start,
disk only. Last-start hashes live in the checkout's own folder, never tracked. Also holds sources() and history(), which
cache.depth, cache.order, cache.churn and cache.proof import.
Core only: sources are the files above, not every byte a session loads.
Why: a cache miss at start is only a number (cache.lint); this names the line. Measured: not measured.
Standard library only.
"""

from __future__ import annotations

import datetime
import difflib
import hashlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

OUT = Path("scratch") / "cache"


def sources(top: Path) -> list[str]:
    """Start-loaded files that exist, as sorted paths relative to top."""
    top = Path(top)
    found = [top / n for n in ("CLAUDE.md", "CLAUDE.local.md", ".claude/CLAUDE.md")]
    found += sorted((top / ".claude" / "rules").glob("*.md")) if (top / ".claude" / "rules").is_dir() else []
    return sorted({p.relative_to(top).as_posix() for p in found if p.is_file()})


def history(top: Path, last: int = 0) -> list[dict]:
    """blame.txt as one {path: 1} per start (oldest first); the last N starts when last > 0."""
    try:
        text = (Path(top) / OUT / "blame.txt").read_text(encoding="utf-8")
    except OSError:
        return []
    starts: list[dict] = []
    for line in text.splitlines():
        if line.startswith("## "):
            starts.append({})
        elif line.startswith("@@ ") and starts:
            starts[-1][line.split()[1]] = 1
    return starts[-last:] if last > 0 else starts


def blame(top: Path) -> list[str]:
    """Lines for this start's block; stores new blobs; saves the hashes. Empty on the first start."""
    blobs = Path(top) / OUT / "blobs"
    blobs.mkdir(parents=True, exist_ok=True)
    old, now, lines = kit.load(top, "cache-blame").get("sha"), {}, []
    for rel in sources(top):
        data = (Path(top) / rel).read_bytes()
        now[rel] = sha = hashlib.sha256(data).hexdigest()
        if not (blobs / sha).exists():
            (blobs / sha).write_bytes(data)
        if old is None or old.get(rel) == sha:
            continue
        kept = blobs / old.get(rel, "-")
        before = kept.read_text(encoding="utf-8", errors="replace").splitlines() if rel in old and kept.exists() else []
        diff = [d for d in difflib.unified_diff(before, data.decode("utf-8", "replace").splitlines(), lineterm="", n=0)
                if d[:1] in "+-" and d[:3] not in ("+++", "---")]
        plus = sum(d[0] == "+" for d in diff)
        lines += [f"@@ {rel} +{plus} -{len(diff) - plus}" + ("" if rel in old else " new")] + diff[:40]
    lines += [f"@@ {rel} gone" for rel in (old or {}) if rel not in now]
    kit.save(top, "cache-blame", {"sha": now})
    return lines if old is not None else []


def reply(ev: dict) -> None:
    if ev.get("hook_event_name") != "SessionStart":
        return None
    top = kit.root(ev)
    lines = blame(top)
    stamp = "## " + datetime.datetime.now().isoformat(timespec="seconds")
    with (top / OUT / "blame.txt").open("a", encoding="utf-8") as out:
        out.write("\n".join([stamp] + lines) + "\n")
    return None


def selftest() -> int:
    top = kit.sandbox()
    ev = {"hook_event_name": "SessionStart", "cwd": str(top)}
    (top / "CLAUDE.md").write_text("a\nb\nc\n", newline="\n")
    (top / ".claude" / "rules").mkdir(parents=True)
    (top / ".claude" / "rules" / "r.md").write_text("rule\n", newline="\n")
    bad = ["spoke"] * (reply(ev) is not None or reply({"hook_event_name": "Stop", "cwd": str(top)}) is not None)
    blame_txt = top / OUT / "blame.txt"
    bad += ["first start blamed"] * ("@@" in blame_txt.read_text())
    reply(ev)
    bad += ["unchanged start blamed"] * ("@@" in blame_txt.read_text())
    (top / "CLAUDE.md").write_text("a\nB\nc\nd\n", newline="\n")
    reply(ev)
    text = blame_txt.read_text()
    bad += ["wrong file/counts"] * ("@@ CLAUDE.md +2 -1" not in text or "@@ .claude/rules/r.md" in text)
    bad += ["diff lines missing"] * ("-b" not in text or "+B" not in text)
    bad += ["old bytes not kept"] * (hashlib.sha256(b"a\nb\nc\n").hexdigest() not in {p.name for p in (top / OUT / "blobs").iterdir()})
    bad += ["history wrong"] * ([sorted(s) for s in history(top)] != [[], [], ["CLAUDE.md"]] or len(history(top, 1)) != 1)
    return kit.report("cache.blame", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
