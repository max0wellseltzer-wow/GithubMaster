"""armsGHM.py: rank bench arms by cost, from usage.txt. Reads only. No session, no tokens.

    python -B workshop/bench/armsGHM.py                  every sheet, newest sheet first
    python -B workshop/bench/armsGHM.py wide-exam        only sheets whose name holds this
    python -B workshop/bench/armsGHM.py wide-exam --md   a markdown table (to paste in a page)
    python -B workshop/bench/armsGHM.py --digest [WORDS] [--arms a,b] [--top N]
                                                         one line per arm, summed over the matching sheets
    python -B workshop/bench/armsGHM.py live [<repo>] [--days N]     real sessions (idea #61): dollars per accepted change
    python -B workshop/bench/armsGHM.py ab next A B [<repo>] [--write]  real-session A/B (idea #57): the stack for the next
                                                         session, alternating; --write records it in ab.txt
    python -B workshop/bench/armsGHM.py ab read [<repo>] [--days N]  per stack in ab.txt: sessions, $ a session, $ per
                                                         accepted change; a verdict only with 5 sessions a side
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
import tempfile
from collections import defaultdict
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import rowsGHM  # noqa: E402  the append-only logs, one file per row
from receiptsGHM import void_row  # noqa: E402  why a row can decide nothing

USAGE = Path(__file__).resolve().parent / "usage.txt"
DIGEST_TOP = 15


def cost(row):
    """A run's whole cost: the lead's list price plus the helpers it started (benchGHM.helper_cost, from 2026-11-28)."""
    return (row.get("cost_list_usd") or 0) + (row.get("helpers_usd") or 0)    # a turn that bought nothing: no price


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
        # a run the API killed (`stop: api_error`, 1,031 rows of the 2026-11-25 outage) is no verdict on the arm: read
        # as WRONG it marked 87 long-cloud arms LOSES with no WRONG
        # answer. nextGHM, powerGHM, creditGHM and lawGHM leave them out too.
        if r.get("arm") and r.get("sheet") and r.get("cost_list_usd") is not None and r.get("stop") != "api_error" and not void_row(r):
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


# ---- live: real sessions, not bench rows (ideas #57, #61) --------------------------------------------------------
AB = Path(__file__).resolve().parent / "ab.txt"
AB_MIN = 5
COMMIT_SHA = __import__("re").compile(r"^\[[^\]\s]+(?: \(root-commit\))? ([0-9a-f]{7,40})\]", __import__("re").M)


def live_priced(path: Path):
    """A transcript's dollars by Claude Code's own price table (price.py); None when the table cannot be read or a
    model in it has no price (then the session is UNPRICED, never $0)."""
    import price
    tiers, models = price.table()
    got = price.price(price.requests(path), tiers, models) if tiers else None
    return None if got is None or got["unknown"] else got["usd"]


def live_session(path: Path, priced=live_priced) -> dict:
    """{t, usd, commits}: the first timestamp, its cost, the SHAs of the commits it made (a Bash `git commit` whose
    result is not an error and prints `[branch sha]`)."""
    t, asked, shas = "", {}, []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            d = json.loads(line)
        except ValueError:
            continue
        t = t or str(d.get("timestamp") or "")
        content = (d.get("message") or {}).get("content") if isinstance(d.get("message"), dict) else None
        for part in content if isinstance(content, list) else []:
            if not isinstance(part, dict):
                continue
            if part.get("type") == "tool_use" and "git commit" in str((part.get("input") or {}).get("command", "")):
                asked[part.get("id")] = True
            if part.get("type") == "tool_result" and part.get("tool_use_id") in asked and not part.get("is_error"):
                body = part.get("content")
                body = body if isinstance(body, str) else " ".join(str(x.get("text", "")) for x in body or [] if isinstance(x, dict))
                shas += COMMIT_SHA.findall(body)
    return {"t": t, "usd": priced(path), "commits": shas, "file": path.name}


def live_accepted(repo: Path, sha: str) -> bool:
    """A commit is accepted when HEAD holds it and no commit on HEAD says it reverts it."""
    import subprocess
    run = lambda *a: subprocess.run(["git", "-C", str(repo), *a], capture_output=True, text=True)  # noqa: E731
    if run("merge-base", "--is-ancestor", sha, "HEAD").returncode != 0:
        return False
    return not run("log", "--format=%H", "-1", f"--grep=This reverts commit {sha}", "HEAD").stdout.strip()


def live_sessions(repo: Path, days: float, priced=live_priced) -> list[dict]:
    import time
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "loadout"))
    import usageGHM
    cut = time.time() - days * 86400
    return [live_session(f, priced) for d in usageGHM.project_dirs(repo) for f in sorted(d.glob("*.jsonl"))
            if f.stat().st_mtime >= cut]


def live_lines(sessions: list[dict], accepted, label: str = "all") -> list[str]:
    """One line: sessions, $ total, $ a session, accepted changes, $ per accepted change (the cost-per-right score of
    workshop/research/2026-11-28_cost-per-right, with 'RIGHT' = a commit still on HEAD and not reverted)."""
    unpriced = sum(1 for x in sessions if x["usd"] is None)
    if unpriced:
        return [f"{label}: {len(sessions)} sessions, {unpriced} UNPRICED (price.py found no price for their model): no score"]
    usd = sum(x["usd"] for x in sessions)
    ok = sum(1 for x in sessions for sha in x["commits"] if accepted(sha))
    per = f"${usd / ok:.3f} per accepted change" if ok else "no accepted change (no score)"
    mean = usd / len(sessions) if sessions else 0.0
    return [f"{label}: {len(sessions)} sessions, ${usd:.2f}, ${mean:.3f} a session, {ok} accepted changes, {per}"]


def ab_ledger(path: Path = AB) -> list[dict]:
    if not path.is_file():
        return []
    out = []
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            out.append(json.loads(line))
        except ValueError:
            pass
    return out


def ab_next(ledger: list[dict], repo: str, a: str, b: str) -> str:
    """The other of A and B from this repo's last entry (A when there is none, or the last was neither)."""
    mine = [x for x in ledger if x.get("repo") == repo and x.get("stack") in (a, b)]
    return b if mine and mine[-1]["stack"] == a else a


