"""armsGHM.py: rank bench arms by cost, from usage.txt. Reads only. No session, no tokens.

    python -B workshop/bench/armsGHM.py                  every sheet, newest sheet first
    python -B workshop/bench/armsGHM.py wide-exam        only sheets whose name holds this
    python -B workshop/bench/armsGHM.py wide-exam --md   a markdown table (to paste in a page)
    python -B workshop/bench/armsGHM.py --digest [WORDS] [--arms a,b] [--top N]
                                                         one line per arm, summed over the matching sheets
    python -B workshop/bench/armsGHM.py --selftest

An arm counts as a winner only if EVERY run of it was RIGHT. A cheap WRONG run is a loss, never a saving.
`vs bare` is the arm's mean cost against bare's mean cost on the same sheet and model. A cost is the lead's plus
its helpers' (`helpers_usd`), so a preset that hands work to helpers is not shown cheaper than it was.

`--digest` prints numbers only and judges nothing. Cut from the neural-lace lace 2026-12-06 (Max): it cost +59% tokens
with no gain in an A/B (p 0.006); it stays as a command, and no workflow or hook calls it. It groups by arm over every sheet whose name holds WORDS (all
sheets when empty) and, with --arms, keeps only those arms. `right=R/V` counts RIGHT over the V rows that carry a
verdict. rereads, denials and compactions are summed, a missing field counting as 0; `carry` says how many rows
carry each of them, so a thin field shows. Without --arms it shows the --top N arms (default 15) with most runs and a
footer for the rest. Reads only: no hook, no file written.
"""
import argparse
import json
import statistics
import sys
from collections import defaultdict
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import rowsGHM  # noqa: E402  the append-only logs, one file per row

USAGE = Path(__file__).resolve().parent / "usage.txt"
DIGEST_TOP = 15


def cost(row):
    """A run's whole cost: the lead's list price plus the helpers it started (benchGHM.helper_cost, from 2026-11-28)."""
    return row["cost_list_usd"] + (row.get("helpers_usd") or 0)


SESSION_WRITE_S = 10      # a session's rows are written together at its end; the clock may tick between two of them


def whole_sessions(rows: list[dict]) -> list[dict]:
    """The rows of one session made one row. A task of several turns writes a row a turn (`phase`), all at the session's
    end: the same repo, arm, sheet and question, each phase once, their `t` within SESSION_WRITE_S of the first (seen
    2026-11-30: five of six rows at :18 and the sixth at :19). Their costs are summed (cost), and the session is
    RIGHT only if every turn's row is. A row with no phase is a session already. Why: the turns of one session rise and
    fall together (a session that went badly is dear in every turn), so they are one draw of the arm, not six."""
    from datetime import datetime
    def when(row: dict) -> float | None:
        try:
            return datetime.fromisoformat(str(row.get("t"))).replace(tzinfo=None).timestamp()
        except ValueError:
            return None
    out, open_ = [], {}
    for row in rows:
        if not row.get("phase"):
            out.append(row)
            continue
        key = tuple(str(row.get(k)) for k in ("sheet", "q", "model", "arm", "pieces_sha", "implements", "repo"))
        at, phase = when(row), str(row["phase"])
        one, began, seen = open_.get(key, (None, None, set()))
        if one is None or phase in seen or at is None or began is None or abs(at - began) > SESSION_WRITE_S:
            one, began, seen = {**row, "phase": None, "cost_list_usd": 0.0, "helpers_usd": 0.0, "verdict": "RIGHT"}, at, set()
            open_[key] = (one, began, seen)
            out.append(one)
        seen.add(phase)
        one["cost_list_usd"] += cost(row)
        if row.get("verdict") != "RIGHT":
            one["verdict"] = row.get("verdict")
    return out


def load(path=USAGE):
    rows = []
    for line in rowsGHM.lines(Path(path)):
        try:
            r = json.loads(line)
        except ValueError:
            continue
        if r.get("arm") and r.get("sheet") and r.get("cost_list_usd") is not None:
            rows.append(r)
    return rows


