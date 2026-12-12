"""The harvester: the loop that revived the soup on 2026-11-05, made into a tool the soup can run on its own skills.

  python harvest.py next K          kept candidates never run whose subject exists here, best scored first
  python harvest.py run NAME...     run each skill's first command on its real subject; one row per run in harvest_runs.jsonl
  python harvest.py report          per skill: runs, last exit, whether the output changed since the run before
  python harvest.py selfcheck       the harvester run on its own newborn skills, and on this file's own run ledger

A run earns a verdict by what it printed, never by a reading. Every row carries a clock (at, UTC) and a run id, the field
GT538 found missing from the soup's own ledger. No model is called. Nothing but harvest_runs.jsonl is written.
Commands written for PowerShell (ConvertFrom-Json, Select-String) are recorded as SKIPPED, not run.
"""
import hashlib, json, os, pathlib, re, subprocess, sys, time

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
LIB = ROOT / "skill-library"
LEDGER = HERE / "ledger.jsonl"
RUNS = HERE / "harvest_runs.jsonl"
PS = re.compile(r"\|\s*ConvertFrom-Json|Select-String\s+-|Get-Content\s+[^|]|\$_\.", re.I)  # cmdlet use, not a mention
CMD = re.compile(r"`([^`]+)`")


def jl(p):
    return [json.loads(x) for x in p.read_text(encoding="utf8").splitlines() if x.strip()] if p.exists() else []


def kept():
    seen, out = set(), []
    for r in jl(LEDGER):
        if r.get("fate") == "kept" and r.get("name") and r["name"] not in seen:
            seen.add(r["name"]); out.append(r)
    return out


def subject(r):
    o = (r.get("object") or "").replace("C:\\Autotrade\\", "").replace("\\", "/")
    return o if o and (ROOT / o).exists() else ""


def first_command(name):
    p = LIB / name / "SKILL.md"
    if not p.is_file():
        return None, "no SKILL.md"
    text = p.read_text(encoding="utf8", errors="replace")
    steps = re.search(r"^1\. .*?(?=\n\n(?:Born from|Status|Run on|20\d\d-)|\Z)", text, re.S | re.M)
    for m in CMD.finditer(steps.group(0) if steps else ""):
        if True:
            c = m.group(1)
            if " " not in c:
                continue
            if PS.search(c) or c.startswith("python -c") and "ConvertFrom" in c:
                return c, "SKIPPED powershell"
            return c.replace("python -c", "python3 -c").replace("python -I -c", "python3 -I -c").replace("python -X utf8 -c", "python3 -X utf8 -c"), ""
    return None, "no command in steps"


def run_one(name, run_id):
    cmd, why = first_command(name)
    row = dict(name=name, run=run_id, at=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), cmd=cmd)
    if why:
        row.update(status=why, exit=None, out="")
    else:
        try:
            p = subprocess.run(["bash", "-c", cmd], cwd=ROOT, capture_output=True, text=True, timeout=180)
            out = (p.stdout or "")[:4000]
            row.update(exit=p.returncode, out=out, err=(p.stderr or "")[-600:], status="RAN" if p.returncode == 0 else "FAILED")
        except subprocess.TimeoutExpired:
            row.update(exit=None, out="", err="timeout 180 s", status="TIMEOUT")
    prev = [r for r in jl(RUNS) if r["name"] == name and r.get("status") == "RAN"]
    row["out_sha"] = hashlib.sha256((row.get("out") or "").encode()).hexdigest()[:12]
    row["changed"] = bool(prev) and prev[-1].get("out_sha") != row["out_sha"]
    row["empty"] = row.get("status") == "RAN" and not (row.get("out") or "").strip()
    with RUNS.open("a", encoding="utf8", newline="\n") as f:
        f.write(json.dumps(row) + "\n")
    return row


def cmd_next(k):
    import platform
    ab = HERE / "absent.json"
    skip = (json.loads(ab.read_text(encoding="utf8")) if ab.exists() else {}).get(platform.node(), {})
    done = {r["name"] for r in jl(RUNS)} | set(skip)
    rows = [r for r in kept() if r["name"] not in done and subject(r) and (LIB / r["name"] / "SKILL.md").is_file()]
    rows.sort(key=lambda r: -(r.get("fas", 0) + r.get("use", 0)))
    for r in rows[:k]:
        print(f"{r.get('fas', 0) + r.get('use', 0):>2}  {r['name']:<42} {subject(r)}")
    print(f"{len(rows)} runnable and never run; {len(done)} run before")


def cmd_run(names):
    run_id = time.strftime("%Y%m%d-%H%M%S")
    for n in names:
        r = run_one(n, run_id)
        head = (r.get("out") or "").strip().splitlines()
        print(f"=== {n}: {r['status']}" + (" (changed since last run)" if r["changed"] else "") + (" EMPTY" if r["empty"] else ""))
        for line in head[:6]:
            print("   ", line[:200])
        if r.get("err") and r["status"] != "RAN":
            print("    err:", r["err"].strip().splitlines()[-1][:200] if r["err"].strip() else "")


def cmd_report():
    by = {}
    for r in jl(RUNS):
        by.setdefault(r["name"], []).append(r)
    for n, rs in sorted(by.items()):
        last = rs[-1]
        print(f"{n:<42} runs {len(rs):>2}  last {last['status']:<18} changed {sum(bool(x.get('changed')) for x in rs)}  empty {sum(bool(x.get('empty')) for x in rs)}")
    print(f"{len(by)} skills, {sum(len(v) for v in by.values())} runs")


def cmd_selfcheck():
    born = [r["id"] for r in jl(HERE / "living_verdicts.jsonl") if r.get("kind") == "new" and r.get("verdict") == "KEEP"]
    cmd_run(born)
    rows = jl(RUNS)
    clock = all("at" in r and "run" in r for r in rows)
    print(f"harvest_runs.jsonl: {len(rows)} rows, every row has a clock and a run id: {clock}")


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a or a[0] == "next":
        cmd_next(int(a[1]) if len(a) > 1 else 20)
    elif a[0] == "run":
        cmd_run(a[1:])
    elif a[0] == "report":
        cmd_report()
    elif a[0] == "selfcheck":
        cmd_selfcheck()
    else:
        print(__doc__)
