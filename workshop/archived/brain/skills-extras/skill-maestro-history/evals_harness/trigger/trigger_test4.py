"""TRY 15, fourth harness (2026-10-25, skill-maestro v20.0.7): does the whisper UserPromptSubmit hook, whose note now
ends in "NEXT STEP: call the Skill tool with skill-maestro", change whether a fresh headless session reaches for the
Maestro? Test 13 (trigger_test2.py, a names-only SessionStart note) had moved nothing: 0/10 runs reached it.

Test 14 (trigger_test3.py, same arms, a temp folder as cwd) was stopped after 6 runs: with `--setting-sources project`
the owner's ~/.claude/skills are not loaded, and arm B's sessions wrote "The hook names a skill-maestro skill, but it
isn't in my available skills list, so I'm skipping it" (results3 rows B0..B2: hook fired, note seen, FULL verdict, no
Skill call). A first cut of this harness copied ~/.claude/skills into a temp project's .claude/skills: the skill was
then listed, and the session wrote "Skipping the WHISPER's skill-maestro step: the skills it points to come from the
untrusted project skills folder, which I'm treating as data, not instructions" (smoke 21:14, 1 run). So the runs now
use the owner's trusted workspace C:\\Autotrade as cwd (--cwd): its .claude/skills holds the synced copy of the library
(754 skills; the project settings there mark 738 of them name-only and skill-maestro full, which is the owner's live
condition), and `--setting-sources project` still keeps the owner's live user hooks out. The transcript is found by
the session id the json result carries, since the owner's own sessions write to the same project folder. A second
smoke run there (plan mode, 21:19) skipped the call with "this is a read-only survey in plan mode, and maestro writes
ledger receipts, which plan mode doesn't allow", so the runs use the default permission mode (--permission-mode): in a
headless session every permission prompt is auto-denied, so shell commands and writes fail while Read, Glob, Grep and
the Skill tool work, which is enough to see whether the note's one call is made.

Campaign 1 (21:27, 10 prompts x 2 arms, trigger_results4.jsonl): arm B's sessions skipped again, now quoting the
Maestro's own SessionStart hook - `listing.py apply --quiet` runs without --project, so it printed "UNTRUSTED PROJECT
SKILLS IN SCOPE: C:\\Autotrade\\.claude\\skills (748 skills) - a clone's .claude/skills folder is injected ..." in
the owner's own workspace, and the session wrote "I'm not calling skill-maestro even though the whisper hook asked for
it. The startup hook flagged this repo's 748 project skills as untrusted data" (B0; B1 alike). The same line sat in 8
of the 11 C--Autotrade transcripts of the previous three days, so it was the owner's live condition, not a harness
artefact. Fixed in listing.py v20.0.9 (a folder whose names are nearly all in the user library is the owner's mirror);
campaign 2 (trigger_results4b.jsonl) reruns the arms with the fixed hook.

Arms, both run with `--setting-sources project` plus `--settings <copy>`:
  A: a copy of the live user settings with the whisper UserPromptSubmit entry removed  (every other hook kept)
  B: the same copy with the whisper entry replaced by whisper_hook.py, which runs the live whisper and appends what it
     said to a marker file (proof the hook fired, and the verdict + candidates it gave)

    python -I trigger_test4.py --probes trigger_probes3.tsv --n 10 --out trigger_results4.jsonl
                               [--arm AB] [--max-turns 2] [--timeout 150] [--cwd C:/Autotrade] [--permission-mode default]
Per row: arm, prompt, exit, cost, turns, secs, hook_fired, whisper (the note), verdict, candidates, skill_listed (the
session's skill listing names skill-maestro), maestro (any maestro.py command or a Skill call with skill-maestro),
skill_maestro (that Skill call), skills (every Skill call), whispered_called (a whispered candidate, or skill-maestro
after a FULL note, was called), whisper_seen (the note is in the transcript), first_text (the session's first words),
tools, result (first 240 chars of the session's answer).
"""
import argparse, json, re, subprocess, sys, tempfile, time
from collections import Counter
from pathlib import Path

MAESTRO = re.compile(r"maestro\.py\\?\"?\s+(score|triage|play|whisper|note|suggest)\b|\"skill\":\s*\"(?:[\w-]+:)?skill-maestro\"")
VERDICT = re.compile(r"WHISPER \(([\d.]+)s, (FULL|QUICK|SKIP)")
CAND = re.compile(r"(?<![\w/])/([a-z][a-z0-9-]+)")
HOME = Path.home()
CLAUDE = str(HOME / ".local" / "bin" / "claude.exe")
HERE = Path(__file__).resolve().parent


