"""Stack experiments, 2026-11-25: many arms (CLI flags, env, prompts, files), each alone and crossed, on graded questions.

    python run.py arms                                   list every arm and what it changes
    python run.py go [--arms A,B] [--reps 2] [--tasks recall] [--model haiku] [--jobs 6]
    python run.py report                                 RESULTS.md from results.jsonl (generated; do not edit)

One fresh copy of GithubMaster per arm (no .git, no answer keys, not this folder). Each question is one headless
`claude -p` session. Graded by the sheet's own `key` command run in the copy afterwards.
Cost measure: total_cost_usd (list price) and units (input 1, cache read 0.1, write 5m 1.25, write 1h 2, output 5).
"""
import argparse, json, os, re, shlex, shutil, subprocess, sys, time, tomllib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
FWP = REPO / "workshop/vaults/wayfinder/first-whole-preset"
SHEETS = {"recall": FWP / "recall-exam.toml", "rent": FWP / "read-task/read-exam.toml"}
COPIES = Path(os.environ.get("XP_COPIES", "/tmp/xp-copies"))
RESULTS = HERE / "results.jsonl"
sys.path.insert(0, str(REPO / "workshop/bench"))
import benchGHM as bench  # noqa: E402  the bench's own truth keys and copy rules grade every arm
SKIP = {".git", *bench.COPY_SKIP}
HIDE = {FWP.resolve(), HERE.resolve()}

SYSMIN = ("You are a coding agent working in the repository at the current directory. Use the tools to find facts; "
          "never guess. Reply with the answer only.")
CAVE = "Style: answer only. No preamble, no recap, no markdown, fewest words that stay correct."
BATCH = ("Tool rule: use as few tool calls as possible. Prefer ONE Bash command that chains grep -rn / find / wc with "
         "&& or ; to get everything at once. Never read a whole file; read line ranges.")
MAPHINT = "SYMBOLS.txt at the repo root lists every Python def/class as `name path:line`. grep it first."
TREEHINT = "TREE.txt at the repo root lists every file with its size. Use it instead of listing folders."
STOP = "Stop as soon as you can answer. Do not verify twice."
TOOLS4 = ["--tools", "Bash,Read,Grep,Glob"]
APP_TOOLS = ["ListConnectors", "ListPlugins", "ListSkills", "McpTaskCheck", "SearchMcpRegistry", "SearchPlugins",
             "SearchSkills", "SendUserFile", "ShowOnboardingRolePicker", "SuggestConnectors", "SuggestPluginInstall",
             "SuggestSkills", "ReadNotifications", "ListMcpResourcesTool", "ReadMcpResourceTool", "ReadMcpResourceDirTool"]
CORE_OFF = APP_TOOLS + ["ListAgents", "Monitor", "SendMessage", "TaskStop", "WebSearch", "WebFetch", "Skill",
                        "TodoWrite", "AskUserQuestion", "EnterPlanMode", "ExitPlanMode", "mcp__graphify"]
sys.path.insert(0, str(REPO / "loadout"))
import settings_merge  # noqa: E402  find_piece: a piece by its name, wherever it moved (kits/skills/ became kits/limit/skills/)
STYLE = (settings_merge.find_piece("skills.skeleton") / "skeleton.md").read_text(encoding="utf-8")   # the shipped piece


def symbols(root: Path) -> str:
    out = []
    for p in sorted(root.rglob("*.py")):
        if SKIP & set(p.parts):
            continue
        for n, line in enumerate(p.read_text(encoding="utf-8", errors="ignore").splitlines(), 1):
            m = re.match(r"\s*(?:async\s+)?(?:def|class)\s+(\w+)", line)
            if m:
                out.append(f"{m.group(1)} {p.relative_to(root).as_posix()}:{n}")
    return "\n".join(out) + "\n"


def tree(root: Path) -> str:
    return "\n".join(f"{p.relative_to(root).as_posix()} {p.stat().st_size}" for p in sorted(root.rglob("*"))
                     if p.is_file() and not (SKIP & set(p.parts))) + "\n"


