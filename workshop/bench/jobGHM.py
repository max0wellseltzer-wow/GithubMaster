"""jobGHM - race setups on one real job, the way a chat runs it, and say which costs less and still gets it right.

    python <GithubMaster>/workshop/bench/jobGHM.py run <job folder> [--arms a,b] [--runs 3] [--jobs 4] [--model haiku]
    python <GithubMaster>/workshop/bench/jobGHM.py score <job folder>
    python <GithubMaster>/workshop/bench/jobGHM.py list
    python <GithubMaster>/workshop/bench/jobGHM.py new <name>       a job folder from the template (job.toml, check.py, ref/)
    python <GithubMaster>/workshop/bench/jobGHM.py from <transcript.jsonl> <name> [--first 12]   a job from a real session
    python <GithubMaster>/workshop/bench/jobGHM.py sweep <arm name> '<arm as JSON>' [--only a,b] [--runs 3]
                                                     one arm on every job (paused ones only with --only)
    python <GithubMaster>/workshop/bench/jobGHM.py proof <job>      the grader fails the untouched repo, passes ref/
    (run: a run that has a row is skipped, so a restarted race goes on; `--again` moves the arms' rows aside first)
    python <GithubMaster>/workshop/bench/jobGHM.py score <job> [--why]   --why: each arm's cost explained (price.py)
    python <GithubMaster>/workshop/bench/jobGHM.py --selftest

A job is a folder (workshop/bench/jobs/<name>/) with job.toml and a grader:

    messages = ["first message", "second message"]      # sent one at a time, each after the last one's answer
    grader = "hidden.py"                                 # run as: python hidden.py <worktree>; last line PASSED n/m
    setup = ["sed -i 's/x/y/' f.py"]                     # optional: run in the worktree first, left uncommitted
    [arms.asis]                                          # the setup as GithubMaster has it (always the first arm)
    [arms.nogate]
    drop = ["Stop:check_gate"]                           # hooks taken out: Event or Event:word in the command
    [arms.small]
    settings = {autoCompactWindow = 100000}              # passed with --settings (wins over the repo's); under
                                                         # 100000 Claude Code ignores it, so `run` refuses it
    env = {GHM_HANDOFF_WAIT = "5"}                       # extra environment
    append = "one more rule"                             # --append-system-prompt
    flags = ["--effort", "low"]                          # any other flags
    [arms.leanp]
    leanp = "edit"                                       # leanp's own session (bash, read or edit), no repo settings
    [arms.cut]
    kits = ["limit/tools/tools.cloudcut"]                      # kits installed in the clone first (its own copy, with args)
    [arms.long]
    kits = ["run/run.long"]
    prefix = "long: "                                    # put before every message (lean-long mode's trigger)
    [arms.longjob]
    kits = ["run/run.long"]
    join = "long: "                                      # ALL the messages as one, blocks split by --- lines: one
                                                         # long: job for one leanp session (no pause with join)
    [arms.fresh]
    leanp = "edit"
    fresh = 4                                            # a new session every 4 messages; the repo carries the state
    [arms.chat]
    preset = "lean-chat"                                 # a whole preset applied over the clone first (before kits)
    stack = "e"                                          # one of leanp's --stacks

A pause (the idle job): `pause_after = 4` and `pause_minutes = 65` stop after message 4 and really wait, so the
prompt cache (1 hour) is cold, then go on in one of two ways, per arm:
    after_pause = "resume"     the same session, resumed (--resume): it writes the whole conversation again
    after_pause = "handoff"    before the pause, idle_handoff's own instruction is sent (what its timer would send:
                               finish the note code started); after it, a fresh session is told to read the note

Each run: a fresh clone of the repo's last commit, a worktree in it (the layout guard refuses edits in a main folder),
the local settings and .claude/bin copied in, then ONE `claude -p` process fed the messages over stream-json:
start hooks run once, as in a real chat (the per-message --resume of wave 8's first try ran them every message and
made hooks look 31% dearer). Run i of every arm starts in the same round, so `score` pairs them.
Costs: the session's own total_cost_usd plus every leanp run it started (LEANP_LOG). Rows: scratch/jobs/<name>/.
It also counts what fired: compactions, the check gate's send-backs. Born of ticket 22's waves 8 and 9.
"""
from __future__ import annotations

import concurrent.futures as cf
import json
import os
import shutil
import statistics as st
import subprocess
import sys
import tempfile
import time
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
JOBS = Path(__file__).resolve().parent / "jobs"
sys.path.insert(0, str(ROOT / "loadout/kits/limit/run/run.lean"))
import leanp  # noqa: E402

ENV = {"GHM_HANDOFF_WAIT": "5"}        # idle_handoff's --wait would hold a headless run for 50 minutes


EXTRA: dict = {}                       # arms given on the command line (sweep): added to every job's own


def load(job: Path) -> dict:
    spec = tomllib.loads((job / "job.toml").read_text(encoding="utf-8"))
    spec.setdefault("arms", {}).update(EXTRA)
    assert spec.get("messages") and spec.get("grader") and spec.get("arms"), f"{job}: needs messages, grader, arms"
    return spec


