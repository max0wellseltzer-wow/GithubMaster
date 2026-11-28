"""evolveGHM.py: every edit to a piece is a bet written down before the bench runs, and the next bench run settles it.
Reads usage.txt; writes only changes.txt. No session, no tokens.

    python -B workshop/bench/evolveGHM.py diff <sheet> <arm>          what moved between the arm's last two versions
    python -B workshop/bench/evolveGHM.py diff <sheet> <arm> --why <q> the rows and transcripts behind one question
    python -B workshop/bench/evolveGHM.py bet <sheet> <arm> --piece <kind/thing/variant> --failed "<evidence>"
              --cause "<why it failed>" --fix "<what the edit does>" --fixes q1,q2 --risks q3,q4 [--cheaper]
    python -B workshop/bench/evolveGHM.py settle                      judge every open bet that has new rows
    python -B workshop/bench/evolveGHM.py show                        every bet and its verdict
    python -B workshop/bench/evolveGHM.py --selftest

The loop, taken from Agentic Harness Engineering (brain/harnesses/agentic-harness-engineering) and run on this bench:
  1. bench   benchGHM.py --exam ... --arm <preset>       rows land in usage.txt, stamped with the arm's pieces_sha
  2. look    diff <sheet> <arm>                          questions that flipped, regressed, held, or are unstable
  3. bet     bet ... BEFORE editing the piece            evidence, cause, fix, which questions it fixes and risks
  4. edit    change the piece; its pieces_sha changes    rows with the old sha are the before, new sha the after
  5. bench   the same sheet and arm again
  6. settle  settle                                      EFFECTIVE, PARTLY, MIXED, HARMFUL or NO EFFECT, and what to do

Why a bet is written first: a prediction told after the result fits any result (21-syn.md, bench.lock). A bet is
hashed when made; settle counts only rows with a new sha run after the bet, and names rows that came before it.

Rules kept from AHE:
  - a bet must name at least one question at risk: an edit that can break nothing is not looked at closely enough
  - a question that was both RIGHT and WRONG under one version is noise: it cannot be bet on, and does not count
  - fix regressions before new bets: diff lists them first, and settle says so
  - the same question bet on twice and still failing, both times through one kind of piece: try another kind
A cheap WRONG is a loss (armsGHM): cost is reported beside the verdict, never instead of it.
Rolling back is left to Max: settle prints the git command; it never runs it.
"""
import hashlib
import importlib.util
import json
import statistics
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
CHANGES = HERE / "changes.txt"      # one JSON row per bet or settlement, append-only, like usage.txt
NEXT_STEP = {"EFFECTIVE": "keep", "PARTLY": "keep; look again at the questions it missed",
             "MIXED": "redesign: it fixed some and broke a question it named",
             "HARMFUL": "roll back now: it broke a question it named and fixed none",
             "NO EFFECT": "roll back: nothing it predicted came true"}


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


def versions(rows: list, sheet: str, arm: str) -> list[tuple[str, list]]:
    """[(pieces_sha, rows)] for one arm on one sheet, oldest version first (by its first row)."""
    by = defaultdict(list)
    for r in rows:
        if r["sheet"] == sheet and r["arm"] == arm and r.get("verdict") in ("RIGHT", "WRONG"):
            by[r.get("pieces_sha")].append(r)
    return sorted(by.items(), key=lambda kv: min(r["t"] for r in kv[1]))


def qname(r: dict) -> str:
    return f"{r['q']}@{r['phase']}" if r.get("phase") else r["q"]


def score(rs: list) -> dict:
    """question -> 'pass', 'fail' or 'unstable' (both verdicts under one version)."""
    seen = defaultdict(set)
    for r in rs:
        seen[qname(r)].add(r["verdict"])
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
    return out


