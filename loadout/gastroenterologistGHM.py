"""gastroenterologistGHM, GithubMaster's gastroenterologist (GHM marks a tool that lives in GithubMaster). Tests a
workspace's DIGESTION: of the files its sessions read into context, which were never used afterwards?
It reads only: it changes nothing, ever, and it runs on demand only (no start hook, nothing to install).

    python <GithubMaster>/loadout/gastroenterologistGHM.py <repo> [<repo> ...] [--last N]   findings, exit 1 if any
    python <GithubMaster>/loadout/gastroenterologistGHM.py --selftest

Every byte a session reads stays in its context and is paid for again in every later request. The gastroenterologist
reads the newest LAST transcripts of the repo and its worktrees, each helper's transcript as its own context
(allergistGHM.collect), and finds each READ: a Read call, or a Bash call that starts with cat, head, tail, sed, nl or
less, with the file names it names. A read's bytes are its tool_result's. A read is DIGESTED when, later in the same
transcript, the file's NAME (its file name; for a common one such as README.md, its folder and file name) comes
(for code, its module name: an import) again in what the session wrote or in a call that is not one more read of it: an Edit, a run, a search, a reply.

Digested is a floor: a read that only informed the session, and was never named again, counts as undigested, so
the figures are an upper bound on waste. What they are good for is comparing: the same file left undigested in
session after session is a file the workspace points sessions at for nothing.

Findings (each line reads `<point>  <what is wrong>  needle: <the smallest fix>`):
  undigested  a file read and never named again in UNDIGESTED_SESSIONS or more sessions; its bytes over them.
              needle: read its outline or the lines needed, or stop pointing sessions at it
  bloat       one session that left BLOAT_BYTES or more of its reads undigested, at least BLOAT_SHARE of what it
              read. needle: outline before reading whole (graphify outline, or Read with offset and limit)

The last line is a summary: reads, the bytes they put into context, and the share of those bytes never used.
Thresholds are round numbers, the owner's to change. Cost to a session: 0 bytes; the run costs one command.
"""

from __future__ import annotations

import json
import re
import shlex
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import usageGHM  # noqa: E402
from acupuncturistGHM import kb  # noqa: E402
from allergistGHM import collect, session_of  # noqa: E402

LAST = 30                    # newest transcripts read
UNDIGESTED_SESSIONS = 3      # sessions a file must be left undigested in
UNDIGESTED_TOP = 10
BLOAT_BYTES = 50_000
BLOAT_SHARE = 0.5
READERS = {"cat", "head", "tail", "sed", "nl", "less"}
COMMON = {"README.md", "SKILL.md", "__init__.py", "install.py", "CLAUDE.md", "package.json", "index.js", "main.py"}
NAMED = re.compile(r"^[\w.~/-]*[\w-]\.[A-Za-z]{1,5}$")


def mention_of(path: str) -> str:
    """What a later mention carries: the file name, or folder/name for a name many folders have."""
    parts = path.replace("\\", "/").rstrip("/").split("/")
    return "/".join(parts[-2:]) if parts[-1] in COMMON and len(parts) > 1 else parts[-1]


def mentioned_in(name: str, said: str) -> bool:
    """Is the file named in this text? Code is also named by its module name (an import): x/toolGHM.py by toolGHM."""
    if name in said:
        return True
    stem, dot, ext = name.rpartition("/")[2].rpartition(".")
    return bool(dot) and ext in ("py", "js", "ts") and len(stem) >= 6 and re.search(rf"\b{re.escape(stem)}\b", said) is not None


def files_read(name: str, inp: dict) -> list[str]:
    """The files one call reads whole or in part; [] when it is no read."""
    if name == "Read":
        return [str(inp.get("file_path"))] if inp.get("file_path") else []
    if name != "Bash":
        return []
    command = str(inp.get("command", ""))
    try:
        words = shlex.split(command.split("|")[0].split("&&")[-1].split(";")[-1])
    except ValueError:
        return []
    if not words or words[0] not in READERS:
        return []
    return [w for w in words[1:] if not w.startswith("-") and NAMED.match(w)]


