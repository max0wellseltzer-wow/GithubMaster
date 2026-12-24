"""evolveGHM.py: every edit to a piece is a bet written down before the bench runs, and the next bench run settles it.
Reads usage.txt; writes only changes.txt. No session, no tokens.

    python -B workshop/bench/evolveGHM.py diff <sheet> <arm>          what moved between the arm's last two versions
    python -B workshop/bench/evolveGHM.py diff <sheet> <arm> --why <q> one question's rows: how each run went, its transcript
    python -B workshop/bench/evolveGHM.py bet <sheet> <arm> --piece <kind/thing/variant> --level <level>
              --failed "<evidence>" --cause "<why it failed>" --fix "<what the edit does>"
              --fixes q1,q2 --risks q3,q4 [--cheaper] [--transfer <second sheet>]
    python -B workshop/bench/evolveGHM.py settle                      judge every open bet that has new rows
    python -B workshop/bench/evolveGHM.py show                        every bet, its verdict, and the receipt it gives
    python -S -B workshop/bench/evolveGHM.py audit                    changes.txt intact: locks match, ids once (the gate)
    python -B workshop/bench/evolveGHM.py clinic [<folder>] [--sheet S] [--arm A]   run `ghm clinic` on the folder (default: this repo)
              and print one `bet` line per kind of finding, ready for a bench to decide (writes nothing; fill the `<q>` ids from `diff`)
    python -B workshop/bench/evolveGHM.py --selftest

The loop, taken from Agentic Harness Engineering (brain/harnesses/agentic-harness-engineering) and run on this bench.
How each AHE idea maps onto GithubMaster: workshop/research/2026-11-28_ahe-hybrid/MAP.md.
  1. bench   benchGHM.py --exam ... --arm <preset>       rows land in usage.txt, stamped with the arm's pieces_sha
  2. look    diff <sheet> <arm>, then --why <q>          what flipped, regressed, held, or is noise; then how a run went
  3. bet     bet ... BEFORE editing the piece            evidence, cause, fix, level, what it fixes, what it risks
  4. edit    change the piece; its pieces_sha changes    rows with the old sha are the before, the new sha the after
  5. bench   the same sheet, arm and model again
  6. settle  settle                                      EFFECTIVE, PARTLY, MIXED, HARMFUL or NO EFFECT, and what to do
  7. bless   bench the arm on the --transfer sheet too   an EFFECTIVE bet that held there is a receipt blessGHM checks

Incidents are a sheet too: benchGHM.py --incidents adds a usage row per replay (arm incidents:<where>, sheet
incidents.txt, question = the id in INCIDENTS.md), so a guard edit is bet on and settled like a piece on an exam.

Why a bet is written first: a prediction told after the result fits any result (21-syn.md, bench.lock). A bet is
hashed when made; settle counts only rows of a new sha run after the bet on the bet's model, and names the rest.

The level is HOW an edit acts, AHE's component level, which a piece's kind does not say (a kit can add a rule
text, a tool or a hook). From advice to force: LEVELS. The same question missed twice at one level: try another.

Rules kept from AHE:
  - a bet must name at least one question at risk: an edit that can break nothing is not looked at closely enough
  - a question both RIGHT and WRONG under one version is noise: it cannot be bet on, and does not count
  - fix regressions before new bets: diff lists them first, settle names those no bet foresaw
  - a piece must not name the question it is bet to fix: that is the answer, not a mechanism
  - NO ANSWER is a failure (AHE counts a timeout as one); NO KEY is the grader's fault and is left out
Rules this bench adds to AHE's:
  - a cheap WRONG is a loss (armsGHM): cost is reported beside the verdict, never instead of it
  - AHE cannot say which file broke a question; a leave-one-out arm <preset>~<piece> can (benchGHM.py --rent)
  - before and after more than 7 days apart is STALE (--rent's rule): the model or the machine may have moved
Rolling back is left to Max: settle prints the git command; it never runs it.
"""
import hashlib
import importlib.util
import json
import re
import statistics
import subprocess
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
LOADOUT = HERE.parents[1] / "loadout"
CHANGES = HERE / "changes.txt"      # one JSON row per bet or settlement, append-only, like usage.txt
GRADED = {"RIGHT": "RIGHT", "WRONG": "WRONG", "NO ANSWER": "WRONG"}     # NO KEY and the rest are not a grade
LEVELS = {   # how an edit acts, from advice the model may ignore to a refusal it cannot pass (AHE's levels, ours)
    "text": "words the model reads: a rule, CLAUDE.md, a skill or tool description (AHE: prompt, tool_desc, skill)",
    "memory": "what is carried to the next session: a card, a ledger, a handoff (AHE: long-term memory)",
    "tool": "a program the model calls, or the output it gets back (AHE: tool_impl)",
    "setting": "settings.json, env, the model or plugins a session runs with (AHE: code_agent.yaml)",
    "hook": "code in the loop that adds or changes what the model sees (AHE: middleware)",
    "gate": "a check that sends a session back until it passes (AHE: none; the Stop gate)",
    "guard": "a refusal before the action (AHE: none; a PreToolUse deny)",
}
NEXT_STEP = {"EFFECTIVE": "keep", "PARTLY": "keep; look again at the questions it missed",
             "MIXED": "redesign: it fixed some and broke a question it named",
             "HARMFUL": "roll back now: it broke a question it named and fixed none",
             "NO EFFECT": "roll back: nothing it predicted came true"}