def diff_lines(rows: list, sheet: str, arm: str, why: str = "") -> list[str]:
    vs = versions(rows, sheet, arm)
    lines = [f"{sheet} | {arm} | {len(vs)} versions: " + ", ".join(f"{sha} ({len(rs)} rows)" for sha, rs in vs)]
    if why:
        for sha, rs in vs:
            for r in rs:
                if qname(r) == why:
                    lines.append(f"  {sha} {r['t']} {r['verdict']:5} ${r['cost_list_usd']:.3f} {r.get('transcript', '(no transcript)')}")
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
    runs = [sum(qname(r) == q for r in rs) for rs in (before, after) for q in {qname(r) for r in rs}]
    if runs and min(runs) < 2:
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
    missing = [k for k in ("piece", "failed", "cause", "fix") if not fields.get(k)]
    if missing or not fields.get("fixes") or not fields.get("risks"):
        raise SystemExit("REFUSED: a bet needs --piece, --failed, --cause, --fix, --fixes and --risks; missing: "
                         + ", ".join(missing + [k for k in ("fixes", "risks") if not fields.get(k)]))
    latest = dict(versions(rows, sheet, arm)).get(sha_now, [])
    if not latest:
        raise SystemExit(f"REFUSED: {arm} as its pieces are now ({sha_now}) has no rows on {sheet}: bench it first, "
                         "so the bet has a before")
    noise = [q for q in fields["fixes"] if score(latest).get(q) == "unstable"]
    if noise:
        raise SystemExit("REFUSED: unstable under this version, noise not signal: " + ", ".join(noise))
    row = {"type": "bet", "id": f"chg-{1 + sum(b['type'] == 'bet' for b in bets)}", "t": fields["t"], "sheet": sheet,
           "arm": arm, "before_sha": sha_now, "git": fields.get("git", ""),
           **{k: fields[k] for k in ("piece", "failed", "cause", "fix", "fixes", "risks")}, "cheaper": bool(fields.get("cheaper"))}
    row["lock"] = hashlib.sha256(json.dumps(row, sort_keys=True).encode()).hexdigest()[:12]
    return row


def judge(bet: dict, rows: list) -> dict | None:
    """The settlement of one bet, or None while no row with a new sha came after it."""
    vs = versions(rows, bet["sheet"], bet["arm"])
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
    return {"type": "settled", "id": bet["id"], "after_sha": sha, "verdict": verdict, "fixed": fixed,
            "missed": [q for q in bet["fixes"] if q not in fixed], "broke": broke,
            "unforeseen": [q for q in m["regressed"] if q not in bet["fixes"] + bet["risks"]],
            "cost": [round(c, 4) for c in m["cost"]], "cheaper_held": (m["cost"][1] < m["cost"][0]) if bet["cheaper"] else None,
            "early_rows": early, "net": m["net"]}


def settle_lines(bets: list, rows: list, write=None) -> list[str]:
    done = {b["id"] for b in bets if b["type"] == "settled"}
    lines, fails = [], defaultdict(list)    # question -> kinds of piece that bet on it and did not fix it
    for b in bets:
        if b["type"] == "settled" and b["verdict"] in ("NO EFFECT", "HARMFUL", "PARTLY"):
            bet = next(x for x in bets if x["id"] == b["id"] and x["type"] == "bet")
            for q in b["missed"]:
                fails[q].append(bet["piece"].split("/")[0])
    for bet in [b for b in bets if b["type"] == "bet" and b["id"] not in done]:
        got = judge(bet, rows)
        if got is None:
            lines.append(f"{bet['id']} open: no rows for {bet['arm']} with a new pieces_sha since the bet")
            continue
        if write:
            write(got)
        for q in got["missed"]:
            fails[q].append(bet["piece"].split("/")[0])
        lines.append(f"{bet['id']} {got['verdict']} ({bet['piece']}): fixed {got['fixed'] or 'none'}, missed {got['missed'] or 'none'}, "
                     f"broke {got['broke'] or 'none'}; cost ${got['cost'][0]:.3f} -> ${got['cost'][1]:.3f}"
                     + ("" if got["cheaper_held"] is None else f", cheaper {'held' if got['cheaper_held'] else 'FAILED'}"))
        lines.append(f"  next: {NEXT_STEP[got['verdict']]}")
        if got["verdict"] in ("HARMFUL", "NO EFFECT", "MIXED") and bet["git"]:
            lines.append(f"  roll back: git checkout {bet['git'][:12]} -- loadout/{bet['piece']}")
        if got["unforeseen"]:
            lines.append(f"  regressed and named by no bet, fix before the next bet: {', '.join(got['unforeseen'])}")
        if got["early_rows"]:
            lines.append(f"  {got['early_rows']} rows of a new version came before the bet: not counted")
    for q, kinds in fails.items():
        if len(kinds) >= 2 and len(set(kinds)) == 1:
            lines.append(f"PIVOT {q}: {len(kinds)} bets through {kinds[0]} missed it; bet through another kind of piece")
    return lines or ["no bets yet: evolveGHM.py bet ..."]


def show_lines(bets: list) -> list[str]:
    settled = {b["id"]: b for b in bets if b["type"] == "settled"}
    return [f"{b['id']} {settled[b['id']]['verdict'] if b['id'] in settled else 'open':9} {b['arm']} | {b['piece']} | "
            f"fixes {','.join(b['fixes'])} | risks {','.join(b['risks'])} | {b['fix'][:70]}" for b in bets if b["type"] == "bet"] \
        or ["no bets yet"]


