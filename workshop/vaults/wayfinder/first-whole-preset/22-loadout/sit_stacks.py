"""Ticket 22-lean-max: the long task under dozens of stacks built on a base preset, no preset file per arm.

    python sit_stacks.py <arm> [<arm> ...] [--model haiku] [--runs N] [--par 3]
    python sit_stacks.py --list

An arm is a base preset (lean-max unless named) plus pieces (`add`, with installer options), minus pieces
(`drop`), plus env and settings, plus lines for the session's steps (`steps`, written to preset.md like a
preset's own). It is put into presetGHM's table under its own name and applied by the real apply(), so the bench's
exam() runs it like any preset: one usage.txt row a phase, graded by the sheet. `--par` runs that many arms at once.
Score with score_runs.py (billed $ and raw tokens a run).
"""
import hashlib
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = HERE.parents[4]
SHEET = HERE.parent / "long-task" / "long-cloud-exam.toml"
FORCE = "Use the {s} skill for every reply and every file you write: read its SKILL.md first, then follow it."
TERSE = "Replies: at most three short lines. Never restate the task, a plan or a file you read."
BATCH = "Every turn re-reads the whole context: put every independent command of a step in ONE Bash call (chain with ;)."
NOREAD = "Never print a whole file: rg -n the names you need, then read only those line ranges (sed -n a,bp)."

