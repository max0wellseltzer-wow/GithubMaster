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
                 add a piece, delete one, swap one for another, shift one to another place in the load order, or mutate
                 one limit (env key). It answers in JSON with its bet written down first: why, what it should fix,
                 what it risks.
    3. build     code checks the proposal (the piece exists, the parent holds what it names) and turns it into a bench
                 arm: `parent~piece` (delete), `parent@KEY=value` (mutate), or a draft preset under
                 loadout/presets/experiments/drafts/evo-*.json (add, swap, shift). A change already judged is refused
    4. test      seriesGHM --tournament --cap: the candidate against its parent on one exam sheet, --runs each, on the
                 cheap screening model; the parent's runs are shared by every cycle of the session
    5. judge     code, never the agent: KEEP when the candidate is right as often as the parent and cheaper per run,
                 or right more often at under 10% more cost; DROP otherwise; NOT ENOUGH when runs are short.
                 The verdict lands in evolver-out/ledger.jsonl, which the next cycle's proposer reads.

Money. Everything bills the key in CONSOLE_API_KEY (or ANTHROPIC_API_KEY), through seriesGHM.paid_env: never the plan,
and never from a Claude Code cloud session (refused there). --cap is the TOTAL this PC's evolver may ever spend, not a
launch's: every proposer and every exam session takes its share from one book, ~/.githubmaster/evolver-money.jsonl
(seriesGHM.Purse), before it starts, and is held to that share by --max-budget-usd. No cap above LIMIT is taken. What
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
LIMIT = 120.0                  # $ in total, all launches together (Max, 2026-12-21: "a hard spending cap of $120")
BOOK = Path(os.environ.get("GHM_DATA") or Path.home() / ".githubmaster") / "evolver-money.jsonl"
CHECKS = 0.02                  # $ booked a cycle for the bench's own key check and plan probes (~$0.001 each)
DRY = 3                        # cycles in a row with nothing to test before the loop stops paying for proposals
PROPOSE_BUDGET = 1.50          # $ one proposer session may spend (--max-budget-usd)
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


def evidence(parent: str, rows: list[dict], root: Path = ROOT) -> str:
    """What the proposer is told: the parent, the tools' own reports (cut), and every past cycle's bet and verdict."""
    import subprocess
    def run(*cmd, cut=2500):
        try:
            done = subprocess.run([sys.executable, "-B", *cmd], cwd=root, capture_output=True, text=True, timeout=300,
                                  encoding="utf-8", errors="replace")
            return (done.stdout or done.stderr)[-cut:]
        except (OSError, subprocess.TimeoutExpired) as e:
            return f"(could not run: {e})"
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
                                 permission_mode="dontAsk", setting_sources=[], max_turns=40, max_budget_usd=budget,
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


def draft(base: dict, parent: str, cycle: str, proposal: dict, entries: list, piece: str, said: str, drafts: Path) -> str:
    """Write the parent with these pieces as a draft preset; its name."""
    name = f"evo-{cycle}-{proposal['kind']}-{re.sub(r'[^a-z0-9]+', '-', piece.lower()).strip('-')}"
    drafts.mkdir(parents=True, exist_ok=True)
    new = {**{k: v for k, v in base.items() if k != "pieces"}, "name": name, "pieces": entries,
           "for": f"Draft by evolverGHM (cycle {cycle}): {parent} with {proposal['kind']} {said}. "
                  f"Why: {str(proposal.get('why', ''))[:300]}"}
    (drafts / f"{name}.json").write_text(json.dumps(new, indent=2) + "\n", encoding="utf-8", newline="\n")
    return name


