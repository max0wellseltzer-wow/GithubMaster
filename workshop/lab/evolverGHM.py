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
                 cheap screening model; the parent's runs are shared by every cycle of the session
    5. judge     code, never the agent: KEEP when the candidate is right as often as the parent and cheaper per run,
                 or right more often at under 10% more cost; DROP otherwise; NOT ENOUGH when runs are short.
                 The verdict lands in evolver-out/ledger.jsonl, which the next cycle's proposer reads.

Money. Everything bills the key in CONSOLE_API_KEY (or ANTHROPIC_API_KEY), through seriesGHM.paid_env: never the plan,
and never from a Claude Code cloud session (refused there). The proposer runs with --max-budget-usd; the bench runs
stop under the cap left after every proposer's cost (seriesGHM's cap). Nothing is committed and nothing in presets/use
changes: a KEEP is a draft and a ledger line for a person (or a later session) to promote with a sonnet confirmation.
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


async def ask_agent(prompt: str, env: dict, brain: str, budget: float) -> tuple[str, float]:
    """(the proposer's last text, its cost in $): one read-only Agent SDK session from the repo root."""
    from claude_agent_sdk import ClaudeAgentOptions, ResultMessage, query
    options = ClaudeAgentOptions(model=brain, cwd=str(ROOT), allowed_tools=["Read", "Grep", "Glob"],
                                 disallowed_tools=["Bash", "Edit", "Write", "WebFetch", "WebSearch", "Agent"],
                                 permission_mode="dontAsk", setting_sources=[], max_turns=40, max_budget_usd=budget,
                                 env=env)
    text, cost = "", 0.0
    async for message in query(prompt=prompt, options=options):
        if isinstance(message, ResultMessage):
            text, cost = str(message.result or ""), float(message.total_cost_usd or 0)
    return text, cost


# ------------------------------------------------------------------ build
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
        name = f"evo-{cycle}-{kind}-{re.sub(r'[^a-z0-9]+', '-', new.lower()).strip('-')}"
        drafts.mkdir(parents=True, exist_ok=True)
        draft = {**{k: v for k, v in known[parent].items() if k != "pieces"}, "name": name, "pieces": entries,
                 "for": f"Draft by evolverGHM (cycle {cycle}): {parent} with {kind} {piece}"
                        f"{' -> ' + new if kind == 'swap' else ''}. Why: {str(proposal.get('why', ''))[:300]}"}
        (drafts / f"{name}.json").write_text(json.dumps(draft, indent=2) + "\n", encoding="utf-8", newline="\n")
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
    keep = (cs >= ps and ccost < pcost) or (cs > ps and ccost <= pcost * (1 + SLACK))
    return {**row, "verdict": "KEEP" if keep else "DROP"}