def ab_split(ledger: list[dict], repo: str, sessions: list[dict]) -> dict:
    """{stack: [sessions]}: each session goes to the stack of the newest entry for this repo written before it began."""
    marks = sorted((x["t"], x["stack"]) for x in ledger if x.get("repo") == repo)
    out: dict = {}
    for s_ in sessions:
        before = [st for t, st in marks if t <= s_["t"]]
        if before:
            out.setdefault(before[-1], []).append(s_)
    return out


def ab_read(ledger, repo, sessions, accepted) -> list[str]:
    split = ab_split(ledger, repo, sessions)
    lines = [ln for st in sorted(split) for ln in live_lines(split[st], accepted, st)]
    few = [st for st in split if len(split[st]) < AB_MIN]
    lines.append(f"TOO FEW: under {AB_MIN} sessions for {', '.join(sorted(few)) or 'either stack (no session after an ab.txt mark)'}; no verdict" if few or len(split) < 2 else
                 "compare the $ per accepted change above; equal-cost tasks are not guaranteed, so read it as a lead")
    return lines


def live_main(argv: list[str]) -> int:
    from datetime import datetime
    opt = lambda k, d: argv[argv.index(k) + 1] if k in argv else d  # noqa: E731
    days = float(opt("--days", 30))
    words = [x for i, x in enumerate(argv) if not x.startswith("--") and (i == 0 or argv[i - 1] != "--days")]
    if words[:1] == ["live"]:
        repo = Path(words[1] if len(words) > 1 else ".").resolve()
        print("\n".join(live_lines(live_sessions(repo, days), lambda sha: live_accepted(repo, sha), str(repo))))
        return 0
    if words[:2] == ["ab", "next"] and len(words) >= 4:
        a, b = words[2], words[3]
        repo = str(Path(words[4] if len(words) > 4 else ".").resolve())
        pick = ab_next(ab_ledger(), repo, a, b)
        if "--write" in argv:
            with open(AB, "a", encoding="utf-8") as fh:
                fh.write(json.dumps({"t": datetime.now().strftime("%Y-%m-%dT%H:%M:%S"), "repo": repo, "stack": pick}) + "\n")
        print(f"next session in {repo}: {pick}   (ghm apply {repo} {pick}){'' if '--write' in argv else '; --write records it'}")
        return 0
    if words[:2] == ["ab", "read"]:
        repo = Path(words[2] if len(words) > 2 else ".").resolve()
        print("\n".join(ab_read(ab_ledger(), str(repo), live_sessions(repo, days), lambda sha: live_accepted(repo, sha))))
        return 0
    print(__doc__)
    return 2


