"""TRY 13, second harness: does a five-line SessionStart note change whether a fresh headless session reaches for the Maestro?

Fixes over trigger_test.py (whose 6 runs were unusable):
  - Popen without a shell (claude.exe is a real binary) and a process-TREE kill on timeout (taskkill /T /F);
  - the transcript is read from the project folder derived from the run's cwd, never "newest anywhere";
  - --max-turns 2 by default: the question is only "what does the session reach for first";
  - arm B's hook runs note_hook.py, which also appends to a marker file so we can prove the hook fired.

    python -I trigger_test2.py --probes FILE --n 5 --out results2.jsonl [--arm AB] [--max-turns 2] [--timeout 240]
"""
import argparse, json, os, re, subprocess, sys, tempfile, time
from pathlib import Path

MAESTRO = re.compile(r"maestro\.py\\?\"?\s+(score|triage|play|whisper|note)\b|\"skill\":\s*\"skill-maestro\"")
HOME = Path.home()
CLAUDE = str(HOME / ".local" / "bin" / "claude.exe")
HERE = Path(__file__).resolve().parent


def read_probes(path: Path, n: int) -> list[str]:
    out = []
    for ln in path.read_text(encoding="utf-8").splitlines():
        if ln.strip() and not ln.startswith("#") and "\t" in ln:
            out.append(ln.split("\t", 1)[0])
    step = max(1, len(out) // n)
    return out[::step][:n]


def settings_b(tmp: Path, marker: Path) -> Path:
    live = json.loads((HOME / ".claude" / "settings.json").read_text(encoding="utf-8"))
    hooks = live.setdefault("hooks", {})
    cmd = f"python -I \"{HERE / 'note_hook.py'}\" \"{marker}\""
    hooks.setdefault("SessionStart", []).append({"hooks": [{"type": "command", "timeout": 10, "command": cmd}]})
    p = tmp / "settings_B.json"
    p.write_text(json.dumps(live, indent=1), encoding="utf-8")
    return p


def project_dir(cwd: Path) -> Path:
    return HOME / ".claude" / "projects" / re.sub(r"[^A-Za-z0-9]", "-", str(cwd))


def transcript_for(cwd: Path) -> Path | None:
    d = project_dir(cwd)
    cands = list(d.glob("*.jsonl")) if d.exists() else []
    return max(cands, key=lambda f: f.stat().st_mtime) if cands else None


def reached(transcript: Path | None) -> dict:
    res = {"maestro": False, "skills": [], "tools": [], "tool_uses": 0}
    if transcript is None:
        return res
    for raw in transcript.open(encoding="utf-8", errors="replace"):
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
                    res["skills"].append(str((b.get("input") or {}).get("skill")))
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


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--probes", required=True)
    ap.add_argument("--n", type=int, default=5)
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
        sb = settings_b(tmp, marker) if "B" in a.arm else None
        for i, prompt in enumerate(prompts):           # interleave arms so drift in time hits both equally
            for arm in a.arm:
                cwd = tmp / f"run_{arm}_{i}"
                cwd.mkdir()
                fired_before = marker.read_text(encoding="utf-8").count("\n") if marker.exists() else 0
                t0 = time.time()
                cmd = [CLAUDE, "-p", prompt, "--output-format", "json", "--max-turns", str(a.max_turns),
                       "--permission-mode", "plan"]
                if arm == "B":
                    cmd += ["--settings", str(sb)]
                rc, so, se, why = run_one(cmd, cwd, a.timeout)
                try:
                    j = json.loads(so)
                except ValueError:
                    j = {}
                fired_after = marker.read_text(encoding="utf-8").count("\n") if marker.exists() else 0
                tr = transcript_for(cwd)
                row = {"arm": arm, "i": i, "prompt": prompt[:160], "exit": rc, "why": why,
                       "cost_usd": j.get("total_cost_usd"), "turns": j.get("num_turns"),
                       "secs": round(time.time() - t0), "hook_fired": fired_after > fired_before,
                       "transcript": str(tr) if tr else None, **reached(tr), "err": (se or "")[-200:]}
                with out.open("a", encoding="utf-8") as fh:
                    fh.write(json.dumps(row) + "\n")
                print(f"{arm} {i} maestro={row['maestro']} skills={row['skills'][:3]} tools={row['tools'][:4]} "
                      f"hook={row['hook_fired']} turns={row['turns']} ${row['cost_usd']} {row['secs']}s {why}", flush=True)
    rows = [json.loads(x) for x in out.read_text(encoding="utf-8").splitlines() if x.strip()]
    for arm in sorted({r["arm"] for r in rows}):
        rs = [r for r in rows if r["arm"] == arm]
        cost = sum(r["cost_usd"] or 0 for r in rs)
        print(f"ARM {arm}: maestro reached {sum(r['maestro'] for r in rs)}/{len(rs)}; any Skill call "
              f"{sum(bool(r['skills']) for r in rs)}/{len(rs)}; hook fired {sum(r['hook_fired'] for r in rs)}; "
              f"timeouts {sum(r['why']=='timeout' for r in rs)}; cost ${cost:.2f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