# An arm: flags, env, appended prompt parts, system prompt, copy changes. Crosses are built from the singles.
SINGLE = {
    "current":   dict(note="repo as committed: its .claude (hooks, rules, preset lean-long local settings)"),
    "bare":      dict(strip=True, note="no .claude folder at all"),
    "safe":      dict(flags=["--safe-mode"], note="--safe-mode: all customizations off"),
    "tools4":    dict(flags=TOOLS4, note="only Bash, Read, Grep, Glob tool definitions are sent"),
    "bashonly":  dict(flags=["--tools", "Bash"], note="only the Bash tool"),
    "noskills":  dict(flags=["--disable-slash-commands"], note="no skills/commands listing"),
    "nomcp":     dict(flags=["--strict-mcp-config"], note="no MCP servers"),
    "sysmin":    dict(sys=SYSMIN, note="whole default system prompt replaced by 2 sentences"),
    "effortlow": dict(flags=["--effort", "low"], note="--effort low"),
    "nothink":   dict(env={"MAX_THINKING_TOKENS": "0"}, note="thinking off"),
    "cave":      dict(add=[CAVE], note="terse-answer instruction appended"),
    "batch":     dict(add=[BATCH], note="one-chained-Bash-call instruction appended"),
    "stop":      dict(add=[STOP], note="stop-early instruction appended"),
    "mapfile":   dict(files={"SYMBOLS.txt": symbols}, add=[MAPHINT], note="symbol index file + hint"),
    "mapinject": dict(inject=symbols, note="whole symbol index pasted into the system prompt"),
    "treefile":  dict(files={"TREE.txt": tree}, add=[TREEHINT], note="file list file + hint"),
    "turns4":    dict(flags=["--max-turns", "4"], note="hard cap 4 turns"),
    "nogit":     dict(env={"CLAUDE_CODE_DISABLE_GIT_INSTRUCTIONS": "1"}, note="no git instructions/status in prompt"),
    "noauto":    dict(env={"CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1", "CLAUDE_CODE_DISABLE_CLAUDE_MDS": "1"},
                      note="auto memory and CLAUDE.md loading off"),
    "baref":     dict(flags=["--bare"], note="--bare minimal mode"),
    # Shippable forms (settings and files a preset can write), each on top of the real lean-long preset.
    "leanlong":  dict(strip=True, preset="lean-long", sources="project,local",
                      note="lean-long applied with presetGHM --local (GithubMaster's best preset), local settings read"),
    "appdeny":   dict(settings={"permissions": {"deny": APP_TOOLS}}, note="deny the 15 app/cloud tools coding never calls"),
    "nograph":   dict(settings={"disabledMcpjsonServers": ["graphify"]}, note="graphify MCP server off (cards stay)"),
    "style":     dict(files={".claude/output-styles/skeleton.md": lambda _r: STYLE},
                      settings={"outputStyle": "Skeleton"}, note="output style that drops the coding instructions"),
    "lowset":    dict(settings={"effortLevel": "low", "env": {"MAX_THINKING_TOKENS": "0"}}, note="effort low + no thinking, as settings"),
    "nohooks":   dict(settings={"disableAllHooks": True}, note="every hook off"),
    "noskill2":  dict(settings={"skillListingBudgetFraction": 0.001}, note="skill listing squeezed to almost nothing"),
    "coredeny":  dict(settings={"permissions": {"deny": CORE_OFF}}, note="deny rules leave only the core tools (tools4 as a setting)"),
    "skeletonp": dict(strip=True, preset="lean-skeleton", sources="project,local", note="the shipped lean-skeleton preset, whole"),
    "bonep":     dict(strip=True, preset="lean-bone", sources="project,local", note="the shipped lean-bone preset, whole"),
    "agentdeny": dict(settings={"permissions": {"deny": CORE_OFF + ["Task"]}}, note="coredeny and no subagents either"),
}
CROSS = {
    "skeleton":      ["sysmin", "tools4", "noskills", "nomcp"],
    "skel+cave":     ["sysmin", "tools4", "noskills", "nomcp", "cave"],
    "skel+batch":    ["sysmin", "tools4", "noskills", "nomcp", "batch"],
    "skel+map":      ["sysmin", "tools4", "noskills", "nomcp", "mapfile"],
    "skel+inject":   ["sysmin", "tools4", "noskills", "nomcp", "mapinject"],
    "skel+low":      ["sysmin", "tools4", "noskills", "nomcp", "effortlow", "nothink"],
    "skel+all":      ["sysmin", "tools4", "noskills", "nomcp", "effortlow", "nothink", "cave", "batch", "stop", "mapfile"],
    "bash+all":      ["sysmin", "bashonly", "noskills", "nomcp", "effortlow", "nothink", "cave", "batch", "stop", "mapfile"],
    "safecuts":      ["tools4", "noskills", "nomcp", "nogit"],
    "safecuts+low":  ["tools4", "noskills", "nomcp", "nogit", "effortlow", "cave"],
    "safecuts+map":  ["tools4", "noskills", "nomcp", "nogit", "mapfile", "batch"],
    "current+cuts":  ["current", "tools4", "noskills", "nomcp"],
    "current+all":   ["current", "tools4", "noskills", "nomcp", "effortlow", "cave", "batch", "mapfile"],
    "bare+cuts":     ["bare", "tools4", "noskills", "nomcp", "nogit", "noauto"],
    "baref+skel":    ["baref", "sysmin", "tools4", "batch", "mapfile"],
    "safe+tree":     ["safe", "treefile", "batch", "cave"],
    "map+tree+batch": ["tools4", "noskills", "mapfile", "treefile", "batch", "stop"],
    "low+cave+stop": ["effortlow", "nothink", "cave", "stop"],
    # wave 2: on top of lean-long, in forms a preset can ship
    "ll+appdeny":    ["leanlong", "appdeny"],
    "ll+nograph":    ["leanlong", "nograph"],
    "ll+style":      ["leanlong", "style"],
    "ll+lowset":     ["leanlong", "lowset"],
    "ll+nohooks":    ["leanlong", "nohooks"],
    "ll+noskill2":   ["leanlong", "noskill2"],
    "ll+map":        ["leanlong", "mapfile"],
    "ll+cuts":       ["leanlong", "appdeny", "nograph", "noskill2"],
    "ll+cuts+style": ["leanlong", "appdeny", "nograph", "noskill2", "style"],
    "ll+cuts+style+map": ["leanlong", "appdeny", "nograph", "noskill2", "style", "mapfile"],
    "ll+everything": ["leanlong", "appdeny", "nograph", "noskill2", "style", "mapfile", "lowset"],
    # wave 3: the tool cut as deny rules, with and without subagents
    "ll+core":       ["leanlong", "coredeny", "nograph", "noskill2"],
    "ll+core+style": ["leanlong", "coredeny", "nograph", "noskill2", "style"],
    "ll+agent+style": ["leanlong", "agentdeny", "nograph", "noskill2", "style"],
}


