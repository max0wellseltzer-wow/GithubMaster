"""shared: what every flow gets from the harness itself: a chooser, a memory all flows share, and a result card.

    python shared.py pick "<what you want, in plain words>"     the flow for it, or that none fits; no model is asked
    python shared.py exam CASES.tsv                              how often it picks right: `words <tab> flow or none` a line
    python shared.py --selftest

pick(repo, words)      [(score, flow name)], best first. A flow is found by its header: `when:` (what a person would say, three
                       times the weight), `goal:`, `why:` and its name. sure(ranked) is the one flow to start, or "" to ask.
learn(repo, row)       one line in <repo>/.claude/flow/lessons.jsonl: {"at", "flow", "block", "kind", "text", "words", "seen",
                       "shown", "won"}. kind: `refused` (a gate said no, and why), `stopped`, `cured` (what got past that gate) or
                       `told` (`flow.py learn "<text>"`). The same text again only counts up `seen`. KEEP lines at most: the least
                       useful go first. A line that holds a secret or an email is never written.
recall(repo, words)    the few lessons that fit this goal or this block, from any flow. Shown when a run starts and when a gated
                       step comes up; a run that ends well counts one `won` for each lesson it was shown, so useless ones sink.

The file is plain JSON lines, so another tool may read it or add to it with learn(). It is in the repo, not in .flow/: commit
it and the next session, on another PC or in the cloud, starts with it. Nothing private belongs in a public repo's copy: only
the gate's own words and up to 12 words of the goal are kept, never the goal itself.
"""

from __future__ import annotations

import json
import re
import sys
import time
from pathlib import Path

from choose import ASK, heads, named, pick, stems, sure
from workkit import SKILLS, Bench, flow

sys.path.insert(0, str(SKILLS / "staged-secret-scan"))
import staged_scan  # noqa: E402

LESSONS, KEEP = Path(".claude") / "flow" / "lessons.jsonl", 200
def chosen(repo: Path, words: str) -> str:
    """The chooser's answer in words: the flow asked for by name, or the five nearest for whoever reads this to judge. Words can
    only bring the right one near (among the first five for 41 of 42 asks of a blind set); which one is meant, or none, takes a reader."""
    ranked, all_ = pick(repo, words), heads(repo)

    def told(name: str) -> str:
        needs = [n.strip() for n in all_[name].get("needs", "").split(",") if n.strip()]
        return f"{name}: {all_[name].get('goal')}" + "".join(f"  [--set {n.split(' ')[0]}=<{' '.join(n.split(' ')[1:])}>]" for n in needs) + (f"  (settings: {all_[name]['vars']})" if all_[name].get("vars") else "")
    start = f"{flow.ME} run <name> --goal \"<their words>\""
    meant = named(all_, words)
    if meant:
        return f"PICK {told(meant)}\nstart: {start.replace('<name>', meant)}"
    near = [n for s, n in ranked[:5] if s > 0]
    if len(re.findall(r"(?:^|\s)\d{1,2}[.)]\s", words)) >= 3 and "ask-proof" in all_:       # a numbered list of asks, whatever each is about
        near = ["ask-proof", *[n for n in near if n != "ask-proof"][:4]]
    if not near:
        return "NONE: no flow here is for that. Do it as plain work; a flow would only add steps."
    return ("NEAREST by words alone, best first. You judge: is one of them what is meant?\n" + "\n".join(f"  {told(n)}" for n in near)
            + f"\nyes: {start}\ntwo could be: ask the owner which, in one line\nno: do it as plain work and say so; a flow would only add steps")


# ---- the memory ----------------------------------------------------------------------------------------------

def lessons(repo: Path) -> list[dict]:
    path = Path(repo) / LESSONS
    rows = []
    for line in path.read_text(encoding="utf-8").split("\n") if path.is_file() else []:
        try:
            row = json.loads(line)
        except ValueError:
            continue                          # a merge's marker or a torn line loses itself, never the file
        if isinstance(row, dict) and row.get("text"):
            rows.append(row)
    return rows


def worth(row: dict) -> float:
    return row.get("seen", 1) + 2 * row.get("won", 0) - 0.5 * max(0, row.get("shown", 0) - 3 * row.get("won", 0)) + 2 * (row.get("kind") == "told")


def write(repo: Path, rows: list[dict]) -> None:
    path = Path(repo) / LESSONS
    path.parent.mkdir(parents=True, exist_ok=True)
    if len(rows) > KEEP:
        good = sorted(rows, key=worth, reverse=True)[:KEEP]
        rows = [r for r in rows if r in good]
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8", newline="\n")