STALE_DAYS = 7


def sibling(name: str):
    """A tool beside this one, loaded by its path (the bench's way: no package, no sys.path)."""
    spec = importlib.util.spec_from_file_location(name, HERE / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def pick_sheet(rows: list, want: str) -> str:
    labels = sorted({r["sheet"] for r in rows if want in r["sheet"]})
    if want in labels:
        return want
    if len(labels) != 1:
        raise SystemExit(f"REFUSED: '{want}' names {len(labels)} sheets" + (": " + "; ".join(labels) if labels else ""))
    return labels[0]


def versions(rows: list, sheet: str, arm: str, model: str = "") -> list[tuple[str, list]]:
    """[(pieces_sha, graded rows)] for one arm on one sheet (and model, if named), oldest version first."""
    by = defaultdict(list)
    for r in rows:
        if r["sheet"] == sheet and r["arm"] == arm and r.get("verdict") in GRADED and (not model or r.get("model") == model):
            by[r.get("pieces_sha")].append(r)
    return sorted(by.items(), key=lambda kv: min(r["t"] for r in kv[1]))


def qname(r: dict) -> str:
    return f"{r['q']}@{r['phase']}" if r.get("phase") else r["q"]


def score(rs: list) -> dict:
    """question -> 'pass', 'fail' or 'unstable' (both grades under one version)."""
    seen = defaultdict(set)
    for r in (r for r in rs if r.get("verdict") in GRADED):
        seen[qname(r)].add(GRADED[r["verdict"]])
    return {q: "unstable" if len(v) > 1 else "pass" if v == {"RIGHT"} else "fail" for q, v in seen.items()}


def moved(before: list, after: list) -> dict:
    """AHE's transition table, per question asked under both versions."""
    a, b = score(before), score(after)
    out = {k: [] for k in ("regressed", "flipped", "unstable", "stable_fail", "stable_pass")}
    for q in sorted(set(a) & set(b)):
        key = ("unstable" if "unstable" in (a[q], b[q]) else "regressed" if (a[q], b[q]) == ("pass", "fail")
               else "flipped" if (a[q], b[q]) == ("fail", "pass") else "stable_" + b[q])
        out[key].append(q)
    held = len(out["stable_pass"]) + len(out["regressed"])
    out["retention"] = len(out["stable_pass"]) / held if held else None
    out["net"] = len(out["flipped"]) - len(out["regressed"])
    out["cost"] = tuple(statistics.mean(r["cost_list_usd"] for r in rs) for rs in (before, after))
    runs = [sum(qname(r) == q for r in rs) for rs in (before, after) for q in {qname(r) for r in rs}]
    out["once"] = bool(runs) and min(runs) < 2
    return out


def how_it_went(r: dict) -> str:
    """AHE's first digest layer without a model reading the trace: what the row already counted about the run."""
    said = [f"{r.get(k)} {k.replace('_', ' ')}" for k in ("turns", "tool_calls", "rereads", "denials", "compactions")
            if r.get(k)]
    return ", ".join(said + ([f"stop {r['stop']}"] if r.get("stop") else []) + ([f"checks {r['checks']}"] if r.get("checks") else []))


def diff_lines(rows: list, sheet: str, arm: str, why: str = "") -> list[str]:
    vs = versions(rows, sheet, arm)
    lines = [f"{sheet} | {arm} | {len(vs)} versions: " + ", ".join(f"{sha} ({len(rs)} rows)" for sha, rs in vs)]
    if why:
        for sha, rs in vs:
            for r in rs:
                if qname(r) == why:
                    lines.append(f"  {sha} {r['t']} {r['verdict']:9} ${r['cost_list_usd']:.3f} {r.get('model', '?')} | {how_it_went(r)}")
                    lines.append(f"      {r.get('transcript', '(no transcript)')}")
        return lines
    if len(vs) < 2:
        return lines + ["only one version: nothing to compare yet"]
    (old, before), (new, after) = vs[-2], vs[-1]
    m = moved(before, after)
    lines.append(f"{old} -> {new}: net {m['net']:+d}, retention " + (f"{m['retention']:.0%}" if m["retention"] is not None else "n/a")
                 + f", mean cost ${m['cost'][0]:.3f} -> ${m['cost'][1]:.3f}")
    for key, say in (("regressed", "REGRESSED, fix these first"), ("flipped", "flipped to RIGHT"),
                     ("unstable", "unstable, noise: do not bet on these"), ("stable_fail", "still WRONG"),
                     ("stable_pass", "held RIGHT, protect")):
        if m[key]:
            lines.append(f"  {say}: " + ", ".join(m[key]))
    models = {r.get("model") for r in before + after}
    if len(models) > 1:
        lines.append(f"  mixed models {sorted(map(str, models))}: a bet compares one model only")
    if m["once"]:
        lines.append("  some questions ran once under a version: noise cannot show; bench them again, or test with --paired")
    return lines


def git_head() -> str:
    return subprocess.run(["git", "rev-parse", "HEAD"], cwd=HERE, capture_output=True, text=True).stdout.strip()


def read_changes(path: Path = CHANGES) -> list[dict]:
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip() and not x.startswith("#")] if path.is_file() else []