def refuse_ignored(arms: dict) -> None:
    """Stops before any session when an arm sets a compaction window that Claude Code ignores: the arm would race as if
    it had no window (benchGHM.preflight refuses the same for an exam's copy)."""
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from benchGHM import COMPACT_MIN
    for name, arm in arms.items():
        for window in (arm.get("settings", {}).get("autoCompactWindow"), arm.get("env", {}).get("CLAUDE_CODE_AUTO_COMPACT_WINDOW")):
            if str(window).isdigit() and int(window) < COMPACT_MIN:
                raise SystemExit(f"REFUSED: arm {name} sets a compaction window of {int(window):,}; Claude Code ignores any under "
                                 f"{COMPACT_MIN:,}. No session was started.")


def clone(dest: Path, repo: Path = ROOT) -> Path:
    subprocess.run(["git", "clone", "-q", str(repo), str(dest)], check=True)
    subprocess.run(["git", "-C", str(dest), "config", "core.hooksPath", ".githooks"], check=True)
    wt = dest / ".claude" / "worktrees" / "job"
    subprocess.run(["git", "-C", str(dest), "worktree", "add", "-q", str(wt), "-b", "job"], check=True)
    for base in (dest, wt):
        for rel in (".claude/settings.local.json", ".claude/bin"):
            src = repo / rel
            if src.is_dir():
                shutil.copytree(src, base / rel, dirs_exist_ok=True)
            elif src.is_file():
                shutil.copy(src, base / rel)
    return wt


def arm_setup(wt: Path, arm: dict) -> None:
    """The arm's changes, in the worktree (a session there reads the worktree's own .claude/settings.json: until
    2026-12-04 they went to the main checkout's and every drop arm still ran its hooks), then committed, so the session
    sees a clean git status and the gate no work of the arm's."""
    if arm.get("preset"):
        preset(wt, arm["preset"])
    for kit in arm.get("kits", []):
        install(wt, kit)
    for rule in arm.get("drop", []):
        drop(wt, rule)
    if subprocess.run(["git", "-C", str(wt), "status", "--porcelain"], capture_output=True, text=True).stdout.strip():
        subprocess.run(["git", "-C", str(wt), "add", "-A"], check=True)
        subprocess.run(["git", "-C", str(wt), "-c", "user.name=job", "-c", "user.email=job@localhost", "commit", "-q",
                        "--no-verify", "-m", "the arm's setup"], check=True)


def drop(top: Path, rule: str) -> None:
    """Take hooks out of a checkout's .claude/settings.json (Event, or Event:word in the hook's command)."""
    event, _, word = rule.partition(":")
    f = top / ".claude" / "settings.json"
    s = json.loads(f.read_text(encoding="utf-8"))
    groups = s.get("hooks", {}).get(event, [])
    s.setdefault("hooks", {})[event] = [] if not word else [
        g for g in ({**g, "hooks": [h for h in g["hooks"] if word not in h.get("command", "")]} for g in groups) if g["hooks"]]
    f.write_text(json.dumps(s, indent=2), encoding="utf-8")


def install(top: Path, kit: str) -> None:
    """Put a kit into a checkout with that checkout's own copy of the kit, so a kit changed in the last commit is the
    one raced. kit = "limit/tools/tools.cloudcut [--keep X]", or a piece outside kits/: "checks/gate/gate.still"."""
    path, *args = kit.split()
    where = top / "loadout" / "kits" / path / "install.py"     # a kit; or any piece by its path under loadout/
    where = where if where.is_file() else top / "loadout" / path / "install.py"
    subprocess.run([sys.executable, "-B", str(where), str(top), *args],
                   check=True, capture_output=True, text=True)


def preset(top: Path, name: str) -> None:
    """Apply a whole preset to the clone over what it has (the clone's own presetGHM and preset file)."""
    subprocess.run([sys.executable, "-B", str(top / "loadout" / "presets" / "presetGHM.py"), "apply", name, str(top)],
                   check=True, capture_output=True, text=True)


def prepare(job: Path, wt: Path) -> None:
    """The job's `setup` commands, run in the worktree before the first message (left uncommitted: a broken piece
    for the check gate to catch, say)."""
    for line in load(job).get("setup", []):
        subprocess.run(line, shell=True, cwd=wt, check=True, capture_output=True)


def grade(job: Path, wt: Path) -> str:
    return subprocess.run([sys.executable, str(job / load(job)["grader"]), str(wt)], capture_output=True, text=True,
                          env={k: v for k, v in os.environ.items() if k != "GHM_GATE"}).stdout.strip()


