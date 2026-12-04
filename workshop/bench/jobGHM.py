"""jobGHM - race setups on one real job, the way a chat runs it, and say which costs less and still gets it right.

    python <GithubMaster>/workshop/bench/jobGHM.py run <job folder> [--arms a,b] [--runs 3] [--jobs 4] [--model haiku]
    python <GithubMaster>/workshop/bench/jobGHM.py score <job folder>
    python <GithubMaster>/workshop/bench/jobGHM.py list
    python <GithubMaster>/workshop/bench/jobGHM.py --selftest

A job is a folder (workshop/bench/jobs/<name>/) with job.toml and a grader:

    messages = ["first message", "second message"]      # sent one at a time, each after the last one's answer
    grader = "hidden.py"                                 # run as: python hidden.py <worktree>; last line PASSED n/m
    [arms.asis]                                          # the setup as GithubMaster has it (always the first arm)
    [arms.nogate]
    drop = ["Stop:check_gate"]                           # hooks taken out: Event or Event:word in the command
    [arms.small]
    settings = {autoCompactWindow = 60000}               # passed with --settings (wins over the repo's)
    env = {GHM_HANDOFF_WAIT = "5"}                       # extra environment
    append = "one more rule"                             # --append-system-prompt
    flags = ["--effort", "low"]                          # any other flags
    [arms.leanp]
    leanp = "edit"                                       # leanp's own session (bash, read or edit), no repo settings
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
sys.path.insert(0, str(ROOT / "loadout/kits/run/run.lean"))
import leanp  # noqa: E402

ENV = {"GHM_HANDOFF_WAIT": "5"}        # idle_handoff's --wait would hold a headless run for 50 minutes


def load(job: Path) -> dict:
    spec = tomllib.loads((job / "job.toml").read_text(encoding="utf-8"))
    assert spec.get("messages") and spec.get("grader") and spec.get("arms"), f"{job}: needs messages, grader, arms"
    return spec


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


def drop(top: Path, rule: str) -> None:
    """Take hooks out of the clone's settings.json (the main checkout's: a worktree runs those)."""
    event, _, word = rule.partition(":")
    f = top / ".claude" / "settings.json"
    s = json.loads(f.read_text(encoding="utf-8"))
    groups = s.get("hooks", {}).get(event, [])
    s.setdefault("hooks", {})[event] = [] if not word else [
        g for g in ({**g, "hooks": [h for h in g["hooks"] if word not in h.get("command", "")]} for g in groups) if g["hooks"]]
    f.write_text(json.dumps(s, indent=2), encoding="utf-8")


def command(arm: dict, wt: Path, model: str) -> list:
    if arm.get("leanp"):
        return leanp.stream_command(wt, model, arm["leanp"], arm.get("stack", "e"))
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
    p.stdin.close()
    try:
        p.wait(timeout=600)
    except subprocess.TimeoutExpired:
        p.kill()
    return turns, err, compactions, sid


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
    top = Path(tempfile.mkdtemp(prefix=f"job-{job.name}-{name}-{i}-"))
    wt = clone(top / "repo")
    for rule in arm.get("drop", []):
        drop(top / "repo", rule)
    ledger = top / "leanp.jsonl"
    env = {**os.environ, **ENV, **arm.get("env", {}), "LEANP_LOG": str(ledger)}
    cmd, msgs, t0 = command(arm, wt, model), spec["messages"], time.time()
    cut = spec.get("pause_after") or len(msgs)
    asked = []
    first = msgs[:cut] + ([lambda sid: asked.append(handoff_ask(wt, sid)) or asked[0]]
                          if cut < len(msgs) and arm.get("after_pause") == "handoff" else [])
    turns, err, compactions, sid = chat(cmd, wt, env, first)
    carried, note = 0.0, asked[0].split(" at ", 1)[1].split(", before", 1)[0] if asked else None
    if cut < len(msgs) and not err:
        carried = (turns[-1]["usd"] or 0) if turns else 0
        time.sleep(float(spec.get("pause_minutes", 65)) * 60)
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
    sent_back = transcript(sid).read_text(errors="replace").count("CHECK FAILED") if transcript(sid) else 0
    graded = subprocess.run([sys.executable, str(job / spec["grader"]), str(wt)], capture_output=True, text=True,
                            env={k: v for k, v in os.environ.items() if k != "GHM_GATE"}).stdout.strip()
    child = sum(json.loads(x).get("usd") or 0 for x in ledger.read_text().splitlines()) if ledger.is_file() else 0
    row = {"job": job.name, "arm": name, "i": i, "model": model,
           "usd": carried + ((turns[-1]["usd"] or 0) if turns else 0), "note": note,
           "child_usd": child, "secs": round(time.time() - t0), "grade": (graded.splitlines() or ["?"])[-1],
           "detail": graded[-800:], "turns": turns, "err": err, "compactions": compactions, "sent_back": sent_back,
           "sid": sid}
    out.write_text(json.dumps(row), encoding="utf-8")
    shutil.rmtree(top, ignore_errors=True)
    return row


def passed(grade: str) -> bool:
    try:
        a, b = grade.split()[-1].split("/")
        return grade.startswith("PASSED") and a == b
    except ValueError:
        return False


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
    lines = [f"| arm | runs | right | median $ | v {names[0]} (paired) | minutes | compactions | sent back |",
             "|---|---|---|---|---|---|---|---|"]
    for a in names:
        rs = list(got[a].values())
        pair = [cost(got[a][i]) / cost(base[i]) - 1 for i in got[a] if i in base and cost(base[i])]
        lines.append(f"| {a} | {len(rs)} | {sum(passed(r['grade']) for r in rs)}/{len(rs)} | "
                     f"{st.median(cost(r) for r in rs):.4f} | {'' if a == names[0] else f'{st.median(pair):+.0%}' if pair else '?'} | "
                     f"{st.median(r['secs'] for r in rs) / 60:.1f} | {sum(r['compactions'] for r in rs)} | "
                     f"{sum(r['sent_back'] for r in rs)} |")
    return "\n".join(lines)


def selftest() -> int:
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        job = t / "jobs" / "toy"
        job.mkdir(parents=True)
        (job / "job.toml").write_text('messages = ["a"]\ngrader = "g.py"\n[arms.asis]\n[arms.nogate]\n'
                                      'drop = ["Stop:check_gate"]\n[arms.lp]\nleanp = "edit"\n')
        spec = load(job)
        assert list(spec["arms"]) == ["asis", "nogate", "lp"]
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
        rows = t / "rows"
        rows.mkdir()
        for arm, i, usd, g in (("asis", 0, 0.02, "PASSED 2/2"), ("asis", 1, 0.04, "PASSED 2/2"),
                               ("nogate", 0, 0.01, "PASSED 1/2"), ("nogate", 1, 0.03, "PASSED 2/2")):
            (rows / f"{arm}.{i}.json").write_text(json.dumps({"arm": arm, "i": i, "usd": usd, "child_usd": 0, "secs": 60,
                                                              "grade": g, "compactions": 0, "sent_back": 1}))
        table = score(job, rows)
        assert "| nogate | 2 | 1/2 | 0.0200 | -38% | 1.0 | 0 | 2 |" in table, table
        assert passed("PASSED 12/12") and not passed("PASSED 11/12") and not passed("?")
    print("selftest ok")
    return 0


def main(a: list) -> int:
    if a == ["--selftest"]:
        return selftest()
    if a[:1] == ["list"]:
        print("\n".join(f"{j.name:12} {len(load(j)['messages'])} messages, arms: {', '.join(load(j)['arms'])}"
                        for j in sorted(JOBS.iterdir()) if (j / "job.toml").is_file()))
        return 0
    if len(a) < 2 or a[0] not in ("run", "score"):
        print(__doc__)
        return 1
    job = Path(a[1]) if Path(a[1]).is_dir() else JOBS / a[1]
    opts = dict(zip(a[2::2], a[3::2]))
    if a[0] == "score":
        print(score(job))
        return 0
    arms = opts.get("--arms", ",".join(load(job)["arms"])).split(",")
    n, model = int(opts.get("--runs", 3)), opts.get("--model", "haiku")
    with cf.ThreadPoolExecutor(int(opts.get("--jobs", 4))) as ex:
        for r in ex.map(lambda x: one(job, x[0], x[1], model), [(arm, i) for i in range(n) for arm in arms]):
            print(r["arm"], r["i"], r["grade"], f"${r['usd'] + r['child_usd']:.4f}", f"{r['secs']}s",
                  f"compactions {r['compactions']} sent back {r['sent_back']}", r["err"] or "", flush=True)
    print(score(job))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