def record(row: dict, path: Path = CHANGES) -> None:
    with path.open("a", encoding="utf-8", newline="\n") as out:
        out.write(json.dumps(row) + "\n")


def make_bet(rows: list, sheet: str, arm: str, fields: dict, sha_now: str, bets: list) -> dict:
    """The bet row, or SystemExit with what is missing. sha_now is the arm's pieces_sha before the edit."""
    missing = [k for k in ("piece", "level", "failed", "cause", "fix") if not fields.get(k)]
    if missing or not fields.get("fixes") or not fields.get("risks"):
        raise SystemExit("REFUSED: a bet needs --piece, --level, --failed, --cause, --fix, --fixes and --risks; missing: "
                         + ", ".join(missing + [k for k in ("fixes", "risks") if not fields.get(k)]))
    if fields["level"] not in LEVELS:
        raise SystemExit("REFUSED: --level is one of: " + "; ".join(f"{k} = {v}" for k, v in LEVELS.items()))
    latest = dict(versions(rows, sheet, arm)).get(sha_now, [])
    if not latest:
        raise SystemExit(f"REFUSED: {arm} as its pieces are now ({sha_now}) has no rows on {sheet}: bench it first, "
                         "so the bet has a before")
    noise = [q for q in fields["fixes"] if score(latest).get(q) == "unstable"]
    if noise:
        raise SystemExit("REFUSED: unstable under this version, noise not signal: " + ", ".join(noise))
    row = {"type": "bet", "id": f"chg-{1 + sum(b['type'] == 'bet' for b in bets)}", "t": fields["t"], "sheet": sheet,
           "arm": arm, "model": Counter(r.get("model") for r in latest).most_common(1)[0][0], "before_sha": sha_now,
           "git": fields.get("git", ""), **{k: fields[k] for k in ("piece", "level", "failed", "cause", "fix", "fixes", "risks")},
           "cheaper": bool(fields.get("cheaper")), "transfer": fields.get("transfer") or ""}
    row["lock"] = hashlib.sha256(json.dumps(row, sort_keys=True).encode()).hexdigest()[:12]
    return row