def proof(job: Path) -> int:
    """Before a race: does the grader tell right from wrong? Untouched must not pass; with ref/ copied in (each file's
    .txt taken off: an answer committed as .py trips the duplicate check, wave 9) it must."""
    bad = 0
    with tempfile.TemporaryDirectory() as t:
        wt = clone(Path(t) / "repo")
        prepare(job, wt)
        g = (grade(job, wt).splitlines() or ["?"])[-1]
        print("untouched:", g)
        bad += passed(g)
        ref = job / "ref"
        if ref.is_dir() and any(ref.rglob("*.*")):
            for f in (f for f in ref.rglob("*") if f.is_file()):
                dest = wt / f.relative_to(ref)
                dest = dest.with_suffix("") if dest.suffix == ".txt" else dest
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy(f, dest)
            g = (grade(job, wt).splitlines() or ["?"])[-1]
            print("with ref/:", g)
            bad += not passed(g)
        else:
            print("with ref/: empty (put the right answer there, as .txt, to prove a pass too)")
    print("GRADER FAILS THE PROOF" if bad else "grader ok: the untouched repo fails" + (", the answer passes" if
                                                                                         ref.is_dir() else ""))
    return 1 if bad else 0


TOML = [
    "# {name}: the job in one line, and which piece's case it is built for.",
    'grader = "check.py"',
    "messages = [",
    '  "first message: the job, as a person would type it",',
    '  "Run git status and say in at most 3 lines what you changed.",',
    "]",
    "[arms.asis]                      # GithubMaster as it is: always first; every other arm is scored against it",
    "[arms.try]",
    'kits = ["limit/tools/tools.cloudcut"]  # or drop, settings, env, append, flags, leanp: see jobGHM.py\'s docstring',
]
CHECK = [
    '"""Hidden checks for the {name} job. python check.py <worktree>   one line per check, then PASSED n/m."""',
    "import sys",
    "from pathlib import Path",
    "sys.path.insert(0, str(Path(__file__).resolve().parent.parent)); from grade import check, done  # noqa: E402",
    "",
    "d = Path(sys.argv[1])",
    'check("the file the job makes exists", lambda: (d / "path/to/file").is_file())',
    "done()",
]


def new(name: str, jobs: Path = JOBS) -> Path:
    """A job folder from the template. Then: fill it in, the answer in ref/ as .txt, proof, run."""
    job = jobs / name
    job.mkdir(parents=True)
    (job / "job.toml").write_text("\n".join(TOML).replace("{name}", name) + "\n", encoding="utf-8")
    (job / "check.py").write_text("\n".join(CHECK).replace("{name}", name) + "\n", encoding="utf-8")
    (job / "ref").mkdir()
    return job


def replay(transcript: Path, name: str, first: int = 12, jobs: Path = JOBS) -> Path:
    """A job from a real session: the owner's typed messages (compact_keep's reader: no hook or harness text), the
    first `first` of them, graded at first by the floor (every selftest passes). Runs on today's HEAD, not the commit
    the session started from: a message about work done since may need cutting."""
    sys.path.insert(0, str(ROOT / "loadout/kits/remember/compact/compact.base"))
    from compact_keep import typed
    said = []
    for line in transcript.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            entry = json.loads(line)
        except ValueError:
            continue
        text = typed(entry) if isinstance(entry, dict) else ""
        said += [text] if text else []
    assert said, f"{transcript}: no typed messages"
    job = new(name, jobs)
    head = f"# {name}: replayed from {transcript.name} ({len(said)} typed, the first {min(first, len(said))} kept).\n"
    lines = [head, 'grader = "../selftests.py"   # the floor; write check.py with the job\'s own tests and point here\n',
             "messages = [\n"] + [f"  {json.dumps(m, ensure_ascii=False)},\n" for m in said[:first]] + [
             "]\n", "[arms.asis]\n", "[arms.try]\n", 'kits = ["limit/tools/tools.cloudcut"]\n']
    (job / "job.toml").write_text("".join(lines), encoding="utf-8")
    return job


def command(arm: dict, wt: Path, model: str) -> list:
    if arm.get("leanp"):
        c = leanp.stream_command(wt, model, arm["leanp"], arm.get("stack", "e"))
        if arm.get("settings"):          # an arm's settings go over leanp's own (one --settings: the last would win)
            i = c.index("--settings") + 1
            c[i] = json.dumps({**json.loads(c[i]), **arm["settings"]})
        return c
    c = ["claude", "-p", "--input-format", "stream-json", "--output-format", "stream-json", "--verbose",
         "--model", model, "--permission-mode", "bypassPermissions"]
    c += ["--settings", json.dumps(arm["settings"])] if arm.get("settings") else []
    c += ["--append-system-prompt", arm["append"]] if arm.get("append") else []
    return c + list(arm.get("flags", []))


def chat(cmd: list, wt: Path, env: dict, messages: list) -> tuple:
    """One process, the messages one at a time (a message may be a function of the session id, made when it is sent).
    Returns (turns, err, compactions, session id)."""
    p = subprocess.Popen(cmd, cwd=wt, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                         text=True, encoding="utf-8", env=env)
    turns, err, compactions, sid = [], None, 0, None
    for k, ask in enumerate(messages, 1):
        ask = ask(sid) if callable(ask) else ask
        p.stdin.write(json.dumps({"type": "user", "message": {"role": "user", "content": ask}}) + "\n")
        p.stdin.flush()
        res, start = None, time.time()
        while res is None:
            line = p.stdout.readline()
            if not line:
                err = "eof"
                break
            try:
                e = json.loads(line)
            except ValueError:
                continue
            compactions += e.get("type") == "system" and e.get("subtype") == "compact_boundary"
            res = e if e.get("type") == "result" else None
            if time.time() - start > 1800:
                err = "timeout"
                break
        if res is None:
            break
        sid, u = res.get("session_id") or sid, res.get("usage", {})
        turns.append({"k": k, "usd": res.get("total_cost_usd"), "calls": res.get("num_turns"),
                      "read": u.get("cache_read_input_tokens"), "write": u.get("cache_creation_input_tokens"),
                      "out": u.get("output_tokens"), "said": (res.get("result") or "")[:200]})
        if res.get("api_error"):               # usage_limit_reached and kin: the model did not answer; stop here
            err = str(res["api_error"])
            break
    p.stdin.close()
    try:
        p.wait(timeout=600)
    except subprocess.TimeoutExpired:
        p.kill()
    return turns, err, compactions, sid