def build(proposal: dict, parent: str, cycle: str, known: dict, pieces: set[str], drafts: Path = DRAFTS) -> tuple:
    """(arm, '') or (None, why the proposal cannot be built). An add, swap or shift writes a draft preset."""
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
    if kind == "shift":
        before = str(proposal.get("with") or "").strip()
        if piece not in have or before not in (*have, "end") or before == piece:
            return None, f"{parent} cannot shift {piece} before {before or 'nothing'}"
        moved = next(e for e in known[parent]["pieces"] if piece_name(e) == piece)
        entries = [e for e in known[parent]["pieces"] if e != moved]
        entries.insert(next((i for i, e in enumerate(entries) if piece_name(e) == before), len(entries)), moved)
        if entries == known[parent]["pieces"]:
            return None, f"{piece} already loads there"
        return draft(known[parent], parent, cycle, proposal, entries, piece, f"{piece} before {before}", drafts), ""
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
        return draft(known[parent], parent, cycle, proposal, entries, new, said, drafts), ""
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
    keep = (cs >= ps and ccost < pcost) or (cs > ps and ccost <= pcost * (1 + SLACK))
    return {**row, "verdict": "KEEP" if keep else "DROP"}


# ------------------------------------------------------------------ the loop
def open_purse(cap: float, book: Path = BOOK, out: Path = OUT, tours: Path = TOURS.parent,
               usage: Path = seriesGHM.USAGE) -> seriesGHM.Purse:
    """The spend book. A new one starts from what the evolver spent before it kept a book (its ledger and tournaments)."""
    purse = seriesGHM.Purse(book, cap)
    if not book.is_file():
        plans = [plan for path in sorted(tours.rglob("*_evolver-*.txt"))
                 for plan in seriesGHM.tournament_series(path.read_text(encoding="utf-8"))]
        old = sum(float(r.get("agent_cost") or 0) for r in ledger(out)) + seriesGHM.spent(plans, usage)
        purse.write({"id": "before-the-book", "what": "ledger and tournaments so far", "usd": round(old, 4), "state": "paid"})
    return purse


def cycle_once(a, n: int, env: dict, purse, tour: Path, since: str, ask=None, run_tour=None,
               out: Path = OUT, drafts: Path = DRAFTS, usage: Path = seriesGHM.USAGE, exams: Path = seriesGHM.EXAMS,
               root: Path = ROOT) -> str:
    """One cycle: 'ok', 'dry' (nothing to test), 'cap' or 'stop'."""
    ask = ask or (lambda prompt, budget: asyncio.run(ask_agent(prompt, env, a.brain, budget)))
    run_tour = run_tour or (lambda: seriesGHM.tournament(tour, cap=a.cap, environ=env, usage=usage, exams=exams))
    rows, known = ledger(out), presets(root)
    sheet = SHEETS[a.sheet]
    prompt = PROMPT.format(sheet=Path(sheet).name, evidence=evidence(a.parent, rows, root))
    # a proposal is worth buying only while a run of the exam still fits behind it
    if purse.left() < PROPOSE_BUDGET + seriesGHM.run_price(sheet, a.model, a.parent, exams):
        return "cap"
    grant = purse.take(f"proposer {a.brain}", PROPOSE_BUDGET)
    if not grant:
        return "cap"
    text, cost = ask(prompt, grant[1])
    purse.settle(grant[0], cost)
    stamp = f"{time.strftime('%m%d%H%M', time.gmtime())}-{n}"
    proposal = parse_proposal(text)
    base = {"t": time.strftime("%Y-%m-%dT%H:%M", time.gmtime()), "cycle": stamp, "parent": a.parent, "sheet": a.sheet,
            "model": a.model, "agent_cost": round(grant[1] if cost is None else cost, 4)}
    if not proposal:
        write_ledger({**base, "arm": None, "verdict": "NO PROPOSAL", "why": (text or "")[-300:]}, out)
        return "dry"
    change = change_of(proposal)
    base.update(kind=change[0], change=change, why=str(proposal.get("why", "")), fixes=str(proposal.get("fixes", "")),
                risks=str(proposal.get("risks", "")))
    if any(r.get("change") == change and r.get("verdict") in ("KEEP", "DROP")
           and all(r.get(k) == base[k] for k in ("parent", "sheet", "model")) for r in rows):
        write_ledger({**base, "arm": None, "verdict": "REPEAT", "why": f"already judged: {' '.join(change)}"}, out)
        return "dry"
    arm, why_not = build(proposal, a.parent, stamp, known, pieces_known(root), drafts)
    if not arm:
        write_ledger({**base, "arm": None, "verdict": "UNBUILDABLE", "why": why_not}, out)
        return "dry"
    with tour.open("a", encoding="utf-8", newline="\n") as f:
        f.write(f"series: --sheet {sheet} --model {a.model} --runs {a.runs} --since {since} --arm {a.parent} --arm {arm}"
                f"{' --anyway' if a.anyway else ''}\n")
    purse.write({"id": f"checks-{os.urandom(4).hex()}", "what": "key check and plan probes", "usd": CHECKS, "state": "paid"})
    code = run_tour()
    capped = code == 3 or purse.left() < purse.LEAST
    verdict = judge(sheet, a.model, a.parent, arm, since, a.runs, usage, exams)
    if capped:                                 # the last session may have been cut short by the cap: that is no verdict
        verdict["verdict"] = "NOT ENOUGH"
    write_ledger({**base, "arm": arm, **verdict, "bench_exit": code}, out)
    return "cap" if capped else "stop" if code else "ok"


