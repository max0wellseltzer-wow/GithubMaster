"""Long-session bench: 8 turns of one real job (`claude -p`, then `--resume`) in a throwaway clone of GithubMaster,
graded by hidden tests after the last turn. python long.py RUNS [arm,...]   rows -> rows.tsv, transcripts -> runs/
"""
import json, os, shutil, subprocess, sys, time, concurrent.futures as cf
from pathlib import Path
S = Path(__file__).resolve().parent; G = Path("/home/user/GithubMaster"); RUNS = S / "runs"; RUNS.mkdir(exist_ok=True)
sys.path.insert(0, str(G / "loadout/kits/run/run.lean")); import leanp
MOD = "loadout/kits/budget/budget.tally"
TURNS = [
 "Look around this repo: README.md and how a piece is laid out under loadout/kits/ (look at loadout/kits/budget/). "
 "In at most 5 lines, say how a piece is laid out. Do not edit anything.",
 f"Create {MOD}/tally.py (standard library only). Add usage(path): read a JSONL transcript; for each line that is "
 "JSON with type == \"assistant\" and a message.usage object, return one dict with int keys input, read, write, output "
 "taken from input_tokens, cache_read_input_tokens, cache_creation_input_tokens, output_tokens (a missing one is 0). "
 "Return a list in file order.",
 "In tally.py add total(path): a dict with the same four keys, each the sum over usage(path). Add cost(path, prices): "
 "prices is a dict with the same four keys, each US dollars per million tokens; return the float dollars of total(path).",
 "Give tally.py a command line: `python tally.py <transcript>` prints exactly one line `input=N read=N write=N "
 "output=N` (the totals); with `--json` after the path it prints total() as JSON instead.",
 "Two fixes in usage(): a line that is not valid JSON is skipped, never an error. And Claude Code writes one message "
 "over several lines that share the same message.id: count each message.id once, keeping the last line that has it "
 "(in the position of its first line). Lines with no message.id are each counted.",
 f"Add {MOD}/install.py following the pattern of the other pieces under loadout/kits/budget/: "
 "`python install.py <repo>` copies tally.py to <repo>/.claude/bin/tally.py, and `python install.py --selftest` checks "
 "that in a temp folder and exits 0 when it works.",
 "Add `python tally.py --selftest`: build a small transcript in a temp folder (include a repeated message.id and a "
 "bad line), check usage, total and cost, print 'selftest ok' and exit 0. Run both selftests and fix anything until "
 "they pass.",
 "Run git status and say in at most 3 lines what you changed.",
]
ENV = {"GHM_HANDOFF_WAIT": "5"}
CLOUD = ["SendUserFile", "ReadNotifications", "ListAgents", "ShowOnboardingRolePicker"]
STYLE = """---
name: lean
description: Few words, no narration
keep-coding-instructions: false
---
You are a coding agent in a git repository (the current directory). Use the tools to find out; never guess.
Answer in as few words as the question allows: no preamble, no narration of steps, no closing summary.
Code, commands and file contents stay whole and exact.
"""


def arm(name, d):
    if name == "stock":
        return ["--setting-sources", "", "--permission-mode", "bypassPermissions"]
    if name == "asis":
        return ["--permission-mode", "bypassPermissions"]
    if name == "asis_nohooks":
        return ["--permission-mode", "bypassPermissions", "--settings", json.dumps({"disableAllHooks": True})]
    if name.startswith("chat"):                             # as-is plus the interactive cuts copied from leanp
        st = {"permissions": {"deny": CLOUD}}
        if "style" in name:
            f = d / ".claude/output-styles/lean.md"; f.parent.mkdir(parents=True, exist_ok=True); f.write_text(STYLE)
            st["outputStyle"] = "lean"
        return ["--permission-mode", "bypassPermissions", "--settings", json.dumps(st)] + \
               (["--strict-mcp-config"] if "nomcp" in name else [])
    if name == "leanp":
        return leanp.command("X", d, tools="edit")[3:]         # after: claude -p X ; carries --model haiku
    raise KeyError(name)


def clone(dest):
    """A clone, and in it the worktree a session works in: GithubMaster's layout guard refuses edits in a main folder
    (`claude -w` is how Max starts one). Returns the worktree. The clone's local files are copied into both."""
    subprocess.run(["git", "clone", "-q", str(G), str(dest)], check=True)
    subprocess.run(["git", "-C", str(dest), "config", "core.hooksPath", ".githooks"], check=True)
    wt = dest / ".claude" / "worktrees" / "job"
    subprocess.run(["git", "-C", str(dest), "worktree", "add", "-q", str(wt), "-b", "job"], check=True)
    for base in (dest, wt):
        for rel in (".claude/settings.local.json", ".claude/bin"):
            src = G / rel
            (shutil.copytree if src.is_dir() else shutil.copy)(src, base / rel)
    return wt


def session(name, i, model="haiku"):
    tag = f"{name}.{i}"; out = RUNS / f"{tag}.json"
    if out.exists(): return json.loads(out.read_text())
    top = Path(f"/tmp/w10/{tag}"); shutil.rmtree(top, ignore_errors=True); top.parent.mkdir(exist_ok=True); d = clone(top)
    sid, turns, t0 = None, [], time.time()
    for k, ask in enumerate(TURNS, 1):
        flags = arm(name, d)
        cmd = ["claude", "-p", ask, "--output-format", "json"] + ([] if "--model" in flags else ["--model", model]) + flags
        cmd += ["--resume", sid] if sid else []
        try:
            p = subprocess.run(cmd, cwd=d, capture_output=True, text=True, timeout=900, stdin=subprocess.DEVNULL,
                               env={**os.environ, **ENV})
            r = json.loads(p.stdout)
        except Exception as e:
            turns.append({"k": k, "err": type(e).__name__ + str(getattr(e, "stdout", ""))[-300:]}); break
        sid = r.get("session_id") or sid
        u = r.get("usage", {})
        turns.append({"k": k, "usd": r.get("total_cost_usd"), "turns": r.get("num_turns"), "err": r.get("is_error"),
                      "in": u.get("input_tokens"), "read": u.get("cache_read_input_tokens"),
                      "write": u.get("cache_creation_input_tokens"), "out": u.get("output_tokens"),
                      "said": (r.get("result") or "")[:200]})
    grade = subprocess.run([sys.executable, str(S / "hidden.py"), str(d)], capture_output=True, text=True)
    row = {"arm": name, "i": i, "turns": turns, "secs": round(time.time() - t0), "grade": grade.stdout.strip()[-400:],
           "sid": sid}
    out.write_text(json.dumps(row))
    return row


if __name__ == "__main__":
    n = int(sys.argv[1]); arms = sys.argv[2].split(",") if len(sys.argv) > 2 else ["stock", "asis", "leanp"]
    jobs = [(a, i) for i in range(n) for a in arms]
    with cf.ThreadPoolExecutor(int(os.environ.get("JOBS", "3"))) as ex:
        for row in ex.map(lambda j: session(*j), jobs):
            print(row["arm"], row["i"], row["grade"].splitlines()[-1] if row["grade"] else "?",
                  max((t.get("usd") or 0 for t in row["turns"]), default=0), len(row["turns"]), flush=True)  # usd is the session so far