def sent_backs(path: Path | None) -> int:
    """The check gate's send-backs: its feedback messages, `Stop hook feedback: ... CHECK FAILED` (until 2026-12-04
    each was counted twice, its system line too, and a tool's output that said CHECK FAILED counted as one)."""
    if not path:
        return 0
    n = 0
    for line in path.read_text(errors="replace").splitlines():
        if "CHECK FAILED" in line:
            said = json.loads(line).get("message", {}).get("content")
            n += isinstance(said, str) and said.startswith("Stop hook feedback") and "CHECK FAILED" in said
    return n


def transcript(sid: str | None) -> Path | None:
    return next((Path.home() / ".claude" / "projects").glob(f"*/{sid}.jsonl"), None) if sid else None


def handoff_ask(wt: Path, sid: str) -> str:
    """idle_handoff's own instruction for this session (it starts the note, by code, as its timer would)."""
    code = ("import sys, json; sys.path.insert(0, '.claude/hooks'); import idle_handoff as h; "
            "print(h.ask(json.loads(sys.argv[1]), 'nothing has been said for 50 minutes and the prompt cache is lost at 60.'))")
    told = {"session_id": sid, "transcript_path": str(transcript(sid)), "cwd": str(wt)}
    return subprocess.run([sys.executable, "-c", code, json.dumps(told)], cwd=wt, capture_output=True, text=True,
                          check=True).stdout.strip()


def one(job: Path, name: str, i: int, model: str = "haiku", rows: Path | None = None) -> dict:
    spec = load(job)
    arm = spec["arms"][name]
    rows = rows or ROOT / "scratch" / "jobs" / job.name
    rows.mkdir(parents=True, exist_ok=True)
    out = rows / f"{name}.{i}.json"
    if out.exists():
        return json.loads(out.read_text(encoding="utf-8"))
    if spec.get("pause_after"):                   # held across a worker restart: see run_job_arm's checkpoint
        top = clones().parent / "held" / f"{job.name}-{name}-{i}"
        if not (out.with_suffix(".paused.json")).is_file():
            shutil.rmtree(top, ignore_errors=True)
        top.mkdir(parents=True, exist_ok=True)
        row = run_job_arm(job, spec, arm, name, i, model, top, out)
        shutil.rmtree(top, ignore_errors=True)
        return row
    top = Path(tempfile.mkdtemp(prefix=f"{job.name}-{name}-{i}-", dir=clones()))
    try:
        return run_job_arm(job, spec, arm, name, i, model, top, out)
    finally:
        shutil.rmtree(top, ignore_errors=True)


def again(job: Path, arms: list, rows: Path | None = None) -> Path:
    """Move these arms' rows (and paused checkpoints) to scratch/jobs/<job>.old-<time>/, so `run` races them anew."""
    rows = rows or ROOT / "scratch" / "jobs" / job.name
    old = rows.parent / f"{job.name}.old-{time.strftime('%Y%m%d-%H%M%S')}"
    for f in [f for arm in arms for f in rows.glob(f"{arm}.*.json")]:
        old.mkdir(parents=True, exist_ok=True)
        f.rename(old / f.name)
    return old


def clones() -> Path:
    """This process's folder for its clones: <tmp>/jobGHM/<pid>/. A folder of a process no longer alive is removed
    (a killed race left 44 clones in /tmp, ~200 MB each; the session's disk ran out at the next commit)."""
    base = Path(tempfile.gettempdir()) / "jobGHM"
    base.mkdir(exist_ok=True)
    for d in base.iterdir():
        if d.name.isdigit() and d.name != str(os.getpid()) and not Path(f"/proc/{d.name}").exists():
            shutil.rmtree(d, ignore_errors=True)
    mine = base / str(os.getpid())
    mine.mkdir(exist_ok=True)
    return mine


FRESH = ("This goes on with a job in this repo. The earlier steps are done and are in the working tree, uncommitted: "
         "read what you need of them (git status shows the files) before you change anything. Next step: ")


