"""nap.links: after a turn, tells the owner which links in the markdown notes it edited no longer resolve.

    Stop hook:  python -S -B .claude/hooks/nap_links.py --hook     checks the .md files written since the prompt
    python nap_links.py --selftest

Card 270, bred from sleep.cards x archive-restore-web (grafting). It checks relative [text](path) links against
disk and [[wiki]] names against the repo's files (tracked or not). When a turn leaves broken ones, one line shown to
the owner (systemMessage: the model's context does not get it) gives their number and the first; when there are more,
it names the file that lists them all, <git folder>/nap/links.txt, which holds the last such turn. No broken link,
or the same ones as last time: nothing is said. Code is not read: a fenced block, an `inline span` and an HTML comment
hold samples, not links. `%20` is read as a space, and a path that starts with / is looked up from the repo root, as
GitHub shows it. It never blocks the session.
Cost every session: 0 bytes at start; one hook run a turn that reads only the notes that turn wrote; 0 tokens.
Measured: not measured.
"""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path
from urllib.parse import unquote

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)(?:\s+(?:\"[^\"]*\"|'[^']*'))?\)")
WIKI = re.compile(r"\[\[(?![\s-])([^\]|#]+)")
CODE = re.compile(r"^[ \t>]*(?P<f>```+|~~~+)[^\n]*\n.*?(?:^[ \t>]*(?P=f)[`~]*[ \t]*$|\Z)|(?P<t>`+)(?!`).+?(?<!`)(?P=t)(?!`)|<!--.*?-->", re.S | re.M)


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
    text = CODE.sub(" ", note.read_text(encoding="utf-8", errors="replace")) if note.is_file() else ""
    out = []
    for target in LINK.findall(text):
        target = unquote(target.split("#")[0].split("?")[0])
        if not target or re.match(r"[a-z][a-z0-9+.-]*:|//|.*[{<]", target, re.I):    # a web address, or a {placeholder}
            continue
        if not os.path.exists(top / target.lstrip("/") if target.startswith("/") else note.parent / target):
            out.append(f"{rel} -> {target}")
    for wiki in WIKI.findall(text):
        if not {wiki.strip(), Path(wiki.strip()).name, Path(wiki.strip()).stem} & names:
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
    lines = "".join(line + "\n" for line in found)
    if path.is_file() and path.read_text(encoding="utf-8", errors="replace") == lines:
        return None                                  # told at the last turn that left them; the owner knows
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(lines, encoding="utf-8")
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
    early = ["links were told before the turn ended"] * (reply({**ev, "hook_event_name": "PostToolUse"}) is not None)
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
    (top / "My File.md").write_text("# mine\n", encoding="utf-8")
    (top / "sub").mkdir()
    (top / "sub" / "deep.md").write_text("# deep\n", encoding="utf-8")
    honest = ("[space](My%20File.md) [root](/other.md) [mail](mailto:a@b.c) [up](HTTPS://example.com) [titled](other.md \"Other\") [[sub/deep]] [[deep.md]] [set]({baseDir}/x.md)\n"
              "`[link](path.md)` and ``[[ -f x ]]`` and [[ -f x ]]\n\n```bash\nif [[ -f gone.sh ]]; then echo \"${a[1]}(b)\"; fi\n[x](y.md)\n```\n"
              "~~~\n[z](z.md)\n~~~\n````\n```\n[q](q.md)\n```\n[r](r.md)\n````\n\n<!-- [old](old.md) -->\n")
    (top / "sub" / "note.md").write_text(honest.replace("(other.md", "(../other.md").replace("(My%20", "(../My%20"), encoding="utf-8")
    rows[1]["message"]["content"][0]["input"] = {"file_path": "sub/note.md", "content": "x"}
    tr.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
    bad += [f"honest links or code were called dead: {(reply(ev) or {}).get('systemMessage')}"] * (reply(ev) is not None)
    (top / "sub" / "note.md").write_text("[titled](gone.md \"Gone\")\n", encoding="utf-8")
    bad += ["a dead link with a title was not told"] * ("sub/note.md -> gone.md" not in (reply(ev) or {}).get("systemMessage", ""))
    bad += ["the same dead links were told again after a second edit"] * (reply(ev) is not None)
    (top / "before.md").write_text("[x](gone-before.md)\n", encoding="utf-8")
    (top / "now.md").write_text("[x](gone-now.md)\n", encoding="utf-8")
    user = lambda content: {"message": {"role": "user", "content": content}}  # noqa: E731
    wrote = lambda name: {"message": {"role": "assistant", "content": [{"type": "tool_use", "name": "Write", "input": {"file_path": name, "content": "x"}}]}}  # noqa: E731
    rows = [user("first"), wrote("before.md"), user("second"), wrote("now.md"), user([{"type": "tool_result", "content": "ok"}]),
            {"message": {"role": "assistant", "content": "Done."}}]                    # neither of these starts a new turn
    tr.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
    said = (reply(ev) or {}).get("systemMessage", "")
    bad += [f"not the notes of this turn alone: {said!r}"] * ("gone-now.md" not in said or "1 link " not in said)
    return kit.report("nap.links", early + bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