def learn(repo: Path, row: dict) -> bool:
    text = re.sub(r"\s+", " ", str(row.get("text", ""))).strip()[:300]
    if len(text) < 12 or staged_scan.scan_text("lesson", text):
        return False
    rows, key = lessons(repo), re.sub(r"\d+", "#", text)
    same = next((r for r in rows if r.get("block") == row.get("block") and re.sub(r"\d+", "#", r["text"]) == key), None)
    if same:
        same["seen"], same["at"] = same.get("seen", 1) + 1, time.strftime("%Y-%m-%d")
    else:
        rows.append({"at": time.strftime("%Y-%m-%d"), "flow": row.get("flow", ""), "block": row.get("block", ""), "kind": row.get("kind", "told"),
                     "text": text, "words": sorted(set(stems(str(row.get("words", "")))))[:12], "seen": 1, "shown": 0, "won": 0})
    write(repo, rows)
    return True


def recall(repo: Path, words: str, block: str = "", most: int = 3) -> list[dict]:
    asked, ranked = set(stems(words)), []
    for r in lessons(repo):
        fit = len(asked & (set(r.get("words") or []) | set(stems(r["text"])))) + 3 * (bool(block) and r.get("block") == block)
        if fit >= 2:
            ranked.append((fit + 0.3 * worth(r), r))
    return [r for _, r in sorted(ranked, key=lambda x: -x[0])[:most]]


def shown(repo: Path, texts: list[str], won: bool = False) -> None:
    rows = lessons(repo)
    for r in rows:
        if r["text"] in texts:
            r["won" if won else "shown"] = r.get("won" if won else "shown", 0) + 1
    if texts:
        write(repo, rows)


def card(repo: Path, state: dict) -> str:
    """The run on one phone screen: how it ended, by whose word, what it left, what is next."""
    rows, folder = flow.history(repo, state), Path(repo) / ".flow" / state["id"]
    head = flow.parse(repo, state["flow"])[0]
    judged = [r for r in rows if r.get("kept")]
    last = judged[-1] if judged else {}
    files = [p.name for p in sorted(folder.iterdir()) if p.is_file() and (p.suffix in (".md", ".svg", ".yml") or p.name in head.get("leaves", ""))]
    whole = flow.audit(repo, state)
    good = state["status"] == "done" and not whole
    word = "DONE" if good else "NOT DONE"
    if state["status"].startswith("ended") and not whole:        # every step was walked and the answer is a plain one, or it left at a stop=
        word = f"ANSWER {rows[-1].get('exit', '')}" if state["pc"] >= len(state["prog"]) else "ENDED EARLY"
    word = "WAITING" if "BROKEN: waiting: " in state["status"] else word      # nothing is wrong: what it is about has not happened yet
    own = sorted(n for n in state.get("blocks", {}) if flow.found(repo, "blocks").get(n) and not flow.found(repo, "blocks")[n].is_relative_to(flow.HERE))
    lines = [f"{word}  {state['flow']}: {(state['goal'] or head.get('goal', ''))[:160]}"]
    lines += [f"how it ended: {state['status']}"] * (not good)
    lines += [f"by the runner's own check ({last.get('block')}): {str(last.get('note', '')).split('| gate: ')[-1][:260]}"] * bool(last)
    wanted = list(dict.fromkeys(g for op in state["prog"] for g in op.get("guards", []))) if "posts" not in state else []
    lines += [f"NOT GUARDED (run --unguarded): it wanted {', '.join(wanted)}"] * bool(wanted)
    lines += [f"judged by this repo's own blocks, not the library's: {', '.join(own)}"] * bool(own)
    lines += [f"left: {', '.join(files)} in .flow/{state['id']}/"] * bool(files)
    lines += [f"{sum(r.get('exit') in ('fail', 'refused', 'gaps', 'moving', 'slower', 'sinks', 'practice', 'void') for r in judged)} times a check said no on the way; "
              f"log {'whole' if not whole else 'BROKEN: ' + whole[0]}"]
    lines += [f"lessons for the next run are in {LESSONS.as_posix()}: read it, and commit it if they may be seen"] * (Path(repo) / LESSONS).is_file()
    return "\n".join(lines)


def exam(repo: Path, path: Path) -> tuple[int, int, int, list[str]]:
    """(right, asked back, cases, the wrong ones). For `none` it is right to say so; to ask back there is a bother and is
    counted with the wrong ones, as is a flow started for nothing."""
    right = back = 0
    wrong, rows = [], [x.split("\t") for x in path.read_text(encoding="utf-8").splitlines() if x.strip() and not x.startswith("#")]
    for words, want in rows:
        ranked = pick(repo, words)
        got = sure(ranked, words)
        near = [n for s, n in ranked[:3] if s >= ASK]
        if (got or ("asked" if near else "none")) == want:
            right += 1
        elif not got and want in near:
            back += 1
        else:
            wrong.append(f"{words[:90]}: wanted {want}, got {got or ('asked back ' + '/'.join(near) if near else 'nothing')}")
    return right, back, len(rows), wrong