import importlib.util  # noqa: E402
_spec = importlib.util.spec_from_file_location("stacking_kit", REPO / "workshop/research/2026-11-25_harness-stacking/kit/run.py")
_kit = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_kit)
merge = _kit.merge  # settings merged the way Claude Code merges them: lists join, dicts merge, the rest is replaced


def arm(name: str) -> dict:
    parts = CROSS.get(name, [name])
    a = dict(flags=[], env={}, add=[], sys=None, strip=False, files={}, inject=None, parts=parts,
             preset=None, settings={}, sources="project")
    for p in parts:
        s = SINGLE[p]
        a["settings"] = merge(a["settings"], s.get("settings", {}))
        a["preset"] = s.get("preset", a["preset"]); a["sources"] = s.get("sources", a["sources"])
        a["flags"] += s.get("flags", []); a["env"].update(s.get("env", {})); a["add"] += s.get("add", [])
        a["files"].update(s.get("files", {})); a["sys"] = s.get("sys", a["sys"]); a["inject"] = s.get("inject", a["inject"])
        a["strip"] = a["strip"] or s.get("strip", False)
    return a


def make_copy(name: str, a: dict, dest: Path) -> Path:
    if dest.exists():
        shutil.rmtree(dest)
    shutil.copytree(REPO, dest, ignore=lambda d, names: {n for n in names if n in SKIP or (Path(d) / n).resolve() in HIDE})
    if a["strip"]:
        shutil.rmtree(dest / ".claude", ignore_errors=True)
    subprocess.run(["git", "init", "-q"], cwd=dest)      # presetGHM applies only to a git repository
    if a["preset"]:
        subprocess.run([sys.executable, str(REPO / "loadout/presets/presetGHM.py"), "apply", a["preset"], str(dest),
                        "--local"], capture_output=True, check=True)
    for fname, fn in a["files"].items():
        (dest / fname).parent.mkdir(parents=True, exist_ok=True)
        (dest / fname).write_text(fn(dest), encoding="utf-8")
    subprocess.run(["git", "init", "-q"], cwd=dest)
    subprocess.run(["git", "add", "-A"], cwd=dest, capture_output=True)
    subprocess.run(["git", "-c", "user.name=x", "-c", "user.email=x@x", "commit", "-qm", "copy"], cwd=dest, capture_output=True)
    return dest


