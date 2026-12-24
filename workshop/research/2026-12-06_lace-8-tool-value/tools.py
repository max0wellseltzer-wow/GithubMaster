"""tools - which tools pay for their place in the start load? Add one tool at a time to the lean six and measure.

    python -I -B tools.py --reps 2 --out rows.jsonl [--model haiku] [--arms a,b] [--tasks fix|open|all]
    python -I -B tools.py --start --out start.jsonl          # start size per arm: 3 "Reply OK." runs each
    python -I -B tools.py --table rows.jsonl [--start start.jsonl]
    python -I -B tools.py --selftest

Max, 2026-12-06: "consider expanding the tool list. Starting context can be absolutely worth the usage savings it
provides (some tools pay for themselves)". lace-7 already showed one: keeping ToolSearch halved the start
(17,620 -> 8,715 tokens) because MCP tools then wait until asked for.

Arms. Each is the lean six (Read, Edit, Write, Bash, Grep, Glob, no MCP, no slash commands, no settings sources) plus
one tool, except the last two:
  lean          the six only (the base)
  +ToolSearch   +Task  +Skill  +Monitor  +WebSearch  +Workflow
  +NotebookEdit a control: nothing here needs it, so its row is the price of one unused schema
  +settings     the six plus ToolSearch, with settings, CLAUDE.md files and MCP loaded (MCP deferred)
  default       a normal session, all 36 built-in tools
An arm's tool is taken off the deny list that the harnesses otherwise apply (Task, WebSearch).

Tasks:
  fix   6 bug fixes: the 4 lace-4 fixtures and the 60 KB lure versions of fx-deep and fx-registry from lace-6
        (lace-3's drive.py, right = tests pass and tests untouched)
  open  6 lace-7 questions, the ones where arms differed or that need a search: cache-weight, brain-core,
        clinic-list, what-prices-tokens, coroner-what, next-refresh (lace-7's open.py, graded by code)
A tool pays for itself if its arm is right at least as often as lean and costs no more, or is right more often.
Whether the model called the added tool at all is counted from each run's transcript.
"""
from __future__ import annotations

import json
import shutil
import statistics
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "2026-12-04_lace-3-code-drives"))
sys.path.insert(0, str(HERE.parent / "2026-12-06_lace-7-lean-open"))
import drive  # noqa: E402
import open as qa  # noqa: E402

SIX = "Read,Edit,Write,Bash,Grep,Glob"
SWITCHES = ["--strict-mcp-config", "--disable-slash-commands", "--setting-sources", ""]
ADDS = ["ToolSearch", "Task", "Skill", "Monitor", "WebSearch", "Workflow", "NotebookEdit"]
ARMS = ["lean"] + [f"+{t}" for t in ADDS] + ["+settings", "default"]
# lace-8b: is ToolSearch worth it once MCP servers load? Same settings arm with and without it, and Skill with the
# skill listing on (the +Skill arm above runs with slash commands off, so it has no skills to call).
EXTRA = ["settings-noTS", "+Skill-listed"]
LACE4 = HERE.parent / "2026-12-04_lace-4-driver-limits"
LACE6 = HERE.parent / "2026-12-06_lace-6-size-threshold"
FIXES = [LACE4 / "fixtures" / n for n in ("fx-datafile", "fx-deep", "fx-registry", "fx-twostage")] + \
        [LACE6 / "fixtures" / n for n in ("fx-deep-lure-60k", "fx-registry-lure-60k")]
OPEN = ["cache-weight", "brain-core", "clinic-list", "what-prices-tokens", "coroner-what", "next-refresh"]


def flags(arm: str, write: bool = True) -> list[str] | None:
    """The CLI switches of an arm; None means a default session (no --tools at all)."""
    six = SIX if write else "Read,Bash,Grep,Glob"
    if arm == "default":
        return None
    if arm == "lean":
        return ["--tools", six, *SWITCHES]
    if arm == "+settings":
        return ["--tools", six + ",ToolSearch"]
    if arm == "settings-noTS":
        return ["--tools", six]
    if arm == "+Skill-listed":
        return ["--tools", six + ",ToolSearch,Skill"]          # +settings plus Skill: skills listed, compare to +settings
    return ["--tools", six + "," + arm[1:], *SWITCHES]


def deny(arm: str, base: str) -> str:
    keep = {"Task": ["Task", "Agent"], "WebSearch": ["WebSearch"]}.get(arm[1:], [])
    keep = keep or (["Skill"] if arm == "+Skill-listed" else [])
    return ",".join(t for t in base.split(",") if t not in keep)