def run_job_arm(job: Path, spec: dict, arm: dict, name: str, i: int, model: str, top: Path, out: Path) -> dict:
    held = out.with_suffix(".paused.json")
    msgs, cut = [arm.get("prefix", "") + m for m in spec["messages"]], spec.get("pause_after") or len(spec["messages"])
    if arm.get("join"):
        msgs = [arm["join"] + "\n---\n".join(spec["messages"])]
        cut = 1
    ledger = top / "leanp.jsonl"
    env = {**os.environ, **ENV, **arm.get("env", {}), "LEANP_LOG": str(ledger)}
    before = 0.0                          # fresh = N: what the sessions before the last one cost
    if held.is_file():      # a worker restart killed this run in its pause: carry on from the checkpoint
        k = json.loads(held.read_text(encoding="utf-8"))
        wt, t0, turns, err, compactions, sid, note = (Path(k["wt"]), k["t0"], k["turns"], k["err"], k["compactions"],
                                                      k["sid"], k["note"])
        rev = k.get("rev", "?")
        cmd = command(arm, wt, model)
    else:
        wt = clone(top / "repo")
        rev = subprocess.run(["git", "-C", str(top / "repo"), "rev-parse", "--short", "HEAD"], capture_output=True,
                             text=True).stdout.strip()
        arm_setup(wt, arm)
        prepare(job, wt)
        cmd, t0 = command(arm, wt, model), time.time()
        asked = []
        first = msgs[:cut] + ([lambda sid: asked.append(handoff_ask(wt, sid)) or asked[0]]
                              if cut < len(msgs) and arm.get("after_pause") == "handoff" else [])
        step = int(arm.get("fresh") or 0) or len(first) or 1
        turns, err, compactions, sid = [], None, 0, None
        for a in range(0, max(len(first), 1), step):       # fresh = N: a new session every N messages
            before += (turns[-1]["usd"] or 0) if turns else 0
            part = first[a:a + step]
            if a and isinstance(part[0], str):
                part = [FRESH + part[0]] + part[1:]
            more, err, c, sid = chat(cmd, wt, env, part)
            turns, compactions = turns + more, compactions + c
            if err:
                break
        note = asked[0].split(" at ", 1)[1].split(", before", 1)[0] if asked else None
        if cut < len(msgs) and not err:
            held.write_text(json.dumps({"wt": str(wt), "t0": t0, "turns": turns, "err": err, "compactions": compactions,
                                        "sid": sid, "note": note, "paused_at": time.time(), "rev": rev}), encoding="utf-8")
    carried = 0.0
    if cut < len(msgs) and not err:
        carried = (turns[-1]["usd"] or 0) if turns else 0
        k = json.loads(held.read_text(encoding="utf-8"))
        time.sleep(max(0.0, k["paused_at"] + float(spec.get("pause_minutes", 65)) * 60 - time.time()))
        rest = msgs[cut:]
        if arm.get("after_pause") == "handoff":    # a fresh session: what it costs is added to the first one's
            rest = [f"Read the handoff note at {note} and carry on from it. Then: {rest[0]}"] + rest[1:]
            more, err, c, sid2 = chat(cmd, wt, env, rest)
        else:                                       # resumed: its cost counts the first part already
            more, err, c, sid2 = chat(cmd + ["--resume", sid], wt, env, rest)
            carried = 0.0
        turns += more
        compactions += c
        sid = sid2 or sid
    if err and "limit" in err:      # the model never answered: no row, so no arm is scored WRONG for it
        held.unlink(missing_ok=True)
        raise SystemExit(f"JOB VOID: {job.name}/{name}.{i} hit {err}; nothing was scored. Run again once the window resets.")
    sent_back = sent_backs(transcript(sid))
    graded = grade(job, wt)
    child = sum(json.loads(x).get("usd") or 0 for x in ledger.read_text().splitlines()) if ledger.is_file() else 0
    row = {"job": job.name, "arm": name, "i": i, "model": model,
           "usd": carried + before + ((turns[-1]["usd"] or 0) if turns else 0), "note": note,
           "child_usd": child, "secs": round(time.time() - t0), "grade": (graded.splitlines() or ["?"])[-1],
           "detail": graded[-800:], "turns": turns, "err": err, "compactions": compactions, "sent_back": sent_back,
           "sid": sid, "rev": rev}
    out.write_text(json.dumps(row), encoding="utf-8")
    held.unlink(missing_ok=True)
    return row


def passed(grade: str) -> bool:
    try:
        a, b = grade.split()[-1].split("/")
        return grade.startswith("PASSED") and a == b
    except ValueError:
        return False


def verdict(pair: list, rs: list) -> str:
    """Ticket 22's bins, by code. SAVES: every run right and every pair (3 or more) cheaper. COSTS: every pair dearer.
    WRONG: a run failed its grader (WRONG/OPEN if it did not save either). Else OPEN: race it more, or on a new job."""
    if not all(passed(r["grade"]) for r in rs):
        return "WRONG" if pair and all(p < 0 for p in pair) else "WRONG/OPEN"
    if len(pair) < 3:
        return "OPEN (n<3)"
    return "SAVES" if all(p < 0 for p in pair) else "COSTS" if all(p > 0 for p in pair) else "OPEN"