def units(u: dict) -> float:
    cc = u.get("cache_creation") or {}
    w1h, w5 = cc.get("ephemeral_1h_input_tokens", 0), cc.get("ephemeral_5m_input_tokens", 0)
    if not cc:
        w5 = u.get("cache_creation_input_tokens", 0)
    return round(u.get("input_tokens", 0) + 0.1 * u.get("cache_read_input_tokens", 0) + 1.25 * w5 + 2 * w1h
                 + 5 * u.get("output_tokens", 0))


def truth(copy: Path, q: dict) -> str | None:
    """The bench's exam_truth for a question with `pick`; for an edit task, PASS when its hidden test exits 0."""
    if "pick" in q:
        return bench.exam_truth(copy, q, {})
    w = shlex.split(q["key"]); w[0] = sys.executable if w[0] == "python" else w[0]
    return "PASS" if subprocess.run(w, cwd=copy, capture_output=True, timeout=300).returncode == 0 else None


def ask(job):
    name, q, rep, model, base = job
    a = arm(name)
    copy = base
    if q.get("build"):           # an edit task gets its own copy
        copy = make_copy(name, a, COPIES / f"{name}--{q['id']}--{rep}")
    prompt = q["ask"] + ("\n\nDo the work in this repository. Stop when it is done and its own tests pass." if q.get("build")
                         else "")      # the bench's own build wording
    cmd = ["claude", "-p", prompt, "--model", model, "--output-format", "stream-json", "--verbose",
           "--setting-sources", a["sources"], *(["--settings", json.dumps(a["settings"])] if a["settings"] else []),
           "--allowedTools", "Bash,Read,Grep,Glob,Edit,Write", "--max-turns", "120" if q.get("build") else "40"]
    sysp = a["sys"]
    extra = list(a["add"])
    if a["inject"]:
        extra.append("Symbol index (name path:line):\n" + a["inject"](copy))
    if sysp:
        cmd += ["--system-prompt", sysp + ("\n\n" + "\n".join(extra) if extra else "")]
    elif extra:
        cmd += ["--append-system-prompt", "\n".join(extra)]
    flags = list(a["flags"])
    if "--max-turns" in flags:
        cmd = cmd[:cmd.index("--max-turns")] + cmd[cmd.index("--max-turns") + 2:]
    cmd += flags
    env = dict(os.environ); env.update(a["env"]); env.update(q.get("_env", {}))
    t = time.time()
    try:
        p = subprocess.run(cmd, cwd=copy, capture_output=True, text=True, timeout=1800 if q.get("build") else 300, env=env, stdin=subprocess.DEVNULL)
        out = p.stdout + p.stderr
    except subprocess.TimeoutExpired as e:
        out = (e.stdout or b"").decode() if isinstance(e.stdout, bytes) else (e.stdout or "")
    r, tools, first = None, [], None
    for line in out.splitlines():
        try:
            e = json.loads(line)
        except ValueError:
            continue
        if e.get("type") == "result":
            r = e
        if e.get("type") == "assistant":
            u = e.get("message", {}).get("usage") or {}
            if first is None and u:
                first = u.get("input_tokens", 0) + u.get("cache_read_input_tokens", 0) + u.get("cache_creation_input_tokens", 0)
            for b in e["message"].get("content") or []:
                if isinstance(b, dict) and b.get("type") == "tool_use":
                    tools.append(b.get("name"))
    row = {"t": time.strftime("%Y-%m-%dT%H:%M:%S"), "arm": name, "q": q["id"], "rep": rep, "model": model,
           "secs": round(time.time() - t), "prefix": first, "tools": len(tools)}
    if not r:
        row.update(verdict="ERROR", err=out[-400:])
        return row
    if q.get("tests"):
        for src, dst in q["tests"].items():
            shutil.copyfile(Path(q["_dir"]) / src, copy / dst)
    want = truth(copy, q)
    ans = r.get("result") or ""
    if q.get("build"):
        ok = want == "PASS"
    else:
        ok = bool(want) and want in ans
    u = r.get("usage") or {}
    row.update(verdict="RIGHT" if ok else "WRONG", turns=r.get("num_turns"), cost=round(r.get("total_cost_usd") or 0, 5),
               units=units(u), cache_read=u.get("cache_read_input_tokens", 0),
               cache_write=u.get("cache_creation_input_tokens", 0), out=u.get("output_tokens", 0),
               answer=ans[:300].replace("\n", " "))
    if q.get("build"):
        shutil.rmtree(copy, ignore_errors=True)
    return row