# ------------------------------------------------------------------ the loop
def cycle_once(a, n: int, env: dict, spent_agent: float, tour: Path, since: str, ask=None, run_tour=None,
               out: Path = OUT, drafts: Path = DRAFTS, usage: Path = seriesGHM.USAGE, exams: Path = seriesGHM.EXAMS,
               root: Path = ROOT) -> tuple[str, float]:
    """One cycle. Returns (status, $ the proposer spent): 'ok', 'cap' or 'stop'."""
    ask = ask or (lambda prompt: asyncio.run(ask_agent(prompt, env, a.brain, min(PROPOSE_BUDGET, a.cap - spent_agent))))
    run_tour = run_tour or (lambda cap: seriesGHM.tournament(tour, cap=cap, usage=usage, exams=exams))
    rows, known = ledger(out), presets(root)
    sheet = SHEETS[a.sheet]
    prompt = PROMPT.format(sheet=Path(sheet).name, evidence=evidence(a.parent, rows, root))
    text, cost = ask(prompt)
    stamp = f"{time.strftime('%m%d%H%M', time.gmtime())}-{n}"
    proposal = parse_proposal(text)
    base = {"t": time.strftime("%Y-%m-%dT%H:%M", time.gmtime()), "cycle": stamp, "parent": a.parent, "sheet": a.sheet,
            "model": a.model, "agent_cost": round(cost, 4)}
    if not proposal:
        write_ledger({**base, "arm": None, "verdict": "NO PROPOSAL", "why": (text or "")[-300:]}, out)
        return "ok", cost
    arm, why_not = build(proposal, a.parent, stamp, known, pieces_known(root), drafts)
    base.update(kind=proposal.get("kind"), why=str(proposal.get("why", "")), fixes=str(proposal.get("fixes", "")),
                risks=str(proposal.get("risks", "")))
    if not arm:
        write_ledger({**base, "arm": None, "verdict": "UNBUILDABLE", "why": why_not}, out)
        return "ok", cost
    with tour.open("a", encoding="utf-8", newline="\n") as f:
        f.write(f"series: --sheet {sheet} --model {a.model} --runs {a.runs} --since {since} --arm {a.parent} --arm {arm}"
                f"{' --anyway' if a.anyway else ''}\n")
    code = run_tour(a.cap - spent_agent - cost)
    verdict = judge(sheet, a.model, a.parent, arm, since, a.runs, usage, exams)
    write_ledger({**base, "arm": arm, **verdict, "bench_exit": code}, out)
    return ("cap" if code == 3 else "stop" if code else "ok"), cost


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
    ap.add_argument("--cap", type=float, help="dollars for the whole session: proposers and bench runs together")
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
        return 0
    if not a.cap or a.cap <= 0:
        print("usage: evolverGHM.py --cap DOLLARS [...]: every cycle spends the Platform credit", file=sys.stderr)
        return 2
    env, why = seriesGHM.paid_env(os.environ)
    if why:
        print(why, file=sys.stderr)
        return 2
    since = time.strftime("%Y-%m-%dT%H:%M", time.gmtime())
    tour = TOURS / f"{time.strftime('%Y-%m-%d')}_evolver-{a.parent}.txt"
    if not tour.is_file():
        tour.write_text(f"# {time.strftime('%Y-%m-%d')} evolver: changes to {a.parent}, proposed by evolverGHM, each against "
                        f"{a.parent} on {a.sheet} ({a.model}); verdicts in workshop/lab/evolver-out/ledger.jsonl\n"
                        "bought with: Max's Claude Platform credit (evolverGHM --cap); resume: rerun evolverGHM\n",
                        encoding="utf-8", newline="\n")
    spent_agent = sum(float(r.get("agent_cost") or 0) for r in ledger() if r.get("t", "") >= since)
    for n in range(a.cycles):
        if a.cap - spent_agent - seriesGHM.spent(seriesGHM.tournament_series(tour.read_text(encoding="utf-8"))) < 2:
            print("=== EVOLVER: cap reached")
            break
        print(f"=== cycle {n + 1}", flush=True)
        status, cost = cycle_once(a, n + 1, env, spent_agent, tour, since)
        spent_agent += cost
        print(show().splitlines()[-2], flush=True)
        if status != "ok":
            print(f"=== EVOLVER stopped: {status}")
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
        verdicts = (judge("d/s.toml", "haiku", "par", "cheap", "2026-06-01", 2, usage, exams)["verdict"] == "KEEP"
                    and judge("d/s.toml", "haiku", "par", "worse", "2026-06-01", 2, usage, exams)["verdict"] == "DROP"
                    and judge("d/s.toml", "haiku", "par", "better", "2026-06-01", 2, usage, exams)["verdict"] == "DROP"
                    and judge("d/s.toml", "haiku", "par", "cheap", "2026-06-01", 3, usage, exams)["verdict"]
                    == "NOT ENOUGH")
        # one whole cycle with a stand-in agent and bench: the series line is written, the verdict lands in the ledger
        out, tour = t / "out", t / "tour.txt"
        tour.write_text("# t\n", encoding="utf-8")
        a = argparse.Namespace(parent="par", sheet="headroom", model="haiku", brain="x", runs=2, anyway=False, cap=10.0)
        told = []
        def fake_ask(prompt):
            told.append(prompt)
            return '{"kind": "delete", "piece": "a.one", "why": "p:1", "fixes": "f", "risks": "r"}', 0.25
        def fake_bench(cap):
            told.append(cap)
            sheet = Path(SHEETS["headroom"]).name
            with exams.open("a", encoding="utf-8") as f:
                for arm, d in (("par", 1.0), ("par", 1.0), ("par~a.one", 0.6), ("par~a.one", 0.6)):
                    f.write(f"2026-06-03T00:00 | r | haiku | 1/1 right | ${d:.2f} | {sheet} abc | arm {arm}\n")
            with usage.open("a", encoding="utf-8") as u:
                for arm in ("par", "par", "par~a.one", "par~a.one"):
                    u.write(json.dumps({"t": "2026-06-03T00:00", "arm": arm, "model": "haiku", "sheet": f"{sheet} abc",
                                        "q": "q", "verdict": "RIGHT"}) + "\n")
            return 0
        status, cost = cycle_once(a, 1, {}, 0.0, tour, "2026-06-02T12:00", fake_ask, fake_bench, out, drafts, usage,
                                  exams, root)
        row = ledger(out)[-1]
        cycled = (status == "ok" and cost == 0.25 and row["arm"] == "par~a.one" and row["verdict"] == "KEEP"
                  and "--arm par --arm par~a.one" in tour.read_text() and told[1] == 9.75 and "PARENT par" in told[0])
        # a proposal it cannot build is logged and spends no bench money
        told.clear()
        cycle_once(a, 2, {}, 0.0, tour, "2026-06-02T12:00", lambda p: ('{"kind": "add", "piece": "nope"}', 0.1),
                   fake_bench, out, drafts, usage, exams, root)
        refused = ledger(out)[-1]["verdict"] == "UNBUILDABLE" and told == []
        # a bench that hits the cap stops the loop
        capped = cycle_once(a, 3, {}, 0.0, tour, "2026-06-02T12:00", fake_ask, lambda cap: 3, out, drafts, usage,
                            exams, root)[0] == "cap"
        shown = "KEPT: par~a.one" in show(out)
        # never from a cloud session, never without a key (seriesGHM.paid_env, shared)
        keyed = seriesGHM.paid_env({"CLAUDE_CODE_REMOTE": "true", "CONSOLE_API_KEY": "k"})[0] is None
        del subprocess
    return built and drafted and parsed and verdicts and cycled and refused and capped and shown and keyed


if __name__ == "__main__":
    sys.exit(main())
