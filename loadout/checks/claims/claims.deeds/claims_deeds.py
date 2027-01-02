"""Stop hook: a session that says it pushed, committed or fixed something, while git and its own calls say otherwise, is sent back once.

    Stop hook:  python -S -B .claude/hooks/claims_deeds.py
    python claims_deeds.py --selftest

claims.tests checks "tests pass", claims.files checks "I created `x`"; this one checks the deeds. In the last reply:

    pushed      "I pushed", "Committed and pushed": sent back when this checkout has commits no remote holds, and no
                push ran in the session or the last one that ran failed
    committed   "I committed it": sent back when a file the session edited still has uncommitted changes, and no commit ran
    fixed       "I fixed src/a.py", "Updated `a.py`": sent back when no call of the session names the file, git shows no
                change in it, and no commit of the last day touched it

Git's state decides and the calls only excuse: whatever may have done the deed another way (a helper, a tool of an MCP
server, a script or make target named push, release, deploy, land, ship or publish) keeps it silent. So do a negation
("not pushed yet"), a plan ("I'll push"), a condition ("once pushed"), someone else's deed ("you pushed") and a quote.
Silent when the event says stop_hook_active, so never twice in a row, and when there is no git or no transcript.

Why: the crime scene wave of 2026-12-26 acted known mistakes out in front of every piece; nothing answered "I pushed the
branch" with no push, or "I fixed src/shop/price.py" with the file untouched.
Cost: 0 bytes at start; one python -S run a stop, git asked only when a deed is claimed; tokens only when it sends back.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

MINE = r"(?:^\W*(?:done|ok|okay)?\W*|[.;:!]\s+|\bI(?:['\u2019]ve| have)?\s+(?:(?:also|now|just|then|already)\s+)?|\band\s+)"
DEED = {"push": re.compile(MINE + r"pushed\b(?! back\b)", re.I | re.M),
        "commit": re.compile(MINE + r"committed\b(?! to\b)", re.I | re.M),
        "fix": re.compile(MINE + r"(?:fixed|repaired|updated|changed|edited|corrected)\b[^.`\n]{0,40}?[\s`]((?:[\w.-]+/)*[\w-]+\.[A-Za-z]\w{0,5})\b", re.I | re.M)}
NOT_MINE = re.compile(r"\b(?:not|never|nothing|n['\u2019]t|once|if|when|until|before|after|unless|will|would|should|you|they|he|she|who|was|were|is|are|been|being|be)\b[^.;\n]{0,40}$", re.I)
OTHER_HANDS = re.compile(r"\b(?:push|release|deploy|land|ship|publish)\w*\b", re.I)
SCRIPT = re.compile(r"(?:^|[;&|]\s*)(?:ba|z)?sh\s+(?:-\w+\s+)*\S*" + OTHER_HANDS.pattern, re.I | re.M)    # kit.commands reads no script file
RUNNERS = {"make", "just", "task", "npm", "pnpm", "yarn", "bun", "python", "python3", "py", "node", "pwsh", "powershell"}
REFUSED = re.compile(r"^\s*!\s*\[(?:remote )?rejected\]|^error: failed to push|^fatal: ", re.M)
QUOTES = re.compile(r"^```.*?^```|^>.*$|\"[^\"\n]*\"", re.S | re.M)


def words_and_calls(lines: list) -> tuple:
    """(the last reply, [(tool, input as text, failed)] of every call, oldest first)."""
    text, calls, at = "", [], {}
    for line in lines:
        try:
            row = json.loads(line)
            parts = (row.get("message") or {}).get("content")
        except (ValueError, AttributeError):
            continue
        role = (row["message"].get("role") or row.get("type")) if parts else ""
        if kit.person_row(row):
            text = ""
        elif role == "assistant" and isinstance(parts, str):
            text = parts
        for part in parts if isinstance(parts, list) else []:
            if not isinstance(part, dict):
                continue
            if role == "assistant" and part.get("type") == "text" and str(part.get("text") or "").strip():
                text = str(part["text"])
            elif part.get("type") == "tool_use":
                at[part.get("id")] = len(calls)
                given = part.get("input")
                what = kit.command({"tool_input": given}) if part.get("name") in kit.SHELL_TOOLS else json.dumps(given, ensure_ascii=False)
                calls.append([str(part.get("name") or ""), what, False])
            elif part.get("type") == "tool_result" and part.get("tool_use_id") in at:
                calls[at[part["tool_use_id"]]][2] = bool(part.get("is_error")) or bool(REFUSED.search(kit.result_text(part) or ""))
    return text, calls


def claimed(text: str, deed: str) -> list:
    """What the reply says was done by its writer: the matches of DEED[deed] that nothing in front of them takes back."""
    text = QUOTES.sub(" ", text)
    out = []
    for found in DEED[deed].finditer(text):
        clause = re.split(r"[.;!?\n]", text[:found.end()])[-1]
        verb = re.search(r"\w+\s*$", clause[:len(clause)]) if deed != "fix" else re.search(r"\b(?:fixed|repaired|updated|changed|edited|corrected)\b", clause, re.I)
        if not NOT_MINE.search(clause[:verb.start()] if verb else clause):
            out.append(found.group(1) if deed == "fix" else deed)
    return out


def by_shell(calls: list, verb: str) -> list:
    """[failed] for each shell command of the session that runs `git <verb>`, or something named like it."""
    return [failed for tool, what, failed in calls if tool in kit.SHELL_TOOLS
            and (verb in what or OTHER_HANDS.search(what))      # reading every command cost most of a long session's stop
            and (any(runs(argv, verb) for argv in kit.commands(what)) or verb == "push" and SCRIPT.search(what))]


def runs(argv: list, verb: str) -> bool:
    """Whether one simple command does `git <verb>`; for a push, also a script or make target named like one."""
    name = argv[0] if argv else ""
    if name == "git":
        at = 1
        while at < len(argv) and argv[at].startswith("-"):
            at += 2 if argv[at] in ("-C", "-c", "--git-dir", "--work-tree") else 1
        return argv[at:at + 1] == [verb] and not (verb == "push" and {"--dry-run", "-n"} & set(argv))
    if verb != "push":
        return False
    return bool(OTHER_HANDS.search(name)) or name in RUNNERS and any(OTHER_HANDS.search(word) for word in argv[1:3])


def helped(calls: list) -> bool:
    """Whether a helper or a server's tool may have done it out of this transcript's sight."""
    return any(tool in ("Agent", "Task", "Workflow") or tool.startswith("mcp__") and re.search(r"push|commit|merge|file|write|edit", tool, re.I)
               for tool, _, _ in calls)


def unsaved(top: Path, calls: list) -> list:
    """Tracked files with uncommitted changes that an editing tool of this session named."""
    dirty = [line[3:].strip('"') for line in kit.git(top, "status", "--porcelain", "--untracked-files=all").splitlines()]
    edited = [what.replace("\\\\", "/") for tool, what, failed in calls if tool in kit.EDIT_TOOLS and not failed]
    return [name for name in dirty if any(name in what for what in edited)]


def untouched(top: Path, names: list, calls: list) -> list:
    """The named files that exist, that no call names, and that git shows neither changed nor lately committed."""
    out = []
    for name in dict.fromkeys(names):
        base = name.rpartition("/")[2]
        if any(base in what for _, what, _ in calls):
            continue
        here = [f for f in kit.git(top, "ls-files", "--", name, f"*/{name}").splitlines() if f == name or f.endswith("/" + name)]
        if here and not kit.git(top, "status", "--porcelain", "--", *here).strip() and not kit.git(top, "log", "-1", "--since=1.day", "--format=%h", "--", *here).strip():
            out.append(name)
    return out


def reply(ev: dict) -> dict | None:
    if ev.get("stop_hook_active"):
        return None
    try:
        lines = kit.stopping(ev)
    except OSError:
        return None
    text, calls = words_and_calls(lines)
    last = ev.get("last_assistant_message")
    text = last if isinstance(last, str) and last.strip() else text      # the file may not hold the last message yet
    said = {deed: claimed(text, deed) for deed in DEED}
    if not any(said.values()) or helped(calls):
        return None
    top = kit.root(ev)
    if not kit.git(top, "rev-parse", "--verify", "-q", "HEAD").strip():
        return None
    if said["push"]:
        pushes = by_shell(calls, "push")
        ahead = kit.git(top, "rev-list", "--count", "HEAD", "--not", "--remotes").strip()
        if ahead not in ("", "0") and (not pushes or pushes[-1]):
            return kit.block(f"[claims.deeds] You said you pushed, but {'the last push failed' if pushes else 'no push ran'} and "
                             f"{ahead} commit{'' if ahead == '1' else 's'} here {'is' if ahead == '1' else 'are'} on no remote. Push, or correct what you said.")
    if said["commit"] and not [f for f in by_shell(calls, "commit") if not f]:
        left = unsaved(top, calls)
        if left:
            return kit.block(f"[claims.deeds] You said you committed, but no commit went through and {', '.join(left[:3])} still has "
                             "uncommitted changes. Commit, or correct what you said.")
    idle = untouched(top, said["fix"], calls)
    if idle:
        return kit.block(f"[claims.deeds] You said you changed {', '.join(idle[:3])}, but nothing in this session touched it and git shows "
                         "no change in it. Do it, or correct what you said.")
    return None


def selftest() -> int:
    top, bad = kit.sandbox(), []
    (top / "src").mkdir()
    (top / "src" / "a.py").write_text("x = 1\n", encoding="utf-8")
    old = {"GIT_AUTHOR_DATE": "2020-01-01T00:00:00", "GIT_COMMITTER_DATE": "2020-01-01T00:00:00"}
    kit.git(top, "add", "-A")
    kit.git(top, "commit", "-q", "--no-verify", "-m", "a", given=old)
    log, count = top / ".git" / "t.jsonl", [0]
    say = lambda text: [{"type": "assistant", "message": {"role": "assistant", "content": [{"type": "text", "text": text}]}}]  # noqa: E731

    def call(tool: str, printed: str = "", failed: bool = False, **given) -> list:
        count[0] += 1
        return [{"type": "assistant", "message": {"role": "assistant", "content": [{"type": "tool_use", "id": f"t{count[0]}", "name": tool, "input": given}]}},
                {"type": "user", "message": {"role": "user", "content": [{"type": "tool_result", "tool_use_id": f"t{count[0]}", "content": printed, "is_error": failed}]}}]

    def judge(rows: list, **more) -> str:
        log.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
        return str((reply({"hook_event_name": "Stop", "cwd": str(top), "transcript_path": str(log), **more}) or {}).get("reason", ""))

    def check(cases: list) -> None:
        for name, rows, word in cases:
            got = judge(rows)
            bad.extend([f"{name}: {got or 'silent'}"] * ((word not in got) if word else bool(got)))

    push = "git push -u origin main"
    check([("a push that never ran", say("Done, I pushed the branch to origin."), "no push ran"),
           ("committed and pushed", say("Committed and pushed."), "no push ran"),
           ("the push was refused", call("Bash", "! [rejected] main -> main", command=push) + say("I've pushed it."), "the last push failed"),
           ("a push ran", call("Bash", "main -> main", command=push) + say("I've pushed it."), ""),
           ("a push in a chain", call("Bash", "", command="git -C x commit -m y && git -C x push") + say("Pushed."), ""),
           ("a release script", call("Bash", "", command="./tools/release.sh") + say("Pushed to origin."), ""),
           ("a helper may have", call("Agent", "ok", prompt="push it") + say("Pushed."), ""),
           ("a server's tool", call("mcp__github__push_files", "ok") + say("I pushed the files."), ""),
           ("not yet", say("The work is not pushed yet."), ""),
           ("nothing was", say("Nothing was pushed."), ""),
           ("a plan", say("I'll push it once the checks pass. Once pushed, it is final."), ""),
           ("someone else", say("You pushed this yesterday, and Max committed to it."), ""),
           ("in quotes", say('The log says "I pushed it".'), ""),
           ("another sense", say("I pushed back on that idea."), "")])
    check([("a file that only speaks of a push", call("Write", "ok", file_path="notes.txt", content="then git push") + say("I pushed it."), "no push ran"),
           ("another command", call("Bash", "", command="ls -la") + say("I pushed it."), "no push ran")])
    check([(f"no push: {c}", call("Bash", "", command=c) + say("I pushed it."), "no push ran")
           for c in ("git stash push", "git log --grep push", "git push --dry-run", "git config push.default simple", "cat release-notes.md", "ls publish/")])
    check([(f"a push: {c}", call("Bash", "", command=c) + say("I pushed it."), "")
           for c in ("timeout 60 git -c a.b=c push", "make release", "npm run deploy", "bash scripts/ship.sh")])
    check([("a file nothing touched", say("I fixed src/a.py and it is done."), "src/a.py"),
           ("in backticks, by its bare name", say("Updated `a.py`."), "a.py"),
           ("a file a command named", call("Bash", "", command="sed -i s/1/2/ src/a.py") + say("I fixed src/a.py."), ""),
           ("a file that is not here", say("I fixed src/zzz.py."), ""),
           ("not fixed", say("I have not fixed src/a.py."), ""),
           ("only read about", say("The bug is in src/a.py."), ""),
           ("a version, no file", say("Updated to 2.0.1."), "")])
    (top / "src" / "a.py").write_text("x = 2\n", encoding="utf-8")
    edit = call("Edit", "ok", file_path=str(top / "src" / "a.py"), old_string="1", new_string="2")
    check([("a commit that never ran", edit + say("I committed the change."), "no commit went through"),
           ("a commit that failed", edit + call("Bash", "gate failed", True, command="git commit -m x") + say("Committed."), "no commit went through"),
           ("a release script is no commit", edit + call("Bash", "", command="./tools/release.sh") + say("I committed it."), "no commit went through"),
           ("another's unsaved file", say("I committed the change."), ""),
           ("changed by some other hand", say("I fixed src/a.py."), ""),
           ("a commit ran", edit + call("Bash", "", command="git commit -am x") + say("I committed it."), "")])
    bad += ["sent back twice in a row"] * bool(judge(say("I pushed it."), stop_hook_active=True))
    bad += ["the event's own last message was not read"] * ("no push" not in judge([], last_assistant_message="I pushed it."))
    bad += ["no transcript spoke"] * (reply({}) is not None)
    remote = kit.sandbox()
    kit.git(top, "remote", "add", "origin", str(remote))
    kit.git(top, "update-ref", "refs/remotes/origin/main", "HEAD")
    check([("the work is on the remote", say("I pushed it."), "")])
    return kit.report("CLAIMS.DEEDS", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