def check_cost_per_right():
    import tempfile
    def use(i, cmd, result, err=False):
        return [json.dumps({"type": "assistant", "timestamp": f"2026-05-0{i}T00:00:00Z", "message": {"content": [
                    {"type": "tool_use", "id": f"u{i}", "name": "Bash", "input": {"command": cmd}}]}}),
                json.dumps({"type": "user", "message": {"content": [
                    {"type": "tool_result", "tool_use_id": f"u{i}", "content": result, "is_error": err}]}})]
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "s.jsonl"
        f.write_text("\n".join(use(1, "git commit -m x", "[main abc1234] x\n 1 file changed")
                               + use(2, "git commit -m y", "[main def5678] y", err=True)
                               + use(3, "git status", "[main 9999999] not a commit")) + "\n", encoding="utf-8")
        s_ = live_session(f, priced=lambda p: 0.6)
    assert s_["commits"] == ["abc1234"] and s_["t"].startswith("2026-05-01"), s_   # an errored commit and a non-commit do not count
    sess = [{"t": "2026-05-01", "usd": 0.6, "commits": ["a1"]}, {"t": "2026-05-02", "usd": 0.4, "commits": ["r1", "a2"]}]
    line = live_lines(sess, lambda sha: sha != "r1")[0]
    assert "2 sessions, $1.00, $0.500 a session, 2 accepted changes, $0.500 per accepted change" in line, line
    assert "no accepted change" in live_lines(sess, lambda sha: False)[0]
    assert "1 UNPRICED" in live_lines(sess + [{"t": "x", "usd": None, "commits": []}], lambda sha: True)[0]
    led = [{"t": "2026-05-01", "repo": "r", "stack": "A"}]
    assert ab_next([], "r", "A", "B") == "A" and ab_next(led, "r", "A", "B") == "B" and ab_next(led, "q", "A", "B") == "A"
    led.append({"t": "2026-05-02", "repo": "r", "stack": "B"})
    split = ab_split(led, "r", [{"t": "2026-05-01T09", "usd": 1, "commits": []}, {"t": "2026-05-02T09", "usd": 2, "commits": []},
                                {"t": "2026-04-30", "usd": 9, "commits": []}])
    assert {k: [x["usd"] for x in v] for k, v in split.items()} == {"A": [1], "B": [2]}, split   # before any mark: neither
    assert ab_read(led, "r", [], lambda s: True)[-1].startswith("TOO FEW")


def selftest():
    rows = [
        {"arm": "bare", "sheet": "s", "model": "m", "cost_list_usd": 1.0, "verdict": "RIGHT", "turns": 10, "t": "1"},
        {"arm": "a", "sheet": "s", "model": "m", "cost_list_usd": 0.5, "verdict": "RIGHT", "turns": 5, "t": "2"},
        {"arm": "cheap", "sheet": "s", "model": "m", "cost_list_usd": 0.1, "verdict": "WRONG", "turns": 2, "t": "3"},
    ]
    assert cost({"cost_list_usd": None}) == 0 == cost({})          # a row with no price is read, not a traceback
    (_, lines), = table(rows)
    assert [d["arm"] for d in lines] == ["a", "bare", "cheap"], lines  # a WRONG run never ranks as a winner
    assert abs(lines[0]["vs_bare"] + 0.5) < 1e-9
    rows.append({"arm": "lead", "sheet": "s", "model": "m", "cost_list_usd": 0.3, "helpers_usd": 0.9, "verdict": "RIGHT",
                 "turns": 3, "t": "4"})
    (_, lines), = table(rows)
    lead = next(d for d in lines if d["arm"] == "lead")
    assert abs(lead["mean"] - 1.2) < 1e-9 and lead["vs_bare"] > 0, lead  # its helpers' cost counts, so it is not cheap
    with tempfile.TemporaryDirectory() as tmp:  # a run the API killed is no verdict on the arm (nextGHM's rule)
        died = Path(tmp) / "usage.txt"
        died.write_text("\n".join(json.dumps(r) for r in [
            {"arm": "a", "sheet": "s", "cost_list_usd": 0.1, "verdict": "RIGHT"},
            {"arm": "a", "sheet": "s", "cost_list_usd": 0.0, "verdict": "WRONG", "stop": "api_error"},
            {"arm": "a", "sheet": "s", "cost_list_usd": 0.1, "verdict": "WRONG", "escaped": 2}]) + "\n", encoding="utf-8")
        assert [r["verdict"] for r in load(died)] == ["RIGHT"], "an api_error or a void run was loaded as a verdict"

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
    check_cost_per_right()
    print("armsGHM selftest OK")


if __name__ == "__main__":
    if sys.argv[1:2] in (["--help"], ["-h"]):
        sys.exit(print(__doc__))
    a = sys.argv[1:]
    if "--selftest" in a:
        selftest()
        sys.exit(0)
    if a[:1] in (["live"], ["ab"]):
        sys.exit(live_main(a))
    if "--digest" in a:
        digest_main([x for x in a if x != "--digest"])
        sys.exit(0)
    md = "--md" in a
    words = [x for x in a if not x.startswith("--")]
    show(table(load(), words[0] if words else ""), md)
