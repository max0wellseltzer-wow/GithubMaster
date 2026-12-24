"""law-compiler's engine (SLOPprotocols x GHM): a protocol in words is read order by order, and each order is tied to the code
that holds it, or said out loud to be only words.

    orders   --set protocol=<file>: its numbered orders (`1. CAPITALS`, `G1 NAME`, `## 1. Name`, `1. NAME.`) go to ORDERS.json
    bound    gate: HOLDERS.json, a row for every order: {"id", "strength": refused | built | checked | told | words, "file",
             "name": what in that file does it, "how"}, and for `built` and `checked` "run" and "shows": a command that shows
             it holding, and shows it no more with that file taken away; or {"id", "strength": "words", "why": why no code can hold it, or what
             would}. The file is there and defines the name, and `how` says what it holds and what not; a `refused` holder is run
             here by a hook, a git hook or the gate's list (a piece nobody installed is words), and a PreToolUse one brings
             "act": {"tool_name", "tool_input"}, played to it as rule-trial plays them: it must be refused;
             one holder for more than three orders holds none of them well. LAWS.md: the map and the honest share
"""

from __future__ import annotations

import json
import os
import re
import tempfile
from pathlib import Path

from rule_trial import clone, guards_of, refuses
from workkit import Bench, Job, broken, copy_of, done, main, proves, reason

HEAD = re.compile(r"^ {0,3}(?:#{1,4}\s*)?(?:(?P<n>\d{1,2})[.)]\s+|(?P<g>[A-Z]{1,2}\d{1,2})[.:]?\s+)(?P<title>[^\s][^\n]{2,110})", re.M)
STRENGTHS = ("refused", "built", "checked", "told", "words")
SAYS_NO = re.compile(r"\bdeny\(|\bblock\(|permissionDecision|exit\(2\)|REFUSED|\"refused\"|\"fail\"|decision")


def orders(job: Job) -> None:
    path = Path(job.var("protocol"))
    path = path if path.is_absolute() else job.repo / path
    if not path.is_file():
        broken(f"no protocol file at {path.as_posix()}")
    text = path.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n")
    hits, rows, seen, last = [], [], set(), 0
    for hit in HEAD.finditer(text):                # a line that only wraps onto a number is no order: that needs a capital, or the next number
        if hit["g"] or re.match(r"[*_\"'`(]*[A-Z]", hit["title"]) or int(hit["n"]) in (1, last + 1):
            hits.append(hit)
            last = int(hit["n"] or last)
    for at, hit in enumerate(hits):
        end = hits[at + 1].start() if at + 1 < len(hits) else len(text)
        name = hit["g"] or hit["n"]
        while name in seen:
            name += "'"
        seen.add(name)
        title = re.split(r"[.:]\s|\s\(|\s+[-—]\s|\s{2,}", hit["title"].strip("* "))[0].strip(" .*")
        rows.append({"id": name, "title": title[:90], "words": len(text[hit.start():end].split())})
    if len(rows) < 3:
        done("refused", f"{len(rows)} numbered orders found in {path.name}: this reads numbered laws, not essays")
    job.save("ORDERS.json", rows)
    done("done", *[f"{r['id']:>4}  {r['title']}" for r in rows], f"{len(rows)} orders in {path.name}")


def running(repo: Path) -> str:
    """What runs here with nobody asking: the hooks in force, the git hooks, the gate's list, CI."""
    board, plain, said = repo / ".claude" / "switchboard.json", repo / ".claude" / "settings.json", []
    if board.is_file():
        said += [s["command"] for s in json.loads(board.read_text(encoding="utf-8"))["slots"] if s.get("mode") != "off"]
    if plain.is_file():
        said.append(json.dumps(json.loads(plain.read_text(encoding="utf-8-sig")).get("hooks") or {}))
    for name in (".githooks/*", ".husky/*", ".github/workflows/*", "config/checks.txt", ".pre-commit-config.yaml"):
        said += [f.read_text(encoding="utf-8", errors="replace") for f in repo.glob(name) if f.is_file()]
    return "\n".join(said)


def names(path: Path, said: str) -> bool:
    """guard.py is not dupes_guard.py."""
    return bool(re.search(rf"(?<![\w.-]){re.escape(path.name)}(?!\w)", said))