def selftest() -> int:
    b = Bench("shared", {".claude/flow/flows/wash.flow": "goal: clean dishes\nwhen: dishes are dirty, wash the plates\nwork\n",
                         ".claude/flow/flows/cook.flow": "goal: a warm meal\nwhen: hungry, cook dinner, bake bread\nneeds: food what to cook\nwork\n",
                         ".claude/flow/flows/plain.flow": "goal: wash and cook\nwork\n"})
    names = set(heads(b.repo))
    b.check("a flow with no when: is offered", "plain" not in names and {"wash", "cook"} <= names)
    b.check("plain words do not find the flow", sure(pick(b.repo, "the plates are dirty again")) == "wash")
    b.write({".claude/flow/flows/ferry-out.flow": "goal: sent\nneeds: flow the flow to send\nwhen: send a flow over\nwork\n"})
    b.check("a flow named as what another works on is started itself", chosen(b.repo, "send cook over by ferry").startswith("PICK ferry-out") and chosen(b.repo, "run cook now").startswith("PICK cook"))
    b.check("its name does not find it", chosen(b.repo, "run cook now").startswith("PICK cook") and "--set food=<what to cook>" in chosen(b.repo, "run cook now"))
    b.write({".claude/flow/flows/ask-proof.flow": "goal: all asks\nwhen: every one of my asks\nwork\n"})
    b.check("a numbered list of asks is not read as one", chosen(b.repo, "1. rinse the plates 2. sweep up 3. dry them").find("\n  ask-proof: ") > 0)
    b.check("the nearest is not named first", "\n  wash: " in chosen(b.repo, "the plates are dirty again")[:120])
    b.check("an ask no flow is for starts one", chosen(b.repo, "zebra quagga okapi").startswith("NONE"))
    b.check("a lesson is not kept", learn(b.repo, {"flow": "wash", "block": "scrub", "kind": "refused", "text": "the plate still had 3 spots", "words": "clean the plates"}))
    learn(b.repo, {"flow": "cook", "block": "scrub", "kind": "refused", "text": "the plate still had 7 spots"})
    rows = lessons(b.repo)
    b.check("the same lesson with another number is a second line", len(rows) == 1 and rows[0]["seen"] == 2)
    b.check("a secret was written", not learn(b.repo, {"text": "the key is " + "ghp_" + "a1B2" * 9}))
    b.check("another flow with the same words does not get it", recall(b.repo, "serve dinner on clean plates")[:1] == rows)
    b.check("a lesson about something else is shown", not recall(b.repo, "translate a poem"))
    b.check("the same block does not get it", recall(b.repo, "", "scrub") == rows or len(recall(b.repo, "x", "scrub")) == 1)
    with open(b.repo / LESSONS, "a", encoding="utf-8") as out:
        out.write("<<<<<<< HEAD\n")
    b.check("a merge marker takes the memory with it", len(lessons(b.repo)) == 1)
    shown(b.repo, [rows[0]["text"]], won=True)
    b.check("a win is not counted", lessons(b.repo)[0]["won"] == 1)
    for n in range(KEEP + 20):
        learn(b.repo, {"block": f"b{'x' * (n % 7)}", "text": f"lesson about {chr(97 + n % 26)}{chr(97 + n // 26)} and nothing else"})
    kept = lessons(b.repo)
    b.check(f"the file grows without end ({len(kept)}) or drops the proven lesson", len(kept) == KEEP and any(r["won"] for r in kept))
    cases = Path(__file__).resolve().parent / "pick-cases.tsv"
    if cases.is_file():
        right, back, total, wrong = exam(Path(__file__).resolve().parent, cases)
        b.check(f"the chooser got worse: {right} right, {back} asked back, of {total}: {wrong[:4]}", right + back >= 0.88 * total)
    return b.end()


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    if sys.argv[1:2] == ["pick"] and sys.argv[2:]:
        print(chosen(Path.cwd(), " ".join(sys.argv[2:])))
    elif sys.argv[1:2] == ["exam"] and sys.argv[2:]:
        ok, asked_back, cases_, bad = exam(Path.cwd(), Path(sys.argv[2]))
        print("\n".join(bad) + f"\n{ok} right, {asked_back} asked back with the right one among three, {len(bad)} wrong, of {cases_}")
    else:
        sys.exit(selftest())