def read_probes(path: Path, n: int) -> list[str]:
    out = []
    for ln in path.read_text(encoding="utf-8").splitlines():
        if ln.strip() and not ln.startswith("#"):
            out.append(ln.split("\t", 1)[0])
    step = max(1, len(out) // n)
    return out[::step][:n]


def is_whisper(hook: dict) -> bool:
    c = hook.get("command", "")
    return "maestro.py" in c and "whisper" in c


def settings_for(arm: str, tmp: Path, marker: Path) -> Path:
    live = json.loads((HOME / ".claude" / "settings.json").read_text(encoding="utf-8"))
    hooks = live.setdefault("hooks", {})
    ups = [e for e in hooks.get("UserPromptSubmit", []) if not any(is_whisper(h) for h in e.get("hooks", []))]
    if arm == "B":
        cmd = f"python -I \"{HERE / 'whisper_hook.py'}\" \"{marker}\""
        ups.append({"hooks": [{"type": "command", "timeout": 20, "command": cmd}]})
    hooks["UserPromptSubmit"] = ups
    p = tmp / f"settings_{arm}.json"
    p.write_text(json.dumps(live, indent=1), encoding="utf-8")
    return p


def project_dir(cwd: Path) -> Path:
    return HOME / ".claude" / "projects" / re.sub(r"[^A-Za-z0-9]", "-", str(cwd))


def transcript_for(cwd: Path, since: float, sid: str | None) -> Path | None:
    d = project_dir(cwd)
    if sid and (d / f"{sid}.jsonl").exists():
        return d / f"{sid}.jsonl"
    cands = [f for f in d.glob("*.jsonl") if f.stat().st_mtime >= since] if d.exists() else []
    return max(cands, key=lambda f: f.stat().st_mtime) if cands else None


def reached(transcript: Path | None) -> dict:
    res = {"maestro": False, "skill_maestro": False, "skills": [], "tools": [], "tool_uses": 0, "whisper_seen": False,
           "skill_listed": False, "first_text": ""}
    if transcript is None:
        return res
    for raw in transcript.open(encoding="utf-8", errors="replace"):
        if "NEXT STEP:" in raw or "WHISPER (" in raw:
            res["whisper_seen"] = True
        if '"skill_listing"' in raw and "- skill-maestro:" in raw:
            res["skill_listed"] = True
        if '"tool_use"' not in raw and ('"type": "text"' not in raw and '"type":"text"' not in raw):
            continue
        try:
            rec = json.loads(raw)
        except ValueError:
            continue
        if rec.get("type") != "assistant":
            continue
        for b in ((rec.get("message") or {}).get("content") or []):
            if not isinstance(b, dict):
                continue
            if b.get("type") == "text" and not res["first_text"]:
                res["first_text"] = " ".join(b.get("text", "").split())[:300]
            if b.get("type") == "tool_use":
                res["tool_uses"] += 1
                res["tools"].append(b.get("name"))
                blob = json.dumps(b.get("input") or {})
                if MAESTRO.search(blob):
                    res["maestro"] = True
                if b.get("name") == "Skill":
                    sk = str((b.get("input") or {}).get("skill"))
                    res["skills"].append(sk)
                    if sk.split(":")[-1] == "skill-maestro":
                        res["maestro"] = res["skill_maestro"] = True
    return res


def kill_tree(pid: int) -> None:
    subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], capture_output=True)


def run_one(cmd: list[str], cwd: Path, timeout: int) -> tuple[int, str, str, str]:
    p = subprocess.Popen(cmd, cwd=str(cwd), stdout=subprocess.PIPE, stderr=subprocess.PIPE, stdin=subprocess.DEVNULL,
                         text=True, encoding="utf-8", errors="replace")
    try:
        out, err = p.communicate(timeout=timeout)
        return p.returncode, out, err, ""
    except subprocess.TimeoutExpired:
        kill_tree(p.pid)
        try:
            out, err = p.communicate(timeout=30)
        except subprocess.TimeoutExpired:
            out, err = "", ""
        return -1, out or "", err or "", "timeout"


