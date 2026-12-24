"""orthopedistGHM, GithubMaster's orthopedist (GHM marks a tool that lives in GithubMaster). Tests a workspace's
JOINTS: where in the repo do sessions waste tokens? It lays the waste over the folders and files of the repo, a heat map.
It reads only: it changes nothing, ever, and it runs on demand only (no start hook, nothing to install).

    python <GithubMaster>/loadout/orthopedistGHM.py <repo> [<repo> ...] [--last N]   findings and the map, exit 1 if findings
    python <GithubMaster>/loadout/orthopedistGHM.py --selftest

It reads the newest LAST transcripts of the repo and its worktrees (allergistGHM.collect, helpers included) and counts
four kinds of WASTE, each in bytes of tool output (the model carried them, ~4 bytes a token), each put at the PLACE
(first PLACE_DEPTH folders of a repo-relative path, and the file) the call named:
  trimmed   a result the trim hook cut ("trim.pointer: ... N bytes"): N bytes were read in full then discarded
  error     a result with is_error
  reread    a Read of a file already read in this session, with no Write/Edit of that file between
  retry     a Bash command run again after the same command's result was an error
A call's place is its file_path (or path, notebook_path); for Bash the first path-like word of the command; paths
outside the repo are one place, "(outside repo)". A worktree's `.claude/worktrees/<name>/` prefix is dropped.

Findings (each line reads `<point>  <what is wrong>  needle: <the smallest fix>`):
  hot         a folder with at least HOT_BYTES wasted in at least HOT_SESSIONS sessions. Shows the split by kind and the
              worst file. needle: by the kind that dominates: trimmed -> `deck x outline FILE` or a map instead of a whole read;
              error -> the allergist names the error; reread -> note what was needed from the first read;
              retry -> read the error, fix, run once
After the findings, the map: the top MAP_ROWS places by wasted KB with a bar, then a summary line (waste share of all
tool output). Thresholds are round numbers, the owner's to change. Cost to a session: 0 bytes.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import usageGHM  # noqa: E402
from acupuncturistGHM import kb  # noqa: E402
from allergistGHM import collect  # noqa: E402

LAST = 30
PLACE_DEPTH = 2
HOT_BYTES = 20_000
HOT_SESSIONS = 2
MAP_ROWS = 8
KINDS = ("trimmed", "error", "reread", "retry")
POINTER = re.compile(r"trim\.pointer:[^\n]*?(\d+) bytes")
WORD_PATH = re.compile(r"(?<![\w.-])((?:\./|/|~/)?[\w.-]+(?:/[\w.@-]+)+)")
WRITERS = ("Write", "Edit", "MultiEdit", "NotebookEdit")
OUTSIDE = "(outside repo)"
NEEDLES = {"trimmed": "`deck x outline FILE` or a map instead of reading it whole",
           "error": "fix what the error names (the allergist lists it), or allow the call",
           "reread": "note what was needed from the first read so the second is not needed",
           "retry": "read the error, fix the cause, run the command once"}


def place_of(raw: str, repo: Path) -> tuple[str, str]:
    """(folder place, file) of a path as a session named it; both repo-relative, or OUTSIDE."""
    text = raw.strip().strip("\"'")
    if not text:
        return "", ""
    text = text.replace("\\", "/")
    root = str(repo.resolve()).replace("\\", "/").rstrip("/")
    if text.startswith(root + "/"):
        text = text[len(root) + 1:]
    text = re.sub(r"^(?:.*?/)?\.claude/worktrees/[^/]+/", "", text, count=1)
    if text.startswith(("/", "~")):
        return OUTSIDE, OUTSIDE
    text = text.removeprefix("./")
    parts = [p for p in text.split("/") if p and p != "."]
    if not parts:
        return "", ""
    folders = parts[:-1][:PLACE_DEPTH]
    return ("/".join(folders) + "/" if folders else "(top)"), "/".join(parts)


def target_of(name: str, args: dict) -> str:
    for key in ("file_path", "path", "notebook_path"):
        if isinstance(args.get(key), str) and args[key]:
            return args[key]
    found = WORD_PATH.search(str(args.get("command", ""))) if name == "Bash" else None
    return found.group(1) if found else ""


def heat(paths: list[Path], repo: Path) -> dict:
    """Waste by place: {place: {kind: bytes, 'sessions': set, 'files': {file: bytes}}}, plus the totals."""
    places: dict[str, dict] = {}
    total = wasted = 0
    bad_lines = 0

    def add(place_file: tuple[str, str], kind: str, size: int, session: str) -> None:
        nonlocal wasted
        place, file = place_file
        if not place or size <= 0:
            return
        rec = places.setdefault(place, {k: 0 for k in KINDS} | {"sessions": set(), "files": {}})
        rec[kind] += size
        rec["sessions"].add(session)
        rec["files"][file] = rec["files"].get(file, 0) + size
        wasted += size

    for path in paths:
        lines, bad = usageGHM.read_jsonl(path)
        bad_lines += bad
        session = path.stem if path.parent.name != "subagents" else path.parent.parent.name
        uses: dict[str, tuple[str, dict]] = {}
        read: set[str] = set()
        failed: set[str] = set()
        for item in lines:
            msg = item.get("message")
            content = msg.get("content") if isinstance(msg, dict) else None
            if not isinstance(content, list):
                continue
            for block in content:
                if not isinstance(block, dict):
                    continue
                if block.get("type") == "tool_use" and item.get("type") == "assistant":
                    name = str(block.get("name", "?"))
                    args = block.get("input") if isinstance(block.get("input"), dict) else {}
                    uses[str(block.get("id"))] = (name, args)
                    if name in WRITERS:
                        read.discard(place_of(target_of(name, args), repo)[1])
                elif block.get("type") == "tool_result":
                    text = usageGHM.message_text(block.get("content"))
                    size = len(text.encode("utf-8", errors="replace"))
                    total += size
                    name, args = uses.get(str(block.get("tool_use_id")), ("?", {}))
                    where = place_of(target_of(name, args), repo)
                    pointer = POINTER.search(text)
                    if pointer:
                        add(where, "trimmed", int(pointer.group(1)), session)
                    command = str(args.get("command", "")) if name == "Bash" else ""
                    if block.get("is_error"):
                        add(where, "error", size, session)
                        if command:
                            failed.add(command)
                    elif command in failed:
                        add(where, "retry", size, session)
                        failed.discard(command)
                    if name == "Read" and where[1] and not block.get("is_error"):
                        if where[1] in read:
                            add(where, "reread", size, session)
                        read.add(where[1])
    return {"places": places, "total": total, "wasted": wasted, "bad": bad_lines}


def findings(result: dict) -> list[str]:
    out = []
    for place, rec in sorted(result["places"].items(), key=lambda kv: -sum(kv[1][k] for k in KINDS)):
        waste = sum(rec[k] for k in KINDS)
        if place == OUTSIDE or waste < HOT_BYTES or len(rec["sessions"]) < HOT_SESSIONS:
            continue
        top = max(KINDS, key=lambda k: rec[k])
        split = ", ".join(f"{k} {kb(rec[k])}" for k in KINDS if rec[k])
        worst = max(rec["files"].items(), key=lambda kv: kv[1])[0]
        out.append(f"{'hot':<12}  {place} wasted {kb(waste)} in {len(rec['sessions'])} sessions ({split}); worst: {worst}  "
                   f"needle: {NEEDLES[top]}")
    return out


def heat_map(result: dict) -> list[str]:
    ranked = sorted(result["places"].items(), key=lambda kv: -sum(kv[1][k] for k in KINDS))[:MAP_ROWS]
    if not ranked:
        return []
    peak = sum(ranked[0][1][k] for k in KINDS) or 1
    return [f"  {place:<34} {kb(sum(rec[k] for k in KINDS)):>9}  {'#' * max(1, round(20 * sum(rec[k] for k in KINDS) / peak)):<20}  "
            f"{len(rec['sessions'])} sessions" for place, rec in ranked]


def summary(result: dict) -> str:
    share = f"{100 * result['wasted'] / result['total']:.1f}%" if result["total"] else "n/a"
    return (f"{'summary':<12}  {len(result['places'])} places carried waste: {kb(result['wasted'])} of {kb(result['total'])} "
            f"tool output ({share})" + (f"; {result['bad']} malformed lines skipped" if result["bad"] else ""))


def selftest() -> int:
    """Planted waste: a hot folder (trimmed + error + re-read + retry across sessions), a cool one, an outside path."""
    import tempfile
    cases = []

    def use(uid, name, **args):
        return json.dumps({"type": "assistant", "message": {"role": "assistant", "content": [
            {"type": "tool_use", "id": uid, "name": name, "input": args}]}})

    def res(uid, text, error=False):
        return json.dumps({"type": "user", "message": {"role": "user", "content": [
            {"type": "tool_result", "tool_use_id": uid, "content": text, "is_error": error}]}})

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        root = Path(tmp).resolve()
        repo = root / "repo"
        big = "x" * 9000
        paths = []
        for n in range(3):
            rows = [use("a", "Read", file_path=str(repo / "loadout/kits/big/thing.py")),
                    res("a", f"[trim.pointer: 400 lines, 12000 bytes (~3000 tokens); ...]\n{big[:100]}"),
                    use("b", "Read", file_path=str(repo / "loadout/kits/big/thing.py")),
                    res("b", big),
                    use("c", "Bash", command="python loadout/kits/big/run.py"),
                    res("c", "Traceback: boom", error=True),
                    use("d", "Bash", command="python loadout/kits/big/run.py"),
                    res("d", "ok again"),
                    use("e", "Read", file_path="/etc/hosts"), res("e", "y" * 30000),
                    use("f", "Read", file_path=str(repo / "docs/a.md")), res("f", "small"),
                    use("g", "Read", file_path=str(repo / ".claude/worktrees/w1/loadout/kits/big/other.py")), res("g", "z" * 50),
                    use("h", "Edit", file_path=str(repo / "docs/a.md")),
                    use("i", "Read", file_path=str(repo / "docs/a.md")), res("i", "small"),
                    "{broken" if n == 2 else use("j", "Bash", command="echo hi")]
            p = root / f"s{n}.jsonl"
            p.write_text("\n".join(rows) + "\n", encoding="utf-8")
            paths.append(p)
        result = heat(paths, repo)
        rec = result["places"].get("loadout/kits/")
        cases.append(("a place is the first two folders", rec is not None))
        cases.append(("a trim pointer's bytes are trimmed waste", rec and rec["trimmed"] == 36000))
        cases.append(("a second read with no edit is a reread", rec and rec["reread"] == 27000 + 0 and rec["files"]["loadout/kits/big/thing.py"] > 0))
        cases.append(("an error is counted once", rec and rec["error"] == 45))
        cases.append(("a command run again after an error is a retry", rec and rec["retry"] == 24))
        cases.append(("a read after an edit is not a reread", "docs/" not in result["places"] or result["places"]["docs/"]["reread"] == 0))
        cases.append(("a path outside the repo is one place", OUTSIDE not in "".join(findings(result))))
        cases.append(("a worktree prefix is dropped", place_of(str(repo / ".claude/worktrees/w1/loadout/kits/big/other.py"), repo)[0] == "loadout/kits/"))
        found = findings(result)
        cases.append(("the hot folder is a finding with a needle", len(found) == 1 and found[0].startswith("hot") and "needle:" in found[0]))
        cases.append(("the finding names the worst file", "loadout/kits/big/thing.py" in found[0]))
        cases.append(("a cool folder is not a finding", "docs/" not in "".join(found)))
        cases.append(("the map ranks the hot place first", heat_map(result)[0].lstrip().startswith("loadout/kits/")))
        cases.append(("a malformed line is counted", result["bad"] == 1 and "1 malformed" in summary(result)))
        cases.append(("no transcripts is clean", findings(heat([], repo)) == [] and heat_map(heat([], repo)) == []))
    problems = [label for label, held in cases if not held]
    for p in problems:
        print("  " + p, file=sys.stderr)
    print("ORTHOPEDIST " + ("FAILED" if problems else f"OK ({len(cases)} cases)"))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if sys.argv[1:2] in (["--help"], ["-h"]):
        sys.exit(print(__doc__))
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    argv = sys.argv[1:]
    last = LAST
    if "--last" in argv:
        i = argv.index("--last")
        try:
            last = int(argv[i + 1])
            del argv[i:i + 2]
        except (IndexError, ValueError):
            sys.exit("orthopedistGHM: --last needs a number")
    code = 0
    for folder in [Path(a) for a in argv if not a.startswith("--")]:
        paths = collect(folder, last)
        if not paths:
            print(f"orthopedistGHM: {folder}: no Claude Code transcripts found for this workspace")
            continue
        result = heat(paths, folder)
        found = findings(result)
        print("\n".join(found + heat_map(result) + [summary(result)]))
        code = 1 if found else code
    sys.exit(code)
