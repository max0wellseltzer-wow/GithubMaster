"""clinic_experiment - which session-start checkup tools catch which planted faults, at what cost.

    python clinic_experiment.py <GithubMaster> [--before <an older acupuncturistGHM.py>]

Builds throwaway workspaces (git repo + remote + Claude transcripts in a private CLAUDE_CONFIG_DIR), each with ONE
planted fault, plus a clean control. Runs every candidate on every workspace. A fault is caught when the tool's
output has a line the control's output lacks (digits masked). Also: the false-alarm rate of acupunctureGHM's
2x-the-median rule under simulated natural variation between sessions.
"""
import json, os, random, re, shutil, statistics, subprocess, sys, tempfile, time
from pathlib import Path

GM = Path(sys.argv[1]).resolve()
BEFORE = sys.argv[sys.argv.index("--before") + 1] if "--before" in sys.argv[:-1] else None
TOOLS = {  # name: (argv after python, runs at session start?)
    **({"before": ([str(Path(BEFORE).resolve())], True)} if BEFORE else {}),
    "acupuncturist": (["loadout/acupuncturistGHM.py"], True),
    "coroner":       (["loadout/coronerGHM.py"], True),
    "pulmonologist": (["loadout/pulmonologistGHM.py"], False),
    "allergist":     (["loadout/allergistGHM.py"], False),
}
T0 = "2026-12-0{d}T10:{m:02d}:00Z"

def call(i, inp=2000, write=0, read=30000, out=500, minute=0, day=1, tools=()):
    return {"type": "assistant", "timestamp": T0.format(d=day, m=minute), "message": {"id": f"m{day}{i}{minute}",
            "model": "claude-x", "usage": {"input_tokens": inp, "cache_creation_input_tokens": write,
            "cache_read_input_tokens": read, "output_tokens": out}, "content": list(tools)}}

def use(uid, name, **given):
    return {"type": "tool_use", "id": uid, "name": name, "input": given}

def result(uid, text, error=False):
    return {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": uid, "content": text,
            **({"is_error": True} if error else {})}]}}

def session(day, plant=None):
    """One ordinary session (8 calls, small results, a little hook output), with the plant if given."""
    L = []
    for i in range(8):
        uid = f"u{day}{i}"
        L.append(call(i, minute=i, day=day, tools=[use(uid, "Bash", command=f"ls part{i}")]))
        L.append(result(uid, "x" * 3000))
    L.append({"type": "attachment", "attachment": {"type": "hook_success", "hookEvent": "SessionStart", "content": "s" * 1500}})
    if plant == "cold":
        L.append(call(20, write=90000, read=0, minute=59, day=day))      # 50 min after the last call
    if plant == "results":
        for i in range(3):
            L.append(call(30 + i, minute=10 + i, day=day, tools=[use(f"big{i}", "Bash", command="cat dump.log")]))
            L.append(result(f"big{i}", "y" * 120000))
    if plant == "hooks":
        for i in range(20):
            L.append({"type": "attachment", "attachment": {"type": "hook_success", "hookEvent": "PostToolUse", "content": "h" * 3000}})
    if plant == "reread":
        for i in range(4):
            L.append(call(40 + i, minute=20 + i, day=day, tools=[use(f"rd{i}", "Read", file_path="/w/src/big.py")]))
            L.append(result(f"rd{i}", "z" * 2000))
    if plant == "back":
        for i in range(3):
            L.append({"type": "user", "message": {"content": "Stop hook feedback: tests failed"}})
    if plant == "compact":
        for i in range(3):
            L.append({"type": "system", "subtype": "compact_boundary", "timestamp": T0.format(d=day, m=30 + i)})
            L.append(call(50 + i, inp=150000, minute=31 + i, day=day))
    if plant in ("error", "dies"):
        for i in range(3):
            L.append(call(60 + i, minute=40 + i, day=day, tools=[use(f"er{day}{i}", "Bash", command="pytest -q")]))
            L.append(result(f"er{day}{i}", "ModuleNotFoundError: No module named 'requests'", error=True))
    return L

def git(repo, *a):
    return subprocess.run(["git", "-C", str(repo), *a], capture_output=True, text=True)

