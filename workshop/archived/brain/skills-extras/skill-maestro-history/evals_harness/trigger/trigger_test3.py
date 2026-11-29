"""TRY 14, third harness (2026-10-25, skill-maestro v20.0.7): does the whisper UserPromptSubmit hook, whose note now
ends in "NEXT STEP: call the Skill tool with skill-maestro", change whether a fresh headless session reaches for the
Maestro? Test 13 (trigger_test2.py, a names-only SessionStart note) had moved nothing: 0/10 runs reached it.

Arms, both run with `--setting-sources project` (so the owner's live ~/.claude/settings.json, which now carries the
whisper hook, is NOT loaded) plus `--settings <copy>`:
  A: a copy of the live user settings with the whisper UserPromptSubmit entry removed  (every other hook kept)
  B: the same copy with the whisper entry replaced by whisper_hook.py, which runs the live whisper and appends what it
     said to a marker file (proof the hook fired, and the verdict + candidates it gave)
Smoke run 2026-10-25 21:10: with --setting-sources project a --settings SessionStart hook fired and the live whisper
did not appear in the transcript.

    python -I trigger_test3.py --probes trigger_probes3.tsv --n 10 --out trigger_results3.jsonl
                               [--arm AB] [--max-turns 2] [--timeout 240]
Per row: arm, prompt, exit, cost, turns, secs, hook_fired, whisper (the note), verdict, candidates, maestro (any
maestro.py command or a Skill call with skill-maestro), skill_maestro (that Skill call), skills (every Skill call),
whispered_called (a whispered candidate, or skill-maestro after a FULL note, was called), whisper_seen (the note's
NEXT STEP line is in the transcript), tools, result (first 240 chars of the session's answer).
"""
import argparse, json, re, subprocess, sys, tempfile, time
from collections import Counter
from pathlib import Path

MAESTRO = re.compile(r"maestro\.py\\?\"?\s+(score|triage|play|whisper|note|suggest)\b|\"skill\":\s*\"skill-maestro\"")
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


def transcript_for(cwd: Path) -> Path | None:
    d = project_dir(cwd)
    cands = list(d.glob("*.jsonl")) if d.exists() else []
    return max(cands, key=lambda f: f.stat().st_mtime) if cands else None


def reached(transcript: Path | None) -> dict:
    res = {"maestro": False, "skill_maestro": False, "skills": [], "tools": [], "tool_uses": 0, "whisper_seen": False}
    if transcript is None:
        return res
    for raw in transcript.open(encoding="utf-8", errors="replace"):
        if "NEXT STEP:" in raw or "WHISPER (" in raw:
            res["whisper_seen"] = True
        if '"tool_use"' not in raw:
            continue
        try:
            rec = json.loads(raw)
        except ValueError:
            continue
        for b in ((rec.get("message") or {}).get("content") or []):
            if isinstance(b, dict) and b.get("type") == "tool_use":
                res["tool_uses"] += 1
                res["tools"].append(b.get("name"))
                blob = json.dumps(b.get("input") or {})
                if MAESTRO.search(blob):
                    res["maestro"] = True
                if b.get("name") == "Skill":
                    sk = str((b.get("input") or {}).get("skill"))
                    res["skills"].append(sk)
                    if sk == "skill-maestro":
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
    ap.add_argument("--timeout", type=int, default=240)
    a = ap.parse_args()
    prompts = read_probes(Path(a.probes), a.n)
    out = Path(a.out)
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        marker = tmp / "hook_fired.txt"
        settings = {arm: settings_for(arm, tmp, marker) for arm in a.arm}
        for i, prompt in enumerate(prompts):           # interleave arms so drift in time hits both equally
            for arm in a.arm:
                cwd = tmp / f"run_{arm}_{i}"
                cwd.mkdir()
                before = marker_lines(marker)
                t0 = time.time()
                cmd = [CLAUDE, "-p", prompt, "--output-format", "json", "--max-turns", str(a.max_turns),
                       "--permission-mode", "plan", "--setting-sources", "project", "--settings", str(settings[arm])]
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
                tr = transcript_for(cwd)
                r = reached(tr)
                called = bool(set(cands) & set(r["skills"])) or (verdict == "FULL" and r["skill_maestro"])
                row = {"arm": arm, "i": i, "prompt": prompt[:200], "exit": rc, "why": why,
                       "cost_usd": j.get("total_cost_usd"), "turns": j.get("num_turns"),
                       "secs": round(time.time() - t0), "hook_fired": bool(new), "whisper": whisper,
                       "whisper_secs": float(m.group(1)) if m else None, "verdict": verdict, "candidates": cands,
                       "whispered_called": called, "transcript": str(tr) if tr else None, **r,
                       "result": str(j.get("result") or "")[:240], "err": (se or "")[-200:]}
                with out.open("a", encoding="utf-8") as fh:
                    fh.write(json.dumps(row) + "\n")
                print(f"{arm} {i} {verdict:5} maestro={row['maestro']} skills={row['skills'][:3]} "
                      f"tools={row['tools'][:4]} hook={row['hook_fired']} seen={row['whisper_seen']} "
                      f"turns={row['turns']} ${row['cost_usd']} {row['secs']}s {why}", flush=True)
    rows = [json.loads(x) for x in out.read_text(encoding="utf-8").splitlines() if x.strip()]
    for arm in sorted({r["arm"] for r in rows}):
        rs = [r for r in rows if r["arm"] == arm]
        cost = sum(r["cost_usd"] or 0 for r in rs)
        print(f"ARM {arm}: maestro reached {sum(r['maestro'] for r in rs)}/{len(rs)}; Skill(skill-maestro) "
              f"{sum(r['skill_maestro'] for r in rs)}; any Skill call {sum(bool(r['skills']) for r in rs)}; "
              f"whispered name called {sum(r['whispered_called'] for r in rs)}; hook fired "
              f"{sum(r['hook_fired'] for r in rs)}; note seen {sum(r['whisper_seen'] for r in rs)}; verdicts "
              f"{dict(Counter(r['verdict'] for r in rs if r['verdict']))}; timeouts {sum(r['why'] == 'timeout' for r in rs)}; "
              f"cost ${cost:.2f}; mean {sum(r['secs'] for r in rs) / len(rs):.0f}s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
