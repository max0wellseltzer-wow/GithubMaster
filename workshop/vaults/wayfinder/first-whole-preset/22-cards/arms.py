"""Screen many token levers and stacks of them on one 7-question task, `claude -p`, haiku, N runs an arm.

    python arms.py <work folder> <rows.tsv> [arm ...] [--runs N] [--model haiku] [--jobs 4]

The work folder is a plain copy of GithubMaster's loadout/ (no .claude/, so no repo hooks steer the run).
Each row: arm, run, right of 7, turns, input, cache written, cache read, output, list $ (claude's own total),
input-side units (read 0.1, write 1h 2, 5m 1.25, input 1) and output tokens kept apart, so the meter can be reweighed.
Truths are computed by grep on the work folder at start, never typed in.
"""
import json, os, re, subprocess, sys, concurrent.futures as cf
from pathlib import Path

HERE = Path(__file__).resolve().parent
TRIM = HERE.parents[3] / "loadout/kits/shrink/trim/trim.pointer/trim_pointer.py"
DENY = ["Artifact", "Workflow", "ScheduleWakeup", "ReportFindings", "SendUserFile", "ShowOnboardingRolePicker",
        "ListAgents", "ReadNotifications", "Agent", "Write", "Edit"]
LEAN = ("Work lean: batch independent commands into one Bash call; answer with grep/wc/find pipelines, never read a "
        "whole file when a grep answers; no explanations, only the answer lines asked for.")
Q = """Answer about the folder loadout/ here. Reply with exactly seven lines `Q1: <answer>` .. `Q7: <answer>`.
Q1: how many lines in loadout/**/*.py match the regex \\bmerge\\( and do not contain "def merge"?
Q2: how many files named install.py are under loadout/kits?
Q3: which folder directly under loadout/kits has the most subfolders (just its name)?
Q4: how many .py files under loadout contain "def selftest"?
Q5: how many lines of loadout/settings_merge.py start with "def "?
Q6: in loadout/kits/shrink/trim/trim.pointer/trim_pointer.py, what number is LIMIT set to?
Q7: in loadout/kits/limit/budget/budget.bill/, which file holds the list prices (file name only)?"""

def truths(w):
    sh = lambda c: subprocess.run(c, shell=True, cwd=w, capture_output=True, text=True).stdout.strip()
    fam = max((len([p for p in d.iterdir() if p.is_dir()]), d.name) for d in (Path(w) / "loadout/kits").iterdir() if d.is_dir())
    lim = re.search(r"^LIMIT, KEEP, WIDE = (\d+)", (Path(w) / "loadout/kits/shrink/trim/trim.pointer/trim_pointer.py").read_text(), re.M)
    return [sh("grep -rE '\\bmerge\\(' --include=*.py loadout | grep -v 'def merge' | wc -l"),
            sh("find loadout/kits -name install.py | wc -l"), fam[1],
            sh("grep -rl 'def selftest' --include=*.py loadout | wc -l"), sh("grep -c '^def ' loadout/settings_merge.py"),
            lim.group(1), "prices.json"]

def arm(name):
    flags, env, settings, sysp = [], {}, {}, []
    for part in name.split("+"):
        if part == "base": pass
        elif part == "deny": settings.setdefault("permissions", {})["deny"] = DENY
        elif part == "noskills": flags += ["--disable-slash-commands"]
        elif part == "mintools": flags += ["--tools", "Bash,Read,Grep,Glob"]
        elif part == "low": flags += ["--effort", "low"]
        elif part == "nothink": env["CLAUDE_CODE_DISABLE_THINKING"] = "1"
        elif part == "ctx": env["USE_API_CONTEXT_MANAGEMENT"] = "1"
        elif part == "caps": env.update(CLAUDE_CODE_FILE_READ_MAX_OUTPUT_TOKENS="2000", BASH_MAX_OUTPUT_LENGTH="4000")
        elif part == "lean": sysp.append(LEAN)
        elif part == "trim": settings.setdefault("hooks", {})["PostToolUse"] = [{"matcher": "Bash", "hooks": [
                {"type": "command", "command": f"python3 -S -B {TRIM}"}]}]
        elif part == "nobundled": env.update(CLAUDE_CODE_DISABLE_BUNDLED_SKILLS="1", CLAUDE_CODE_DISABLE_CLAUDE_API_SKILL="1")
        elif part == "nomem": env["CLAUDE_CODE_DISABLE_AUTO_MEMORY"] = "1"
        elif part == "5m": env["FORCE_PROMPT_CACHING_5M"] = "1"
        elif part == "bashonly": flags += ["--tools", "Bash"]
        elif part == "sys": flags += ["--system-prompt", "You are a coding agent in a shell. Use the tools to check facts; "
                                      "never guess. Reply only with what was asked."]
        elif part == "sonnet": flags += ["--model", "sonnet"]
        else: raise SystemExit(f"unknown lever {part}")
    if sysp: flags += ["--append-system-prompt", " ".join(sysp)]
    return flags, env, settings

def run(w, name, i, model, truth):
    flags, env, settings = arm(name)
    cmd = ["claude", "-p", Q, "--model", model, "--output-format", "json", "--allowedTools", "Bash,Read,Grep,Glob",
           "--settings", json.dumps(settings), "--no-session-persistence", *flags]
    try:
        p = subprocess.run(cmd, cwd=w, env={**os.environ, **env}, capture_output=True, text=True, timeout=400, stdin=subprocess.DEVNULL)
        d = json.loads(p.stdout)
    except Exception as e:
        return [name, i, "ERR", type(e).__name__] + [""] * 7
    u, text = d.get("usage", {}), str(d.get("result", ""))
    got = dict(re.findall(r"Q(\d):\s*`?([^`\n]+?)`?\s*$", text, re.M))
    right = sum(1 for k, t in enumerate(truth, 1) if got.get(str(k), "").strip().strip(".").lower().endswith(t.lower()))
    cc = u.get("cache_creation", {})
    units = u.get("input_tokens", 0) + 0.1 * u.get("cache_read_input_tokens", 0) + 2 * cc.get("ephemeral_1h_input_tokens", 0) + 1.25 * cc.get("ephemeral_5m_input_tokens", 0)
    return [name, i, right, d.get("num_turns"), u.get("input_tokens"), u.get("cache_creation_input_tokens"),
            u.get("cache_read_input_tokens"), u.get("output_tokens"), round(d.get("total_cost_usd", 0), 5), round(units), cc.get("ephemeral_5m_input_tokens", 0)]

if __name__ == "__main__":
    a = sys.argv[1:]
    opt = lambda k, dflt: a[a.index(k) + 1] if k in a else dflt
    runs, model, jobs = int(opt("--runs", 3)), opt("--model", "haiku"), int(opt("--jobs", 4))
    pos = [x for j, x in enumerate(a) if not x.startswith("--") and (j == 0 or not a[j - 1].startswith("--"))]
    w, out, names = pos[0], Path(pos[1]), pos[2:]
    truth = truths(w)
    print("truth", truth, flush=True)
    with cf.ThreadPoolExecutor(jobs) as ex, out.open("a") as f:
        for row in ex.map(lambda t: run(w, t[0], t[1], model, truth), [(n, i) for i in range(1, runs + 1) for n in names]):
            f.write("\t".join(map(str, row)) + "\n"); f.flush(); print(*row, sep="\t", flush=True)
