"""steps.fold: two look-ups in a row, and the second never needed the first one's answer? They could have been one step.

    PostToolBatch hook:  python -S -B .claude/hooks/steps_fold.py
    python steps_fold.py --selftest

Every step reads the whole context back, whatever it fetches. "Batch independent calls" is a line in many presets, said
at the start and forgotten by the middle. This says it at the moment it was missed, and only then: when ROW steps in a
row were look-ups that needed nothing from the step before, the session is told once, in one line. It is told again
only after AGAIN more such steps, at most MOST times a session.

A step needs the one before when a word of its calls (a path, a file's name, an identifier, a line number) stands in
what the step before returned and was not already in what that step asked. Unsure counts as needed: a failed call, a
cut answer, the same file again, a command that may change something. So it stays quiet more often than it must.
The toy it comes from: GHM modular's fold, which closes a run of modules into one block.
State: one small JSON per session in the git folder (hookkit). Nothing is written in the repo.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
if not (HERE / "hookkit.py").is_file() and HERE.parent.name != ".claude":
    sys.path += [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

ROW, AGAIN, MOST = 2, 6, 3           # steps in a row before the line; more of them before it is said again; times a session
KEEP = 60_000                        # characters of an answer that are looked through; a longer one counts as needed
STATE = "steps-fold.json"
LOOKS = {"Read", "Grep", "Glob", "LS", "WebFetch", "WebSearch"}
READS = {"ls", "cat", "head", "tail", "grep", "egrep", "fgrep", "rg", "wc", "pwd", "echo", "printf", "find", "diff", "stat", "which", "cd",
         "true", "sort", "uniq", "cut", "tr", "date", "test", "file", "du", "df", "basename", "dirname", "jq", "nl", "tree", "sed", "awk",
         "Get-Content", "Get-ChildItem", "Select-String", "Test-Path", "Get-Item"}
GIT = {"status", "log", "diff", "show", "branch", "rev-parse", "ls-files", "remote", "blame", "grep", "describe"}
WORD = re.compile(r"[A-Za-z_][\w-]{3,}|\d{2,}")
PLAIN = set("""grep head tail find sort uniq echo print true false null none name type file files path text json yaml toml python python3
node bash home users user windows program temp http https with from that this then else done each class import return self main master
origin status diff show oneline maxdepth include exclude output_mode content files_with_matches limit offset pattern file_path
command description glob""".split())


def text_of(content) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "".join(str(p.get("text") or "") if isinstance(p, dict) else str(p) for p in content)
    return "" if content is None else json.dumps(content, ensure_ascii=False)


def looks(name: str, ask: dict) -> bool:
    """This call only looks: it changes nothing, as far as can be read here."""
    if name in LOOKS:
        return True
    if name not in ("Bash", "PowerShell"):
        return False
    line = str(ask.get("command") or "")
    if not line.strip() or ask.get("run_in_background") or kit.shell_writes(line):
        return False
    ran = kit.commands(line, name == "PowerShell")
    for argv in ran:
        rest = [w for w in argv[1:] if not w.startswith("-")]
        if argv[0] == "git":
            if not rest or not GIT & set(rest[:2]) or {"-D", "-d", "-m", "add", "remove", "set-url"} & set(argv):
                return False
        elif argv[0] not in READS or (argv[0] == "find" and {"-delete", "-exec", "-execdir", "-ok"} & set(argv)):
            return False
    return bool(ran)


def kind(calls: list) -> str:
    """"look" when every call of the step only looks, else ""."""
    return "look" if calls and all(looks(name, ask) for name, ask in calls) else ""


def words(ask: dict) -> set:
    """What a call is about: names and line numbers in its input, common words and its description aside."""
    said = " ".join(str(v) for k, v in ask.items() if k not in ("description", "timeout", "limit"))
    return {w for w in WORD.findall(said) if w.lower() not in PLAIN}


def target(name: str, ask: dict) -> str:
    return str(ask.get("file_path") or "") if name == "Read" else str(ask.get("url") or "")


def foldable(before: list, now: list) -> bool:
    """before: [(name, input, answer, failed)] of one step; now: [(name, input)] of the next. True when both only
    look and nothing in `now` can be traced to an answer of `before`."""
    if not kind([(n, a) for n, a, *_ in before]) or not kind(now):
        return False
    if any(failed or len(answer) > KEEP for *_, answer, failed in before):
        return False
    asked = set().union(*(words(a) for _, a, *_ in before))
    same = {target(n, a) for n, a, *_ in before} - {""}
    told = "\n".join(answer for _, _, answer, _ in before)
    for name, ask in now:
        about = words(ask)
        if not about or target(name, ask) in same or any((name, ask) == (n, a) for n, a, *_ in before):
            return False
        if any(w in told for w in about - asked):
            return False
        if not about - asked:                                # only words it had asked about: the same thing looked at closer
            return False
    return True


def reply(ev: dict) -> dict | None:
    calls = [c for c in ev.get("tool_calls") or [] if isinstance(c, dict)]
    top = kit.root(ev)
    who = f"{ev.get('session_id')}/{ev.get('agent_id') or ''}"
    data = kit.load(top, STATE)
    mine = data.get(who) or {"row": 0, "said": 0, "wait": 0}
    before, asks = mine.get("last") or [], [(str(c.get("tool_name") or ""), c.get("tool_input") or {}) for c in calls]
    hit = ev.get("prompt_id") == mine.get("prompt") and foldable(before, asks)
    mine["row"] = mine["row"] + 1 if hit else 0
    mine["wait"] = max(0, mine["wait"] - hit)
    mine["prompt"] = ev.get("prompt_id")
    answers = [text_of(c.get("tool_response")) for c in calls]
    mine["last"] = [[n, a, t, len(t) > KEEP] for (n, a), t in zip(asks, answers)] if kind(asks) and sum(map(len, answers)) <= KEEP else []
    say = mine["row"] >= ROW and mine["said"] < MOST and not mine["wait"]
    if say:
        mine.update(row=0, said=mine["said"] + 1, wait=AGAIN)
    data.pop(who, None)
    data[who] = mine
    kit.save(top, STATE, dict(list(data.items())[-4:]))
    return kit.context("PostToolBatch", "[steps.fold] The last look-ups did not need each other's answers. Send the ones you "
                       "already know you want together, in one message: each extra step reads the whole context again.") if say else None


def selftest() -> int:
    bad, top = [], kit.sandbox()
    def step(*calls, session="s", prompt="p"):
        return reply({"hook_event_name": "PostToolBatch", "session_id": session, "prompt_id": prompt, "cwd": str(top),
                      "tool_calls": [{"tool_name": n, "tool_input": a, "tool_response": t} for n, a, t in calls]})
    read = lambda name, text="nothing here": ("Read", {"file_path": f"/r/{name}.py"}, text)              # noqa: E731
    bad += ["spoke at the first look-up"] * bool(step(read("alpha")))
    bad += ["spoke at the first one that could fold"] * bool(step(read("beta")))
    said = step(read("gamma"))
    bad += ["silent at two in a row"] * ("steps.fold" not in str(said))
    bad += ["said again at once"] * bool(step(read("delta")) or step(read("epsilon")))
    step(read("alpha", "import beta"), session="t")
    bad += ["a file the answer named was called independent"] * bool(step(read("beta", "import gamma"), session="t") or step(read("gamma"), session="t"))
    for n, line in enumerate(("make build", "git push origin main", "echo x > notes.txt", "find . -delete", "git branch -D old", "python -c 'print(1)'", "rm junk")):
        bad += [f"`{line}` was called a look"] * looks("Bash", {"command": line})
    for line in ("git log --oneline | head -5", "cd /a && grep -rn 'x y' src 2>/dev/null", "sed -n 1,5p notes.md", "ls -la; wc -l a.py"):
        bad += [f"`{line}` was not called a look"] * (not looks("Bash", {"command": line}))
    a = [("Grep", {"pattern": "load_rates"}, "src/rates.py:120:def load_rates", False)]
    bad += ["a line number from a search was missed"] * foldable(a, [("Read", {"file_path": "/r/other.py", "offset": 120})])
    bad += ["a failed look-up was folded"] * foldable([("Read", {"file_path": "/r/alpha.py"}, "no such file", True)], [("Read", {"file_path": "/r/beta.py"})])
    bad += ["more of the same file was folded"] * foldable([("Read", {"file_path": "/r/alpha.py"}, "x", False)], [("Read", {"file_path": "/r/alpha.py", "offset": 400})])
    step(read("one1"), session="u", prompt="p1")
    bad += ["a new prompt was counted as the same run"] * bool(step(read("two2"), session="u", prompt="p2") or step(read("three3"), session="u", prompt="p2"))
    return kit.report("steps.fold", bad)


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    kit.run(reply)
