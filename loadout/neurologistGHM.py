"""neurologistGHM, GithubMaster's neurologist (GHM marks a tool that lives in GithubMaster). Tests a workspace's
MEMORY under pressure: what does a compaction summary forget of what the session did before it?
It reads only: it changes nothing, ever, and it runs on demand only (no start hook, nothing to install).

    python <GithubMaster>/loadout/neurologistGHM.py <repo> [<repo> ...] [--last N]   findings, exit 1 if any
    python <GithubMaster>/loadout/neurologistGHM.py --selftest

It reads the newest LAST top-level transcripts of the repo and its worktrees (allergistGHM.collect). A compaction
summary is a user line with isCompactSummary (as pulmonologistGHM counts them). For each one it sets what the session
had done up to that line against the summary's text, case-blind:
  files     every file a Write, Edit, MultiEdit or NotebookEdit changed (its file name): named in the summary or dropped
  scripts   every script or command a Bash call ran (audiologistGHM.obey_key: a file name, else two words): same test
  asks      every sentence the person typed with a standing word (never, always, must, don't, only, instead, from now):
            kept when at least half of its distinctive words (5+ letters, not common) are in the summary, else dropped
What was done accumulates over the session (a later summary should still hold an earlier edit).

Findings (each line reads `<point>  <what is wrong>  needle: <the smallest fix>`):
  forgot      a compaction whose summary dropped at least FORGET_MIN items in all. Lists the first few of each kind.
              needle: a PreCompact hook that lists the files edited and the person's standing asks, or
              `memory.py add working "<title>" --body TEXT` before the session compacts
The last line is a summary: compactions read and the share of what was done that summaries kept. A summary that
names a file by its folder path only still counts as naming it (the file name is looked for). Thresholds are
round numbers, the owner's to change. Cost to a session: 0 bytes.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import usageGHM  # noqa: E402
from allergistGHM import collect  # noqa: E402
from audiologistGHM import obey_key  # noqa: E402

LAST = 30
FORGET_MIN = 3                  # items dropped before a summary is called forgetful
ASK_KEEP = 0.5                  # share of an ask's distinctive words a summary must hold
SHOW = 3
WRITERS = ("Write", "Edit", "MultiEdit", "NotebookEdit")
STANDING = re.compile(r"\b(never|always|must|don'?t|do not|only|instead|from now|make sure|not to)\b", re.I)
COMMON = {"should", "could", "would", "which", "their", "there", "these", "those", "about", "after", "before", "again",
          "because", "please", "never", "always", "don't", "instead", "every", "other", "using", "being"}


def stems_of(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z][a-z0-9_]{4,}", text.lower()) if w not in COMMON}


def person_text(item: dict) -> str:
    """What the person typed on this user line ('' for tool results, summaries and hook notes)."""
    msg = item.get("message")
    content = msg.get("content") if isinstance(msg, dict) else None
    if item.get("type") != "user" or item.get("isCompactSummary") or item.get("isMeta"):
        return ""
    if isinstance(content, list) and any(isinstance(b, dict) and b.get("type") == "tool_result" for b in content):
        return ""
    text = usageGHM.message_text(content)
    return "" if text.lstrip().startswith(("<", "[")) else text


def forgetting(path: Path) -> tuple[list[dict], int]:
    """Per compaction of one transcript: {n, files, scripts, asks dropped, and totals}; plus malformed lines."""
    lines, bad = usageGHM.read_jsonl(path)
    files: dict[str, None] = {}
    scripts: dict[str, None] = {}
    asks: list[str] = []
    out = []
    for item in lines:
        if item.get("isCompactSummary") is True:
            msg = item.get("message")
            summary = usageGHM.message_text(msg.get("content") if isinstance(msg, dict) else "").lower()
            have = stems_of(summary)
            lost_asks = []
            for ask in asks:
                need = stems_of(ask)
                if need and len(need & have) / len(need) < ASK_KEEP:
                    lost_asks.append(ask)
            row = {"n": len(out) + 1,
                   "files": [f for f in files if f.lower() not in summary],
                   "scripts": [s for s in scripts if s.lower() not in summary],
                   "asks": lost_asks,
                   "total": len(files) + len(scripts) + len(asks)}
            row["dropped"] = len(row["files"]) + len(row["scripts"]) + len(row["asks"])
            out.append(row)
            continue
        text = person_text(item)
        if text:
            for sentence in re.split(r"(?<=[.!?\n])\s+", text):
                if STANDING.search(sentence) and len(stems_of(sentence)) >= 2:
                    asks.append(sentence.strip()[:160])
            continue
        msg = item.get("message")
        content = msg.get("content") if isinstance(msg, dict) else None
        if item.get("type") != "assistant" or not isinstance(content, list):
            continue
        for block in content:
            if not (isinstance(block, dict) and block.get("type") == "tool_use"):
                continue
            args = block.get("input") if isinstance(block.get("input"), dict) else {}
            if block.get("name") in WRITERS:
                target = str(args.get("file_path") or args.get("notebook_path") or "")
                if target:
                    files[target.replace("\\", "/").rsplit("/", 1)[-1]] = None
            elif block.get("name") == "Bash":
                key = obey_key("".join(c for c in str(args.get("command", "")).split("&&")[0].split("|")[0]).strip().strip("`"))
                if key:
                    scripts[key] = None
    return out, bad


def findings(paths: list[Path]) -> tuple[list[str], dict]:
    out = []
    totals = {"compactions": 0, "done": 0, "dropped": 0, "bad": 0}
    for path in paths:
        if path.parent.name == "subagents":
            continue
        rows, bad = forgetting(path)
        totals["bad"] += bad
        for row in rows:
            totals["compactions"] += 1
            totals["done"] += row["total"]
            totals["dropped"] += row["dropped"]
            if row["dropped"] < FORGET_MIN:
                continue
            parts = [f"{len(row[k])} {k} ({', '.join(x[:50] for x in row[k][:SHOW])}{' ...' * (len(row[k]) > SHOW)})"
                     for k in ("files", "scripts", "asks") if row[k]]
            out.append(f"{'forgot':<12}  {path.stem[:8]} compaction {row['n']} dropped {row['dropped']} of {row['total']}: "
                       f"{'; '.join(parts)}  needle: a PreCompact hook that lists the edited files and standing asks, or "
                       "`memory.py add working \"<title>\" --body TEXT` before compacting")
    return out, totals


def summary(totals: dict) -> str:
    kept = f"{100 * (totals['done'] - totals['dropped']) / totals['done']:.0f}%" if totals["done"] else "n/a"
    return (f"{'summary':<12}  {totals['compactions']} compactions read; summaries kept {kept} of what was done "
            f"({totals['done'] - totals['dropped']} of {totals['done']})"
            + (f"; {totals['bad']} malformed lines skipped" if totals["bad"] else ""))


def selftest() -> int:
    """Planted session: three files edited, a script run, a standing ask; one summary keeps all, another drops them."""
    import tempfile
    cases = []

    def say(role, content, **extra):
        return json.dumps({"type": role, "message": {"role": role, "content": content}, **extra})

    def tool(name, **args):
        return say("assistant", [{"type": "tool_use", "id": "x", "name": name, "input": args}])

    def compact(text):
        return say("user", text, isCompactSummary=True)

    work = [say("user", "Never touch the vault folder. Also add a parser."),
            say("user", [{"type": "tool_result", "tool_use_id": "x", "content": "Always ignore me, a result"}]),
            tool("Edit", file_path="/r/src/parser.py"), tool("Write", file_path="C:\\r\\src\\lexer.py"),
            tool("Edit", file_path="/r/docs/guide.md"), tool("Bash", command="python -B tools/lint.py src && echo ok"),
            tool("Read", file_path="/r/never_edited.py")]
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        root = Path(tmp)
        good = root / "good.jsonl"
        good.write_text("\n".join(work + [compact("Edited parser.py, lexer.py and guide.md; lint.py ran. The person said never "
                                                  "touch the vault folder.")]) + "\n", encoding="utf-8")
        poor = root / "poor.jsonl"
        poor.write_text("\n".join(work + [compact("We worked on code."), tool("Edit", file_path="/r/src/late.py"),
                                          compact("parser.py lexer.py guide.md lint.py vault folder late.py"), "{broken"]) + "\n", encoding="utf-8")
        none = root / "none.jsonl"
        none.write_text("\n".join(work) + "\n", encoding="utf-8")
        sub = root / "poor" / "subagents" / "agent-1.jsonl"
        sub.parent.mkdir(parents=True)
        sub.write_text("\n".join(work + [compact("nothing")]) + "\n", encoding="utf-8")
        rows, _ = forgetting(poor)
        cases.append(("two compactions are read", len(rows) == 2))
        cases.append(("a poor summary drops the three files", rows[0]["files"] == ["parser.py", "lexer.py", "guide.md"]))
        cases.append(("a Windows path gives its file name", "lexer.py" in rows[0]["files"]))
        cases.append(("a script is dropped by its key", rows[0]["scripts"] == ["lint.py"]))
        cases.append(("a standing ask is dropped", len(rows[0]["asks"]) == 1 and "vault" in rows[0]["asks"][0]))
        cases.append(("a tool result's 'Always' is no ask", all("ignore me" not in a for a in rows[0]["asks"])))
        cases.append(("a later summary that names all drops none", rows[1]["dropped"] == 0))
        found, totals = findings([good, poor, none, sub])
        cases.append(("one forgetful compaction is one finding", len(found) == 1 and found[0].startswith("forgot") and found[0].split()[1] == "poor"))
        cases.append(("the finding lists kinds and a needle", "3 files" in found[0] and "1 asks" in found[0] and "needle:" in found[0]))
        cases.append(("a helper's transcript is not read", totals["compactions"] == 3))
        cases.append(("a malformed line is counted", totals["bad"] == 1 and "1 malformed" in summary(totals)))
        cases.append(("no transcripts is clean", findings([])[0] == []))
    problems = [label for label, held in cases if not held]
    for p in problems:
        print("  " + p, file=sys.stderr)
    print("NEUROLOGIST " + ("FAILED" if problems else f"OK ({len(cases)} cases)"))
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
            sys.exit("neurologistGHM: --last needs a number")
    code = 0
    for folder in [Path(a) for a in argv if not a.startswith("--")]:
        paths = collect(folder, last)
        if not paths:
            print(f"neurologistGHM: {folder}: no Claude Code transcripts found for this workspace")
            continue
        found, totals = findings(paths)
        print("\n".join(found + [summary(totals)]))
        code = 1 if found else code
    sys.exit(code)