def tool_calls(session_file: Path | None, tool: str) -> int:
    if not session_file or not session_file.is_file():
        return 0
    n = 0
    for line in session_file.open(encoding="utf-8", errors="replace"):
        try:
            item = json.loads(line)
        except ValueError:
            continue
        for p in (item.get("message") or {}).get("content") or []:
            if isinstance(p, dict) and p.get("type") == "tool_use" and p.get("name") in (tool, "Agent" if tool == "Task" else tool):
                n += 1
    return n


def run_fix(arm: str, fixture: Path, model: str) -> dict:
    f = flags(arm, write=True)
    drive.DENY = deny(arm, "WebFetch,WebSearch,Agent,Task")
    if f is None:
        row = drive.one("agentic", fixture, model)
    else:
        drive.LEAN = f
        row = drive.one("lean", fixture, model)
    return {**row, "arm": arm, "task": fixture.name, "kind": "fix"}


def run_open(arm: str, qid: str, model: str, root: Path) -> dict:
    q = next(a for a in qa.ASKED if a[0] == qid)
    f = flags(arm, write=False)
    qa.DENY = deny(arm, "Edit,Write,NotebookEdit,Agent,Task,WebFetch,WebSearch")
    if arm == "+NotebookEdit":
        qa.DENY = ",".join(t for t in qa.DENY.split(",") if t != "NotebookEdit")
    qa.flags = lambda _arm: [] if f is None else f
    row = qa.one(arm, q[0], q[1], q[2], q[3], q[4], root, model)
    added = {"+settings": "ToolSearch", "+Skill-listed": "Skill"}.get(arm, arm[1:] if arm.startswith("+") else "")
    used = tool_calls(qa.transcript(root, str(row.get("session"))), added) if added else 0
    return {**row, "task": qid, "kind": "open", "used": used}


def start_size(arm: str, model: str) -> dict:
    f = flags(arm, write=True)
    with tempfile.TemporaryDirectory() as empty:
        cmd = ["claude", "-p", "Reply with the single word OK.", "--output-format", "json", "--model", model, *(f or [])]
        run = subprocess.run(cmd, cwd=empty, capture_output=True, text=True, timeout=300, stdin=subprocess.DEVNULL)
    try:
        u = json.loads(run.stdout.strip().splitlines()[-1]).get("usage") or {}
    except (ValueError, IndexError):
        return {"arm": arm, "error": run.stderr[-200:]}
    return {"arm": arm, "start": sum(int(u.get(k) or 0) for k in ("input_tokens", "cache_creation_input_tokens",
                                                                  "cache_read_input_tokens"))}


def table(rows: list[dict], starts: list[dict]) -> str:
    st = {a: statistics.median([s["start"] for s in starts if s.get("arm") == a and "start" in s] or [0]) for a in ARMS + EXTRA}
    out = ["| arm | start tokens | fix right | fix mean $ | open right | open mean $ | all right | all mean $ | "
           "added tool used (runs) | pays? |", "|---" * 10 + "|"]
    base = None
    for arm in ARMS + [a for a in EXTRA if any(r["arm"] == a for r in rows)]:
        cell = []
        for kind in ("fix", "open", None):
            rs = [r for r in rows if r["arm"] == arm and "error" not in r and kind in (None, r.get("kind"))]
            right = sum(bool(r.get("right")) for r in rs)
            usd = sum(r.get("usd") or 0 for r in rs) / len(rs) if rs else float("nan")
            cell.append((right, len(rs), usd))
        allr, n, usd = cell[2]
        used = sum(1 for r in rows if r["arm"] == arm and (r.get("used") or 0) > 0)
        if arm == "lean" or (arm == "+settings" and not any(r["arm"] == "lean" for r in rows)):
            base, verdict = (allr / n if n else 0, usd), "base"     # lace-8b has no lean rows: +settings is its base
        elif base and n:
            rate = allr / n
            verdict = "yes" if (rate >= base[0] and usd <= base[1]) or rate > base[0] else "no"
        else:
            verdict = "-"
        out.append(f"| {arm} | {st.get(arm, 0):,.0f} | {cell[0][0]}/{cell[0][1]} | {cell[0][2]:.4f} | {cell[1][0]}/{cell[1][1]} | "
                   f"{cell[1][2]:.4f} | {allr}/{n} | {usd:.4f} | {used} | {verdict} |")
    errs = [r for r in rows if "error" in r]
    if errs:
        out.append(f"\n{len(errs)} runs failed: " + "; ".join(f"{r['arm']}/{r.get('task')}: {r['error']}" for r in errs[:20]))
    return "\n".join(out)


