"""evolver: an agent that evolves GithubMaster's context layers on a Platform API key, one bet at a time, to a dollar cap.

    python -B workshop/lab/evolverGHM.py --cap 120                     cycles until the cap: propose, build, test, judge
    python -B workshop/lab/evolverGHM.py --cap 120 --cycles 5 --parent keel --model haiku --brain sonnet
    python -B workshop/lab/evolverGHM.py --show                        the ledger so far; spends nothing
    python -B workshop/lab/evolverGHM.py --selftest                    a stand-in agent and bench; no session, no tokens

Max, 2026-12-19: "create an agent and use my credits to make githubmaster the best workflow building workflow, and a
context layer manager, builder, tester, judger, and automated context shifter, adder, deleter and mutater."
The pieces already existed as no-token tools (variantsGHM drafts, retireGHM, fulluseGHM --shelf, soupGHM, the bench);
what was missing was the loop that spends money and closes. One cycle:

    1. evidence  code gathers what GHM's own tools say (retire report, the shelf, the parent's pieces, past cycles)
    2. propose   an Agent SDK session (read-only: Read, Grep, Glob) picks ONE change to the parent preset:
                 add a piece, delete one, swap one for another, or mutate one limit (env key). It answers in JSON with
                 its bet written down first: why, what it should fix, what it risks.
    3. build     code checks the proposal (the piece exists, the parent holds what it names) and turns it into a bench
                 arm: `parent~piece` (delete), `parent@KEY=value` (mutate), or a draft preset under
                 loadout/presets/experiments/drafts/evo-*.json (add, swap)
    4. test      seriesGHM --tournament --cap: the candidate against its parent on one exam sheet, --runs each, on the
                 cheap model. A candidate that looks better sits a second, fresh round of --confirm runs an arm
    5. judge     code, never the agent. Better means right as often and at least 5% cheaper, or right more often at
                 under 10% more cost. KEEP needs both rounds: three runs alone are a coin toss on cost
    6. shift     a KEEP becomes a draft preset and the parent of the next cycle, so wins stack; a DROP's draft is
                 deleted (its pieces stay in the ledger). Later launches pick the chain up where it stopped

Verdicts, bets and every dollar go to workshop/lab/evolver-out/ledger.jsonl; the next proposer reads them.

Money. Everything bills the key in CONSOLE_API_KEY (or ANTHROPIC_API_KEY), through seriesGHM.paid_env: never the plan,
and never from a Claude Code cloud session (refused there). --cap is for every launch together, not for one: the
ledger's proposers plus the runs of every evolver tournament file count, and a --cap over $120 (HARD_CAP) is refused.
Each session carries --max-budget-usd, and nothing starts unless the dearest it could cost still fits. A session may
pass its own budget by the turn it is in. The money record is this checkout's: do not delete evolver-out/, the
*_evolver-*.txt tournament files or the bench's rows while the credit lasts.

Nothing is committed and nothing in presets/use changes: a person (or a later session) promotes a KEEP after a sonnet
confirmation. It combines and tunes pieces that exist; it writes no new piece.
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "workshop" / "bench"))
import seriesGHM  # noqa: E402  the capped, resumable bench runner

OUT = ROOT / "workshop" / "lab" / "evolver-out"
DRAFTS = ROOT / "loadout" / "presets" / "experiments" / "drafts"
TOURS = ROOT / "workshop" / "bench" / "tournaments" / "open"
SHEETS = {"headroom": "workshop/vaults/wayfinder/first-whole-preset/headroom-task/headroom-exam.toml",
          "long-cloud": "workshop/vaults/wayfinder/first-whole-preset/long-task/long-cloud-exam.toml"}
KINDS = ("add", "delete", "swap", "mutate")
PROPOSE_BUDGET = 1.50          # $ one proposer session may spend (--max-budget-usd)
HARD_CAP = 120.0               # $ for the evolver's whole life, every launch together (Max, 2026-12-21)
ASK_BUDGET = {"haiku": 1.0}    # $ one exam session may spend; the dearest headroom run on haiku so far cost $0.19
ASK_BUDGET_OTHER = 3.0         # any other model
ASKS_A_RUN = 4                 # sessions one exam run may hold (phases, a late question)
KEY_CHECK = 0.01               # $ booked for seriesGHM's key check before each bench call (about $0.001)
MARGIN = 0.05                  # a candidate only as right must be at least this much cheaper
IDLE_STOP = 5                  # cycles in a row that reached no bench run: stop, the proposer is stuck
SLACK = 0.10                   # a candidate right MORE often may cost up to this much more and still be kept


# ------------------------------------------------------------------ evidence
def pieces_known(root: Path = ROOT) -> set[str]:
    """Every piece a preset can name: the folder of each install.py under loadout/guards, checks and kits."""
    return {p.parent.name for kind in ("guards", "checks", "kits")
            for p in (root / "loadout" / kind).rglob("install.py") if "/archived/" not in p.as_posix()}


def presets(root: Path = ROOT) -> dict:
    return {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in sorted((root / "loadout" / "presets").rglob("*.json"))
            if "pieces" in p.read_text(encoding="utf-8")[:4000]}


def piece_name(entry: str) -> str:
    """A preset entry's piece: `tools.core --no-agents` is `tools.core`."""
    return entry.split()[0]