def table(rows, want=""):
    groups = defaultdict(lambda: defaultdict(list))  # (sheet, model) -> arm -> rows
    newest = {}
    for r in rows:
        if want and want not in r["sheet"]:
            continue
        k = (r["sheet"], r.get("model", "?"))
        groups[k][r["arm"]].append(r)
        newest[k] = max(newest.get(k, ""), r.get("t", ""))
    out = []
    for k in sorted(groups, key=lambda k: newest[k], reverse=True):
        arms = groups[k]
        base = arms.get("bare")
        base_mean = statistics.mean(cost(x) for x in base) if base else None
        lines = []
        for arm, rs in arms.items():
            costs = [cost(x) for x in rs]
            right = sum(1 for x in rs if x.get("verdict") == "RIGHT")
            mean = statistics.mean(costs)
            lines.append({
                "arm": arm, "n": len(rs), "right": right, "mean": mean,
                "min": min(costs), "max": max(costs),
                "turns": statistics.mean(x.get("turns") or 0 for x in rs),
                "vs_bare": (mean / base_mean - 1) if base_mean else None,
                "winner": right == len(rs),
            })
        lines.sort(key=lambda d: (not d["winner"], d["mean"]))
        out.append((k, lines))
    return out


def show(groups, md=False):
    for (sheet, model), lines in groups:
        print(f"\n{sheet} ({model})" if not md else f"\n**{sheet}** ({model})\n")
        if md:
            print("| arm | runs | right | mean $ | min-max $ | turns | vs bare |")
            print("|---|---|---|---|---|---|---|")
        for d in lines:
            vb = f"{d['vs_bare']:+.0%}" if d["vs_bare"] is not None else "-"
            mark = "" if d["winner"] else " LOSES (a WRONG run)"
            if md:
                print(f"| {d['arm']}{mark} | {d['n']} | {d['right']}/{d['n']} | {d['mean']:.3f} | "
                      f"{d['min']:.3f}-{d['max']:.3f} | {d['turns']:.0f} | {vb} |")
            else:
                print(f"  {d['arm']:38} {d['right']}/{d['n']} right  mean ${d['mean']:.3f}  "
                      f"({d['min']:.3f}-{d['max']:.3f})  turns {d['turns']:.0f}  vs bare {vb}{mark}")


def digest_lines(rows, words="", arms=None, top=DIGEST_TOP):
    """One line per arm over the matching sheets: runs, right over verdict rows, cost sum and median, median tokens,
    sums of rereads, denials and compactions (a missing field counts as 0), and `carry`: how many rows carry each."""
    groups = defaultdict(list)
    for r in rows:
        if words and words not in r["sheet"]:
            continue
        if arms and r["arm"] not in arms:
            continue
        groups[r["arm"]].append(r)
    if arms:
        names, hidden = sorted(arms, key=lambda a: (-len(groups.get(a, [])), a)), 0
    else:
        names = sorted(groups, key=lambda a: (-len(groups[a]), a))
        names, hidden = names[:top], max(0, len(groups) - top)
    if not names:
        return ["no runs match"]
    lines = []
    for arm in names:
        rs = groups.get(arm, [])
        if not rs:
            lines.append(f"{arm} n=0 (no runs match)")
            continue
        vr = [r for r in rs if r.get("verdict") is not None]
        costs = [cost(r) for r in rs]

        def med(key):
            return statistics.median(r.get(key) or 0 for r in rs)

        def total(key):
            return sum(r.get(key) or 0 for r in rs)

        def carry(key):
            return sum(1 for r in rs if r.get(key) is not None)

        lines.append(
            f"{arm} n={len(rs)} right={sum(1 for r in vr if r['verdict'] == 'RIGHT')}/{len(vr)} "
            f"cost=${sum(costs):.2f} med=${statistics.median(costs):.4f} "
            f"cread={med('cache_read'):.0f} in={med('in'):.0f} out={med('out'):.0f} "
            f"rereads={total('rereads')} denials={total('denials')} compactions={total('compactions')} "
            f"carry=v{len(vr)}/r{carry('rereads')}/d{carry('denials')}/c{carry('compactions')}")
    if hidden:
        lines.append(f"+{hidden} arms not shown; name them with --arms")
    return lines


