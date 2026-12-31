"""evolver: an agent that evolves GithubMaster's context layers on a Platform API key, one bet at a time.

    python -B workshop/lab/evolverGHM.py --go                          cycle after cycle: propose, build, test, judge
    python -B workshop/lab/evolverGHM.py --cap 20 --cycles 5 --parent keel --model haiku --brain sonnet
    python -B workshop/lab/evolverGHM.py --show                        the ledger so far; spends nothing
    python -B workshop/lab/evolverGHM.py --selftest                    a stand-in agent and bench; no session, no tokens

Max, 2026-12-19: "create an agent and use my credits to make githubmaster the best workflow building workflow, and a
context layer manager, builder, tester, judger, and automated context shifter, adder, deleter and mutater."
The pieces already existed as no-token tools (variantsGHM drafts, retireGHM, fulluseGHM --shelf, soupGHM, the bench);
what was missing was the loop that spends money and closes. One cycle:

    1. evidence  code gathers what GHM's own tools say (retire report, the shelf, the parent's pieces, past cycles)
    2. propose   an Agent SDK session (read-only: Read, Grep, Glob) picks ONE change to the parent preset:
                 add a piece, delete one, swap one for another, shift one to another place in the load order, or mutate
                 one limit (env key). It answers in JSON with its bet written down first: why, what it should fix,
                 what it risks.
    3. build     code checks the proposal (the piece exists, the parent holds what it names) and turns it into a bench
                 arm: `parent~piece` (delete), `parent@KEY=value` (mutate), or a draft preset under
                 loadout/presets/experiments/drafts/evo-*.json (add, swap, shift). A change already judged is refused
    4. test      seriesGHM --tournament --cap: the candidate against its parent on one exam sheet, --runs each, on the
                 cheap screening model; the parent's runs are shared by every cycle of the session. A candidate that
                 looks better sits a second, fresh round of --confirm runs an arm
    5. judge     code, never the agent. Better means right as often and at least 5% cheaper, or right more often at
                 under 10% more cost. KEEP needs both rounds: three runs alone are a coin toss on cost. NOT CONFIRMED
                 when the second round is lost, DROP when the first is, NOT ENOUGH when runs are short
    6. stack     a KEEP becomes a draft preset and the parent of the next cycle, so wins add up; a losing draft is
                 deleted (its pieces stay in the ledger). A later launch picks the chain up where it stopped
Verdicts land in evolver-out/ledger.jsonl, which the next cycle's proposer reads.

Money. Everything bills the key in CONSOLE_API_KEY (or ANTHROPIC_API_KEY), through seriesGHM.paid_env: never the plan,
and never from a Claude Code cloud session (refused there). There is no dollar cap unless --cap names one (Max, 2026-12-31, over his $120 of 2026-12-21).
--cap is the TOTAL this PC's evolver may ever spend, not a launch's: every proposer and every exam session takes its share from one book, ~/.githubmaster/evolver-money.jsonl
(seriesGHM.Purse), before it starts, and is held to that share by --max-budget-usd. Without --cap the book only counts. What
the book cannot hold back is a helper an exam session starts with its own `claude -p`: it is booked when the session
ends. The key's own spend limit on platform.claude.com is the wall behind this one.
Nothing is committed and nothing in presets/use changes: a KEEP is a draft and a ledger line for a person (or a later
session) to promote with a sonnet confirmation.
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
KINDS = ("add", "delete", "swap", "shift", "mutate")
NO_CAP = seriesGHM.NO_CAP      # no dollar cap unless --cap names one (Max, 2026-12-31)
BOOK = Path(os.environ.get("GHM_DATA") or Path.home() / ".githubmaster") / "evolver-money.jsonl"
CHECKS = 0.02                  # $ booked a cycle for the bench's own key check and plan probes (~$0.001 each)
DRY = 3                        # cycles in a row with nothing to test before the loop stops paying for proposals
EACH = {"haiku": 1.0}          # with --cap: $ one exam session may spend; the dearest headroom run on haiku so far cost $0.19
EACH_OTHER = 3.0               # any other model
PROPOSE_BUDGET = 1.50          # with --cap: $ one proposer session may spend (--max-budget-usd)
MARGIN = 0.05                  # a candidate only as right must be at least this much cheaper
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
    lines += [f"- {r.get('arm')}: {r.get('verdict')} ({r.get('why', '')[:160]})" for r in rows[-40:]] or ["- none yet"]
    return "\n\n".join(lines)


# ------------------------------------------------------------------ propose
PROMPT = """You evolve GithubMaster's context layers: the presets that decide what a Claude Code session loads (hooks,
rules, skills, limits). Read what you need in this repository (loadout/presets/, loadout/*/README.md, PIECES.md under
workshop/maps/, workshop/bench/ reports), then propose exactly ONE change to the parent preset that you expect makes
sessions cheaper per right answer, or right more often, on the exam sheet `{sheet}`.

Kinds: add (a piece the parent lacks), delete (a piece it has), swap (one of its pieces for another), mutate (set one
of its env limits to a new value), shift (move one of its pieces to load just before another). A change a past cycle
judged is refused. Claim only what a line you read shows.

{evidence}

Answer with ONLY one JSON object, no prose around it:
{{"kind": "add|delete|swap|shift|mutate", "piece": "<piece to add, delete, swap out or shift>",
  "with": "<swap: piece to put in; shift: the piece it goes before, or end>",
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


async def ask_agent(prompt: str, env: dict, brain: str, budget: float) -> tuple[str, float | None]:
    """(the proposer's last text, its cost in $ or None when it never said): one read-only Agent SDK session from the
    repo root."""
    from claude_agent_sdk import ClaudeAgentOptions, ResultMessage, query
    for name in seriesGHM.NOT_THE_KEY:         # the SDK lays `env` over os.environ, so a name left out of env comes back
        os.environ.pop(name, None)
    options = ClaudeAgentOptions(model=brain, cwd=str(ROOT), allowed_tools=["Read", "Grep", "Glob"],
                                 disallowed_tools=["Bash", "Edit", "Write", "WebFetch", "WebSearch", "Agent"],
                                 permission_mode="dontAsk", setting_sources=[], max_turns=40, max_budget_usd=budget if budget < NO_CAP else None,
                                 env=env)
    text, cost = "", None
    try:
        async for message in query(prompt=prompt, options=options):
            if isinstance(message, ResultMessage):
                text, cost = str(message.result or ""), message.total_cost_usd
    except Exception as e:                     # a proposer that dies must still be booked and logged
        text = f"{text}\nproposer failed: {type(e).__name__}: {e}"
    return text, cost


# ------------------------------------------------------------------ build
def change_of(proposal: dict) -> list[str]:
    """What a proposal changes, without its reasons: two proposals with the same one are the same bet."""
    kind = str(proposal.get("kind") or "")
    names = {"swap": ("piece", "with"), "shift": ("piece", "with"), "mutate": ("key", "value")}.get(kind, ("piece",))
    return [kind, *(str(proposal.get(n) or "").strip() for n in names)]


def slug(word: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", word.lower()).strip("-")


def draft(name: str, base: dict, entries: list, env: dict, why: str, drafts: Path) -> str:
    """Write the base preset with these pieces and limits as a draft; its name. `measured` was the base's: left out."""
    drafts.mkdir(parents=True, exist_ok=True)
    new = {**{k: v for k, v in base.items() if k not in ("pieces", "env", "measured")}, "name": name, "pieces": entries,
           **({"env": env} if env else {}), "for": why}
    (drafts / f"{name}.json").write_text(json.dumps(new, indent=2) + "\n", encoding="utf-8", newline="\n")
    return name


def promote(arm: str, parent: str, cycle: str, known: dict, drafts: Path) -> str:
    """The preset a kept arm becomes: its own draft (add, swap, shift), or a new one for `parent~piece` and
    `parent@KEY=value`."""
    base, why = known[parent], f"Draft by evolverGHM (cycle {cycle}): {arm}, kept after both rounds."
    if "~" in arm:
        piece = arm.split("~", 1)[1]
        return draft(f"evo-{cycle}-delete-{slug(piece)}", base, [e for e in base["pieces"] if piece_name(e) != piece],
                     base.get("env", {}), why, drafts)
    if "@" in arm:
        key, value = arm.split("@", 1)[1].split("=", 1)
        return draft(f"evo-{cycle}-mutate-{slug(key)}", base, base["pieces"], {**base.get("env", {}), key: value}, why, drafts)
    return arm


def build(proposal: dict, parent: str, cycle: str, known: dict, pieces: set[str], drafts: Path = DRAFTS) -> tuple:
    """(arm, '') or (None, why the proposal cannot be built). An add, swap or shift writes a draft preset."""
    if parent not in known:
        return None, f"no preset {parent}"
    have = [piece_name(e) for e in known[parent].get("pieces", [])]
    kind, piece = proposal.get("kind"), str(proposal.get("piece") or "").strip()

    def write(entries: list, new: str, said: str) -> str:
        return draft(f"evo-{cycle}-{kind}-{slug(new)}", known[parent], entries, known[parent].get("env", {}),
                     f"Draft by evolverGHM (cycle {cycle}): {parent} with {kind} {said}. "
                     f"Why: {str(proposal.get('why', ''))[:300]}", drafts)

    if kind == "delete":
        return (f"{parent}~{piece}", "") if piece in have else (None, f"{parent} has no piece {piece}")
    if kind == "mutate":
        key, value = str(proposal.get("key") or ""), str(proposal.get("value") or "")
        if key not in known[parent].get("env", {}):
            return None, f"{parent} sets no limit {key}"
        if not value or re.search(r"[\s~@=]", value):
            return None, f"value {value!r} is not one word"
        return f"{parent}@{key}={value}", ""
    if kind == "shift":
        before = str(proposal.get("with") or "").strip()
        if piece not in have or before not in (*have, "end") or before == piece:
            return None, f"{parent} cannot shift {piece} before {before or 'nothing'}"
        moved = next(e for e in known[parent]["pieces"] if piece_name(e) == piece)
        entries = [e for e in known[parent]["pieces"] if e != moved]
        entries.insert(next((i for i, e in enumerate(entries) if piece_name(e) == before), len(entries)), moved)
        if entries == known[parent]["pieces"]:
            return None, f"{piece} already loads there"
        return write(entries, piece, f"{piece} before {before}"), ""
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
        said = f"{piece} -> {new}" if kind == "swap" else piece
        return write(entries, new, said), ""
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
def open_purse(cap: float, book: Path = BOOK, out: Path = OUT, tours: Path = TOURS.parent,
               usage: Path = seriesGHM.USAGE) -> seriesGHM.Purse:
    """The spend book. A new one starts from what the evolver spent before it kept a book (its ledger and tournaments)."""
    purse = seriesGHM.Purse(book, cap)
    if not book.is_file():
        plans = [plan for path in sorted(tours.rglob("*_evolver-*.txt"))
                 for plan in seriesGHM.tournament_series(path.read_text(encoding="utf-8"))]
        # PR 524's version kept its money in the ledger: a cycle's last row counts, other_cost beside agent_cost
        rows = {r.get("cycle", i): r for i, r in enumerate(ledger(out))}.values()
        old = sum(float(r.get(k) or 0) for r in rows for k in ("agent_cost", "other_cost")) + seriesGHM.spent(plans, usage)
        purse.write({"id": "before-the-book", "what": "ledger and tournaments so far", "usd": round(old, 4), "state": "paid"})
    return purse


def cycle_once(a, n: int, env: dict, purse, tour: Path, since: str, ask=None, run_tour=None,
               out: Path = OUT, drafts: Path = DRAFTS, usage: Path = seriesGHM.USAGE, exams: Path = seriesGHM.EXAMS,
               root: Path = ROOT, clock=None) -> str:
    """One cycle: 'ok', 'dry' (nothing to test), 'cap' or 'stop'."""
    ask = ask or (lambda prompt, budget: asyncio.run(ask_agent(prompt, env, a.brain, budget)))
    run_tour = run_tour or (lambda: seriesGHM.tournament(tour, cap=a.cap, environ=env, usage=usage, exams=exams))
    rows, known = ledger(out), presets(root)
    clock = clock or (lambda: time.strftime("%Y-%m-%dT%H:%M", time.gmtime()))
    parent, sheet = current_parent(a.parent, rows, known), SHEETS[a.sheet]
    prompt = PROMPT.format(sheet=Path(sheet).name, evidence=evidence(parent, rows, root))
    # a proposal is worth buying only while a run of the exam still fits behind it
    if purse.left() < PROPOSE_BUDGET + seriesGHM.run_price(sheet, a.model, parent, exams):
        return "cap"
    grant = purse.take(f"proposer {a.brain}", PROPOSE_BUDGET if purse.cap < NO_CAP else NO_CAP)
    if not grant:
        return "cap"
    text, cost = ask(prompt, grant[1])
    purse.settle(grant[0], cost)
    stamp = f"{time.strftime('%m%d%H%M', time.gmtime())}-{n}"
    proposal = parse_proposal(text)
    base = {"t": clock(), "cycle": stamp, "parent": parent, "sheet": a.sheet,
            "model": a.model, "agent_cost": round(cost if cost is not None else grant[1] if grant[1] < NO_CAP else 0.0, 4)}
    if not proposal:
        write_ledger({**base, "arm": None, "verdict": "NO PROPOSAL", "why": (text or "")[-300:]}, out)
        return "dry"
    change = change_of(proposal)
    base.update(kind=change[0], change=change, why=str(proposal.get("why", "")), fixes=str(proposal.get("fixes", "")),
                risks=str(proposal.get("risks", "")))
    if any(r.get("change") == change and r.get("verdict") in ("KEEP", "DROP", "NOT CONFIRMED")
           and all(r.get(k) == base[k] for k in ("parent", "sheet", "model")) for r in rows):
        write_ledger({**base, "arm": None, "verdict": "REPEAT", "why": f"already judged: {' '.join(change)}"}, out)
        return "dry"
    arm, why_not = build(proposal, parent, stamp, known, pieces_known(root), drafts)
    if not arm:
        write_ledger({**base, "arm": None, "verdict": "UNBUILDABLE", "why": why_not}, out)
        return "dry"
    if (drafts / f"{arm}.json").is_file():
        base["pieces"] = json.loads((drafts / f"{arm}.json").read_text(encoding="utf-8"))["pieces"]

    def bench(runs: int, from_: str) -> tuple[int, bool, dict]:
        """One round: (the bench's exit code, whether the cap stopped it, the verdict on runs after `from_`)."""
        with tour.open("a", encoding="utf-8", newline="\n") as f:
            f.write(f"series: --sheet {sheet} --model {a.model} --runs {runs} --since {from_} --arm {parent} --arm {arm}"
                    f"{' --anyway' if a.anyway else ''}\n")
        purse.write({"id": f"checks-{os.urandom(4).hex()}", "what": "key check and plan probes", "usd": CHECKS, "state": "paid"})
        code = run_tour()
        capped = code == 3 or purse.left() < purse.LEAST
        verdict = judge(sheet, a.model, parent, arm, from_, runs, usage, exams)
        if capped:                             # the last session may have been cut short by the cap: that is no verdict
            verdict["verdict"] = "NOT ENOUGH"
        return code, capped, verdict

    code, capped, verdict = bench(a.runs, since)
    if not code and verdict["verdict"] == "KEEP":
        base["screen"] = verdict
        code, capped, verdict = bench(a.confirm, clock())       # only runs that end after this minute count
        if verdict["verdict"] == "DROP":
            verdict["verdict"] = "NOT CONFIRMED"
    if verdict["verdict"] == "KEEP":
        verdict["to"] = promote(arm, parent, stamp, known, drafts)
    elif verdict["verdict"] in ("DROP", "NOT CONFIRMED"):
        (drafts / f"{arm}.json").unlink(missing_ok=True)        # this cycle wrote it; its pieces are in the ledger row
    write_ledger({**base, "arm": arm, **verdict, "bench_exit": code}, out)
    return "cap" if capped else "stop" if code else "ok"


def show(out: Path = OUT) -> str:
    rows = ledger(out)
    if not rows:
        return "no cycles yet"
    lines = [f"{r['t']}  {r.get('verdict'):<13} {r.get('arm') or '-':<45} right {r.get('right', '-')} vs "
             f"{r.get('parent_right', '-')}  $/run {r.get('cost')} vs {r.get('parent_cost')}" for r in rows]
    kept = [f"{r['arm']} (now {r['to']})" if r.get("to") else r["arm"] for r in rows if r.get("verdict") == "KEEP"]
    return "\n".join(lines + [f"KEPT: {', '.join(kept) or 'none yet'} (confirm on sonnet before any presets/use move)"])


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--go", action="store_true", help="run with no dollar cap; every cycle spends the Platform credit")
    ap.add_argument("--cap", type=float, help="run to a cap: dollars in total, every launch so far included")
    ap.add_argument("--cycles", type=int, default=1000, help="at most this many cycles")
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
        if BOOK.is_file():
            print(f"MONEY: ${seriesGHM.Purse(BOOK, NO_CAP).total():.2f} spent or held, all launches ({BOOK})")
        return 0
    if a.cap is None and a.go:
        a.cap = NO_CAP
    if a.cap is None or not a.cap > 0:
        print("usage: evolverGHM.py --go (no dollar cap) or --cap DOLLARS (the total of all launches) [...]: every cycle "
              "spends the Platform credit", file=sys.stderr)
        return 2
    limit = f" of ${a.cap:.2f}" if a.cap < NO_CAP else ""
    env, why = seriesGHM.paid_env(os.environ)
    if why:
        print(why, file=sys.stderr)
        return 2
    purse = open_purse(a.cap)
    # benchGHM.exam_ask takes every session's share here
    env.update(GHM_PURSE=str(BOOK), GHM_PURSE_CAP=str(a.cap), GHM_PURSE_EACH=str(EACH.get(a.model, EACH_OTHER)))
    since = time.strftime("%Y-%m-%dT%H:%M", time.gmtime())
    tour = TOURS / f"{time.strftime('%Y-%m-%d')}_evolver-{a.parent}.txt"
    if not tour.is_file():
        tour.write_text(f"# {time.strftime('%Y-%m-%d')} evolver: changes to {a.parent}, proposed by evolverGHM, each against "
                        f"{a.parent} on {a.sheet} ({a.model}); verdicts in workshop/lab/evolver-out/ledger.jsonl\n"
                        "bought with: Max's Claude Platform credit (evolverGHM); resume: rerun evolverGHM\n",
                        encoding="utf-8", newline="\n")
    dry = 0
    for n in range(a.cycles):
        print(f"=== cycle {n + 1}: ${purse.total():.2f}{limit} spent", flush=True)
        status = cycle_once(a, n + 1, env, purse, tour, since)
        print(show().splitlines()[-2:][0], flush=True)
        dry = dry + 1 if status == "dry" else 0
        if status in ("cap", "stop") or dry == DRY:
            print(f"=== EVOLVER stopped: {'cap reached' if status == 'cap' else status}")
            break
    print(f"MONEY: ${purse.total():.2f}{limit} spent, all launches")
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
        shifted, _ = build({"kind": "shift", "piece": "c.three", "with": "a.one"}, "par", "3", known, pieces, drafts)
        stays = [build({"kind": "shift", "piece": p, "with": w}, "par", "3", known, pieces, drafts)[0]
                 for p, w in (("a.one", "c.three"), ("c.three", "end"), ("b.two", "a.one"), ("a.one", ""))]
        built = (built and stays == [None] * 4 and shifted == "evo-3-shift-c-three"
                 and json.loads((drafts / f"{shifted}.json").read_text())["pieces"] == ["c.three", "a.one --x"])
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
        verdicts = (judge("d/s.toml", "haiku", "par", "cheap", "2026-06-01", 2, usage, exams)["verdict"] == "KEEP"
                    and judge("d/s.toml", "haiku", "par", "hair", "2026-06-01", 2, usage, exams)["verdict"] == "DROP"
                    and judge("d/s.toml", "haiku", "par", "worse", "2026-06-01", 2, usage, exams)["verdict"] == "DROP"
                    and judge("d/s.toml", "haiku", "par", "better", "2026-06-01", 2, usage, exams)["verdict"] == "DROP"
                    and judge("d/s.toml", "haiku", "par", "cheap", "2026-06-01", 3, usage, exams)["verdict"]
                    == "NOT ENOUGH")
        # one whole cycle with a stand-in agent and bench: the series line is written, the verdict lands in the ledger
        out, tour = t / "out", t / "tour.txt"
        tour.write_text("# t\n", encoding="utf-8")
        a = argparse.Namespace(parent="par", sheet="headroom", model="haiku", brain="x", runs=2, confirm=2, anyway=False,
                               cap=10.0)
        told, purse, live = [], seriesGHM.Purse(t / "book.jsonl", 20.0), root / "loadout" / "presets" / "drafts"
        def fake_ask(prompt, budget):
            told.append((prompt, budget))
            return '{"kind": "delete", "piece": "a.one", "why": "p:1", "fixes": "f", "risks": "r"}', 0.25
        def sits(*rounds):
            """A bench whose n-th call sits two runs an arm on June n+3: the candidate at rounds[n] dollars a run."""
            days = iter(enumerate(rounds, 3))
            def sit():
                told.append("bench")
                day, dollars = next(days)
                sheet = Path(SHEETS["headroom"]).name
                arm = tour.read_text(encoding="utf-8").splitlines()[-1].split("--arm ")[-1]
                with exams.open("a", encoding="utf-8") as f, usage.open("a", encoding="utf-8") as u:
                    for one, d in (("par", 1.0), ("par", 1.0), (arm, dollars), (arm, dollars)):
                        f.write(f"2026-06-0{day}T00:00 | r | haiku | 1/1 right | ${d:.2f} | {sheet} abc | arm {one}\n")
                        u.write(json.dumps({"t": f"2026-06-0{day}T00:00", "arm": one, "model": "haiku",
                                            "sheet": f"{sheet} abc", "q": "q", "verdict": "RIGHT", "cost_list_usd": 0.5}) + "\n")
                return 0
            return sit
        def go(n, ask, bench=None, purse=purse, since="2026-06-02T12:00"):
            told.clear()
            return cycle_once(a, n, {}, purse, tour, since, ask, bench or sits(0.6, 0.6), out, live, usage, exams, root,
                              lambda: "2026-06-03T12:00")
        # won the screen, lost the fresh round: not kept, its draft deleted, the parent stays, the same bet is not bought again
        add = lambda p, b: ('{"kind": "add", "piece": "b.two"}', 0.1)
        go(1, add, sits(0.6, 1.2))
        row = ledger(out)[-1]
        lost = (row["verdict"] == "NOT CONFIRMED" and told == ["bench"] * 2 and row["pieces"][-1] == "b.two"
                and row["screen"]["verdict"] == "KEEP" and row["arm"] not in presets(root)
                and current_parent("par", ledger(out), presets(root)) == "par"
                and go(1, add) == "dry" and ledger(out)[-1]["verdict"] == "REPEAT" and told == [])
        # lost the screen: no second round is bought
        lost = lost and go(1, lambda p, b: ('{"kind": "swap", "piece": "a.one", "with": "b.two"}', 0.1), sits(1.2)) == "ok" \
            and ledger(out)[-1]["verdict"] == "DROP" and told == ["bench"]
        spent, asked = purse.total(), sum(r["agent_cost"] for r in ledger(out))
        for f in (exams, usage):
            f.write_text("", encoding="utf-8")
        # won both rounds: the kept arm is a preset now, and the next cycle's parent
        status = go(1, fake_ask)
        row = ledger(out)[-1]
        cycled = (status == "ok" and abs(purse.total() - spent - 0.25 - 2 * CHECKS) < 1e-6 and row["arm"] == "par~a.one"
                  and row["verdict"] == "KEEP" and "--arm par --arm par~a.one" in tour.read_text() and told[1:] == ["bench"] * 2
                  and "PARENT par" in told[0][0] and told[0][1] == PROPOSE_BUDGET
                  and presets(root)[row["to"]]["pieces"] == ["c.three"]
                  and current_parent("par", ledger(out), presets(root)) == row["to"])
        shown = "KEPT: par~a.one (now evo-" in show(out)
        moved = promote("par@GHM_X=9", "par", "7", presets(root), live)
        mutated = presets(root)[moved]["env"] == {"GHM_X": "9"}
        go(2, lambda p, b: (told.append(p), ("no json", 0.1))[1])
        cycled = cycled and f"PARENT {row['to']}" in told[0] and ledger(out)[-1]["parent"] == row["to"]
        (out / "ledger.jsonl").write_text(json.dumps({**row, "to": None}) + "\n", encoding="utf-8")      # par is the parent again
        # the same bet again, and a proposal it cannot build, are logged and spend no bench money
        repeated = go(2, fake_ask) == "dry" and ledger(out)[-1]["verdict"] == "REPEAT" and "bench" not in told
        refused = (repeated and go(3, lambda p, b: ('{"kind": "add", "piece": "nope"}', 0.1)) == "dry"
                   and ledger(out)[-1]["verdict"] == "UNBUILDABLE" and told == [])
        # a proposer that dies unpriced is charged its whole share
        before = purse.total()
        unpriced = go(4, lambda p, b: ("proposer failed", None)) == "dry" and purse.total() == before + PROPOSE_BUDGET
        # a bench that hits the cap stops the loop with no verdict; a book with no room buys no proposal
        other = lambda p, b: ('{"kind": "mutate", "key": "GHM_X", "value": "9"}', 0.1)
        capped = (go(5, other, lambda: 3) == "cap" and ledger(out)[-1]["verdict"] == "NOT ENOUGH"
                  and go(6, fake_ask, purse=seriesGHM.Purse(purse.path, purse.total() + 1.6)) == "cap" and told == [])
        # the cap is a total: a new launch opens the same book, and a first book starts from what was spent before it
        spent_so_far = purse.total()
        total = (open_purse(20, purse.path, out, t, usage).total() == spent_so_far
                 and main([]) == 2 and main(["--cap", "0"]) == 2)
        # with no cap a proposer gets no dollar limit, and one that dies unpriced leaves the book as it was
        given, free = [], seriesGHM.Purse(t / "free.jsonl", NO_CAP)
        total = (total and go(7, lambda p, b: (given.append(b) or "proposer failed", None), purse=free) == "dry"
                 and given == [NO_CAP] and free.total() == 0.0)
        (t / "tours").mkdir()
        (t / "tours" / "2026-06-02_evolver-par.txt").write_text(tour.read_text(), encoding="utf-8")
        seeded = open_purse(20, t / "first.jsonl", out, t / "tours", usage).total()
        write_ledger({"cycle": "524", "verdict": "OPEN", "agent_cost": 1.5, "other_cost": 4.01}, t / "older")
        write_ledger({"cycle": "524", "verdict": "DROP", "agent_cost": 0.5, "other_cost": 0.01}, t / "older")
        write_ledger({"cycle": "died", "verdict": "OPEN", "agent_cost": 1.5, "other_cost": 4.01}, t / "older")
        total = total and open_purse(20, t / "older.jsonl", t / "older", t / "none", usage).total() == 6.02
        total = total and abs(seeded - (8 * 0.5 + sum(r["agent_cost"] for r in ledger(out)))) < 1e-6
        # never from a cloud session, never without a key (seriesGHM.paid_env, shared)
        keyed = seriesGHM.paid_env({"CLAUDE_CODE_REMOTE": "true", "CONSOLE_API_KEY": "k"})[0] is None
        del subprocess
    proofs = {"built": built, "drafted": drafted, "parsed": parsed, "verdicts": verdicts, "lost": lost, "cycled": cycled,
              "shown": shown, "mutated": mutated, "refused": refused, "unpriced": unpriced, "capped": capped, "total": total,
              "keyed": keyed}
    failed = [name for name, ok in proofs.items() if not ok]
    if failed:
        print("failed: " + ", ".join(failed))
    return not failed


if __name__ == "__main__":
    sys.exit(main())