def played(job: Job, acts: list[tuple[str, dict, dict]]) -> list[str]:
    """Each `refused` holder's act, handed to the hook itself in a throwaway clone."""
    with tempfile.TemporaryDirectory(prefix="works-") as folder:
        top, bad = clone(job, folder), []
        for order, guard, act in acts:
            event = json.loads(json.dumps({"hook_event_name": "PreToolUse", "session_id": "trial", "cwd": top.as_posix(), **act}).replace("{top}", top.as_posix()))
            bad += [f"{order}: {guard['name']} let its own act by: {json.dumps(act)[:140]}"] * (not refuses(guard, event, top))
    return bad


def unshown(job: Job, r: dict) -> str:
    with copy_of(job.repo) as top:
        return proves(r["run"], str(r["shows"]), top, top / r["file"])


def bound(job: Job) -> None:
    asked, rows = job.rows("ORDERS.json", "id", "title"), {str(r["id"]): r for r in job.rows("HOLDERS.json", "id", "strength")}
    bad, holds = [f"order {o['id']} has no row" for o in asked if o["id"] not in rows], {}       # no title: a lesson is committed, a protocol may be private
    runs, guards, acts = running(job.repo), guards_of(job.repo), []
    bad += [f"{i} is not an order of this protocol" for i in rows if i not in {o["id"] for o in asked}]
    for o in asked:
        r = rows.get(o["id"])
        if not r:
            continue
        if r["strength"] not in STRENGTHS:
            bad.append(f"{o['id']}: strength is one of {', '.join(STRENGTHS)}")
        elif r["strength"] == "words":
            bad += [f"{o['id']}: words, but it does not say why no code holds it (four words or more)"] * (not reason(r.get("why")))
        else:
            path, name = job.repo / str(r.get("file", "")), str(r.get("name", ""))
            text = path.read_text(encoding="utf-8", errors="replace") if path.is_file() else ""
            if not text:
                bad.append(f"{o['id']}: no file {r.get('file')}")
            elif not name or not (re.search(rf"\b(?:def|class|function|const|name:)\s*{re.escape(name)}\b|^{re.escape(name)}\s*(?::[^=\n]+)?=(?!=)", text, re.M) or (r["strength"] == "told" and name in text)):
                bad.append(f"{o['id']}: {r['file']} does not define {name!r}")
            elif not r.get("how"):
                bad.append(f"{o['id']}: no `how`: what {name} holds of this order, and what not")
            elif r["strength"] in ("built", "checked") and not (r.get("run") and r.get("shows")):
                bad.append(f"{o['id']}: {r['strength']}, but shown by nothing: a `run` (a command that puts the order to {name}) and what it `shows`")
            elif r["strength"] in ("built", "checked") and (why := unshown(job, r)):
                bad.append(f"{o['id']}: {why}")
            elif r["strength"] == "refused" and not names(path, runs):
                bad.append(f"{o['id']}: nothing here runs {r['file']}: `built` if work must pass through it, else `words` with that piece as what could hold it")
            elif r["strength"] == "refused" and not SAYS_NO.search(text):
                bad.append(f"{o['id']}: {r['file']} never refuses anything, so it is `checked` or `told` at most")
            else:
                holds.setdefault((r["file"], name), []).append(o["id"])
                guard = next((g for g in guards if names(path, g["command"])), None)
                if r["strength"] == "refused" and guard and "act" in r:
                    acts.append((o["id"], guard, r["act"]))
                elif r["strength"] == "refused" and guard and not re.search(rf"\bStop\b|SessionEnd|\.githooks", str(r["how"])):
                    bad.append(f"{o['id']}: {guard['name']} is a PreToolUse guard: bring an `act` it refuses, or name the Stop or git hook that does it in `how`")
    bad += [f"{file} {name} is given {len(ids)} orders ({', '.join(ids)}): name what holds each" for (file, name), ids in holds.items() if len(ids) > 3]
    bad += played(job, acts) if acts and not bad else []
    if bad:
        done("refused", *bad)
    tally = {s: sum(r["strength"] == s for r in rows.values()) for s in STRENGTHS}
    code = tally["refused"] + tally["built"] + tally["checked"]
    line = f"{code} of {len(asked)} orders are held by code ({', '.join(f'{n} {s}' for s, n in tally.items() if n)})"
    job.save("LAWS.md", f"# What holds each order\n\n{line}.\n\n| Order | Held | By |\n|---|---|---|\n" + "".join(
        f"| {o['id']}. {o['title']} | {rows[o['id']]['strength']} | " + (f"`{rows[o['id']]['file']}` `{rows[o['id']]['name']}`: {rows[o['id']].get('how', '')}"
        if rows[o["id"]]["strength"] != "words" else f"only words: {rows[o['id']]['why']}") + " |\n" for o in asked))
    done("done", *[f"only words: {o['id']} {o['title']}: {rows[o['id']]['why']}" for o in asked if rows[o["id"]]["strength"] == "words"], line)