ARMS = {
    # the bases
    "x-lean-long": {"base": "lean-long"},
    "x-lean-max": {},
    "x-tools-only": {"base": "bare-tools"},
    # one piece more (stacking, no cross-pollination)
    **{f"x+{p}": {"add": [p]} for p in ["reads.once", "reads.outline", "reads.fence", "trim.diff", "trim.quiet",
                                         "trim.same", "trim.shell", "trim.checkline", "compact.indra",
                                         "packet.delta", "packet.handbrief", "budget.fresh", "memory.recipes"]},
    # skills (the repo's own languages), forced into use
    **{f"x+skill-{s}": {"add": [f"skills.lang --skill {s}"], "steps": [FORCE.format(s=s)]}
       for s in ["sutra", "braid", "longrun", "indra", "ops-lean", "receipt-cage"]},
    # levers (env) and steps
    "x+effort-low": {"env": {"CLAUDE_CODE_EFFORT_LEVEL": "low"}},
    "x+nothink": {"env": {"CLAUDE_CODE_DISABLE_THINKING": "1"}},
    "x+terse": {"steps": [TERSE]},
    "x+batch": {"steps": [BATCH]},
    "x+noread": {"steps": [NOREAD]},
    # pieces taken out (does the base carry dead weight?)
    "x-no-graphify": {"drop": ["graphify.base"]},
    "x-no-fractal": {"drop": ["fractal.base", "fractal.rules"]},
    "x-no-rtk": {"drop": ["rtk.base"]},
    "x-no-caveman": {"env_drop": ["CAVEMAN_DEFAULT_MODE"]},
    # cross-pollination: families stacked together
    "x+trim-all": {"add": ["trim.diff", "trim.quiet", "trim.same", "trim.shell", "trim.checkline"]},
    "x+reads-all": {"add": ["reads.once", "reads.outline", "reads.fence"]},
    "x+steps-all": {"steps": [TERSE, BATCH, NOREAD]},
    "x+think-off-low": {"env": {"CLAUDE_CODE_EFFORT_LEVEL": "low", "CLAUDE_CODE_DISABLE_THINKING": "1"}},
    "x+sutra-steps": {"add": ["skills.lang --skill sutra"], "steps": [FORCE.format(s="sutra"), TERSE, BATCH, NOREAD]},
    "x+sink": {"add": ["trim.diff", "trim.quiet", "trim.same", "trim.shell", "trim.checkline", "reads.once",
                       "reads.outline", "reads.fence", "compact.indra"], "steps": [TERSE, BATCH, NOREAD]},
    "x+sink-cold": {"add": ["trim.diff", "trim.quiet", "trim.same", "trim.shell", "trim.checkline", "reads.once",
                            "reads.outline", "reads.fence", "compact.indra"], "steps": [TERSE, BATCH, NOREAD],
                    "env": {"CLAUDE_CODE_EFFORT_LEVEL": "low", "CLAUDE_CODE_DISABLE_THINKING": "1"}},
    "x+bare-sink": {"base": "bare-tools", "add": ["rtk.base", "trim.pointer", "trim.diff", "trim.quiet",
                                                  "reads.once", "reads.outline"], "steps": [TERSE, BATCH, NOREAD]},
    # round 2 (start load is at its floor, ~7.4k: what is left is turns x context): shrink the context itself
    "x+pct50": {"env": {"CLAUDE_AUTOCOMPACT_PCT_OVERRIDE": "50"}},   # the window floors at 100k: compact at a share
    "x+pct30": {"env": {"CLAUDE_AUTOCOMPACT_PCT_OVERRIDE": "30"}},
    "x+ttl5m": {"env": {"CLAUDE_CODE_PROMPT_CACHE_TTL": "5m"}},
    "x+small-out": {"env": {"BASH_MAX_OUTPUT_LENGTH": "2000", "CLAUDE_CODE_FILE_READ_MAX_OUTPUT_TOKENS": "2000"}},
    "x+mega": {"add": ["trim.diff", "trim.quiet", "trim.same", "trim.shell", "trim.checkline", "reads.once",
                       "reads.outline", "reads.fence"], "steps": [TERSE, BATCH, NOREAD],
               "env": {"CLAUDE_AUTOCOMPACT_PCT_OVERRIDE": "50", "CLAUDE_CODE_PROMPT_CACHE_TTL": "5m",
                       "BASH_MAX_OUTPUT_LENGTH": "2000", "CLAUDE_CODE_FILE_READ_MAX_OUTPUT_TOKENS": "2000"}},
    # round 3 (2026-11-27): crosses of round 1's winners (memory.recipes, sink-cold, budget.fresh, reads.outline)
    "x+recipes-cold": {"add": ["memory.recipes", "trim.diff", "trim.quiet", "trim.same", "trim.shell", "trim.checkline",
                               "reads.once", "reads.outline", "reads.fence", "compact.indra"],
                       "steps": [TERSE, BATCH, NOREAD],
                       "env": {"CLAUDE_CODE_EFFORT_LEVEL": "low", "CLAUDE_CODE_DISABLE_THINKING": "1"}},
    "x+winners": {"add": ["memory.recipes", "budget.fresh", "reads.outline", "packet.delta", "trim.quiet"],
                  "env": {"CLAUDE_CODE_EFFORT_LEVEL": "low", "CLAUDE_CODE_DISABLE_THINKING": "1"}},
    "x+recipes-outline": {"add": ["memory.recipes", "reads.outline"]},
    "x+recipes-raw": {"add": ["memory.recipes", "reads.outline"], "env": {"CLAUDE_AUTOCOMPACT_PCT_OVERRIDE": "30"}},
    # round 4: x+winners plus sink-cold's pieces, minus the two pieces whose removal cost nothing (graphify, fractal)
    "x+ultimate": {"add": ["memory.recipes", "budget.fresh", "reads.outline", "packet.delta", "trim.quiet",
                           "trim.diff", "trim.same", "trim.shell", "trim.checkline", "reads.once", "reads.fence",
                           "compact.indra"], "drop": ["graphify.base", "fractal.base", "fractal.rules"],
                   "steps": [TERSE, BATCH, NOREAD],
                   "env": {"CLAUDE_CODE_EFFORT_LEVEL": "low", "CLAUDE_CODE_DISABLE_THINKING": "1"}},
}


def bare_tools():
    """No pieces, only lean-max's deny list: the tool cut alone."""
    p = json.loads((G / "loadout/presets/experiments/lean-max/lean-max.json").read_text(encoding="utf-8"))
    return {"name": "bare-tools", "for": "lean-max's tool deny list alone", "pieces": [], "env": {},
            "settings": {"permissions": p["settings"]["permissions"]}, "workflow": ["PRESET bare-tools"]}