def digestion(paths: list[Path]) -> dict:
    """Reads of the given transcripts, each digested or not. Takes paths so a test never touches ~/.claude."""
    files: dict[str, dict] = {}
    sessions: dict[str, dict] = {}
    reads = read_bytes = waste = bad_lines = 0
    for path in paths:
        lines, bad = usageGHM.read_jsonl(path)
        bad_lines += bad
        context = f"{session_of(path)}/{path.stem}"
        pending: dict[str, list] = {}          # tool_use id -> names it read, until its result comes
        open_reads: list[dict] = []            # reads not yet digested in this transcript
        gone = {"read": 0, "waste": 0}
        for item in lines:
            msg = item.get("message")
            content = msg.get("content") if isinstance(msg, dict) else None
            if not isinstance(content, list):
                continue
            for block in content:
                if not isinstance(block, dict):
                    continue
                kind = block.get("type")
                if item.get("type") == "assistant" and kind in ("text", "tool_use"):
                    inp = block.get("input") if isinstance(block.get("input"), dict) else {}
                    said = str(block.get("text") or "") if kind == "text" else json.dumps(inp, ensure_ascii=False)
                    reading = {mention_of(f) for f in files_read(str(block.get("name", "")), inp)} if kind == "tool_use" else set()
                    for rec in [r for r in open_reads if r["name"] not in reading and mentioned_in(r["name"], said)]:
                        open_reads.remove(rec)
                    if reading:
                        pending[str(block.get("id"))] = sorted(reading)
                elif kind == "tool_result" and str(block.get("tool_use_id")) in pending:
                    names = pending.pop(str(block.get("tool_use_id")))
                    size = len(usageGHM.message_text(block.get("content")).encode("utf-8", errors="replace"))
                    for name in names:
                        share = size // len(names)
                        open_reads.append({"name": name, "bytes": share})
                        reads += 1
                        read_bytes += share
                        gone["read"] += share
        for rec in open_reads:
            entry = files.setdefault(rec["name"], {"sessions": set(), "bytes": 0})
            entry["sessions"].add(context.split("/")[0])
            entry["bytes"] += rec["bytes"]
            waste += rec["bytes"]
            gone["waste"] += rec["bytes"]
        if gone["read"]:
            sessions[context] = gone
    return {"files": files, "sessions": sessions, "reads": reads, "read_bytes": read_bytes, "waste": waste,
            "bad": bad_lines}


def findings(result: dict) -> list[str]:
    out = []
    left = [(n, r) for n, r in result["files"].items() if len(r["sessions"]) >= UNDIGESTED_SESSIONS]
    left.sort(key=lambda nr: -nr[1]["bytes"])
    for name, rec in left[:UNDIGESTED_TOP]:
        out.append(f"{'undigested':<12}  {name} read and never named again in {len(rec['sessions'])} sessions, "
                   f"{kb(rec['bytes'])} carried  needle: read its outline or the lines needed, or stop pointing "
                   "sessions at it")
    for context, gone in sorted(result["sessions"].items(), key=lambda kv: -kv[1]["waste"]):
        if gone["waste"] >= BLOAT_BYTES and gone["waste"] >= BLOAT_SHARE * gone["read"]:
            out.append(f"{'bloat':<12}  session {context[:8]} left {kb(gone['waste'])} of {kb(gone['read'])} read "
                       "undigested  needle: outline before reading whole (graphify outline, or Read with offset "
                       "and limit)")
    return out


def summary(result: dict) -> str:
    pct = f"{100 * result['waste'] / result['read_bytes']:.0f}%" if result["read_bytes"] else "n/a"
    return (f"{'summary':<12}  {result['reads']} reads put {kb(result['read_bytes'])} into context; {pct} of it "
            "was never named again" + (f"; {result['bad']} malformed lines skipped" if result["bad"] else ""))