def names_the_answer(piece: str, questions: list, root: Path = LOADOUT) -> list[str]:
    """Files of the piece that name a question it is bet to fix: a piece fitted to one question, not a mechanism."""
    ids = {q.split("@")[0] for q in questions}
    folder = root / piece
    hits = []
    for path in sorted(p for p in folder.rglob("*") if p.is_file() and "__pycache__" not in p.parts) if folder.is_dir() else []:
        text = path.read_text(encoding="utf-8", errors="replace")
        hits += [f"{path.relative_to(root).as_posix()} names {q}" for q in sorted(ids) if re.search(rf"(?<![\w-]){re.escape(q)}(?![\w-])", text)]
    return hits


def judge(bet: dict, rows: list, root: Path = LOADOUT) -> dict | None:
    """The settlement of one bet, or None while no row of a new sha came after it on its model."""
    vs = versions(rows, bet["sheet"], bet["arm"], bet.get("model", ""))
    before = dict(vs).get(bet["before_sha"], [])
    late = [(sha, [r for r in rs if r["t"] > bet["t"]]) for sha, rs in vs if sha != bet["before_sha"]]
    late = [(sha, rs) for sha, rs in late if rs]
    if not before or not late:
        return None
    sha, after = late[-1]
    early = sum(1 for s, rs in vs if s != bet["before_sha"] for r in rs if r["t"] <= bet["t"])
    m = moved(before, after)
    fixed = [q for q in bet["fixes"] if q in m["flipped"]]
    broke = [q for q in bet["risks"] if q in m["regressed"]]
    verdict = ("MIXED" if broke and fixed else "HARMFUL" if broke else "EFFECTIVE" if len(fixed) == len(bet["fixes"])
               else "PARTLY" if fixed else "NO EFFECT")
    gap = (datetime.fromisoformat(min(r["t"] for r in after)) - datetime.fromisoformat(max(r["t"] for r in before))).days \
        if all("T" in r["t"] for r in before + after) else 0
    return {"type": "settled", "id": bet["id"], "after_sha": sha, "verdict": verdict, "fixed": fixed,
            "missed": [q for q in bet["fixes"] if q not in fixed], "broke": broke,
            "unforeseen": [q for q in m["regressed"] if q not in bet["fixes"] + bet["risks"]],
            "cost": [round(c, 4) for c in m["cost"]], "cheaper_held": (m["cost"][1] < m["cost"][0]) if bet["cheaper"] else None,
            "early_rows": early, "net": m["net"], "once": m["once"], "stale": gap > STALE_DAYS,
            "fitted": names_the_answer(bet["piece"], bet["fixes"], root)}


def settle_lines(bets: list, rows: list, write=None, root: Path = LOADOUT) -> list[str]:
    done = {b["id"] for b in bets if b["type"] == "settled"}
    by_id = {b["id"]: b for b in bets if b["type"] == "bet"}
    lines, misses = [], defaultdict(list)    # question -> levels of the bets that were to fix it and did not
    for b in bets:
        if b["type"] == "settled":
            for q in b.get("missed", []):
                misses[q].append(by_id[b["id"]].get("level", "?"))
    for bet in [b for b in bets if b["type"] == "bet" and b["id"] not in done]:
        got = judge(bet, rows, root)
        if got is None:
            lines.append(f"{bet['id']} open: no rows for {bet['arm']} on {bet.get('model', '?')} with a new pieces_sha since the bet")
            continue
        if write:
            write(got)
        for q in got["missed"]:
            misses[q].append(bet.get("level", "?"))
        lines.append(f"{bet['id']} {got['verdict']} ({bet['piece']}, {bet.get('level', '?')}): fixed {got['fixed'] or 'none'}, "
                     f"missed {got['missed'] or 'none'}, broke {got['broke'] or 'none'}; cost ${got['cost'][0]:.3f} -> ${got['cost'][1]:.3f}"
                     + ("" if got["cheaper_held"] is None else f", cheaper {'held' if got['cheaper_held'] else 'FAILED'}"))
        lines.append(f"  next: {NEXT_STEP[got['verdict']]}")
        if got["verdict"] in ("HARMFUL", "NO EFFECT", "MIXED") and bet["git"]:
            lines.append(f"  roll back: git checkout {bet['git'][:12]} -- loadout/{bet['piece']}")
        if got["unforeseen"]:
            lines.append(f"  regressed and named by no bet, fix before the next bet: {', '.join(got['unforeseen'])}. "
                         f"Which piece did it: bench {bet['arm']}~<piece>, then benchGHM.py --rent")
        if got["fitted"]:
            lines.append("  FITTED, the piece names what it is to fix (an answer, not a mechanism): " + "; ".join(got["fitted"]))
        if got["once"]:
            lines.append("  a question ran once under a version: one run cannot show noise; bench again before trusting this")
        if got["stale"]:
            lines.append(f"  STALE: before and after are over {STALE_DAYS} days apart; bench both again on one day")
        if got["early_rows"]:
            lines.append(f"  {got['early_rows']} rows of a new version came before the bet: not counted")
    for q, levels in misses.items():
        if len(levels) >= 2 and len(set(levels)) == 1:
            others = [k for k in LEVELS if k != levels[0]]
            lines.append(f"PIVOT {q}: {len(levels)} bets at level {levels[0]} missed it; bet at another level: {', '.join(others)}")
    return lines or ["no bets yet: evolveGHM.py bet ..."]