def ledger(out: Path = OUT) -> list[dict]:
    path = out / "ledger.jsonl"
    if not path.is_file():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def write_ledger(row: dict, out: Path = OUT) -> None:
    out.mkdir(parents=True, exist_ok=True)
    with (out / "ledger.jsonl").open("a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(row) + "\n")


def run_reserve(model: str) -> float:
    """The most one exam run can cost: every session it may hold, each at its full budget."""
    return ASKS_A_RUN * ASK_BUDGET.get(model, ASK_BUDGET_OTHER)


def settled(rows: list[dict]) -> list[dict]:
    """The last row of each cycle: an OPEN row (money held before a call) gives way to the row its cycle ended with."""
    return list({r.get("cycle", i): r for i, r in enumerate(rows)}.values())


def evolver_plans(tours: Path = TOURS) -> list:
    """Every series line any evolver tournament ever wrote, in tournaments/open/ and tournaments/done/."""
    return [plan for folder in (tours, tours.parent / "done") for path in sorted(folder.glob("*_evolver-*.txt"))
            for plan in seriesGHM.tournament_series(path.read_text(encoding="utf-8"))]


def lifetime(out: Path = OUT, tours: Path = TOURS, usage: Path = seriesGHM.USAGE) -> float:
    """Dollars spent by every launch so far. A cycle that died midway counts what its OPEN row held."""
    own = sum(float(r.get("agent_cost") or 0) + float(r.get("other_cost") or 0) for r in settled(ledger(out)))
    return round(own + seriesGHM.spent(evolver_plans(tours), usage), 4)


def current_parent(start: str, rows: list[dict], known: dict) -> str:
    """The preset the next cycle changes: `start`, moved along every KEEP made from it."""
    now = start
    for r in rows:
        if r.get("verdict") == "KEEP" and r.get("parent") == now and r.get("to") in known:
            now = r["to"]
    return now


def evidence(parent: str, rows: list[dict], root: Path = ROOT) -> str:
    """What the proposer is told: the parent, the tools' own reports (cut), and every past cycle's bet and verdict."""
    import subprocess
    def run(*cmd, cut=2500):
        try:
            done = subprocess.run([sys.executable, "-B", *cmd], cwd=root, capture_output=True, text=True, timeout=300,
                                  encoding="utf-8", errors="replace")
            if done.returncode and "Traceback" in done.stderr:
                return f"(could not run: {done.stderr.strip().splitlines()[-1][:200]})"
            return (done.stdout or done.stderr)[-cut:]
        except (OSError, subprocess.TimeoutExpired) as e:
            return f"(could not run: {e})"
    run("workshop/bench/benchGHM.py", "--map")      # the shelf reads PIECES.md, which is generated and never committed
    known = presets(root)
    lines = [f"PARENT {parent}: " + json.dumps(known.get(parent, {}).get("pieces", [])),
             "ENV LIMITS of the parent: " + json.dumps(known.get(parent, {}).get("env", {})),
             "RETIRE REPORT (pieces the bench says cost):\n" + run("workshop/bench/retireGHM.py"),
             "THE SHELF (built and benched, in no stack):\n" + run("workshop/bench/fulluseGHM.py", "--shelf"),
             "PAST CYCLES (do not repeat one; learn from the verdicts):"]
    lines += [f"- {r.get('arm')}: {r.get('verdict')} ({r.get('why', '')[:160]})" for r in settled(rows)[-40:]
              if r.get("verdict") != "OPEN"] or ["- none yet"]
    return "\n\n".join(lines)


# ------------------------------------------------------------------ propose
PROMPT = """You evolve GithubMaster's context layers: the presets that decide what a Claude Code session loads (hooks,
rules, skills, limits). Read what you need in this repository (loadout/presets/, loadout/*/README.md, PIECES.md under
workshop/maps/, workshop/bench/ reports), then propose exactly ONE change to the parent preset that you expect makes
sessions cheaper per right answer, or right more often, on the exam sheet `{sheet}`.

Kinds: add (a piece the parent lacks), delete (a piece it has), swap (one of its pieces for another), mutate (set one
of its env limits to a new value). Prefer a change no past cycle tried. Claim only what a line you read shows.

{evidence}

Answer with ONLY one JSON object, no prose around it:
{{"kind": "add|delete|swap|mutate", "piece": "<piece to add, delete, or swap out>", "with": "<swap: piece to put in>",
  "key": "<mutate: env key>", "value": "<mutate: new value>", "why": "<the evidence, as path:line>",
  "fixes": "<what should get better>", "risks": "<what could get worse>"}}"""


def parse_proposal(text: str) -> dict | None:
    found = re.findall(r"\{.*\}", text or "", re.S)
    for chunk in reversed(found):
        try:
            data = json.loads(chunk)
        except ValueError:
            continue
        if isinstance(data, dict) and data.get("kind") in KINDS:
            return data
    return None


def agent_env(env: dict) -> dict:
    """The SDK lays this over the shell's own environment, so a variable left out would still reach the session: each
    one that could bill something other than the key is blanked by name."""
    return {**env, **{name: "" for name in seriesGHM.NOT_THE_KEY if name not in env}}


async def ask_agent(prompt: str, env: dict, brain: str, budget: float) -> tuple[str, float]:
    """(the proposer's last text, its cost in $): one read-only Agent SDK session from the repo root. A session that
    fails before it reports a cost is booked at its whole budget."""
    from claude_agent_sdk import ClaudeAgentOptions, ResultMessage, query
    options = ClaudeAgentOptions(model=brain, cwd=str(ROOT), tools=["Read", "Grep", "Glob"],
                                 allowed_tools=["Read", "Grep", "Glob"],
                                 disallowed_tools=["Bash", "Edit", "Write", "WebFetch", "WebSearch", "Agent"],
                                 permission_mode="dontAsk", setting_sources=[], max_turns=40, max_budget_usd=budget,
                                 env=agent_env(env))
    text, cost = "", None
    try:
        async for message in query(prompt=prompt, options=options):
            if isinstance(message, ResultMessage):
                text = str(message.result or "")
                cost = message.total_cost_usd if message.total_cost_usd is not None else cost
    except Exception as e:      # the SDK raises on a budget stop, a dead CLI or a lost connection: one lost cycle
        text = text or f"proposer failed: {type(e).__name__}: {e}"
    return text, float(budget if cost is None else cost)


# ------------------------------------------------------------------ build
def write_draft(name: str, parent: dict, entries: list, env: dict, why: str, drafts: Path) -> str:
    """A draft preset: the parent with other pieces or limits. The parent's `measured` is not the draft's: left out."""
    drafts.mkdir(parents=True, exist_ok=True)
    draft = {**{k: v for k, v in parent.items() if k not in ("pieces", "measured")}, "name": name, "pieces": entries,
             **({"env": env} if env else {}), "for": why}
    (drafts / f"{name}.json").write_text(json.dumps(draft, indent=2) + "\n", encoding="utf-8", newline="\n")
    return name


def slug(word: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", word.lower()).strip("-")


def shift(arm: str, parent: str, cycle: str, known: dict, drafts: Path) -> str:
    """The preset a kept arm becomes: its own draft (add, swap), or a new one for `parent~piece` and `parent@KEY=value`."""
    old, why = known[parent], f"Draft by evolverGHM (cycle {cycle}): {arm}, kept after both rounds."
    if "~" in arm:
        piece = arm.split("~", 1)[1]
        return write_draft(f"evo-{cycle}-delete-{slug(piece)}", old,
                           [e for e in old["pieces"] if piece_name(e) != piece], old.get("env", {}), why, drafts)
    if "@" in arm:
        key, value = arm.split("@", 1)[1].split("=", 1)
        return write_draft(f"evo-{cycle}-mutate-{slug(key)}", old, old["pieces"], {**old["env"], key: value}, why, drafts)
    return arm


def change_of(proposal: dict) -> str:
    """The change in one line, so the same one is not paid for twice."""
    return " ".join(str(proposal.get(k) or "-").strip() for k in {
        "add": ("kind", "piece"), "delete": ("kind", "piece"), "swap": ("kind", "piece", "with"),
        "mutate": ("kind", "key", "value")}[proposal["kind"]])


def build(proposal: dict, parent: str, cycle: str, known: dict, pieces: set[str], drafts: Path = DRAFTS) -> tuple:
    """(arm, '') or (None, why the proposal cannot be built). An add or swap writes a draft preset."""
    if parent not in known:
        return None, f"no preset {parent}"
    have = [piece_name(e) for e in known[parent].get("pieces", [])]
    kind, piece = proposal.get("kind"), str(proposal.get("piece") or "").strip()
    if kind == "delete":
        return (f"{parent}~{piece}", "") if piece in have else (None, f"{parent} has no piece {piece}")
    if kind == "mutate":
        key, value = str(proposal.get("key") or ""), str(proposal.get("value") or "")
        if key not in known[parent].get("env", {}):
            return None, f"{parent} sets no limit {key}"
        if not value or re.search(r"[\s~@=]", value):
            return None, f"value {value!r} is not one word"
        return f"{parent}@{key}={value}", ""
    if kind in ("add", "swap"):
        new = piece if kind == "add" else str(proposal.get("with") or "").strip()
        if new not in pieces:
            return None, f"no piece {new} under loadout/"
        if new in have:
            return None, f"{parent} already has {new}"
        entries = list(known[parent]["pieces"])
        if kind == "swap":
            if piece not in have:
                return None, f"{parent} has no piece {piece}"
            entries = [new if piece_name(e) == piece else e for e in entries]
        else:
            entries.append(new)
        name = write_draft(f"evo-{cycle}-{kind}-{slug(new)}", known[parent], entries, known[parent].get("env", {}),
                           f"Draft by evolverGHM (cycle {cycle}): {parent} with {kind} {piece}"
                           f"{' -> ' + new if kind == 'swap' else ''}. Why: {str(proposal.get('why', ''))[:300]}", drafts)
        return name, ""
    return None, f"unknown kind {kind}"


# ------------------------------------------------------------------ judge
def judge(sheet: str, model: str, parent: str, arm: str, since: str, need: int,
          usage: Path = seriesGHM.USAGE, exams: Path = seriesGHM.EXAMS) -> dict:
    """The verdict by code: right shares from seriesGHM.grade's rows, finished runs and mean $ a run from exams.txt
    (grade's own run count joins back-to-back runs of one arm on a sheet without phases)."""
    _, table = seriesGHM.grade(usage, sheet, [parent, arm], since, need, model=model)
    done = seriesGHM.count(exams, sheet, [parent, arm], since, model)
    def price(a):
        dollars = [float(c[1:].replace(",", "")) for c in seriesGHM.costs(exams, sheet, a, since, model)]
        return sum(dollars) / len(dollars) if dollars else None
    (pr, pa, _), (cr, ca, _) = table[parent], table[arm]
    pn, cn = done[parent], done[arm]
    pcost, ccost = price(parent), price(arm)
    row = {"parent_right": f"{pr}/{pa}", "right": f"{cr}/{ca}", "parent_cost": pcost, "cost": ccost}
    if pn < need or cn < need or not pa or not ca or pcost is None or ccost is None:
        return {**row, "verdict": "NOT ENOUGH"}
    ps, cs = pr / pa, cr / ca
    keep = (cs >= ps and ccost <= pcost * (1 - MARGIN)) or (cs > ps and ccost <= pcost * (1 + SLACK))
    return {**row, "verdict": "KEEP" if keep else "DROP"}


# ------------------------------------------------------------------ the loop
def cycle_once(a, n: int, env: dict, tour: Path, since: str, ask=None, run_tour=None, out: Path = OUT,
               drafts: Path = DRAFTS, usage: Path = seriesGHM.USAGE, exams: Path = seriesGHM.EXAMS, root: Path = ROOT,
               clock=None) -> str:
    """One cycle: 'ok' (a bench run judged), 'idle' (nothing to test), 'cap' or 'stop'. Every call's money is held in
    an OPEN ledger row before it starts, so a crash or a closed window cannot lose it."""
    clock = clock or (lambda: time.strftime("%Y-%m-%dT%H:%M", time.gmtime()))
    ask = ask or (lambda prompt: asyncio.run(ask_agent(prompt, env, a.brain, PROPOSE_BUDGET)))
    bench_env = {**os.environ, "GHM_ASK_BUDGET": str(ASK_BUDGET.get(a.model, ASK_BUDGET_OTHER))}
    run_tour = run_tour or (lambda cap: seriesGHM.tournament(tour, cap=cap, usage=usage, exams=exams, environ=bench_env))
    reserve = run_reserve(a.model)
    left = lambda: a.cap - lifetime(out, tour.parent, usage)
    if left() < PROPOSE_BUDGET + reserve + KEY_CHECK:
        return "cap"
    rows, known = ledger(out), presets(root)
    parent, sheet = current_parent(a.parent, rows, known), SHEETS[a.sheet]
    stamp = f"{time.strftime('%Y%m%d%H%M%S', time.gmtime())}-{n}"
    base = {"t": clock(), "cycle": stamp, "parent": parent, "sheet": a.sheet, "model": a.model,
            "agent_cost": PROPOSE_BUDGET, "other_cost": 0.0, "arm": None}
    prompt = PROMPT.format(sheet=Path(sheet).name, evidence=evidence(parent, rows, root))
    write_ledger({**base, "verdict": "OPEN"}, out)
    text, cost = ask(prompt)
    base["agent_cost"] = round(cost, 4)
    proposal = parse_proposal(text)
    if not proposal:
        write_ledger({**base, "verdict": "NO PROPOSAL", "why": (text or "")[-300:]}, out)
        return "idle"
    base.update(kind=proposal["kind"], change=change_of(proposal), why=str(proposal.get("why", "")),
                fixes=str(proposal.get("fixes", "")), risks=str(proposal.get("risks", "")))
    tried = any((r.get("parent"), r.get("sheet"), r.get("model"), r.get("change")) == (parent, a.sheet, a.model, base["change"])
                and r.get("verdict") in ("KEEP", "DROP", "NOT CONFIRMED") for r in rows)
    arm, why_not = (None, f"already tried on {parent}: {base['change']}") if tried else \
        build(proposal, parent, stamp, known, pieces_known(root), drafts)
    if not arm:
        write_ledger({**base, "verdict": "UNBUILDABLE", "why": why_not}, out)
        return "idle"
    base["arm"] = arm
    if (drafts / f"{arm}.json").is_file():
        base["pieces"] = json.loads((drafts / f"{arm}.json").read_text(encoding="utf-8"))["pieces"]

    def bench(runs: int, from_: str) -> tuple[int, dict]:
        """(exit code, verdict) of one round; exit 1 is a run that left no row, booked at the most it could cost."""
        with tour.open("a", encoding="utf-8", newline="\n") as f:
            f.write(f"series: --sheet {sheet} --model {a.model} --runs {runs} --since {from_} --arm {parent} --arm {arm}"
                    f"{' --anyway' if a.anyway else ''}\n")
        base["other_cost"] = round(base["other_cost"] + KEY_CHECK, 4)
        # seriesGHM counts this file's own runs against the cap it is given; the rest of the evolver's life is taken off
        own = seriesGHM.spent(seriesGHM.tournament_series(tour.read_text(encoding="utf-8")), usage)
        write_ledger({**base, "verdict": "OPEN"}, out)
        allowed = own + a.cap - lifetime(out, tour.parent, usage) - reserve
        write_ledger({**base, "verdict": "OPEN", "other_cost": round(base["other_cost"] + reserve, 4)}, out)
        code = run_tour(round(allowed, 4)) if allowed > own else 3
        if code == 1:
            base["other_cost"] = round(base["other_cost"] + reserve, 4)
        return code, judge(sheet, a.model, parent, arm, from_, runs, usage, exams)

    code, verdict = bench(a.runs, since)
    if not code and verdict["verdict"] == "KEEP":
        base["screen"] = verdict
        code, verdict = bench(a.confirm, clock())
        if verdict["verdict"] == "DROP":
            verdict["verdict"] = "NOT CONFIRMED"
    if verdict["verdict"] == "KEEP":
        verdict["to"] = shift(arm, parent, stamp, known, drafts)
    elif verdict["verdict"] in ("DROP", "NOT CONFIRMED"):
        (drafts / f"{arm}.json").unlink(missing_ok=True)      # this cycle wrote it; its pieces are in the ledger row
    write_ledger({**base, **verdict, "bench_exit": code}, out)
    return "cap" if code == 3 else "stop" if code else "ok"


def show(out: Path = OUT) -> str:
    rows = settled(ledger(out))
    if not rows:
        return "no cycles yet"
    lines = [f"{r['t']}  {r.get('verdict'):<11} {r.get('arm') or '-':<45} right {r.get('right', '-')} vs "
             f"{r.get('parent_right', '-')}  $/run {r.get('cost')} vs {r.get('parent_cost')}" for r in rows]
    kept = [f"{r['arm']} (now {r['to']})" for r in rows if r.get("verdict") == "KEEP"]
    return "\n".join(lines + [f"KEPT: {', '.join(kept) or 'none yet'} (confirm on sonnet before any presets/use move)"])


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--cap", type=float, help=f"dollars for every launch together, proposers and bench runs; at most {HARD_CAP:.0f}")
    ap.add_argument("--cycles", type=int, default=1000, help="at most this many cycles (default: until the cap)")
    ap.add_argument("--parent", default="keel", help="the first preset; each KEEP becomes the next one")
    ap.add_argument("--sheet", default="headroom", choices=sorted(SHEETS))
    ap.add_argument("--model", default="haiku", help="the model that sits the exam (cheap screening)")
    ap.add_argument("--brain", default="sonnet", help="the model that proposes")
    ap.add_argument("--runs", type=int, default=3, help="runs an arm before a verdict")
    ap.add_argument("--confirm", type=int, default=5, help="fresh runs an arm a candidate must also win before KEEP")
    ap.add_argument("--anyway", action="store_true", help="run sheets itemsGHM calls dead")
    ap.add_argument("--show", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        ok = selftest()
        print("EVOLVER OK" if ok else "EVOLVER FAILED")
        return 0 if ok else 1
    if a.show:
        print(show())
        print(f"SPENT: ${lifetime():.2f} of at most ${HARD_CAP:.0f}, every launch together")
        return 0
    if not a.cap or a.cap <= 0:
        print("usage: evolverGHM.py --cap DOLLARS [...]: every cycle spends the Platform credit", file=sys.stderr)
        return 2
    if a.cap > HARD_CAP:
        print(f"REFUSED: --cap {a.cap:g} is over the evolver's lifetime limit of ${HARD_CAP:.0f}.", file=sys.stderr)
        return 2
    env, why = seriesGHM.paid_env(os.environ)
    if why:
        print(why, file=sys.stderr)
        return 2
    since = time.strftime("%Y-%m-%dT%H:%M", time.gmtime())
    # a file per launch: a broken arm in an older file would stop every launch that reused it
    tour = TOURS / f"{time.strftime('%Y-%m-%d', time.gmtime())}_evolver-{a.parent}-{time.strftime('%H%M%S', time.gmtime())}.txt"
    tour.write_text(f"# {time.strftime('%Y-%m-%d', time.gmtime())} evolver: changes to {a.parent}, proposed by evolverGHM, on "
                    f"{a.sheet} ({a.model}); verdicts in workshop/lab/evolver-out/ledger.jsonl\n"
                    "bought with: Max's Claude Platform credit (evolverGHM --cap); resume: rerun evolverGHM\n",
                    encoding="utf-8", newline="\n")
    idle = 0
    for n in range(a.cycles):
        print(f"=== cycle {n + 1}: ${lifetime():.2f} of ${a.cap:.2f} spent", flush=True)
        status = cycle_once(a, n + 1, env, tour, since)
        print("\n".join(show().splitlines()[-2:]), flush=True)
        idle = idle + 1 if status == "idle" else 0
        if status in ("cap", "stop") or idle >= IDLE_STOP:
            print(f"=== EVOLVER stopped: {'cap reached' if status == 'cap' else status if status == 'stop' else 'proposer stuck'}")
            break
    print(show())
    return 0


# ------------------------------------------------------------------ selftest
def selftest() -> bool:
    import subprocess
    import tempfile
    with tempfile.TemporaryDirectory(prefix="evolver-test-") as tmp:
        t = Path(tmp)
        root = t / "repo"
        for kind, name in (("kits", "a.one"), ("kits", "b.two"), ("guards", "c.three")):
            (root / "loadout" / kind / name).mkdir(parents=True)
            (root / "loadout" / kind / name / "install.py").write_text("", encoding="utf-8")
        (root / "loadout" / "presets" / "use").mkdir(parents=True)
        (root / "loadout" / "presets" / "use" / "par.json").write_text(json.dumps(
            {"name": "par", "pieces": ["a.one --x", "c.three"], "env": {"GHM_X": "5"}}), encoding="utf-8")
        known, pieces, drafts = presets(root), pieces_known(root), t / "drafts"
        built = (build({"kind": "delete", "piece": "a.one"}, "par", "1", known, pieces, drafts) == ("par~a.one", "")
                 and build({"kind": "mutate", "key": "GHM_X", "value": "9"}, "par", "1", known, pieces, drafts)
                 == ("par@GHM_X=9", "")
                 and build({"kind": "delete", "piece": "b.two"}, "par", "1", known, pieces, drafts)[0] is None
                 and build({"kind": "mutate", "key": "NOPE", "value": "1"}, "par", "1", known, pieces, drafts)[0] is None
                 and build({"kind": "add", "piece": "zz"}, "par", "1", known, pieces, drafts)[0] is None
                 and build({"kind": "add", "piece": "c.three"}, "par", "1", known, pieces, drafts)[0] is None)
        added, _ = build({"kind": "add", "piece": "b.two", "why": "w"}, "par", "1", known, pieces, drafts)
        swapped, _ = build({"kind": "swap", "piece": "a.one", "with": "b.two"}, "par", "2", known, pieces, drafts)
        drafted = (added == "evo-1-add-b-two" and json.loads((drafts / f"{added}.json").read_text())["pieces"]
                   == ["a.one --x", "c.three", "b.two"] and json.loads((drafts / f"{swapped}.json").read_text())["pieces"]
                   == ["b.two", "c.three"] and json.loads((drafts / f"{added}.json").read_text())["env"] == {"GHM_X": "5"})
        parsed = (parse_proposal('thinking...\n{"kind": "delete", "piece": "a.one"}')["piece"] == "a.one"
                  and parse_proposal("no json here") is None and parse_proposal('{"kind": "rename"}') is None)
        # judge: from exams lines and usage rows written as the bench writes them
        exams, usage = t / "exams.txt", t / "usage.txt"
        def runs(arm, dollars, rights):
            with exams.open("a", encoding="utf-8") as f, usage.open("a", encoding="utf-8") as u:
                for d, ok in zip(dollars, rights):
                    f.write(f"2026-06-02T00:00 | r | haiku | {int(ok)}/1 right | ${d:.2f} | s.toml abc | arm {arm}\n")
                    u.write(json.dumps({"t": "2026-06-02T00:00", "arm": arm, "model": "haiku", "sheet": "s.toml abc",
                                        "q": "q", "verdict": "RIGHT" if ok else "WRONG", "cost_list_usd": d}) + "\n")
        runs("par", [1.0, 1.0], [True, True])
        runs("cheap", [0.5, 0.5], [True, True])
        runs("worse", [0.5, 0.5], [True, False])
        runs("better", [1.05, 1.05], [True, True])
        runs("hair", [0.97, 0.97], [True, True])
        verdicts = (judge("d/s.toml", "haiku", "par", "hair", "2026-06-01", 2, usage, exams)["verdict"] == "DROP"
                    and judge("d/s.toml", "haiku", "par", "cheap", "2026-06-01", 2, usage, exams)["verdict"] == "KEEP"
                    and judge("d/s.toml", "haiku", "par", "worse", "2026-06-01", 2, usage, exams)["verdict"] == "DROP"
                    and judge("d/s.toml", "haiku", "par", "better", "2026-06-01", 2, usage, exams)["verdict"] == "DROP"
                    and judge("d/s.toml", "haiku", "par", "cheap", "2026-06-01", 3, usage, exams)["verdict"]
                    == "NOT ENOUGH")
        # one whole cycle with a stand-in agent and bench: the series line is written, the verdict lands in the ledger
        out, tour = t / "out", t / "open" / "2026-06-02_evolver-par-1.txt"
        tour.parent.mkdir()
        tour.write_text("# t\n", encoding="utf-8")
        a = argparse.Namespace(parent="par", sheet="headroom", model="haiku", brain="x", runs=2, confirm=2, anyway=False,
                               cap=20.0)
        sheet, told, real_presets = Path(SHEETS["headroom"]).name, [], root / "loadout" / "presets" / "drafts"
        def fake_ask(prompt, answer='{"kind": "delete", "piece": "a.one", "why": "p:1", "fixes": "f", "risks": "r"}'):
            told.append(prompt)
            return answer, 0.25
        def fake_bench(arm, *rounds):
            """A bench whose n-th call sits two runs an arm on day n+3: the candidate at rounds[n] dollars a run."""
            days = iter(enumerate(rounds, 3))
            def sit(cap):
                told.append(cap)
                day, dollars = next(days)
                for one, d in (("par", 1.0), ("par", 1.0), (arm, dollars), (arm, dollars)):
                    with exams.open("a", encoding="utf-8") as f, usage.open("a", encoding="utf-8") as u:
                        f.write(f"2026-06-0{day}T00:00 | r | haiku | 1/1 right | ${d:.2f} | {sheet} abc | arm {one}\n")
                        u.write(json.dumps({"t": f"2026-06-0{day}T00:00", "arm": one, "model": "haiku",
                                            "sheet": f"{sheet} abc", "q": "q", "verdict": "RIGHT", "cost_list_usd": d}) + "\n")
                return 0
            return sit
        def cycle(n, ask, bench, since="2026-06-02T12:00", clock="2026-06-03T12:00"):
            return cycle_once(a, n, {}, tour, since, ask, bench, out, real_presets, usage, exams, root, lambda: clock)
        # KEEP: won the screen and the fresh round; the kept arm is a preset now and the next cycle's parent
        status = cycle(1, fake_ask, fake_bench("par~a.one", 0.6, 0.6))
        row = ledger(out)[-1]
        held = 20 - 0.25 - KEY_CHECK - run_reserve("haiku")          # all that is left but one run at its dearest
        cycled = (status == "ok" and row["arm"] == "par~a.one" and row["verdict"] == "KEEP" and row["agent_cost"] == 0.25
                  and "--arm par --arm par~a.one" in tour.read_text() and "PARENT par" in told[0]
                  and [round(x, 4) for x in told[1:]] == [round(held, 4), round(held - KEY_CHECK, 4)]
                  and lifetime(out, tour.parent, usage) == round(6.4 + 0.25 + 2 * KEY_CHECK, 4)
                  and presets(root)[row["to"]]["pieces"] == ["c.three"]
                  and current_parent("par", ledger(out), presets(root)) == row["to"])
        shown = "KEPT: par~a.one (now evo-" in show(out)
        moved = shift("par@GHM_X=9", "par", "7", presets(root), real_presets)
        mutated = presets(root)[moved]["env"] == {"GHM_X": "9"}
        # a proposal it cannot build, or one already judged, is logged and spends no bench money
        told.clear()
        a.parent = row["to"]
        refused = cycle(2, lambda p: ('{"kind": "add", "piece": "nope"}', 0.1), told.append) == "idle" and told == [] \
            and ledger(out)[-1]["verdict"] == "UNBUILDABLE"
        # the screen is won and the fresh round lost: not kept, its draft deleted, the parent stays
        (out / "ledger.jsonl").unlink()
        usage.write_text("", encoding="utf-8")
        exams.write_text("", encoding="utf-8")
        a.parent = "par"
        def luck(cap):
            arm = tour.read_text(encoding="utf-8").splitlines()[-1].split("--arm ")[-1]
            luck.sit = luck.sit or fake_bench(arm, 0.6, 1.2)
            return luck.sit(cap)
        luck.sit = None
        add = lambda p: fake_ask(p, '{"kind": "add", "piece": "b.two"}')
        cycle(3, add, luck)
        row = ledger(out)[-1]
        lost = (row["verdict"] == "NOT CONFIRMED" and row["pieces"][-1] == "b.two" and row["arm"] not in presets(root)
                and current_parent("par", ledger(out), presets(root)) == "par" and cycle(4, add, told.append) == "idle"
                and "already tried" in ledger(out)[-1]["why"])
        # money: a run that left no row, and a cycle killed midway, count at the most they could cost, in every launch
        before = lifetime(out, tour.parent, usage)
        crashed = cycle(5, fake_ask, lambda cap: 1, "2026-07-01") == "stop" and lifetime(out, tour.parent, usage) \
            == round(before + 0.25 + KEY_CHECK + run_reserve("haiku"), 4)
        before = lifetime(out, tour.parent, usage)
        def killed(prompt):
            raise KeyboardInterrupt
        try:
            cycle(6, killed, told.append)
        except KeyboardInterrupt:
            pass
        crashed = crashed and lifetime(out, tour.parent, usage) == round(before + PROPOSE_BUDGET, 4)
        # the cap: a bench that hits it stops the loop, and a second launch with nothing left starts no session
        a.cap = 100.0
        capped = cycle(7, fake_ask, lambda cap: 3, "2026-07-01") == "cap"
        a.cap = lifetime(out, tour.parent, usage) + PROPOSE_BUDGET + run_reserve("haiku")
        told.clear()
        second = tour.with_name("2026-06-04_evolver-par-2.txt")
        second.write_text("# t\n", encoding="utf-8")
        capped = capped and cycle_once(a, 1, {}, second, "2026-06-04", fake_ask, told.append, out, real_presets, usage,
                                       exams, root) == "cap" and told == []
        capped = capped and main(["--cap", str(HARD_CAP + 1)]) == 2
        blanked = agent_env({"ANTHROPIC_API_KEY": "k", "ANTHROPIC_BASE_URL": "u"})
        blanked = blanked["CLAUDE_CODE_OAUTH_TOKEN"] == "" == blanked["ANTHROPIC_AUTH_TOKEN"] and blanked["ANTHROPIC_BASE_URL"] == "u"
        # never from a cloud session, never without a key (seriesGHM.paid_env, shared)
        keyed = seriesGHM.paid_env({"CLAUDE_CODE_REMOTE": "true", "CONSOLE_API_KEY": "k"})[0] is None
        del subprocess
    proofs = {"built": built, "drafted": drafted, "parsed": parsed, "verdicts": verdicts, "cycled": cycled, "shown": shown,
              "mutated": mutated, "refused": refused, "lost": lost, "crashed": crashed, "capped": capped,
              "blanked": blanked, "keyed": keyed}
    failed = [name for name, ok in proofs.items() if not ok]
    if failed:
        print("failed: " + ", ".join(failed))
    return not failed


if __name__ == "__main__":
    sys.exit(main())
