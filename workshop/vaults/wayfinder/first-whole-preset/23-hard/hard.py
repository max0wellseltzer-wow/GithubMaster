"""Hard coding task, 5 v 5: do low effort and no thinking lose right answers? And does a hybrid keep both?

    python hard.py <rows.tsv> [arm ...] [--runs 5] [--model haiku] [--jobs 5]

Each run: a fresh copy of fixture/'s task files (buggy calc.py, 3 weak tests) in /tmp/claude-0/race/hard/, `claude -p` asked to make
calc.py meet its docstring; then hidden_test.py (71 cases, never in the copy) scores it. Right = all 71 pass.
Arms (levers joined by +): base | cuts (deny + no skills + 5 tools + lean rule) | low | nothink | esc
  esc = the hybrid: the cheap run first, then the harness runs the hidden-free check the agent could run itself
  (its own test_calc.py, plus the docstring's examples turned into asserts by code) and only on a failure resumes the
  same session once at effort high with thinking on. Cost is both passes summed.
Row: arm, run, passed of 71, right, turns, input, cache written, cache read, output, list $, escalated.
"""
import json, os, re, shutil, subprocess, sys, tempfile, concurrent.futures as cf
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "22-cards"))
from arms import DENY as SCREEN_DENY  # noqa: E402  the screen's deny list, plus Skill
FIX = HERE / "fixture"   # task files kept as .txt: data, not repo code; hard.py writes them out as .py
N = 71
RACE = Path("/tmp/claude-0/race/hard")
DENY = [t for t in SCREEN_DENY if t not in ("Write", "Edit")] + ["Skill"]
LEAN = ("Work lean: batch independent commands into one Bash call; read only the lines you need; "
        "no explanations, only the answer lines asked for.")
TOOLS = "Bash,Read,Edit,Write,Grep,Glob"
Q = ("Fix calc.py in this folder so it meets the spec in its docstring exactly, every rule and every example. "
     "test_calc.py is incomplete. Run your checks with python -m pytest -q. When done reply DONE.")
CHECK = """import sys
sys.path.insert(0, ".")
from calc import evaluate
# only the examples written in calc.py's own docstring: what the agent could check itself
OK = [("2**3**2", 512), ("-2**2", -4), ("2**-1", 0.5), ("1_000", 1000), ("1e3", 1000.0), ("7//2", 3), ("-7//2", -4),
      ("-7 % 3", 2), ("7/2", 3.5), ("6/3", 2.0),
      ("0 or 5", 5), ("3 and 4", 4), ("0 and 1/0", 0), ("not 1 == 2", True), ("1 < 2 < 3", True), ("1 > 2 < 1/0", False),
      ("z if 0 else 1", 1)]
ERR = [("1 if 2", 6), ("if", 0), ("1 = 1", 2), ("1+", 2), ("(1+2", 4), ("1 2", 2), ("3)", 1), ("", 0), ("1__0", 1), ("2 $ 3", 2)]
bad = []
for e, v in OK:
    try:
        g = evaluate(e)
        if g != v or type(g) is not type(v): bad.append(f"{e!r} gave {g!r}, spec {v!r}")
    except Exception as x: bad.append(f"{e!r}: {type(x).__name__} {x}")
for e, at in ERR:
    try: evaluate(e); bad.append(f"{e!r} raised nothing, spec: ValueError ... at {at}")
    except ValueError as x:
        if not str(x).endswith(f"at {at}"): bad.append(f"{e!r}: {x} (spec: at {at})")
    except Exception as x: bad.append(f"{e!r}: {type(x).__name__} (spec: ValueError at {at})")
print("\\n".join(bad) or "OK")
"""

def arm(name):
    flags, env, settings, cuts = [], {}, {}, False
    for part in name.split("+"):
        if part in ("base", "esc"): pass
        elif part == "cuts":
            cuts = True
            settings["permissions"] = {"deny": DENY}
            flags += ["--disable-slash-commands", "--tools", "Bash,Read,Edit,Grep,Glob", "--append-system-prompt", LEAN]
        elif part == "low": flags += ["--effort", "low"]
        elif part == "nothink": env["CLAUDE_CODE_DISABLE_THINKING"] = "1"
        else: raise SystemExit(f"unknown lever {part}")
    return flags, env, settings

def claude(w, prompt, flags, env, settings, model, resume=None):
    cmd = ["claude", "-p", prompt, "--model", model, "--output-format", "json", "--allowedTools", TOOLS,
           "--settings", json.dumps(settings), *flags] + (["--resume", resume] if resume else [])
    p = subprocess.run(cmd, cwd=w, env={**os.environ, **env}, capture_output=True, text=True, timeout=900,
                       stdin=subprocess.DEVNULL)
    return json.loads(p.stdout)