def transfer_state(bet: dict, settled: dict, rows: list) -> tuple[bool | None, str]:
    """Did the edit hold on a second sheet (AHE's transfer test)? (True, why), (False, why), or (None, why) while the
    second sheet has no rows of both the before and the after version on the bet's model."""
    if not bet.get("transfer"):
        return None, "no --transfer sheet was named in the bet"
    vs = dict(versions(rows, bet["transfer"], bet["arm"], bet.get("model", "")))
    before, after = vs.get(bet["before_sha"]), vs.get(settled.get("after_sha"))
    if not before or not after:
        return None, f"bench {bet['arm']} on {bet['transfer']} under both versions ({bet['before_sha']}, {settled.get('after_sha')})"
    broke = moved(before, after)["regressed"]
    return (False, "regressed there: " + ", ".join(broke)) if broke else (True, f"held on {bet['transfer']}")


def receipt_holds(bet_id: str, bets: list, rows: list) -> tuple[bool, str]:
    """A receipt is true when the bet's lock is intact, it settled EFFECTIVE, and it held on its transfer sheet."""
    bet = next((b for b in bets if b["type"] == "bet" and b["id"] == bet_id), None)
    settled = next((b for b in bets if b["type"] == "settled" and b["id"] == bet_id), None)
    if bet is None:
        return False, f"{bet_id} is no bet in changes.txt"
    if lock_of(bet) != bet.get("lock"):
        return False, f"{bet_id}'s lock does not match its fields: changed after it was made"
    if not settled or settled["verdict"] != "EFFECTIVE":
        return False, f"{bet_id} is {settled['verdict'] if settled else 'not settled'}, not EFFECTIVE"
    held, why = transfer_state(bet, settled, rows)
    return bool(held), why


def receipt_faults(text: str, bets: list, rows: list) -> list[str]:
    """Every chg-N a receipt text names that does not hold (blessGHM asks this of each blessing). Prose: none."""
    return [f"{bet_id}: {why}" for bet_id in re.findall(r"\bchg-\d+\b", text)
            for held, why in [receipt_holds(bet_id, bets, rows)] if not held]


def lock_of(bet: dict) -> str:
    return hashlib.sha256(json.dumps({k: v for k, v in bet.items() if k != "lock"}, sort_keys=True).encode()).hexdigest()[:12]


def changes_faults(bets: list) -> list[str]:
    """Faults in changes.txt: a lock that does not match, an id twice, a settlement of no bet or settled twice."""
    ids = [b["id"] for b in bets if b["type"] == "bet"]
    out = [f"{b['id']}: lock {b.get('lock')} does not match its fields ({lock_of(b)}): edited after it was made"
           for b in bets if b["type"] == "bet" and lock_of(b) != b.get("lock")]
    out += [f"{i}: two bets have this id" for i in sorted({i for i in ids if ids.count(i) > 1})]
    sets = [b["id"] for b in bets if b["type"] == "settled"]
    out += [f"{i}: settled, but no bet has this id" for i in sorted(set(sets) - set(ids))]
    out += [f"{i}: settled twice" for i in sorted({i for i in sets if sets.count(i) > 1})]
    return out


