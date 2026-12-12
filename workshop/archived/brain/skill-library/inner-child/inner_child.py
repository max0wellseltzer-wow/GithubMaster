"""inner-child - turn a plan or task into a game: levels, points, unlocks, bosses, combos, win and lose (backs inner-child).

    python inner_child.py --selftest
    python inner_child.py <plan file|text> [--json]
Each step becomes a level worth 10 points per 3 content words (more words, more work). Steps with an irreversible
verb (land, push, merge, delete, deploy, launch, send, publish, tell) are BOSS levels worth triple and give one
life only. A step that names something an earlier step made is LOCKED until that level is cleared (the unlock rules).
Back-to-back steps on the same object form a COMBO (+5). Win = every level cleared in order with all bosses beaten
first try; lose = a boss fails twice or a locked level is played early. Par = number of levels.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, STOP, load_subject, report, run_cli, sentences, view, words  # noqa: E402

NAME = "inner-child"
BOSS = set("land push merge delete deploy launch send publish tell release drop ship post pay sign".split())
VERBS = BOSS | set("download rebuild build run score check write read fix test fetch clean update install "
                   "make create find review plan draft refresh load save copy move rename archive tag ask".split())


def _nouns(step: str) -> set:
    ws = [w for w in words(step) if w not in STOP and w not in VERBS and len(w) > 2]
    return {w[:-1] if w.endswith("s") and len(w) > 4 else w for w in ws}


def apply(subject, kind=None, **opts) -> dict:
    k, val = load_subject(subject, kind)
    if k == "text":
        val = [s.rstrip(".!") for s in sentences(val)]
    elif k != "plan":
        raise ValueError(f"{NAME} reads a plan or task text, not {k}")
    steps = [s for s in val if s.strip()]
    if not steps:
        raise ValueError(f"{NAME} needs at least one step")
    levels, total = [], 0
    for i, s in enumerate(steps):
        ws = words(s)
        content = [w for w in ws if w not in STOP]
        verb = next((w for w in ws if w in VERBS), ws[0] if ws else "")
        boss = verb in BOSS
        pts = 10 * (1 + len(content) // 3) * (3 if boss else 1)
        nouns = _nouns(s)
        needs = [j + 1 for j in range(i) if nouns & levels[j]["nouns"]]
        combo = bool(i and nouns & levels[i - 1]["nouns"])
        pts += 5 if combo else 0
        total += pts
        levels.append({"level": i + 1, "step": s, "points": pts, "boss": boss, "combo": combo,
                       "unlock_after": needs, "nouns": nouns})
    f = []
    for L in levels:
        tags = (["BOSS (one life)"] if L["boss"] else []) + (["COMBO +5"] if L["combo"] else [])
        lock = f", locked until level {L['unlock_after'][-1]}" if L["unlock_after"] else ""
        f.append({"what": f"Level {L['level']}: {L['step'][:70]} - {L['points']} pts{lock}"
                          + (f" [{', '.join(tags)}]" if tags else ""),
                  "level": L["level"], "points": L["points"], "boss": L["boss"], "unlock_after": L["unlock_after"]})
    bosses = [L["level"] for L in levels if L["boss"]]
    win = (f"WIN: clear all {len(levels)} levels for {total} pts, beating "
           + (f"boss level(s) {bosses} on the first try" if bosses else "every level (no bosses - a speedrun)"))
    lose = "LOSE: " + "; ".join((["a boss level fails twice"] if bosses else [])
                                + ["a locked level is played before its unlock"]
                                + ["a cleared level has to be redone (minus its points)"])
    f.append({"what": win, "rule": "win"})
    f.append({"what": lose, "rule": "lose"})
    f.append({"what": f"Par: {len(levels)} moves; bonus x2 if finished at par with no redo", "rule": "par"})
    return view(NAME, "plan", f, f"{len(levels)} levels, {total} pts max, {len(bosses)} boss(es), "
                f"{sum(L['combo'] for L in levels)} combo(s), {sum(bool(L['unlock_after']) for L in levels)} locked",
                max_score=total, bosses=bosses, par=len(levels))


def _selftest() -> bool:
    ok = {}
    p = apply(PROBES["plan"], kind="plan")
    lv = {d["level"]: d for d in p["findings"] if "level" in d}
    ok["probe: 'land the change on main' and 'tell Max the result' are boss levels"] = lv[5]["boss"] and lv[6]["boss"]
    ok["probe: 'run the screener' is not a boss"] = not lv[3]["boss"]
    ok["probe: win, lose and par rules are written"] = {d.get("rule") for d in p["findings"]} >= {"win", "lose", "par"}
    q = apply(["build the cache", "score the cache", "push the cache"])
    ql = [d for d in q["findings"] if "level" in d]
    ok["planted dependency: steps on 'cache' are locked behind level 1"] = ql[1]["unlock_after"] == [1] and ql[2]["unlock_after"] == [1, 2]
    ok["planted combo and boss scoring: push is triple, combos add 5"] = (ql[2]["points"] == 10 * 1 * 3 + 5
                                                                        and q["stats"]["max_score"] == 10 + 15 + 35)
    ok["text input becomes levels by sentence"] = apply("Download the bars. Rebuild the index.")["stats"]["par"] == 2
    try:
        apply([1.0, 2.0])
        ok["planted bad input (series) is refused"] = False
    except ValueError:
        ok["planted bad input (series) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli(NAME, apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