def selftest() -> int:
    bad = []
    bad += ["arms"] if len(ARMS) != 10 or len(set(ARMS)) != 10 else []
    bad += ["lean"] if flags("lean") != ["--tools", SIX, *SWITCHES] else []
    bad += ["add"] if flags("+Task") != ["--tools", SIX + ",Task", *SWITCHES] else []
    bad += ["settings"] if flags("+settings") != ["--tools", SIX + ",ToolSearch"] else []
    bad += ["default"] if flags("default") is not None else []
    bad += ["noTS"] if flags("settings-noTS") != ["--tools", SIX] else []
    bad += ["skill-listed"] if flags("+Skill-listed") != ["--tools", SIX + ",ToolSearch,Skill"] else []
    bad += ["read-only six"] if flags("lean", write=False)[1] != "Read,Bash,Grep,Glob" else []
    bad += ["deny task"] if deny("+Task", "WebFetch,WebSearch,Agent,Task") != "WebFetch,WebSearch" else []
    bad += ["deny other"] if deny("+Skill", "WebFetch,WebSearch,Agent,Task") != "WebFetch,WebSearch,Agent,Task" else []
    bad += [f"fixture {f.name}"] if any(not f.is_dir() for f in FIXES) else []
    bad += ["open ids"] if any(q not in {a[0] for a in qa.ASKED} for q in OPEN) else []
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp) / "s.jsonl"
        t.write_text(json.dumps({"message": {"content": [{"type": "tool_use", "name": "Agent"}, {"type": "tool_use", "name": "Read"}]}}) + "\n")
        bad += ["count"] if tool_calls(t, "Task") != 1 or tool_calls(t, "Read") != 1 else []
    rows = [{"arm": "lean", "kind": "fix", "right": True, "usd": 0.002}, {"arm": "+Task", "kind": "fix", "right": True, "usd": 0.003},
            {"arm": "+ToolSearch", "kind": "fix", "right": True, "usd": 0.001}]
    tab = table(rows, [])
    bad += ["verdict"] if "| +Task |" not in tab or "| no |" not in tab.split("+Task")[1].split("\n")[0] or \
        "| yes |" not in tab.split("+ToolSearch")[1].split("\n")[0] else []
    print("tools selftest:", "PASS" if not bad else f"FAIL {bad}")
    return 1 if bad else 0


def main(argv: list[str]) -> int:
    opt = lambda k, d=None: argv[argv.index(k) + 1] if k in argv else d  # noqa: E731
    if "--selftest" in argv:
        return selftest()
    if "--table" in argv:
        load = lambda p: [json.loads(l) for l in Path(p).read_text(encoding="utf-8").splitlines() if l.strip()] if p else []  # noqa: E731
        print(table(load(opt("--table")), load(opt("--start"))))
        return 0
    if "--out" not in argv:
        print(__doc__)
        return 2
    out, model = Path(opt("--out")), opt("--model", "haiku")
    arms = opt("--arms", ",".join(ARMS)).split(",")
    if "--start" in argv:
        for rep in range(3):
            for arm in arms:
                row = {**start_size(arm, model), "rep": rep}
                with out.open("a", encoding="utf-8") as f:
                    f.write(json.dumps(row) + "\n")
                print(json.dumps(row), flush=True)
        return 0
    kinds = opt("--tasks", "all")
    tasks = ([("fix", f) for f in FIXES] if kinds in ("fix", "all") else []) + \
            ([("open", q) for q in OPEN] if kinds in ("open", "all") else [])
    k = 0
    for rep in range(int(opt("--reps", "2"))):
        for kind, task in tasks:
            for arm in arms[k % len(arms):] + arms[:k % len(arms)]:
                try:
                    row = run_fix(arm, task, model) if kind == "fix" else run_open(arm, task, model, Path("/home/user"))
                except subprocess.TimeoutExpired as e:
                    row = {"arm": arm, "task": str(getattr(task, "name", task)), "kind": kind, "error": f"timeout {e.cmd[:2]}"}
                row["rep"] = rep
                with out.open("a", encoding="utf-8") as f:
                    f.write(json.dumps(row) + "\n")
                print(json.dumps({x: row.get(x) for x in ("rep", "kind", "task", "arm", "right", "usd", "used", "error")}), flush=True)
            k += 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