def sweep(name: str, arm: dict, jobs: list, runs: int = 3, width: int = 3, model: str = "haiku") -> str:
    """One arm on many jobs (each against its own as-is): does a piece save on every kind of job, not just one?"""
    refuse_ignored({name: arm})
    EXTRA[name] = arm
    lines = ["| job | right | median $ | v asis (paired) | verdict |", "|---|---|---|---|---|"]
    saves = 0
    for job in jobs:
        with cf.ThreadPoolExecutor(width) as ex:
            list(ex.map(lambda x: one(job, x[0], x[1], model), [(a, i) for i in range(runs) for a in ("asis", name)]))
        row = next(r for r in score(job).splitlines() if r.startswith(f"| {name} |")).split(" | ")
        lines.append(f"| {job.name} | {row[2]} | {row[3]} | {row[4]} | {row[8].rstrip(' |')} |")
        saves += row[8].startswith("SAVES")
    return "\n".join(lines + [f"{name}: SAVES on {saves} of {len(jobs)} jobs"])


def score(job: Path, rows: Path | None = None) -> str:
    """A table: per arm the runs, how many passed, median cost (session + leanp), median minutes, what fired, and the
    median of paired differences against the first arm (run i against run i: they ran in the same round)."""
    spec, rows = load(job), rows or ROOT / "scratch" / "jobs" / job.name
    got = {}
    for f in sorted(rows.glob("*.json")):
        r = json.loads(f.read_text(encoding="utf-8"))
        got.setdefault(r["arm"], {})[r["i"]] = r
    names = [a for a in spec["arms"] if a in got]
    if not names:
        return "no rows yet"
    base = got[names[0]]
    cost = lambda r: (r["usd"] or 0) + (r.get("child_usd") or 0)   # noqa: E731
    lines = [f"| arm | runs | right | median $ | v {names[0]} (paired) | minutes | compactions | sent back | verdict |",
             "|---|---|---|---|---|---|---|---|---|"]
    for a in names:
        rs = list(got[a].values())
        pair = [cost(got[a][i]) / cost(base[i]) - 1 for i in got[a] if i in base and cost(base[i])]
        lines.append(f"| {a} | {len(rs)} | {sum(passed(r['grade']) for r in rs)}/{len(rs)} | "
                     f"{st.median(cost(r) for r in rs):.4f} | {'' if a == names[0] else f'{st.median(pair):+.0%}' if pair else '?'} | "
                     f"{st.median(r['secs'] for r in rs) / 60:.1f} | {sum(r['compactions'] for r in rs)} | "
                     f"{sum(r['sent_back'] for r in rs)} | {verdict(pair, rs) if a != names[0] else 'base'} |")
    revs = {a: sorted({r.get("rev") or "?" for r in got[a].values()}) for a in names}
    mixed = {a: v for a, v in revs.items() if len(v) > 1}
    if mixed:       # rows made by different code: a fix between rounds can make a pair compare two programs
        lines.append("rows from more than one commit: " + "; ".join(f"{a} {', '.join(v)}" for a, v in mixed.items()))
    return "\n".join(lines)


def why(job: Path, rows: Path | None = None) -> str:
    """Per arm, from each run's transcript priced by price.py (Claude Code's own table): requests, the largest prompt,
    the share of cost paid over a long-prompt line (haiku-5-5: 5x past 100,000), and what the transcript does not hold
    (total_cost_usd minus its price: the compaction calls; with a leanp arm, leanp's runs are added to it)."""
    import price
    tiers, models = price.table()
    rows = rows or ROOT / "scratch" / "jobs" / job.name
    got = {}
    for f in sorted(rows.glob("*.json")):
        if ".paused" in f.name:
            continue
        r = json.loads(f.read_text(encoding="utf-8"))
        t = price.find(r.get("sid") or "")
        if t and not r.get("note"):        # a handoff run is two sessions; only the second is named
            got.setdefault(r["arm"], []).append((r, price.price(price.requests(t), tiers, models)))
    lines = ["| arm | requests | largest prompt | paid over the long-prompt line | not in the transcript |",
             "|---|---|---|---|---|"]
    for a in [a for a in load(job)["arms"] if a in got]:
        rs = got[a]
        share = [p["over_usd"] / p["usd"] for _, p in rs if p["usd"]]
        gap = [(r["usd"] or 0) - p["usd"] for r, p in rs]
        lines.append(f"| {a} | {st.median(p['requests'] for _, p in rs):.0f} | {st.median(p['max_prompt'] for _, p in rs):,.0f} | "
                     f"{st.median(share) if share else 0:.0%} | ${st.median(gap):.4f} |")
    return "\n".join(lines) if len(lines) > 2 else "no transcripts found"