def show_lines(bets: list, rows: list) -> list[str]:
    settled = {b["id"]: b for b in bets if b["type"] == "settled"}
    out = []
    for b in (b for b in bets if b["type"] == "bet"):
        verdict = settled[b["id"]]["verdict"] if b["id"] in settled else "open"
        out.append(f"{b['id']} {verdict:9} {b['arm']} | {b['piece']} ({b.get('level', '?')}) | fixes {','.join(b['fixes'])} | "
                   f"risks {','.join(b['risks'])} | {b['fix'][:60]}")
        if verdict == "EFFECTIVE":
            held, why = receipt_holds(b["id"], bets, rows)
            out.append(f"  receipt: workshop/bench/changes.txt {b['id']} EFFECTIVE (lock {b['lock']}): a blessing may cite it"
                       if held else f"  no receipt yet: {why}")
    return out or ["no bets yet"]


def selftest() -> bool:
    import tempfile
    assert clinic_bet_selftest()

    def row(t, sha, q, v, cost=1.0, model="m"):
        return {"t": t, "sheet": "s abc", "arm": "p", "pieces_sha": sha, "q": q, "verdict": v, "cost_list_usd": cost, "model": model}
    rows = [row("1", "old", "a", "WRONG"), row("1", "old", "b", "RIGHT"), row("1", "old", "c", "RIGHT"),
            row("1", "old", "d", "RIGHT"), row("1", "old", "d", "WRONG"), row("1", "old", "e", "NO ANSWER"),
            row("1", "old", "f", "NO KEY")]
    assert score(rows)["d"] == "unstable" and score(rows)["e"] == "fail" and "f" not in score(rows)
    fields = {"t": "2", "piece": "kits/x/x.base", "level": "hook", "failed": "a WRONG", "cause": "c", "fix": "f",
              "fixes": ["a"], "risks": ["b"]}
    for bad, why in (({"risks": []}, "risks"), ({"fixes": ["d"]}, "unstable"), ({"level": "vibes"}, "--level is one of")):
        try:
            make_bet(rows, "s abc", "p", {**fields, **bad}, "old", [])
            raise AssertionError(f"a bet was taken with {bad}")
        except SystemExit as no:
            assert why in str(no), no
    try:
        make_bet(rows, "s abc", "p", fields, "edited-unbenched", [])
        raise AssertionError("a bet with no before was taken")
    except SystemExit as no:
        assert "bench it first" in str(no)
    bet = make_bet(rows, "s abc", "p", fields, "old", [])
    assert bet["id"] == "chg-1" and len(bet["lock"]) == 12 and bet["model"] == "m"
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "kits/x/x.base").mkdir(parents=True)
        (root / "kits/x/x.base/hook.py").write_text("if q == 'a': answer()  # names the question\n", encoding="utf-8")
        assert judge(bet, rows, root) is None                                         # no new version yet
        early = [row("1.5", "new", "a", "RIGHT")]                                     # a new version run before the bet
        after = [row("3", "new", "a", "RIGHT", 0.5), row("3", "new", "b", "RIGHT", 0.5), row("3", "new", "c", "WRONG", 0.5),
                 row("3", "new", "e", "WRONG", 0.5), row("3", "new", "a", "WRONG", 0.1, model="other")]
        got = judge(bet, rows + early + after, root)
        assert got["verdict"] == "EFFECTIVE" and got["unforeseen"] == ["c"] and got["early_rows"] == 1, got  # other model left out
        assert got["fitted"] == ["kits/x/x.base/hook.py names a"] and got["once"], got
        m = moved(rows, after[:-1])
        assert m["flipped"] == ["a"] and m["regressed"] == ["c"] and m["stable_fail"] == ["e"] and m["net"] == 0
        assert judge(bet, rows + [row("3", "new", "a", "WRONG"), row("3", "new", "b", "WRONG")], root)["verdict"] == "HARMFUL"
        assert judge(bet, rows + [row("3", "new", "a", "RIGHT"), row("3", "new", "b", "WRONG")], root)["verdict"] == "MIXED"
        assert judge(bet, rows + [row("3", "new", "a", "WRONG")], root)["verdict"] == "NO EFFECT"
        assert not names_the_answer("kits/x/x.base", ["ab"], root)                    # a longer name is not the question
        stamped = [row("2026-11-01T00:00:00", "old", "a", "WRONG")]
        late_bet = {**bet, "t": "2026-11-02T00:00:00"}
        assert judge(late_bet, stamped + [row("2026-11-20T00:00:00", "new", "a", "RIGHT")], root)["stale"]
        bets = [bet, {"type": "settled", "id": "chg-1", "verdict": "NO EFFECT", "missed": ["a"]}, {**bet, "id": "chg-2", "t": "4"}]
        said = settle_lines(bets, rows + [row("5", "newer", "a", "WRONG")], root=root)
        assert any(x.startswith("PIVOT a: 2 bets at level hook") for x in said), said
        assert any("FITTED" in x for x in said), said
    won = {"type": "settled", "id": "chg-1", "verdict": "EFFECTIVE", "after_sha": "new"}
    assert any("no receipt yet: no --transfer" in x for x in show_lines([bet, won], rows))       # no second sheet named
    far = make_bet(rows, "s abc", "p", {**fields, "transfer": "s2 def"}, "old", [])
    two = [{**r, "sheet": "s2 def"} for r in (row("1", "old", "z", "RIGHT"), row("3", "new", "z", "RIGHT"))]
    assert receipt_holds("chg-1", [far, won], rows) == (False, receipt_holds("chg-1", [far, won], rows)[1])  # not benched there
    assert receipt_holds("chg-1", [far, won], rows + two)[0] and any("receipt:" in x for x in show_lines([far, won], rows + two))
    lost = two[:1] + [{**two[1], "verdict": "WRONG"}]
    assert "regressed there: z" in receipt_holds("chg-1", [far, won], rows + lost)[1]
    assert receipt_faults("prose only", [far, won], rows) == [] and receipt_faults("see chg-9", [far, won], rows)
    forged = {**far, "fixes": ["b"]}
    assert not receipt_holds("chg-1", [forged, won], rows + two)[0] and changes_faults([forged, won])
    assert changes_faults([far, won]) == [] and changes_faults([far, far, won, won]) and changes_faults([won])
    print("evolveGHM selftest OK")
    return True


