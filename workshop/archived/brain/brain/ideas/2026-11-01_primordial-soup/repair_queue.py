"""Repair loop: harvester failures feed back into what the harvester offers next.

  python repair_queue.py        reads harvest_runs.jsonl; writes absent.json (skills whose subject is missing on this machine, so
                                harvest.py next stops offering them here) and prints the skills with no runnable command, with the
                                first step a living writer would give one to
"""
import json, pathlib, platform, re

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
RUNS, ABSENT = HERE / "harvest_runs.jsonl", HERE / "absent.json"


def jl(p):
    return [json.loads(x) for x in p.read_text(encoding="utf8").splitlines() if x.strip()] if p.exists() else []


def main():
    host = platform.node()
    old = json.loads(ABSENT.read_text(encoding="utf8")) if ABSENT.exists() else {}
    absent = dict(old)
    nocmd = {}
    for r in jl(RUNS):
        err = r.get("err") or ""
        if r.get("status") == "FAILED" and ("No such file" in err or "FileNotFoundError" in err or "cannot access" in err):
            absent.setdefault(host, {})[r["name"]] = re.sub(r".*(No such file or directory: |cannot access ')", "", err.strip().splitlines()[-1])[:120]
        if r.get("status") == "no command in steps":
            nocmd[r["name"]] = True
    ABSENT.write_text(json.dumps(absent, indent=1, sort_keys=True), encoding="utf8", newline="\n")
    print(f"absent.json: {len(absent.get(host, {}))} skills whose subject is missing on {host}")
    for n in sorted(nocmd):
        p = ROOT / "skill-library" / n / "SKILL.md"
        step = next((l for l in p.read_text(encoding="utf8", errors="replace").splitlines() if l.startswith("1. ")), "") if p.exists() else ""
        print(f"NO COMMAND  {n}: {step[:150]}")
    print(f"{len(nocmd)} skills need a command before the harvester can test them")


if __name__ == "__main__":
    main()