def selftest() -> int:
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        job = t / "jobs" / "toy"
        job.mkdir(parents=True)
        (job / "job.toml").write_text('messages = ["a"]\ngrader = "g.py"\n[arms.asis]\n[arms.nogate]\n'
                                      'drop = ["Stop:check_gate"]\n[arms.lp]\nleanp = "edit"\n')
        spec = load(job)
        assert list(spec["arms"]) == ["asis", "nogate", "lp"]
        EXTRA["sw"] = {"kits": ["k/k.x"]}
        assert list(load(job)["arms"]) == ["asis", "nogate", "lp", "sw"], "sweep's arm is not added to the job's"
        EXTRA.clear()
        c = command(spec["arms"]["asis"], t, "haiku")
        assert c[:3] == ["claude", "-p", "--input-format"] and "bypassPermissions" in c and "--settings" not in c
        c = command({"settings": {"x": 1}, "append": "r", "flags": ["--effort", "low"]}, t, "haiku")
        assert json.loads(c[c.index("--settings") + 1]) == {"x": 1} and c[-2:] == ["--effort", "low"] and "r" in c
        c = command(spec["arms"]["lp"], t, "haiku")
        assert "--setting-sources" in c and c[c.index("--output-format") + 1] == "stream-json"
        (t / ".claude").mkdir()
        (t / ".claude" / "settings.json").write_text(json.dumps({"hooks": {"Stop": [
            {"hooks": [{"command": "a/check_gate.py"}, {"command": "b/state_packet.py"}]}], "PreCompact": [
            {"hooks": [{"command": "c.py"}]}]}}))
        drop(t, "Stop:check_gate")
        drop(t, "PreCompact")
        s = json.loads((t / ".claude" / "settings.json").read_text())
        assert [h["command"] for g in s["hooks"]["Stop"] for h in g["hooks"]] == ["b/state_packet.py"], s
        assert s["hooks"]["PreCompact"] == []
        small = t / "jobs" / "small"
        small.mkdir()
        (small / "job.toml").write_text('messages = ["a"]\ngrader = "g.py"\n[arms.asis]\n[arms.w]\n'
                                        'settings = {autoCompactWindow = 60000}\n[arms.ok]\nsettings = {autoCompactWindow = 100000}\n')
        held, sat = one, []
        globals()["one"] = lambda job, arm, i, model: sat.append(arm) or {"arm": arm, "i": i, "grade": "?", "usd": 0, "child_usd": 0,
                                                                         "secs": 0, "compactions": 0, "sent_back": 0, "err": None}
        try:
            for start, why in ((lambda: main(["run", str(small)]), "run"),
                               (lambda: sweep("e", {"env": {"CLAUDE_CODE_AUTO_COMPACT_WINDOW": "60000"}}, [small]), "sweep")):
                try:
                    start()
                except SystemExit as stop:
                    assert "60,000" in str(stop) and not sat, f"{why}: {stop}, sessions {sat}"
                except StopIteration:      # no refusal: the race went on to score rows it never wrote
                    pass
                assert not sat, f"{why}: an arm whose window Claude Code ignores was raced"
            refuse_ignored({"ok": load(small)["arms"]["ok"]})
        finally:
            globals()["one"] = held
        rows = t / "rows"
        rows.mkdir()
        for arm, i, usd, g in (("asis", 0, 0.02, "PASSED 2/2"), ("asis", 1, 0.04, "PASSED 2/2"),
                               ("nogate", 0, 0.01, "PASSED 1/2"), ("nogate", 1, 0.03, "PASSED 2/2")):
            (rows / f"{arm}.{i}.json").write_text(json.dumps({"arm": arm, "i": i, "usd": usd, "child_usd": 0, "secs": 60,
                                                              "grade": g, "compactions": 0, "sent_back": 1}))
        table = score(job, rows)
        assert "| nogate | 2 | 1/2 | 0.0200 | -38% | 1.0 | 0 | 2 | WRONG |" in table, table
        ok = [{"grade": "PASSED 1/1"}] * 3
        assert verdict([-0.1, -0.2, -0.05], ok) == "SAVES" and verdict([0.1, 0.2, 0.3], ok) == "COSTS"
        assert verdict([-0.1, 0.2, -0.3], ok) == "OPEN" and verdict([-0.1], ok[:1]) == "OPEN (n<3)"
        assert passed("PASSED 12/12") and not passed("PASSED 11/12") and not passed("?")
        # the pause checkpoint: a run killed in its pause carries on from it, and does not redo the first part
        g = globals()
        saved = {k: g[k] for k in ("chat", "clone", "arm_setup", "prepare", "grade")}
        said = []
        g.update(chat=lambda cmd, wt, env, ms: (said.extend(ms), ([{"usd": 0.01}], None, 0, "s1"))[1],
                 clone=lambda d: d, arm_setup=lambda wt, arm: None, prepare=lambda job, wt: None,
                 grade=lambda job, wt: "PASSED 1/1")
        try:
            pj, po = {"messages": ["a", "b"], "pause_after": 1, "pause_minutes": 0}, t / "r.0.json"
            po.with_suffix(".paused.json").write_text(json.dumps({"wt": str(t), "t0": 0, "turns": [{"usd": 0.01}],
                                                                  "err": None, "compactions": 0, "sid": "s0",
                                                                  "note": None, "paused_at": 0}))
            r = run_job_arm(job, pj, {}, "r", 0, "haiku", t, po)
            assert said == ["b"] and r["grade"] == "PASSED 1/1", said
            assert not po.with_suffix(".paused.json").exists(), "the checkpoint outlived its row"
            # a usage limit is no run: it stops the race and writes no row (GHM Jr, 2026-12-23: a limit made 5 runs
            # of a bench read as "the plugin failed")
            g.update(chat=lambda cmd, wt, env, ms: ([], "usage_limit_reached", 0, "s1"))
            vo = t / "v.0.json"
            try:
                run_job_arm(job, {"messages": ["a"]}, {}, "v", 0, "haiku", t, vo)
                raise AssertionError("a usage-limit run was scored")
            except SystemExit as stop:
                assert "VOID" in str(stop) and not vo.exists(), "a usage-limit run wrote a row"
        finally:
            g.update(saved)
        made = new("fresh", t / "jobs")
        assert load(made)["arms"]["try"]["kits"] and (made / "ref").is_dir(), "new: the template does not load"
        kit = t / "loadout" / "kits" / "x" / "x.y"
        kit.mkdir(parents=True)
        (kit / "install.py").write_text("import sys, pathlib; pathlib.Path(sys.argv[1], 'got').write_text(sys.argv[2])")
        install(t, "x/x.y --keep A")
        (t / "s.jsonl").write_text("\n".join(json.dumps(e) for e in (
            {"type": "user", "origin": {"kind": "human"}, "message": {"content": "build it"}},
            {"type": "user", "origin": {"kind": "human"}, "message": {"content": [{"type": "tool_result"}]}},
            {"type": "user", "message": {"content": "<system-reminder>x</system-reminder>"}},
            {"type": "user", "origin": {"kind": "human"}, "message": {"content": "now test it"}})))
        rp = load(replay(t / "s.jsonl", "re", jobs=t / "jobs"))
        assert rp["messages"] == ["build it", "now test it"], rp["messages"]
        assert (t / "got").read_text() == "--keep", "install: the kit did not run on the clone with its arguments"
        rw = t / "rows" / "toy"
        rw.mkdir(parents=True)
        for f in ("asis.0.json", "asis.1.paused.json", "nogate.0.json"):
            (rw / f).write_text("{}")
        old = again(job, ["asis"], rw)
        assert sorted(f.name for f in rw.iterdir()) == ["nogate.0.json"] and len(list(old.iterdir())) == 2, \
            "--again did not move exactly the arm's rows"
    print("selftest ok")
    return 0