CLINIC_PIECE = {   # finding kind -> (piece that would act on it, level, what the edit does)
    "tall": ("kits/find/reads/reads.budget", "tool", "the Read of a file over 2000 lines goes by offset/limit, not the top 2000"),
    "wide": ("kits/shrink/trim/trim.pointer", "hook", "a line over 2000 chars is rewrapped where it is written, or pointed to"),
    "shallow": ("kits/shrink/trim/trim.pointer", "hook", "the largest recurring intake kinds are trimmed to a pointer"),
    "flare": ("kits/remember/sleep/sleep.brief", "text", "after one failure the brief says change approach"),
    "stiff": ("checks/physiotherapist/physiotherapist.base", "hook", "a slow hook is made async or lighter"),
}


def clinic_findings(text: str) -> list:
    """(clinician, kind, count, first line, needle) per kind of finding in `ghm clinic` output; clear clinicians give none."""
    clinician, found = "", {}
    for line in text.splitlines():
        head = re.match(r"^([a-z]+)\s+(clear|findings|broke)\s*$", line)
        if head:
            clinician = head.group(1)
            continue
        m = re.match(r"^\s{4,8}([a-z]+)\s{2,}(.*?)\s+needle:\s*(.*)$", line)
        if m and clinician and m.group(1) not in ("event",):
            key = (clinician, m.group(1))
            found.setdefault(key, [0, m.group(2), m.group(3)])[0] += 1
    return [(c, k, v[0], v[1], v[2]) for (c, k), v in found.items()]


def clinic_bet_lines(text: str, sheet: str = "<sheet>", arm: str = "<arm>") -> list:
    """One `bet` command line per kind of clinic finding, in the form `bet` reads. --fixes/--risks hold `<q>` to fill from `diff`."""
    out = []
    for clinician, kind, n, first, needle in clinic_findings(text):
        piece, level, fix = CLINIC_PIECE.get(kind, (f"checks/{clinician}/{clinician}.base", "text", needle))
        failed = f"{clinician} finding {kind} x{n}: {first}"
        out.append(f'bet {sheet} {arm} --piece {piece} --level {level} --failed {json.dumps(failed[:300])} '
                   f'--cause {json.dumps("the clinic found it on this repo: " + needle[:160])} --fix {json.dumps(fix)} --fixes <q> --risks <q>')
    return out