def selftest() -> int:
    """Planted reads: one used by an Edit, one named in a reply, one never named, one bloated session."""
    import tempfile
    cases = []

    def use(i, name, inp):
        return json.dumps({"type": "assistant", "message": {"role": "assistant", "content": [
            {"type": "tool_use", "id": i, "name": name, "input": inp}]}})

    def result(i, text):
        return json.dumps({"type": "user", "message": {"role": "user", "content": [
            {"type": "tool_result", "tool_use_id": i, "content": text}]}})

    def say(text):
        return json.dumps({"type": "assistant", "message": {"role": "assistant", "content": [{"type": "text", "text": text}]}})

    cases.append(("a Read reads its file", files_read("Read", {"file_path": "/r/a.py"}) == ["/r/a.py"]))
    cases.append(("sed -n reads its file", files_read("Bash", {"command": "sed -n 1,9p src/b.py | cut -c1-80"}) == ["src/b.py"]))
    cases.append(("a run is no read", files_read("Bash", {"command": "python src/b.py"}) == []))
    cases.append(("a common name keeps its folder", mention_of("/x/kits/README.md") == "kits/README.md"))
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        root = Path(tmp)
        paths = []
        for n in range(3):
            rows = [use(f"a{n}", "Read", {"file_path": "/r/edited.py"}), result(f"a{n}", "x" * 100),
                    use(f"b{n}", "Read", {"file_path": "/r/cited.py"}), result(f"b{n}", "y" * 100),
                    use(f"c{n}", "Bash", {"command": "cat /r/ignored.py"}), result(f"c{n}", "z" * 300),
                    use(f"d{n}", "Read", {"file_path": "/r/ignored.py"}), result(f"d{n}", "z" * 300),
                    use(f"e{n}", "Edit", {"file_path": "/r/edited.py", "old_string": "a", "new_string": "b"}),
                    say("cited.py says so")]
            p = root / f"s{n}.jsonl"
            p.write_text("\n".join(rows) + "\n", encoding="utf-8")
            paths.append(p)
        big = root / "big.jsonl"
        big.write_text("\n".join([use("g", "Read", {"file_path": "/r/huge.md"}), result("g", "h" * 60_000),
                                  say("done"), "{broken"]) + "\n", encoding="utf-8")
        early = root / "early.jsonl"           # named before it was read is not digesting it
        early.write_text("\n".join([say("now read late.py"), use("l", "Read", {"file_path": "/r/late.py"}),
                                    result("l", "q")]) + "\n", encoding="utf-8")
        got = digestion(paths + [big, early])
        found = findings(got)
        joined = "\n".join(found)
        cases.append(("code is named by its import", mentioned_in("tools/doctorGHM.py", "from doctorGHM import kb")
                      and not mentioned_in("tools/doctorGHM.py", "doctorGHMx")))
        cases.append(("a file then edited is digested", "edited.py" not in got["files"]))
        cases.append(("a file named in a reply is digested", "cited.py" not in got["files"]))
        cases.append(("a second read of a file does not digest it", "ignored.py" in got["files"]))
        cases.append(("a file left in 3 sessions is undigested", any(f.startswith("undigested") and "ignored.py" in f for f in found)))
        cases.append(("a session that wasted most of a big read is bloat", any(f.startswith("bloat") and "big" in f for f in found)))
        cases.append(("a name said before the read does not digest it", "late.py" in got["files"]))
        cases.append(("the bytes add up", got["read_bytes"] == 3 * 800 + 60_000 + 1 and got["waste"] == 3 * 600 + 60_000 + 1))
        cases.append(("a malformed line is counted", got["bad"] == 1))
        cases.append(("the summary gives the share", "never named again" in summary(got) and "huge.md" not in joined))
        cases.append(("no transcripts at all is clean", findings(digestion([])) == []))
    problems = [label for label, held in cases if not held]
    for p in problems:
        print("  " + p, file=sys.stderr)
    print("GASTROENTEROLOGIST " + ("FAILED" if problems else f"OK ({len(cases)} cases)"))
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
            sys.exit("gastroenterologistGHM: --last needs a number")
    code = 0
    for folder in [Path(a) for a in argv if not a.startswith("--")]:
        paths = collect(folder, last)
        if not paths:
            print(f"gastroenterologistGHM: {folder}: no Claude Code transcripts found for this workspace")
            continue
        got = digestion(paths)
        found = findings(got)
        print("\n".join(found + [summary(got)]))
        code = 1 if found else code
    sys.exit(code)