def show(out: Path = OUT) -> str:
    rows = ledger(out)
    if not rows:
        return "no cycles yet"
    lines = [f"{r['t']}  {r.get('verdict'):<11} {r.get('arm') or '-':<45} right {r.get('right', '-')} vs "
             f"{r.get('parent_right', '-')}  $/run {r.get('cost')} vs {r.get('parent_cost')}" for r in rows]
    kept = [r["arm"] for r in rows if r.get("verdict") == "KEEP"]
    return "\n".join(lines + [f"KEPT: {', '.join(kept) or 'none yet'} (confirm on sonnet before any presets/use move)"])


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--cap", type=float, help=f"dollars in total, every launch so far included; at most {LIMIT:.0f}")
    ap.add_argument("--cycles", type=int, default=1000, help="at most this many cycles (default: until the cap)")
    ap.add_argument("--parent", default="keel", help="the preset every change is made to and judged against")
    ap.add_argument("--sheet", default="headroom", choices=sorted(SHEETS))
    ap.add_argument("--model", default="haiku", help="the model that sits the exam (cheap screening)")
    ap.add_argument("--brain", default="sonnet", help="the model that proposes")
    ap.add_argument("--runs", type=int, default=3, help="runs an arm before a verdict")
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
            print(f"MONEY: ${seriesGHM.Purse(BOOK, LIMIT).total():.2f} spent or held, all launches ({BOOK})")
        return 0
    if not a.cap or not 0 < a.cap <= LIMIT:
        print(f"usage: evolverGHM.py --cap DOLLARS [...]: every cycle spends the Platform credit; the cap is the total of "
              f"all launches, at most {LIMIT:.0f}", file=sys.stderr)
        return 2
    env, why = seriesGHM.paid_env(os.environ)
    if why:
        print(why, file=sys.stderr)
        return 2
    purse = open_purse(a.cap)
    env.update(GHM_PURSE=str(BOOK), GHM_PURSE_CAP=str(a.cap))     # benchGHM.exam_ask takes every session's share here
    since = time.strftime("%Y-%m-%dT%H:%M", time.gmtime())
    tour = TOURS / f"{time.strftime('%Y-%m-%d')}_evolver-{a.parent}.txt"
    if not tour.is_file():
        tour.write_text(f"# {time.strftime('%Y-%m-%d')} evolver: changes to {a.parent}, proposed by evolverGHM, each against "
                        f"{a.parent} on {a.sheet} ({a.model}); verdicts in workshop/lab/evolver-out/ledger.jsonl\n"
                        "bought with: Max's Claude Platform credit (evolverGHM --cap); resume: rerun evolverGHM\n",
                        encoding="utf-8", newline="\n")
    dry = 0
    for n in range(a.cycles):
        print(f"=== cycle {n + 1}: ${purse.total():.2f} of ${a.cap:.2f} spent", flush=True)
        status = cycle_once(a, n + 1, env, purse, tour, since)
        print(show().splitlines()[-2:][0], flush=True)
        dry = dry + 1 if status == "dry" else 0
        if status in ("cap", "stop") or dry == DRY:
            print(f"=== EVOLVER stopped: {'cap reached' if status == 'cap' else status}")
            break
    print(f"MONEY: ${purse.total():.2f} of ${a.cap:.2f} spent, all launches")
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
        verdicts = (judge("d/s.toml", "haiku", "par", "cheap", "2026-06-01", 2, usage, exams)["verdict"] == "KEEP"
                    and judge("d/s.toml", "haiku", "par", "worse", "2026-06-01", 2, usage, exams)["verdict"] == "DROP"
                    and judge("d/s.toml", "haiku", "par", "better", "2026-06-01", 2, usage, exams)["verdict"] == "DROP"
                    and judge("d/s.toml", "haiku", "par", "cheap", "2026-06-01", 3, usage, exams)["verdict"]
                    == "NOT ENOUGH")
        # one whole cycle with a stand-in agent and bench: the series line is written, the verdict lands in the ledger
        out, tour = t / "out", t / "tour.txt"
        tour.write_text("# t\n", encoding="utf-8")
        a = argparse.Namespace(parent="par", sheet="headroom", model="haiku", brain="x", runs=2, anyway=False, cap=10.0)
        told, purse = [], seriesGHM.Purse(t / "book.jsonl", 20.0)
        def fake_ask(prompt, budget):
            told.append((prompt, budget))
            return '{"kind": "delete", "piece": "a.one", "why": "p:1", "fixes": "f", "risks": "r"}', 0.25
        def fake_bench():
            told.append("bench")
            sheet = Path(SHEETS["headroom"]).name
            with exams.open("a", encoding="utf-8") as f:
                for arm, d in (("par", 1.0), ("par", 1.0), ("par~a.one", 0.6), ("par~a.one", 0.6)):
                    f.write(f"2026-06-03T00:00 | r | haiku | 1/1 right | ${d:.2f} | {sheet} abc | arm {arm}\n")
            with usage.open("a", encoding="utf-8") as u:
                for arm in ("par", "par", "par~a.one", "par~a.one"):
                    u.write(json.dumps({"t": "2026-06-03T00:00", "arm": arm, "model": "haiku", "sheet": f"{sheet} abc",
                                        "q": "q", "verdict": "RIGHT", "cost_list_usd": 0.5}) + "\n")
            return 0
        def go(n, ask, bench=fake_bench, purse=purse):
            told.clear()
            return cycle_once(a, n, {}, purse, tour, "2026-06-02T12:00", ask, bench, out, drafts, usage, exams, root)
        status = go(1, fake_ask)
        row = ledger(out)[-1]
        cycled = (status == "ok" and purse.total() == 0.25 + CHECKS and row["arm"] == "par~a.one" and row["verdict"] == "KEEP"
                  and "--arm par --arm par~a.one" in tour.read_text() and told[1] == "bench"
                  and "PARENT par" in told[0][0] and told[0][1] == PROPOSE_BUDGET)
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
                  and go(6, fake_ask, purse=seriesGHM.Purse(purse.path, purse.total() + 2.5)) == "cap" and told == [])
        # the cap is a total: a new launch opens the same book, and a first book starts from what was spent before it
        spent_so_far = purse.total()
        total = (open_purse(20, purse.path, out, t, usage).total() == spent_so_far
                 and main(["--cap", str(LIMIT + 1)]) == 2)
        (t / "tours").mkdir()
        (t / "tours" / "2026-06-02_evolver-par.txt").write_text(tour.read_text(), encoding="utf-8")
        seeded = open_purse(20, t / "first.jsonl", out, t / "tours", usage).total()
        total = total and abs(seeded - (4 * 0.5 + sum(r["agent_cost"] for r in ledger(out)))) < 1e-6
        shown = "KEPT: par~a.one" in show(out)
        # never from a cloud session, never without a key (seriesGHM.paid_env, shared)
        keyed = seriesGHM.paid_env({"CLAUDE_CODE_REMOTE": "true", "CONSOLE_API_KEY": "k"})[0] is None
        del subprocess
    return built and drafted and parsed and verdicts and cycled and refused and unpriced and capped and total and shown and keyed


if __name__ == "__main__":
    sys.exit(main())