def preset_for(name):
    sys.path.insert(0, str(G / "loadout/presets"))
    import presetGHM
    arm = ARMS[name]
    base = arm.get("base", "lean-max")
    p = json.loads(json.dumps(bare_tools() if base == "bare-tools" else presetGHM.presets()[base]))
    drop = set(arm.get("drop", []))
    p["pieces"] = [x for x in p["pieces"] if x.split()[0] not in drop] + [x for x in arm.get("add", []) if x not in p["pieces"]]
    p["env"] = {k: v for k, v in {**p.get("env", {}), **arm.get("env", {})}.items() if k not in arm.get("env_drop", [])}
    p["workflow"] = list(p.get("workflow", [])) + [f"{i}. {s}" for i, s in enumerate(arm.get("steps", []), 7)]
    p["name"] = name
    return presetGHM, p


class Tool:
    def apply(self, name, copy, without=()):
        presetGHM, p = preset_for(name)
        real = presetGHM.presets
        presetGHM.presets = lambda: {**real(), name: p}
        try:
            return presetGHM.apply(name, copy, without=without)
        finally:
            presetGHM.presets = real


PLAN_STOP = 0.5      # Max's seven-day plan share past which no new arm starts (the 2026-11-25 screen ran it to 100%)


def plan_used():
    """Live: the seven-day share one tiny haiku turn reports (~$0.003). 1.0 when it cannot tell (stop to be safe)."""
    try:
        out = subprocess.run(["claude", "-p", "Reply ok.", "--model", "haiku", "--output-format", "stream-json",
                              "--verbose", "--no-session-persistence"], cwd="/tmp", capture_output=True, text=True,
                             timeout=120).stdout
        for line in out.splitlines():
            e = json.loads(line) if line.startswith("{") else {}
            if e.get("type") == "rate_limit_event":
                return float(e["rate_limit_info"]["unifiedWindows"]["seven_day"]["utilization"])
    except Exception:
        pass
    return 1.0


def one(arm, model):
    if plan_used() >= PLAN_STOP:
        return f"{arm}: SKIPPED, plan {plan_used():.0%} used (stop at {PLAN_STOP:.0%})"
    code = (f"import sys; sys.path.insert(0, {str(HERE)!r}); sys.path.insert(0, {str(G / 'workshop/bench')!r});"
            f"import sit_stacks as s, benchGHM as b, tomllib;"
            f"b.preset_tool = s.Tool; b.pieces_sha = lambda n: s.sha(n);"
            f"sheet = tomllib.loads(open({str(SHEET)!r}).read()); sheet['_dir'] = {str(SHEET.parent)!r};"
            f"b.exam(b.G.parent, sheet, {model!r}, b.EXAMS, label='x-stacks ' + {SHEET.name!r}, arm={arm!r})")
    done = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=5400)
    last = [l for l in done.stdout.splitlines() if " right |" in l]
    return f"{arm}: {last[-1] if last else 'NO ROW ' + done.stderr[-300:]}"


def sha(name):
    return hashlib.sha256(json.dumps(preset_for(name)[1], sort_keys=True).encode()).hexdigest()[:12]


def main(argv):
    if argv[:1] == ["--list"]:
        for a in ARMS:
            print(a, json.dumps(ARMS[a])[:150])
        return 0
    opt = lambda k, d: argv[argv.index(k) + 1] if k in argv else d
    model, runs, par = opt("--model", "haiku"), int(opt("--runs", 1)), int(opt("--par", 3))
    arms = [w for i, w in enumerate(argv) if not w.startswith("--") and (i == 0 or argv[i - 1] not in ("--model", "--runs", "--par", "--resume"))]
    if "--resume" in argv:          # the container restarts and kills the screen: skip arms with a valid run since
        import score_runs
        since = opt("--resume", "")
        done = {r["arm"] for r in score_runs.runs("long-cloud", since) if not r["broken"] and r["model"] == model}
        print(f"resume: {len(done & set(arms))} arms already have a valid run since {since}", flush=True)
        arms = [a for a in arms if a not in done]
    bad = [a for a in arms if a not in ARMS]
    if bad:
        raise SystemExit(f"no arm {bad}")
    with ThreadPoolExecutor(par) as pool:
        for line in pool.map(lambda a: one(a, model), [a for _ in range(runs) for a in arms]):
            print(line, flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
