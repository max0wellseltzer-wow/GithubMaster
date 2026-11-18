"""A repo's long-term memory: one dated note per thing remembered, sorted by type, never edited.
Installed by memory.base as .claude/hooks/memory.py. Standard library only. It is three things:

  a command     python .claude/hooks/memory.py add <type> "<title>" [--body TEXT] [--source S ...]
                                                   [--stale-after YYYY-MM-DD] [--replaces PATH] [--by WHO]
                                                   [--ask "QUESTION"]   a question for Max, in a FREE type: it
                                                   shows in his Waiting on Max dashboard; he fills in `answer:`
                                                   and the next session is shown it at start
                python .claude/hooks/memory.py list [type] [--all]
                python .claude/hooks/memory.py sweep        exit 1: a stale note, a broken link, an edited note
  SessionStart  (--start) prints the short-term notes and the newest titles, at most CAP bytes.
  PreToolUse    refuses an Edit or Write to a note that already exists. A note is corrected by adding a
                new one with --replaces; the old one stays, so nothing remembered is ever lost.

The types and their folders are the lines of config/memory-types.txt, `type = folder`. Sessions cannot
write that file: a new type is a line Max adds, never a folder a session invents. A folder under memory/
is split by year. A folder elsewhere (a docs folder the repo already had) is used flat and keeps its own
rules. The types in FREE are the malleable ones: their notes may be rewritten or thrown out.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve()      # the root, whether this was copied into .claude/hooks/ or runs where it lives
ROOT = next((p for p in HERE.parents if (p / ".git").exists() or (p / ".claude").is_dir()), HERE.parent)
OWNER = os.environ.get("GHM_OWNER") or "the owner"      # what this PC's owner is called: an installer writes it into the settings
TYPES = "config/memory-types.txt"
FREE = {"working", "drafts"}
CAP = 2_000
HEAD = re.compile(r"\A---\n(.*?)\n---\n", re.S)


def types() -> dict[str, str]:
    path = ROOT / TYPES
    lines = path.read_text(encoding="utf-8").splitlines() if path.is_file() else []
    pairs = (line.split("=", 1) for line in lines if "=" in line and not line.lstrip().startswith("#"))
    return {name.strip(): folder.strip().strip("/") for name, folder in pairs}


def fields(path: Path) -> dict[str, str]:
    found = HEAD.match(path.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n"))
    pairs = (line.split(":", 1) for line in (found.group(1).splitlines() if found else []) if ":" in line[:14])
    return {key.strip(): value.strip() for key, value in pairs}


def notes(only: str = "") -> list[dict]:
    out = []
    for name, folder in types().items():
        if only and name != only:
            continue
        for path in sorted((ROOT / folder).rglob("*.md")) if (ROOT / folder).is_dir() else []:
            if path.name.lower() == "readme.md":
                continue
            head = fields(path)
            title = next((line[2:].strip() for line in path.read_text(encoding="utf-8", errors="replace").splitlines()
                          if line.startswith("# ")), path.stem)
            out.append({"type": name, "path": path.relative_to(ROOT).as_posix(), "title": title,
                        "date": head.get("date", path.stem[:15]), "stale_after": head.get("stale_after", ""),
                        "replaces": head.get("replaces", ""), "question": head.get("question", ""),
                        "answer": head.get("answer", ""), "asked": head.get("waiting_on", "") == OWNER.lower()})
    replaced = {note["replaces"] for note in out if note["replaces"]}
    today = dt.date.today().isoformat()
    for note in out:
        note["replaced"] = note["path"] in replaced
        note["stale"] = bool(note["stale_after"]) and note["stale_after"][:10] < today and not note["replaced"]
    return sorted(out, key=lambda note: note["date"], reverse=True)


def add(a: argparse.Namespace) -> int:
    known = types()
    if a.type not in known:
        print(f"REFUSED: {a.type!r} is not a memory type. Types: {', '.join(known)}. A new one is a line {OWNER} adds in {TYPES}.",
              file=sys.stderr)
        return 1
    if a.replaces and not (ROOT / a.replaces).is_file():
        print(f"REFUSED: --replaces {a.replaces} is not a file.", file=sys.stderr)
        return 1
    now = dt.datetime.now(dt.timezone.utc)
    folder = ROOT / known[a.type]
    if known[a.type].split("/")[0] == "memory":
        folder = folder / str(now.year)
    slug = re.sub(r"[^a-z0-9]+", "-", a.title.lower()).strip("-")[:60] or "note"
    path = folder / f"{now:%Y-%m-%d_%H%M}_{slug}.md"
    if path.exists():
        print(f"REFUSED: {path.relative_to(ROOT).as_posix()} exists. Notes are not overwritten.", file=sys.stderr)
        return 1
    body = a.body if a.body is not None else ("" if sys.stdin.isatty() else sys.stdin.read())
    stamp = now.strftime("%Y-%m-%dT%H:%M:%SZ")
    head = [f"type: {a.type}", f"date: {stamp}", f"generated: {{ by: {a.by}, at: {stamp} }}", "verified:",
            "sources:" + "".join(f"\n  - {source}" for source in a.source), f"stale_after: {a.stale_after}"]
    if a.replaces:
        head.append("replaces: " + Path(a.replaces).as_posix())
    if a.ask:                                   # a question for Max: he fills in `answer:` (the Waiting on Max dashboard)
        if a.type not in FREE:
            print(f"REFUSED: a question goes in a type {OWNER} may edit: {', '.join(sorted(FREE))}.", file=sys.stderr)
            return 1
        head += ["waiting_on: " + OWNER.lower(), "question: " + a.ask.replace("\n", " "), "answer:"]
    folder.mkdir(parents=True, exist_ok=True)
    path.write_text("---\n" + "\n".join(head) + f"\n---\n# {a.title}\n\n{body.strip()}\n", encoding="utf-8", newline="\n")
    print(path.relative_to(ROOT).as_posix())
    return 0


def edited() -> list[str]:
    """Notes outside the FREE types that git says were changed or deleted since the last commit."""
    clean = [folder for name, folder in types().items() if name not in FREE and folder.split("/")[0] == "memory"]
    done = subprocess.run(["git", "status", "--porcelain", "--", *clean], cwd=ROOT, capture_output=True, text=True)
    return [line[3:] for line in done.stdout.splitlines() if line[:2].strip() in ("M", "D", "MM", "AM", "RM")] if clean else []


def sweep() -> int:
    found = notes()
    paths = {note["path"] for note in found}
    problems = [f"stale since {note['stale_after'][:10]}: {note['path']}" for note in found if note["stale"]]
    problems += [f"replaces a missing note: {note['path']}" for note in found
                 if note["replaces"] and note["replaces"] not in paths]
    problems += [f"edited or deleted, must be replaced instead: {path}" for path in edited()]
    print("\n".join(problems) if problems else f"MEMORY OK ({len(found)} notes)")
    return 1 if problems else 0


def start() -> int:
    found = [note for note in notes() if not note["replaced"]]
    out = ["MEMORY: `python .claude/hooks/memory.py add <type> \"<title>\" --body ...` when you learn something "
           "that outlives this session (types: " + ", ".join(types()) + "). Never edit a note: add one with "
           "--replaces. `list` shows all; read a note before redoing what it covers."]
    for note in found:
        if note["asked"]:
            out.append(f"[{OWNER} answered] {note['question']} -> {note['answer']}  ({note['path']})" if note["answer"]
                       else f"[waiting on {OWNER}, do not decide this yourself] {note['question']}  ({note['path']})")
        elif note["type"] == "working":
            body = HEAD.sub("", (ROOT / note["path"]).read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n"))
            out.append(f"[working] {note['title']}: " + re.sub(r"\A# .*\n", "", body.lstrip())[:400].strip())
    seen: dict[str, int] = {}
    for note in found:
        seen[note["type"]] = seen.get(note["type"], 0) + 1
        if note["type"] != "working" and seen[note["type"]] <= 3:
            out.append(f"[{note['type']}] {note['title']}  ({note['path']})" + ("  STALE" if note["stale"] else ""))
    text = "\n".join(out)
    print(text if len(text.encode()) <= CAP else text.encode()[:CAP].decode(errors="ignore") + "\n(cut; run list)")
    return 0


def guard(event: dict) -> int:
    target = (event.get("tool_input") or {}).get("file_path") or ""
    if event.get("tool_name") not in ("Edit", "Write", "MultiEdit") or not target:
        return 0
    try:
        rel = Path(target).resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return 0
    if rel == TYPES:
        print(f"REFUSED: {TYPES} is {OWNER}'s. Ask them to add the type.", file=sys.stderr)
        return 2
    for name, folder in types().items():
        if name not in FREE and folder.split("/")[0] == "memory" and rel.startswith(folder + "/") and (ROOT / rel).exists():
            print(f"REFUSED: {rel} is a memory note and notes are never edited. Add the correction as a new note: "
                  f"python .claude/hooks/memory.py add {name} \"<title>\" --replaces {rel}", file=sys.stderr)
            return 2
    return 0


def main() -> int:
    global ROOT
    sys.stdout.reconfigure(encoding="utf-8")
    if "--start" in sys.argv or len(sys.argv) == 1:      # run by Claude Code, which hands over the event
        try:
            event = {} if sys.stdin.isatty() else json.load(sys.stdin)
        except (json.JSONDecodeError, ValueError):
            event = {}
        event = event if isinstance(event, dict) else {}
        # In a git worktree Claude Code runs the main checkout's hooks and names the worktree only in the event,
        # so the checkout judged is the one that holds the file, or the session's folder: never this file's own.
        asked = event.get("tool_input") if isinstance(event.get("tool_input"), dict) else {}
        at = Path(os.path.abspath(str(asked.get("file_path") or event.get("cwd") or ROOT)))
        ROOT = next((tree for tree in (Path(os.path.abspath(note.parent / note.read_text(encoding="utf-8", errors="replace").strip())).parent
                                       for note in (ROOT / ".git" / "worktrees").glob("*/gitdir")) if tree == at or tree in at.parents), ROOT)
        return start() if "--start" in sys.argv else guard(event)
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="command", required=True)
    one = sub.add_parser("add")
    one.add_argument("type")
    one.add_argument("title")
    one.add_argument("--body")
    one.add_argument("--source", action="append", default=[])
    one.add_argument("--stale-after", default="")
    one.add_argument("--replaces", default="")
    one.add_argument("--by", default="claude-code")
    one.add_argument("--ask", default="", help=f"a question only {OWNER} can answer; they fill in the note's answer field")
    two = sub.add_parser("list")
    two.add_argument("type", nargs="?", default="")
    two.add_argument("--all", action="store_true", help="include replaced notes")
    sub.add_parser("sweep")
    a = ap.parse_args()
    if a.command == "add":
        return add(a)
    if a.command == "sweep":
        return sweep()
    for note in notes(a.type):
        if a.all or not note["replaced"]:
            print(f"{note['date'][:10]}  {note['type']:10}  {note['title']}  ({note['path']})"
                  + ("  STALE" if note["stale"] else "") + ("  REPLACED" if note["replaced"] else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