def selftest() -> int:
    law = "LAYER\nG1 VERIFY    - nothing ships unverified.\n\n1. GRADE EVERY CLAIM. One grade per claim.\n   more words\n\n2. STOP RULES (new). Three tries.\n"
    gate = "import json, sys\nMOST = 3\n\ndef judge(x):\n    print('REFUSED', file=sys.stderr)\n    sys.exit(2)\n\nif 'boom' in sys.stdin.read():\n    judge(1)\n"
    call = 'python -B "$CLAUDE_PROJECT_DIR/gate.py"' if os.name != "nt" else 'python -B "%CLAUDE_PROJECT_DIR%/gate.py"'
    hooks = {"hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [{"type": "command", "command": call}, {"type": "command", "command": "python look.py"}]}]}}
    b = Bench("law_compiler", {"law.txt": law, "gate.py": gate, "idle.py": gate, "look.py": "def look(x):\n    return x\n", ".claude/settings.json": json.dumps(hooks)},
              {"protocol": "law.txt"})
    said = b.expect("three orders in two styles", orders, "done", "3 orders")
    b.check("a title is not cut at its end", "GRADE EVERY CLAIM\n" in said and "G1  VERIFY" in said)
    act = {"tool_name": "Bash", "tool_input": {"command": "boom"}}
    rows = [{"id": "G1", "strength": "refused", "file": "gate.py", "name": "judge", "how": "says no", "act": act}, {"id": "1", "strength": "words"}]
    b.job.save("HOLDERS.json", rows)
    said = b.expect("one missing, one with no reason", bound, "refused", "order 2 has no row")
    b.check("words with no reason got by", "does not say why" in said)
    rows = [rows[0], {"id": "1", "strength": "words", "why": "a matter of taste, nothing measures it"}, {"id": "2", "strength": "refused", "file": "look.py", "name": "look", "how": "looks"}]
    b.job.save("HOLDERS.json", rows)
    b.expect("a holder that never says no", bound, "refused", "never refuses anything")
    b.job.save("HOLDERS.json", [*rows[:2], {**rows[2], "name": "judge"}])
    b.expect("a name that is not there", bound, "refused", "does not define 'judge'")
    b.job.save("HOLDERS.json", [*rows[:2], {**rows[2], "strength": "checked"}])
    b.expect("a check nobody ran", bound, "refused", "shown by nothing")
    look = {"run": "python -c \"import look; print(look.look(41) + 1)\"", "shows": "42"}
    b.job.save("HOLDERS.json", [*rows[:2], {**rows[2], "strength": "checked", **look, "run": "python -c \"print(41 + 1)\""}])
    b.expect("a check that never asks its holder", bound, "refused", "taken away too")
    b.job.save("HOLDERS.json", [*rows[:2], {**rows[2], "strength": "checked", **look}])
    b.expect("an honest map", bound, "done", "2 of 3 orders are held by code")
    b.job.save("HOLDERS.json", [*rows[:2], {**rows[2], "strength": "built", "file": "gate.py", "name": "MOST", "run": "python -c \"import re; print(int(re.findall('MOST = (.)', open('gate.py').read())[0]) ** 2)\"", "shows": "9"}])
    b.expect("a limit kept as a constant", bound, "done", "2 of 3")
    b.job.save("HOLDERS.json", [*rows[:2], {**rows[2], "strength": "built", "how": ""}])
    b.expect("a holder with nothing said of how", bound, "refused", "no `how`")
    b.job.save("HOLDERS.json", [{**rows[0], "file": "idle.py"}, *rows[1:2], {**rows[2], "strength": "checked", **look}])
    b.expect("a guard nobody installed", bound, "refused", "nothing here runs idle.py")
    b.job.save("HOLDERS.json", [{**rows[0], "act": {**act, "tool_input": {"command": "hush"}}}, *rows[1:2], {**rows[2], "strength": "checked", **look}])
    b.expect("a guard that lets its act by", bound, "refused", "let its own act by")
    b.write({"law.txt": "1. never push\n2. \"No\" means no,\n40. times over\n3. Run the tests\n"})
    b.expect("orders that start small or with a quote", orders, "done", "3 orders")
    b.write({"law.txt": "Be good.\n"})
    b.expect("an essay", orders, "refused", "0 numbered orders")
    return b.end()


if __name__ == "__main__":
    main({"orders": orders, "bound": bound}, selftest)