def selftest() -> bool:
    def row(t, sha, q, v, cost=1.0):
        return {"t": t, "sheet": "s abc", "arm": "p", "pieces_sha": sha, "q": q, "verdict": v, "cost_list_usd": cost}
    rows = [row("1", "old", "a", "WRONG"), row("1", "old", "b", "RIGHT"), row("1", "old", "c", "RIGHT"),
            row("1", "old", "d", "RIGHT"), row("1", "old", "d", "WRONG"), row("1", "old", "e", "WRONG")]
    assert score(rows)["d"] == "unstable"
    fields = {"t": "2", "piece": "kits/x/x.base", "failed": "a WRONG", "cause": "c", "fix": "f", "fixes": ["a"], "risks": ["b"]}
    try:
        make_bet(rows, "s abc", "p", {**fields, "risks": []}, "old", [])
        raise AssertionError("a bet with no risk was taken")
    except SystemExit as no:
        assert "risks" in str(no)
    try:
        make_bet(rows, "s abc", "p", {**fields, "fixes": ["d"]}, "old", [])
        raise AssertionError("a bet on noise was taken")
    except SystemExit as no:
        assert "unstable" in str(no)
    try:
        make_bet(rows, "s abc", "p", fields, "edited-unbenched", [])
        raise AssertionError("a bet with no before was taken")
    except SystemExit as no:
        assert "bench it first" in str(no)
    bet = make_bet(rows, "s abc", "p", fields, "old", [])
    assert bet["id"] == "chg-1" and len(bet["lock"]) == 12
    assert judge(bet, rows) is None                                        # no new version yet
    early = [row("1.5", "new", "a", "RIGHT")]                              # a new version run before the bet
    after = [row("3", "new", "a", "RIGHT", 0.5), row("3", "new", "b", "RIGHT", 0.5), row("3", "new", "c", "WRONG", 0.5),
             row("3", "new", "e", "WRONG", 0.5)]
    got = judge(bet, rows + early + after)
    assert got["verdict"] == "EFFECTIVE" and got["unforeseen"] == ["c"] and got["early_rows"] == 1, got
    m = moved(rows, after)
    assert m["flipped"] == ["a"] and m["regressed"] == ["c"] and m["stable_fail"] == ["e"] and m["net"] == 0
    hurt = [row("3", "new", "a", "WRONG"), row("3", "new", "b", "WRONG")]
    assert judge(bet, rows + hurt)["verdict"] == "HARMFUL"
    assert judge(bet, rows + [row("3", "new", "a", "RIGHT"), row("3", "new", "b", "WRONG")])["verdict"] == "MIXED"
    assert judge(bet, rows + [row("3", "new", "a", "WRONG")])["verdict"] == "NO EFFECT"
    bet2 = {**bet, "id": "chg-2", "t": "4"}
    miss = [row("5", "newer", "a", "WRONG")]
    bets = [bet, {"type": "settled", "id": "chg-1", "verdict": "NO EFFECT", "missed": ["a"]}, bet2]
    assert any(x.startswith("PIVOT a") for x in settle_lines(bets, rows + hurt + miss)), settle_lines(bets, rows + hurt + miss)
    print("evolveGHM selftest OK")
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
    rows = sibling("armsGHM").load()
    if words[0] == "diff" and len(words) == 3:
        print("\n".join(diff_lines(rows, pick_sheet(rows, words[1]), words[2], str(flags.get("why", "")))))
        return 0
    if words[0] == "bet" and len(words) == 3:
        sheet, arm = pick_sheet(rows, words[1]), words[2]
        import time
        sha_now = sibling("benchGHM").pieces_sha(arm.split("~")[0])
        split = lambda k: [q for q in (flags[k] if isinstance(flags.get(k), str) else "").split(",") if q]  # noqa: E731
        fields = {"t": time.strftime("%Y-%m-%dT%H:%M:%S"), "git": git_head(), "cheaper": flags.get("cheaper"),
                  **{k: flags.get(k) for k in ("piece", "failed", "cause", "fix")}, "fixes": split("fixes"), "risks": split("risks")}
        bet = make_bet(rows, sheet, arm, fields, sha_now, read_changes())
        record(bet)
        print(f"{bet['id']} locked {bet['lock']}: edit {bet['piece']}, then bench {arm} on {sheet} and run settle")
        return 0
    if words[0] == "settle":
        print("\n".join(settle_lines(read_changes(), rows, write=record)))
        return 0
    if words[0] == "show":
        print("\n".join(show_lines(read_changes())))
        return 0
    print(__doc__)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