def workspace(root, name, plant):
    remote, repo, home = root / name / "remote.git", root / name / "repo", root / name / "home"
    subprocess.run(["git", "init", "-q", "--bare", str(remote)])
    subprocess.run(["git", "clone", "-q", str(remote), str(repo)], capture_output=True)
    git(repo, "config", "user.email", "x@x"); git(repo, "config", "user.name", "x")
    (repo / "a.txt").write_text("a\n"); (repo / ".gitignore").write_text("scratch/\n")
    git(repo, "add", "."); git(repo, "commit", "-qm", "a"); git(repo, "push", "-q", "origin", "HEAD")
    if plant == "lock":
        lock = repo / ".git" / "index.lock"; lock.write_text(""); os.utime(lock, (time.time() - 3600,) * 2)
    if plant == "midway":
        git(repo, "checkout", "-qb", "b"); (repo / "a.txt").write_text("b\n"); git(repo, "commit", "-qam", "b")
        git(repo, "checkout", "-q", "-"); (repo / "a.txt").write_text("c\n"); git(repo, "commit", "-qam", "c")
        git(repo, "merge", "b")
    if plant == "detached":
        git(repo, "checkout", "-q", "--detach")
    if plant == "unpushed":
        (repo / "a.txt").write_text("u\n"); git(repo, "commit", "-qam", "u")
    if plant == "stash":
        for i in range(3):
            (repo / "a.txt").write_text(f"s{i}\n"); git(repo, "stash", "-q")
    if plant == "bulky":
        with open(repo / "dump.bin", "wb") as f: f.truncate(6_000_000)
    if plant == "claudemd":
        (repo / "CLAUDE.md").write_text("rule\n" * 3000)
    if plant == "scratch":
        (repo / "scratch").mkdir()
        with open(repo / "scratch" / "old.out", "wb") as f: f.truncate(60_000_000)
    proj = home / "projects" / re.sub(r"[^A-Za-z0-9]", "-", str(repo.resolve()))
    proj.mkdir(parents=True)
    for day in range(1, 8):           # six ordinary sessions, then the last one
        last = day == 7
        p = plant if (last or (plant == "error" and day >= 5)) else None
        lines = session(day, p if p in ("cold", "results", "hooks", "reread", "back", "compact", "error", "dies") else None)
        path = proj / f"s{day}aaaaaaaa.jsonl"
        path.write_text("".join(json.dumps(l) + "\n" for l in lines))
        os.utime(path, (1_000_000 + day * 1000,) * 2)
        if last and plant == "helpers":
            sub = proj / path.stem / "subagents"; sub.mkdir(parents=True)
            (sub / "h.jsonl").write_text("".join(json.dumps(call(i, inp=60000, read=0, day=7, minute=i)) + "\n" for i in range(6)))
    return repo, home

def run(tool, repo, home):
    argv, _ = TOOLS[tool]
    env = {**os.environ, "CLAUDE_CONFIG_DIR": str(home)}
    env.pop("CLAUDE_PROJECT_DIR", None)
    t = time.perf_counter()
    done = subprocess.run([sys.executable, "-B", str(GM / argv[0]), str(repo)], capture_output=True, text=True, env=env, timeout=120)
    text = (done.stdout + done.stderr).replace(str(repo.parent.parent), "<ROOT>").replace(repo.parent.name, "<WS>")
    return text, time.perf_counter() - t

mask = lambda text: {re.sub(r"\d+", "#", l.strip()) for l in text.splitlines() if l.strip()}
STATIC = ["lock", "midway", "detached", "unpushed", "stash", "bulky", "claudemd", "scratch"]
FLOW = ["cold", "results", "hooks", "reread", "back", "helpers", "compact", "error", "dies"]

def main():
    root = Path(tempfile.mkdtemp(prefix="clinic-"))
    try:
        ctrl = workspace(root, "control", None)
        base = {t: run(t, *ctrl) for t in TOOLS}
        caught, times, sizes = {t: {} for t in TOOLS}, {t: [base[t][1]] for t in TOOLS}, {t: [] for t in TOOLS}
        for plant in STATIC + FLOW:
            ws = workspace(root, plant, plant)
            for t in TOOLS:
                out, dt = run(t, *ws)
                new = mask(out) - mask(base[t][0])
                caught[t][plant] = bool(new)
                times[t].append(dt)
                if new: sizes[t].append(len(out.encode()))
        print("control output lines:", {t: len(mask(base[t][0])) for t in TOOLS})
        print(f"\n{'plant':10}" + "".join(f"{t[:12]:>14}" for t in TOOLS))
        for plant in STATIC + FLOW:
            print(f"{plant:10}" + "".join(f"{'CAUGHT' if caught[t][plant] else '-':>14}" for t in TOOLS))
        print(f"\n{'caught':10}" + "".join(f"{sum(caught[t].values()):>11}/{len(STATIC)+len(FLOW)}" for t in TOOLS))
        print(f"{'median s':10}" + "".join(f"{statistics.median(times[t]):>14.2f}" for t in TOOLS))
        print(f"{'out bytes':10}" + "".join(f"{(statistics.median(sizes[t]) if sizes[t] else 0):>14.0f}" for t in TOOLS))
        start = [t for t in TOOLS if TOOLS[t][1]]
        for combo in (["acupuncturist"], ["acupuncturist", "coroner"], list(TOOLS)):
            n = sum(any(caught[t][p] for t in combo) for p in STATIC + FLOW)
            print(f"union {'+'.join(c[:6] for c in combo):42} catches {n}/{len(STATIC)+len(FLOW)}")
    finally:
        shutil.rmtree(root, ignore_errors=True)
    # natural variation: how often does 2x-the-median fire on a session drawn from the SAME distribution as its 10
    # predecessors (a false alarm), and how often on one at 3x the true typical value (a real leak)?
    sys.path.insert(0, str(GM / "loadout"))
    import pulseGHM as A
    rng = random.Random(7)
    print("\nnatural variation (lognormal per-session spread sigma; results KB around 300 KB typical):")
    for sigma in (0.3, 0.5, 0.8, 1.2):
        def row(scale=1.0):
            v = 300_000 * scale * rng.lognormvariate(0, sigma)
            return {"rewritten": 0, "results": v, "hooks": 0, "in": 0, "write": 0, "read": 0, "out": 0,
                    "helper_tokens": 0, "back": 0, "cold": 0, "session": "x"}
        more = {"largest": (0, ""), "reads": {}, "by_event": {}, "compactions": 0}
        fa = sum(bool(A.pulse(row(), more, [row() for _ in range(10)])) for _ in range(4000)) / 4000
        hit = sum(bool(A.pulse(row(3.0), more, [row() for _ in range(10)])) for _ in range(4000)) / 4000
        print(f"  sigma {sigma}: false alarm {fa:6.1%}   a real 3x leak caught {hit:6.1%}")

main()