def digest_main(argv):
    p = argparse.ArgumentParser(prog="armsGHM.py --digest")
    p.add_argument("words", nargs="*", help="keep only sheets whose name holds these words")
    p.add_argument("--arms", help="comma list of arms to show (then --top is not used)")
    p.add_argument("--top", type=int, default=DIGEST_TOP, help="without --arms: arms to show, most runs first")
    args = p.parse_args(argv)
    if args.top < 1:
        p.error("--top must be at least 1")
    arms = [x for x in (args.arms or "").split(",") if x] or None
    for line in digest_lines(load(), " ".join(args.words), arms, args.top):
        print(line)


def selftest():
    rows = [
        {"arm": "bare", "sheet": "s", "model": "m", "cost_list_usd": 1.0, "verdict": "RIGHT", "turns": 10, "t": "1"},
        {"arm": "a", "sheet": "s", "model": "m", "cost_list_usd": 0.5, "verdict": "RIGHT", "turns": 5, "t": "2"},
        {"arm": "cheap", "sheet": "s", "model": "m", "cost_list_usd": 0.1, "verdict": "WRONG", "turns": 2, "t": "3"},
    ]
    (_, lines), = table(rows)
    assert [d["arm"] for d in lines] == ["a", "bare", "cheap"], lines  # a WRONG run never ranks as a winner
    assert abs(lines[0]["vs_bare"] + 0.5) < 1e-9
    rows.append({"arm": "lead", "sheet": "s", "model": "m", "cost_list_usd": 0.3, "helpers_usd": 0.9, "verdict": "RIGHT",
                 "turns": 3, "t": "4"})
    (_, lines), = table(rows)
    lead = next(d for d in lines if d["arm"] == "lead")
    assert abs(lead["mean"] - 1.2) < 1e-9 and lead["vs_bare"] > 0, lead  # its helpers' cost counts, so it is not cheap

    dig = [
        {"arm": "p", "sheet": "s1", "cost_list_usd": 0.2, "verdict": "RIGHT", "rereads": 2, "denials": 1,
         "compactions": 1, "cache_read": 100, "in": 4, "out": 50},
        {"arm": "p", "sheet": "s1", "cost_list_usd": 0.2, "verdict": "WRONG", "rereads": 3, "denials": 0,
         "compactions": 2, "cache_read": 300, "in": 6, "out": 70},
        {"arm": "p", "sheet": "s2", "cost_list_usd": 0.1},  # no verdict, no fields: counts as 0, not as WRONG
        {"arm": "big", "sheet": "s1", "cost_list_usd": 0.1, "verdict": "RIGHT"},
        {"arm": "big", "sheet": "s1", "cost_list_usd": 0.1, "verdict": "RIGHT"},
        {"arm": "big", "sheet": "s2", "cost_list_usd": 0.1, "verdict": "RIGHT"},
        {"arm": "mid", "sheet": "s1", "cost_list_usd": 0.1, "verdict": "RIGHT"},
        {"arm": "mid", "sheet": "s2", "cost_list_usd": 0.1, "verdict": "RIGHT"},
        {"arm": "small", "sheet": "s1", "cost_list_usd": 0.1, "verdict": "RIGHT"},
    ]
    pl = digest_lines(dig, arms=["p"])
    assert pl == ["p n=3 right=1/2 cost=$0.50 med=$0.2000 cread=100 in=4 out=50 rereads=5 denials=1 compactions=3 "
                  "carry=v2/r2/d2/c2"], pl  # verdicts only on verdict rows; sums; carry shows the thin fields
    assert digest_lines(dig, words="s2", arms=["p"])[0].startswith("p n=1 right=0/0 "), "sheet filter"
    capped = digest_lines(dig, top=2)  # runs: big 3, p 3 (name order), mid 2, small 1
    assert [x.split()[0] for x in capped[:2]] == ["big", "p"] and capped[-1] == \
        "+2 arms not shown; name them with --arms", capped  # the cap footer appears
    assert [x.split()[0] for x in digest_lines(dig, arms=["small"])] == ["small"]  # no footer when named
    assert digest_lines(dig, words="nope") == ["no runs match"]
    print("armsGHM selftest OK")


if __name__ == "__main__":
    a = sys.argv[1:]
    if "--selftest" in a:
        selftest()
        sys.exit(0)
    if "--digest" in a:
        digest_main([x for x in a if x != "--digest"])
        sys.exit(0)
    md = "--md" in a
    words = [x for x in a if not x.startswith("--")]
    show(table(load(), words[0] if words else ""), md)
