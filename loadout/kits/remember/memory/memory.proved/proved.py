"""Facts a session states are kept only while the files still show them: no `add` to run, no command executed.

    SessionStart and Stop hook:  python -S -B .claude/hooks/proved.py
    python proved.py list          every kept fact, each `holds` or `WRONG` today
    python proved.py --selftest

The session is asked, at its start, to end a reply that learned something lasting with lines such as

    FACT: a request is retried 5 times | net/client.py has `RETRIES = 5`

and the check is one of `has`, `lacks` (a text in a file), `exists`, `absent` (a path). At Stop the hook keeps each such
line whose check holds now; at each later start it checks them all again and hands over only those that still hold.
A check is read, never run: a claim in a reply cannot execute anything. Refused: a check that fails today, a number in
the sentence that the check does not hold (`retried 5 times` against `RETRIES = 3`), a path outside the repo or in a
secret file, a text under MIN characters, a secret, a line inside a code block. What a check cannot see stays unseen: a
sentence may say more than its check, so each fact is printed with its check for the reader to weigh.

Bred from mem0 (Apache-2.0; facts are taken from the conversation with nobody calling add, and the same fact is kept
once) and memory.base's --proof (a note is true only while its proof holds). Facts live in memory/proved.jsonl where
the repo has memory/, else in the git folder (that clone only). Standard library only.
"""
from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path[:0] = [str(HERE.parent)]
if not (HERE.parent / "hookkit.py").is_file():      # beside it where installed; in GithubMaster, the kit's folder
    sys.path += [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

ROOT = next((p for p in HERE.parents if (p / ".git").exists() or (p / ".claude").is_dir()), HERE.parent)
KEEP, PER_REPLY, CAP, MIN, LONG, BIG = 200, 5, 900, 4, 200, 1_000_000
HOW = ("PROVED FACTS: learned something lasting about this repo? End the reply with lines "
       "`FACT: <sentence> | <file> has `<exact text>`` (or lacks, or `<path> exists|absent`). "
       "Only those the files show are kept, and each drops out once they stop showing it.")
LINE = re.compile(r"^\s*(?:[-*]\s+)?FACT:\s*(?P<fact>[^|]+?)\s*\|\s*`?(?P<path>[^\s`]+?)`?\s+"
                  r"(?:(?P<op>has|lacks)\s+`(?P<text>[^`]+)`|(?P<bare>exists|absent))\s*\.?\s*$")
SECRET_FILE = re.compile(r"(?i)^\.env|\.(pem|key)$|^\.git$")


def holds(text: str, body: str) -> bool:
    """`text` is in `body` as written, not as the start or end of a longer name or number (`N = 5` is not in `N = 50`)."""
    left = r"(?<!\w)" if re.match(r"\w", text) else ""
    right = r"(?!\w|\.\d)" if re.search(r"\w$", text) else ""
    return re.search(left + re.escape(text) + right, body) is not None


def check(root: Path, path: str, op: str, text: str) -> bool:
    """Whether the files show it now. False too for anything that may not be looked at."""
    try:
        at = (root / path).resolve()
        parts = at.relative_to(root.resolve()).parts
        if any(SECRET_FILE.search(part) for part in parts):
            return False
        if op in ("exists", "absent"):
            return at.exists() is (op == "exists")
        if at.stat().st_size > BIG:
            return False
        return holds(text, at.read_text(encoding="utf-8").replace("\r\n", "\n")) is (op == "has")
    except (OSError, ValueError):       # missing, outside the repo, not text
        return False


def claims(reply_text: str) -> list[dict]:
    """The FACT lines of a reply, outside code blocks, that are whole enough to judge."""
    out, fenced = [], False
    for line in reply_text.splitlines():
        if line.lstrip().startswith("```"):
            fenced = not fenced
            continue
        found = None if fenced else LINE.match(line)
        if not found:
            continue
        got = {"fact": found["fact"], "path": found["path"], "op": found["op"] or found["bare"], "text": found["text"] or ""}
        shown = got["path"] + " " + got["text"]
        short = len(got["fact"]) <= LONG and len(got["text"]) <= LONG
        thin = found["op"] and len(got["text"].strip()) < MIN
        numbers = re.findall(r"\d+(?:\.\d+)*", got["fact"])
        if short and not thin and all(holds(n, shown) for n in numbers):
            out.append(got)
    return out


def memory():
    """memory.base's script: beside this one where installed, in the folder next door in GithubMaster."""
    sys.path += [str(HERE.parents[1] / "memory.base")]
    import memory as found
    return found


def store(root: Path) -> Path | None:
    if (root / "memory").is_dir():
        return root / "memory" / "proved.jsonl"
    found = kit.git(root, "rev-parse", "--absolute-git-dir").strip()
    return Path(found) / "ghm-proved.jsonl" if found else None


def kept(root: Path) -> list[dict]:
    """The facts on file, oldest first; a line that is not one is passed over."""
    path, out = store(root), []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines() if path and path.is_file() else []:
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if isinstance(row, dict) and all(isinstance(row.get(k), str) for k in ("fact", "path", "op", "text")):
            out.append(row)
    return out


def keep(root: Path, reply_text: str) -> int:
    """Put the reply's true claims on file, one per check (the newest sentence wins). How many were taken."""
    new = [c for c in claims(reply_text) if check(root, c["path"], c["op"], c["text"])][:PER_REPLY]
    path = store(root) if new else None
    if not path:
        return 0
    secret_in = memory().secret_in
    new = [c for c in new if not secret_in(c["fact"] + "\n" + c["text"])]
    rows = {(r["path"], r["op"], r["text"]): r for r in kept(root)}
    for c in new:
        key = (c["path"], c["op"], c["text"])
        rows.pop(key, None)
        rows[key] = c
    tmp = path.with_name(f"{path.name}.{os.getpid()}.tmp")
    tmp.write_text("".join(json.dumps(r) + "\n" for r in list(rows.values())[-KEEP:]), encoding="utf-8", newline="\n")
    os.replace(tmp, path)
    return len(new)


def line_of(row: dict) -> str:
    check_ = f"{row['path']} {row['op']}" + (f" `{row['text']}`" if row["text"] else "")
    return " ".join(f"- {row['fact']} [{check_}]".split())


def handed(root: Path) -> str:
    """What a start is told: how to state a fact, then the facts that hold now, newest first, in CAP bytes."""
    out, dropped, size = [HOW], 0, len(HOW.encode())
    for row in reversed(kept(root)):
        if not check(root, row["path"], row["op"], row["text"]):
            dropped += 1
            continue
        line = line_of(row)
        if size + len(line.encode()) < CAP:
            out.append(line)
            size += len(line.encode()) + 1
    if dropped:
        out.append(f"({dropped} earlier facts no longer hold and are left out: proved.py list)")
    return "\n".join(out)


def session_tree(ev: dict, main: Path) -> Path:
    """The git worktree the session works in (Claude Code runs the main checkout's hooks there and names it only in `cwd`),
    else the main checkout: a fact about the worktree's files is checked against those."""
    at = Path(str(ev.get("cwd") or main)).resolve()
    return next((tree for tree in ((note.parent / note.read_text(encoding="utf-8", errors="replace").strip()).resolve().parent
                                   for note in (main / ".git" / "worktrees").glob("*/gitdir")) if tree == at or tree in at.parents), main)


def reply(ev: dict, root: Path | None = None) -> dict | None:
    root = root or session_tree(ev, ROOT)
    if ev.get("hook_event_name") == "SessionStart":
        return kit.context("SessionStart", handed(root))
    if ev.get("hook_event_name") == "Stop":
        keep(root, str(ev.get("last_assistant_message") or ""))
    return None


def selftest() -> int:
    import tempfile
    bad = []
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        root = Path(tmp).resolve() / "repo"
        (root / "memory").mkdir(parents=True)
        (root / "net").mkdir()
        client = root / "net" / "client.py"
        client.write_text("RETRIES = 5\n", encoding="utf-8")
        (root / ".env").write_text("PORT=8080\n", encoding="utf-8")
        (root.parent / "outside.txt").write_text("outside text\n", encoding="utf-8")
        token = "ghp_" + "q7Rk2ZtB9wLxC4mN8vYpD1sHf5JgT3aE6uKo"
        (root / "cfg.txt").write_text(f"key {token}\n", encoding="utf-8")
        good = "FACT: a request is retried 5 times | net/client.py has `RETRIES = 5`"
        said = "\n".join([
            "Done.", good, "- FACT: there is no old client | net/old.py absent",
            "FACT: retried 9 times | net/client.py has `RETRIES = 5`",          # the number is not in the check
            "FACT: timeout is set | net/client.py has `TIMEOUT`",               # not in the file
            "FACT: the port is set | .env has `PORT=8080`",                     # a secret file is never read
            "FACT: a file outside | ../outside.txt has `outside text`",
            "FACT: too thin | net/client.py has `=`",
            f"FACT: the key is there | cfg.txt has `{token}`",
            "```", "FACT: quoted as an example | net/client.py has `RETRIES`", "```"])
        stop = {"hook_event_name": "Stop", "last_assistant_message": said}
        if reply(stop, root) is not None:
            bad.append("Stop spoke")
        reply(stop, root)                                          # the same reply twice: nothing doubles
        facts = [r["fact"] for r in kept(root)]
        if facts != ["a request is retried 5 times", "there is no old client"]:
            bad.append(f"kept {facts}")
        start = lambda: reply({"hook_event_name": "SessionStart"}, root)["hookSpecificOutput"]["additionalContext"]  # noqa: E731
        if "retried 5 times" not in start() or "no longer hold" in start():
            bad.append("a true fact was not handed over")
        many = "\n".join(f"FACT: gone for good | gone/{w} absent" for w in "abcdefg")
        if keep(root, many) != PER_REPLY:
            bad.append("one reply put more than PER_REPLY facts on file")
        store(root).unlink()
        reply(stop, root)
        client.write_text("RETRIES = 50\nMAX_RETRIES = 5\n", encoding="utf-8")      # 5 is not 50, nor another name's 5
        if "retried 5 times" in start():
            bad.append("a text matched inside a longer number or name")
        client.write_bytes(b"RETRIES = 3\r\n")
        after = start()
        if "retried 5 times" in after or "1 earlier facts no longer hold" not in after or "no old client" not in after:
            bad.append("a fact the code no longer shows was handed over")
        for i in range(40):
            keep(root, f"FACT: long one {'x' * 100} | net/client.py has `RETRIES = 3`\nFACT: p{i} | net exists")
            (root / f"f{i}").write_text("text here", encoding="utf-8")
            keep(root, f"FACT: {'y' * 150} | f{i} has `text here`")
        if len(start().encode()) > CAP + 100:
            bad.append("the start is over its cap")
        for junk in ({}, {"hook_event_name": "Stop"}, {"hook_event_name": "Stop", "last_assistant_message": ["FACT:"]}):
            if reply(junk, root) is not None:
                bad.append(f"spoke on {junk}")
        store(root).write_text('not json\n{"fact": 1}\n', encoding="utf-8")
        if kept(root):
            bad.append("a junk line passed for a fact")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        main, tree = Path(tmp).resolve() / "main", Path(tmp).resolve() / "tree"
        (main / ".git" / "worktrees" / "tree").mkdir(parents=True)
        (tree / "src").mkdir(parents=True)
        (main / ".git" / "worktrees" / "tree" / "gitdir").write_text((tree / ".git").as_posix() + "\n", encoding="utf-8")
        for cwd, want in ((tree / "src", tree), (main, main), (tmp, main), ("", main)):
            if session_tree({"cwd": str(cwd)}, main) != want:
                bad.append(f"a session in {cwd or 'no folder'} was not judged by {want.name}")
    print("PROVED FAILED " + "; ".join(bad) if bad else "PROVED OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    if sys.argv[1:] == ["list"]:
        for row_ in kept(ROOT):
            print("holds" if check(ROOT, row_["path"], row_["op"], row_["text"]) else "WRONG", line_of(row_))
        sys.exit(0)
    kit.run(reply)