def main(a: list) -> int:
    if a == ["--selftest"]:
        return selftest()
    if a[:1] == ["list"]:
        print("\n".join(f"{j.name:12} {len(load(j)['messages'])} messages, arms: {', '.join(load(j)['arms'])}"
                        for j in sorted(JOBS.iterdir()) if (j / "job.toml").is_file()))
        return 0
    if a[:1] == ["new"] and len(a) == 2:
        job = new(a[1])
        print(f"made {job}: fill in job.toml and check.py, the answer in ref/ (as .txt), then\n"
              f"  python3 -B workshop/bench/jobGHM.py proof {a[1]}\n  python3 -B workshop/bench/jobGHM.py run {a[1]}")
        return 0
    if a[:1] == ["from"] and len(a) in (3, 5):
        job = replay(Path(a[1]), a[2], int(dict(zip(a[3::2], a[4::2])).get("--first", 12)))
        print(f"made {job} from {a[1]}: read job.toml, cut what no longer fits, then proof and run")
        return 0
    if a[:1] == ["sweep"] and len(a) >= 3:
        opts = dict(zip(a[3::2], a[4::2]))
        names = opts.get("--only", ",".join(j.name for j in sorted(JOBS.iterdir()) if (j / "job.toml").is_file()
                                            and not load(j).get("pause_after"))).split(",")
        print(sweep(a[1], json.loads(a[2]), [JOBS / n for n in names], int(opts.get("--runs", 3)),
                    int(opts.get("--jobs", 3)), opts.get("--model", "haiku")))
        return 0
    if a[:1] == ["proof"] and len(a) == 2:
        return proof(Path(a[1]) if Path(a[1]).is_dir() else JOBS / a[1])
    if len(a) < 2 or a[0] not in ("run", "score"):
        print(__doc__)
        return 1
    job = Path(a[1]) if Path(a[1]).is_dir() else JOBS / a[1]
    opts = dict(zip(a[2::2], a[3::2]))
    if a[0] == "score":
        print(score(job) + ("\n\n" + why(job) if "--why" in a else ""))
        return 0
    arms = opts.get("--arms", ",".join(load(job)["arms"])).split(",")
    refuse_ignored({arm: load(job)["arms"][arm] for arm in arms})
    n, model = int(opts.get("--runs", 3)), opts.get("--model", "haiku")
    if "--again" in a:      # a run with a row is skipped (so a restarted race goes on); --again races these arms anew
        print(f"old rows kept in {again(job, arms)}")
    with cf.ThreadPoolExecutor(int(opts.get("--jobs", 4))) as ex:
        for r in ex.map(lambda x: one(job, x[0], x[1], model), [(arm, i) for i in range(n) for arm in arms]):
            print(r["arm"], r["i"], r["grade"], f"${r['usd'] + r['child_usd']:.4f}", f"{r['secs']}s",
                  f"compactions {r['compactions']} sent back {r['sent_back']}", r["err"] or "", flush=True)
    print(score(job))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