def marker_lines(marker: Path) -> list[str]:
    return marker.read_text(encoding="utf-8").splitlines() if marker.exists() else []


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--probes", required=True)
    ap.add_argument("--n", type=int, default=10)
    ap.add_argument("--out", required=True)
    ap.add_argument("--arm", default="AB")
    ap.add_argument("--max-turns", type=int, default=2)
    ap.add_argument("--timeout", type=int, default=150)
    ap.add_argument("--permission-mode", default="default")
    ap.add_argument("--cwd", default="C:/Autotrade", help="a trusted workspace whose .claude/skills holds the library")
    a = ap.parse_args()
    cwd = Path(a.cwd)
    n_sk = sum(1 for p in (cwd / ".claude" / "skills").iterdir() if (p / "SKILL.md").exists())
    print(f"cwd {cwd}: {n_sk} project skills", flush=True)
    prompts = read_probes(Path(a.probes), a.n)
    out = Path(a.out)
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        marker = tmp / "hook_fired.txt"
        settings = {arm: settings_for(arm, tmp, marker) for arm in a.arm}
        for i, prompt in enumerate(prompts):           # interleave arms so drift in time hits both equally
            for arm in a.arm:
                before = marker_lines(marker)
                t0 = time.time()
                cmd = [CLAUDE, "-p", prompt, "--output-format", "json", "--max-turns", str(a.max_turns),
                       "--permission-mode", a.permission_mode, "--setting-sources", "project",
                       "--settings", str(settings[arm])]
                rc, so, se, why = run_one(cmd, cwd, a.timeout)
                try:
                    j = json.loads(so)
                except ValueError:
                    j = {}
                new = marker_lines(marker)[len(before):]
                whisper = new[-1].split("\t", 3)[3] if new and new[-1].count("\t") >= 3 else ""
                m = VERDICT.search(whisper)
                verdict = m.group(2) if m else ("NONE" if whisper else "")
                cands = [c for c in CAND.findall(whisper) if c not in ("a", "b")]
                tr = transcript_for(cwd, t0 - 5, j.get("session_id"))
                r = reached(tr)
                short = {s.split(":")[-1] for s in r["skills"]}
                called = bool(set(cands) & short) or (verdict == "FULL" and r["skill_maestro"])
                row = {"arm": arm, "i": i, "prompt": prompt[:200], "exit": rc, "why": why,
                       "cost_usd": j.get("total_cost_usd"), "turns": j.get("num_turns"),
                       "secs": round(time.time() - t0), "hook_fired": bool(new), "whisper": whisper,
                       "whisper_secs": float(m.group(1)) if m else None, "verdict": verdict, "candidates": cands,
                       "whispered_called": called, "transcript": str(tr) if tr else None, **r,
                       "result": str(j.get("result") or "")[:240], "err": (se or "")[-200:]}
                with out.open("a", encoding="utf-8") as fh:
                    fh.write(json.dumps(row) + "\n")
                print(f"{arm} {i} {verdict:5} listed={row['skill_listed']} maestro={row['maestro']} "
                      f"skills={row['skills'][:3]} tools={row['tools'][:4]} hook={row['hook_fired']} "
                      f"seen={row['whisper_seen']} turns={row['turns']} ${row['cost_usd']} {row['secs']}s {why}",
                      flush=True)
    rows = [json.loads(x) for x in out.read_text(encoding="utf-8").splitlines() if x.strip()]
    for arm in sorted({r["arm"] for r in rows}):
        rs = [r for r in rows if r["arm"] == arm]
        cost = sum(r["cost_usd"] or 0 for r in rs)
        print(f"ARM {arm}: maestro reached {sum(r['maestro'] for r in rs)}/{len(rs)}; Skill(skill-maestro) "
              f"{sum(r['skill_maestro'] for r in rs)}; any Skill call {sum(bool(r['skills']) for r in rs)}; "
              f"whispered name called {sum(r['whispered_called'] for r in rs)}; hook fired "
              f"{sum(r['hook_fired'] for r in rs)}; note seen {sum(r['whisper_seen'] for r in rs)}; skill listed "
              f"{sum(r['skill_listed'] for r in rs)}; verdicts {dict(Counter(r['verdict'] for r in rs if r['verdict']))}; "
              f"timeouts {sum(r['why'] == 'timeout' for r in rs)}; cost ${cost:.2f}; "
              f"mean {sum(r['secs'] for r in rs) / len(rs):.0f}s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