def go(args):
    names = args.arms.split(",") if args.arms else list(SINGLE) + list(CROSS)
    qs = []
    for t in args.tasks.split(","):
        sheet = tomllib.loads(SHEETS[t].read_text(encoding="utf-8"))
        for q in sheet["q"]:
            q["_dir"] = str(SHEETS[t].parent); q["_env"] = sheet.get("session_env", {})
            qs.append(q)
    bases = {}
    for n in names:
        bases[n] = make_copy(n, arm(n), COPIES / n)
    done = set()                 # a rerun skips what already has a graded row (an ERROR row is tried again)
    if RESULTS.exists():
        for l in RESULTS.read_text(encoding="utf-8").splitlines():
            r = json.loads(l)
            if r["verdict"] != "ERROR":
                done.add((r["arm"], r["q"], r["rep"], r["model"]))
    jobs = [(n, q, rep, args.model, bases[n]) for rep in range(args.reps) for q in qs for n in names
            if (n, q["id"], rep, args.model) not in done]
    print(f"{len(jobs)} sessions, {len(names)} arms", flush=True)
    with ThreadPoolExecutor(args.jobs) as pool, RESULTS.open("a", encoding="utf-8") as f:
        for row in pool.map(ask, jobs):
            f.write(json.dumps(row) + "\n"); f.flush()
            print(row["arm"], row["q"], row["verdict"], row.get("cost"), row.get("units"), row.get("prefix"), flush=True)


def report(_):
    rows = [json.loads(l) for l in RESULTS.read_text(encoding="utf-8").splitlines() if l.strip()]
    by = {}
    for r in rows:
        by.setdefault((r["model"], r["arm"], r["q"] in ("rent-csv",)), []).append(r)
    lines = ["# Stack experiments: results (generated by run.py report; do not edit)", "",
             "Lower cost is better. right = graded correct. prefix = tokens in the first request (fixed cost per turn).",
             "vs current = cost change against the `current` arm (repo as committed) on the same model and task kind.", ""]
    for (model, edit) in sorted({(k[0], k[2]) for k in by}):
        base = by.get((model, "current", edit))
        bc = sum(r.get("cost", 0) for r in base) / len(base) if base else None
        lines += [f"## {model}, {'edit task (rent-csv)' if edit else 'recall questions'}", "",
                  "| arm | parts | runs | right | avg cost $ | vs current | avg units | avg prefix | avg turns | avg tools |",
                  "|---|---|---|---|---|---|---|---|---|---|"]
        arms = [(k[1], v) for k, v in by.items() if k[0] == model and k[2] == edit]
        def avg(v, key):
            xs = [r.get(key) or 0 for r in v if r["verdict"] != "ERROR"]
            return sum(xs) / len(xs) if xs else 0
        for name, v in sorted(arms, key=lambda kv: avg(kv[1], "cost")):
            right = sum(r["verdict"] == "RIGHT" for r in v)
            c = avg(v, "cost")
            vs = f"{(c / bc - 1) * 100:+.0f}%" if bc else "-"
            lines.append(f"| {name} | {'+'.join(CROSS.get(name, [name]))} | {len(v)} | {right}/{len(v)} | {c:.4f} | {vs} | "
                         f"{avg(v, 'units'):.0f} | {avg(v, 'prefix'):.0f} | {avg(v, 'turns'):.1f} | {avg(v, 'tools'):.1f} |")
        lines.append("")
    (HERE / "RESULTS.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["arms", "go", "report"])
    ap.add_argument("--arms"); ap.add_argument("--reps", type=int, default=2); ap.add_argument("--tasks", default="recall")
    ap.add_argument("--model", default="haiku"); ap.add_argument("--jobs", type=int, default=6)
    args = ap.parse_args()
    if args.cmd == "arms":
        for n, s in SINGLE.items():
            print(f"{n:14} {s['note']}")
        for n, p in CROSS.items():
            print(f"{n:14} = {' + '.join(p)}")
    else:
        {"go": go, "report": report}[args.cmd](args)