def clinic_bet_selftest() -> bool:
    text = ("acupuncturist   clear\noptometrist     findings\n    repo: 2 findings\n"
            "      tall        a.txt is 9000 lines  needle: split a.txt\n      tall        b.txt is 8000 lines  needle: split b.txt\n"
            "      wide        S.md has a line of 17557 chars  needle: rewrap it\nallergist       findings\n"
            "    flare         Bash cd  10x  needle: after one failure, change approach\n    zork          24 errors  needle: do x\nCLINIC FOUND SOMETHING\n")
    got = clinic_findings(text)
    assert [(c, k, n) for c, k, n, _, _ in got] == [("optometrist", "tall", 2), ("optometrist", "wide", 1), ("allergist", "flare", 1),
                                                 ("allergist", "zork", 1)], got
    lines = clinic_bet_lines(text, "S", "A")
    assert lines[0].startswith("bet S A --piece kits/find/reads/reads.budget --level tool --failed ") and "x2" in lines[0], lines
    assert all(re.search(r"--level (%s)\b" % "|".join(LEVELS), ln) for ln in lines) and len(lines) == 4, lines
    assert "--piece checks/allergist/allergist.base --level text" in lines[3] and clinic_bet_lines("x clear\n") == []
    return True


def main(argv: list[str]) -> int:
    if "--selftest" in argv:
        return 0 if selftest() else 1
    flags, words, i = {}, [], 0
    while i < len(argv):
        if argv[i].startswith("--"):
            takes = argv[i] not in ("--cheaper",)
            flags[argv[i][2:]] = argv[i + 1] if takes and i + 1 < len(argv) else True
            i += 2 if takes else 1
        else:
            words.append(argv[i])
            i += 1
    if not words:
        print(__doc__)
        return 0
    if words[0] == "audit":
        faults = changes_faults(read_changes())
        print("\n".join(faults + [f"changes.txt {'FAULTS' if faults else 'OK'} ({len(read_changes())} rows)"]))
        return 1 if faults else 0
    rows = sibling("armsGHM").load()
    if words[0] == "diff" and len(words) == 3:
        print("\n".join(diff_lines(rows, pick_sheet(rows, words[1]), words[2], str(flags.get("why", "")))))
        return 0
    if words[0] == "bet" and len(words) == 3:
        import time
        sheet, arm = pick_sheet(rows, words[1]), words[2]
        bench = sibling("benchGHM")
        sha_now = bench.incident_sha(arm.split(":", 1)[1]) if arm.startswith("incidents:") else bench.pieces_sha(arm.split("~")[0])
        split = lambda k: [q for q in (flags[k] if isinstance(flags.get(k), str) else "").split(",") if q]  # noqa: E731
        fields = {"t": time.strftime("%Y-%m-%dT%H:%M:%S"), "git": git_head(), "cheaper": flags.get("cheaper"),
                  **{k: flags.get(k) for k in ("piece", "level", "failed", "cause", "fix")}, "fixes": split("fixes"), "risks": split("risks"),
                  "transfer": pick_sheet(rows, flags["transfer"]) if isinstance(flags.get("transfer"), str) else ""}
        bet = make_bet(rows, sheet, arm, fields, sha_now, read_changes())
        record(bet)
        print(f"{bet['id']} locked {bet['lock']}: edit {bet['piece']}, then bench {arm} on {sheet} with {bet['model']}, then settle")
        return 0
    if words[0] == "settle":
        print("\n".join(settle_lines(read_changes(), rows, write=record)))
        return 0
    if words[0] == "clinic":
        door = HERE.parent.parent / "loadout" / "ghmGHM.py"
        got = subprocess.run([sys.executable, "-B", str(door), "clinic", words[1] if len(words) > 1 else str(HERE.parent.parent)],
                             capture_output=True, text=True)
        lines = clinic_bet_lines(got.stdout, flags.get("sheet") or "<sheet>", flags.get("arm") or "<arm>")
        print("\n".join(lines) if lines else "the clinic found nothing to bet on")
        return 0
    if words[0] == "show":
        print("\n".join(show_lines(read_changes(), rows)))
        return 0
    print(__doc__)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
