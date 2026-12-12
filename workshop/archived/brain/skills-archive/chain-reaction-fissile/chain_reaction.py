"""chain-reaction-fissile: one planted fault, a moderated cascade of checks, and its multiplication factor k.

spec.json:
  {"seed": ["unit_core"],
   "checks": {"unit_core": {"cmd": "python -m pytest tests/test_core.py -q", "triggers": ["integration", "golden"]},
              "integration": {"cmd": "...", "triggers": ["e2e"]}, ...}}

Generation 0 runs the seed checks. Every check that FAILS (exit != 0) is a fission: its triggers are queued
for the next generation. A check runs at most once. Control rods: --max-runs, --max-gen, --max-children.
Reports per generation: run, failed, passed (DARK - the fault did not reach them); k = all failures after gen 0 / all failures that could trigger (ratio of sums);
SUBCRITICAL (cascade dies, k < 0.9), CRITICAL (0.9-1.1), SUPERCRITICAL (> 1.1), CAPPED if a rod stopped it,
DUD if the seed checks did not fail at all (the planted fault was not detected).

python chain_reaction.py spec.json [--max-runs 30] [--max-gen 6] [--max-children 4] [--timeout 600]
python chain_reaction.py spec.json --simulate-fail a,b,c      (no commands run; names listed fail)
python chain_reaction.py --selftest
"""
import argparse, json, subprocess, sys
from pathlib import Path


def react(checks, seed, runner, max_runs=30, max_gen=6, max_children=4):
    done, gens, capped = {}, [], None
    frontier = list(dict.fromkeys(seed))
    g = 0
    while frontier:
        if g >= max_gen:
            capped = f"max-gen {max_gen}"
            break
        gen = {"gen": g, "run": [], "failed": [], "dark": []}
        nxt = []
        for c in frontier:
            if c in done:
                continue
            if len(done) >= max_runs:
                capped = f"max-runs {max_runs}"
                break
            passed = runner(c)
            done[c] = passed
            gen["run"].append(c)
            if passed:
                gen["dark"].append(c)
            else:
                gen["failed"].append(c)
                kids = [k for k in checks.get(c, {}).get("triggers", []) if k not in done and k in checks]
                if len(kids) > max_children:
                    capped = capped or f"max-children {max_children} at {c}"
                nxt.extend(kids[:max_children])
        gens.append(gen)
        if capped and capped.startswith("max-runs"):
            break
        frontier = list(dict.fromkeys(nxt))
        g += 1
    ks = [len(gens[i + 1]["failed"]) / len(gens[i]["failed"]) for i in range(len(gens) - 1) if gens[i]["failed"]]
    parents = sum(len(gens[i]["failed"]) for i in range(len(gens) - 1))
    k = sum(len(gens[i + 1]["failed"]) for i in range(len(gens) - 1)) / parents if parents else 0.0   # ratio of sums
    if not gens or not gens[0]["failed"]:
        verdict = "DUD"
    else:
        verdict = "SUBCRITICAL" if k < 0.9 else "CRITICAL" if k <= 1.1 else "SUPERCRITICAL"
    unknown = sorted({t for c in checks.values() for t in c.get("triggers", [])} - set(checks))
    return {"generations": gens, "k_per_gen": [round(x, 3) for x in ks], "k_mean": round(k, 3),
            "verdict": verdict + (f" CAPPED ({capped})" if capped else ""), "unknown_triggers": unknown,
            "never_reached": sorted(set(checks) - set(done))}


def shell_runner(checks, timeout):
    def run(name):
        try:
            return subprocess.run(checks[name]["cmd"], shell=True, timeout=timeout,
                                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0
        except (subprocess.TimeoutExpired, KeyError):
            return False
    return run


def render(r):
    out = []
    for g in r["generations"]:
        out.append(f"gen {g['gen']}: run {len(g['run'])} failed {len(g['failed'])} {g['failed']} dark {g['dark']}")
    out.append(f"k per generation {r['k_per_gen']} overall k {r['k_mean']}; VERDICT {r['verdict']}")
    if r["never_reached"]:
        out.append(f"never reached: {r['never_reached']}")
    if r["unknown_triggers"]:
        out.append(f"triggers with no check defined: {r['unknown_triggers']}")
    return "\n".join(out)


def _selftest():
    ok = True

    def check(name, cond):
        nonlocal ok
        ok &= bool(cond)
        print(("PASS " if cond else "FAIL ") + name)

    tree = {"s": {"triggers": ["a", "b"]}, "a": {"triggers": ["c", "d"]}, "b": {"triggers": ["e", "f"]},
            "c": {"triggers": []}, "d": {"triggers": []}, "e": {"triggers": []}, "f": {"triggers": ["ghost"]}}
    allfail = lambda c: False
    r = react(tree, ["s"], allfail)
    check("binary tree of failures: k = 2 then 2", r["k_per_gen"] == [2.0, 2.0] and r["verdict"] == "SUPERCRITICAL")
    check("undefined trigger is reported", r["unknown_triggers"] == ["ghost"])
    r = react(tree, ["s"], lambda c: c not in {"s", "a"})
    check("only s and a fail: dies out SUBCRITICAL", r["verdict"] == "SUBCRITICAL" and r["generations"][-1]["failed"] == [])
    check("passing children are DARK", set(r["generations"][1]["dark"]) == {"b"})
    check("seed passes -> DUD", react(tree, ["s"], lambda c: True)["verdict"] == "DUD")
    r = react(tree, ["s"], allfail, max_runs=3)
    check("max-runs rod caps the cascade", "CAPPED (max-runs 3)" in r["verdict"] and sum(len(g["run"]) for g in r["generations"]) == 3)
    r = react(tree, ["s"], allfail, max_children=1)
    check("max-children rod trims fan-out", "max-children" in r["verdict"] and r["k_per_gen"] == [1.0, 1.0])
    loop = {"x": {"triggers": ["y"]}, "y": {"triggers": ["x"]}}
    r = react(loop, ["x"], allfail)
    check("a trigger loop runs each check once", sum(len(g["run"]) for g in r["generations"]) == 2)
    sh = shell_runner({"ok": {"cmd": "exit 0"}, "bad": {"cmd": "exit 3"}}, 30)
    check("shell runner reads exit codes", sh("ok") is True and sh("bad") is False and sh("missing") is False)
    return ok


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("spec", nargs="?")
    ap.add_argument("--max-runs", type=int, default=30)
    ap.add_argument("--max-gen", type=int, default=6)
    ap.add_argument("--max-children", type=int, default=4)
    ap.add_argument("--timeout", type=float, default=600)
    ap.add_argument("--simulate-fail")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return 0 if _selftest() else 1
    if not a.spec:
        ap.error("spec.json is required")
    spec = json.loads(Path(a.spec).read_text(encoding="utf-8"))
    checks = spec["checks"]
    if a.simulate_fail is not None:
        fails = {x.strip() for x in a.simulate_fail.split(",") if x.strip()}
        runner = lambda c: c not in fails
    else:
        runner = shell_runner(checks, a.timeout)
    r = react(checks, spec["seed"], runner, a.max_runs, a.max_gen, a.max_children)
    print(json.dumps(r, indent=1) if a.json else render(r))
    return 0


if __name__ == "__main__":
    sys.exit(main())