def lay(w, names):
    w.mkdir(parents=True, exist_ok=True)
    for n in names:
        (w / n).write_text((FIX / f"{n}.txt").read_text())

def score(w):
    with tempfile.TemporaryDirectory() as t:
        lay(Path(t), ["hidden_test.py"])
        p = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "hidden_test.py"],
                           cwd=t, env={**os.environ, "CALC_DIR": str(w)}, capture_output=True, text=True, timeout=120)
    m = re.search(r"(\d+) passed", p.stdout)
    return int(m.group(1)) if m else 0

def selfcheck(w):
    t = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider"], cwd=w, capture_output=True, text=True, timeout=120)
    c = subprocess.run([sys.executable, "-c", CHECK], cwd=w, capture_output=True, text=True, timeout=60)
    out = (c.stdout + c.stderr).strip()
    return t.returncode == 0 and out == "OK", (t.stdout[-1500:] + "\n" + out)[-3000:]

def run(name, i, model):
    w = RACE / f"{name}_{i}"
    if w.exists(): shutil.rmtree(w)
    lay(w, ["calc.py", "test_calc.py"])
    flags, env, settings = arm(name)
    tot, esc = {}, 0
    try:
        d = claude(w, Q, flags, env, settings, model)
        ds = [d]
        if "esc" in name.split("+"):
            ok, why = selfcheck(w)
            if not ok:
                esc = 1
                f2 = [x for x in flags if x not in ("low",)]
                f2 = [x for j, x in enumerate(f2) if not (x == "--effort" or (j and f2[j - 1] == "--effort"))]
                e2 = {k: v for k, v in env.items() if k != "CLAUDE_CODE_DISABLE_THINKING"}
                ds.append(claude(w, "A check of calc.py against its docstring failed:\n" + why +
                                 "\nFix every failure, then re-check every rule of the spec. Reply DONE.",
                                 f2 + ["--effort", "high"], e2, settings, model, resume=d["session_id"]))
    except Exception as e:
        return [name, i, "ERR", type(e).__name__] + [""] * 7
    for d in ds:
        u = d.get("usage", {})
        for k in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens", "output_tokens"):
            tot[k] = tot.get(k, 0) + u.get(k, 0)
        tot["cost"] = tot.get("cost", 0) + d.get("total_cost_usd", 0)
        tot["turns"] = tot.get("turns", 0) + (d.get("num_turns") or 0)
    s = score(w)
    return [name, i, s, int(s == N), tot["turns"], tot["input_tokens"], tot["cache_creation_input_tokens"],
            tot["cache_read_input_tokens"], tot["output_tokens"], round(tot["cost"], 5), esc]

def selftest():
    """The fixture still has exactly one right answer: the reference passes all N, the task as given fails some,
    and the self-check passes on the reference."""
    bad = []
    with tempfile.TemporaryDirectory() as t:
        ref, task = Path(t) / "ref", Path(t) / "task"
        lay(task, ["calc.py", "test_calc.py"])
        lay(ref, ["calc.py", "test_calc.py"])
        doc = (FIX / "calc.py.txt").read_text().split('"""')[1]
        (ref / "calc.py").write_text('"""' + doc + '"""\n' + (FIX / "reference_calc.py.txt").read_text().split('"""', 2)[2])
        s_ref, s_task = score(ref), score(task)
        bad += [f"reference passes {s_ref} of {N}"] * (s_ref != N)
        bad += [f"the task as given already passes {s_task} of {N}"] * (s_task >= N)
        ok, why = selfcheck(ref)
        bad += ["self-check fails the reference: " + why[-200:]] * (not ok)
    for b in bad:
        print("  " + b)
    print("HARD FIXTURE FAILED" if bad else f"HARD FIXTURE OK (reference {N}/{N}, task {s_task}/{N}, self-check passes the reference)")
    return 1 if bad else 0

if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["--selftest"]:
        sys.exit(selftest())
    opt = lambda k, dflt: a[a.index(k) + 1] if k in a else dflt
    runs, model, jobs = int(opt("--runs", 5)), opt("--model", "haiku"), int(opt("--jobs", 5))
    pos = [x for j, x in enumerate(a) if not x.startswith("--") and (j == 0 or not a[j - 1].startswith("--"))]
    out, names = Path(pos[0]), pos[1:]
    RACE.mkdir(parents=True, exist_ok=True)
    with cf.ThreadPoolExecutor(jobs) as ex, out.open("a") as f:
        for row in ex.map(lambda t: run(t[0], t[1], model), [(n, i) for i in range(1, runs + 1) for n in names]):
            f.write("\t".join(map(str, row)) + "\n"); f.flush(); print(*row, sep="\t", flush=True)
