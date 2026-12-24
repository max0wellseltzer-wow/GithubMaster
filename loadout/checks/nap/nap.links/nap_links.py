"""nap.links: after a turn, tells the owner which links in the markdown notes it edited no longer resolve.

    Stop hook:  python -S -B .claude/hooks/nap_links.py --hook     checks the .md files written since the prompt
    python nap_links.py --selftest

Card 270, bred from sleep.cards x archive-restore-web (grafting). It checks relative [text](path) links against
disk and [[wiki]] names against the repo's files (tracked or not). When a turn leaves broken ones, one line shown to
the owner (systemMessage: the model's context does not get it) gives their number and the first; when there are more,
it names the file that lists them all, <git folder>/nap/links.txt, which holds the last such turn. No broken link:
nothing is said. It never blocks the session.
Cost every session: 0 bytes at start; one hook run a turn that reads only the notes that turn wrote; 0 tokens.
Measured: not measured.
"""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
WIKI = re.compile(r"\[\[([^\]|#]+)")


def turn_notes(top: Path, rows: list) -> list:
    """The .md files written since the last typed prompt, relative to the checkout."""
    start = 0
    for n, row in enumerate(rows):
        msg = row.get("message") or {}
        if isinstance(msg, dict) and msg.get("role") == "user" and isinstance(msg.get("content"), str):
            start = n
    found = set()
    for _, name, ask in kit.tool_uses(rows[start:]):
        for path in kit.writes(name, ask if isinstance(ask, dict) else {}):
            p = Path(path)
            if p.is_absolute():
                try:
                    p = p.relative_to(top)
                except ValueError:
                    continue
            if p.suffix == ".md":
                found.add(p.as_posix())
    return sorted(found)


def broken_in(top: Path, rel: str, names: set) -> list:
    note = top / rel
    text = note.read_text(encoding="utf-8", errors="replace") if note.is_file() else ""
    out = []
    for target in LINK.findall(text):
        target = target.split("#")[0].split("?")[0]
        if target and not re.match(r"[a-z]+:", target) and not os.path.exists(note.parent / target):
            out.append(f"{rel} -> {target}")
    for wiki in WIKI.findall(text):
        if wiki.strip() not in names:
            out.append(f"{rel} -> [[{wiki.strip()}]]")
    return out


def reply(ev: dict) -> dict | None:
    if ev.get("hook_event_name") != "Stop":
        return None
    top = kit.root(ev)
    notes = turn_notes(top, kit.transcript(ev))
    if notes:
        names = {Path(x).stem for x in kit.git(top, "ls-files", "-co", "--exclude-standard").splitlines()}
        found = [line for rel in notes for line in broken_in(top, rel, names)]
    else:
        found = []
    if not found:
        return None
    path = kit.home(top) / "nap" / "links.txt"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(line + "\n" for line in found), encoding="utf-8")
    many = f"{len(found)} links in the notes this turn edited lead nowhere, first" if len(found) > 1 else "1 link in the notes this turn edited leads nowhere"
    return {"systemMessage": f"[nap.links] {many}: {found[0][:200]}" + (f" (all of them: {path.as_posix()})" if len(found) > 1 else "")}


def selftest() -> int:
    import json
    top = kit.sandbox()
    (top / "other.md").write_text("# other\n", encoding="utf-8")
    note = "[ok](other.md) [bad](missing.md) [web](https://example.com) [[other]] [[nowhere]]\n"
    (top / "note.md").write_text(note, encoding="utf-8")
    rows = [{"message": {"role": "user", "content": "edit the note"}},
            {"message": {"role": "assistant", "content": [
                {"type": "tool_use", "name": "Write", "input": {"file_path": "note.md", "content": note}}]}}]
    tr = top / "session.jsonl"
    tr.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
    ev = {"hook_event_name": "Stop", "cwd": str(top), "transcript_path": str(tr)}
    said = (reply(ev) or {}).get("systemMessage", "")
    bad = [f"two broken links were told as {said!r}"] * ("2 links" not in said or "note.md -> missing.md" not in said or "links.txt" not in said)
    got = (kit.home(top) / "nap" / "links.txt").read_text(encoding="utf-8").splitlines()
    bad += [f"broken links were {got}"] * (got != ["note.md -> missing.md", "note.md -> [[nowhere]]"])
    rows[1]["message"]["content"][0]["input"] = {"file_path": "code.py", "content": "x"}
    tr.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
    bad += ["a turn with no note was told of links"] * (reply(ev) is not None)
    (top / "note.md").write_text("[ok](other.md) [bad](missing.md)\n", encoding="utf-8")
    rows[1]["message"]["content"][0]["input"] = {"file_path": "note.md", "content": "x"}
    tr.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
    said = (reply(ev) or {}).get("systemMessage", "")
    bad += [f"one broken link was told as {said!r}"] * ("1 link " not in said or "note.md -> missing.md" not in said or "links.txt" in said)
    (top / "note.md").write_text("[ok](other.md)\n", encoding="utf-8")
    bad += ["a note with every link whole was told"] * (reply(ev) is not None)
    return kit.report("nap.links", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
