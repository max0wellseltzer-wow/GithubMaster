"""Stop, UserPromptSubmit and SessionStart hook: what the session asked the owner to do is kept, and shown again.

    Stop, UserPromptSubmit, SessionStart hook:  python -S -B .claude/hooks/owner_todo.py
    python owner_todo.py --selftest

A session marks what only the owner can do with a line holding "👉" then "YOU" ("👉 **YOU:** merge #109"), or says it in
a heading of its own that ends in a colon ("Next steps for you:", "What only you can do:", "You still need to:"; PLAIN).
Nothing this piece installs asks for the mark, and until 2026-12-24 a plain reply was not kept. At
each Stop this hook reads the session's last reply (the event's last_assistant_message, else the transcript's
last 512 KB) and keeps every such item: its line and the lines after it, up to a blank line, cut at 400
characters, once: the same thing asked again in other words (same_ask) is the same item. The owner never has to ask "do I have to do something?":
  - at session start, the open items (oldest first, at most 5) are shown once per session;
  - a prompt like "what do I do", "what's left for me", "my todo" or "todo?" gets the open list, numbered;
  - "done 3", "done 1,2" or "done all" ticks items off and says so in one line.
State: owner-todo.json in the git folder. Never blocks; silent when nothing is open or anything fails.
"""

from __future__ import annotations

import json
import re
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
if not (HERE / "hookkit.py").is_file() and HERE.parent.name != ".claude":      # beside decides; in GithubMaster the kit's folder, after the standard library
    sys.path += [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

TAIL, STATE, CUT, SHOWN = 512 * 1024, "owner-todo.json", 400, 5
MARK = re.compile(r"👉\W*YOU\b")
PLAIN = re.compile(r"^[\s#>*_-]*(?:(?:the |your )?(?:next|remaining|open|last) (?:steps?|things?|actions?|to-?dos?) (?:left )?for you|(?:things )?left for you(?: to do)?"
                   r"|(?:what|things|the (?:one|only) thing) (?:only )?you(?: still)? (?:can|need to|have to|must) do|only you can do(?: this| these)?|you(?:'ll| will)?(?: still)? (?:need|have) to(?: do)?"
                   r"|(?:for you|your part|your turn|over to you|i need (?:this |these )?from you|what i need from you))"
                   r"(?: (?:now|next|before [\w ]{1,30}|by hand))?(?: \([^)\n]{1,40}\))?[*_]*:", re.I)
ACTS = {"merge", "review", "approve", "close", "delete", "add", "create", "install", "run", "sign", "pay", "publish", "revoke", "rotate", "set", "turn"}
ASKS = re.compile(r"\b(what do i (do|need to do|have to do)|what'?s left for me|my to-?dos?|owner to-?dos?)\b|"
                  r"^\s*to-?dos?\s*\??\s*$", re.I)
DONE = re.compile(r"^\s*done\s+(all|\d+(?:\s*,\s*\d+)*)\s*\.?\s*$", re.I)


def last_reply(ev: dict) -> str:
    """The session's last reply: every assistant text after the newest prompt the owner typed."""
    if isinstance(ev.get("last_assistant_message"), str) and ev["last_assistant_message"].strip():
        return ev["last_assistant_message"]
    try:
        with open(str(ev.get("transcript_path")), "rb") as f:
            f.seek(max(0, f.seek(0, 2) - TAIL))
            lines = f.read().decode("utf-8", "replace").splitlines()
    except (OSError, TypeError):
        return ""
    texts = []
    for line in reversed(lines):
        try:
            entry = json.loads(line)
        except ValueError:
            continue
        msg = (entry.get("message") or {}) if isinstance(entry, dict) else {}
        content = msg.get("content")
        if msg.get("role") == "user" and isinstance(content, str) and not entry.get("isMeta") and not entry.get("isCompactSummary"):
            break
        if msg.get("role") == "assistant" and isinstance(content, list):
            texts += [str(p.get("text") or "") for p in reversed(content) if isinstance(p, dict) and p.get("type") == "text"]
    return "\n\n".join(reversed(texts))


def same_ask(a: str, b: str) -> bool:
    """Two items ask for one thing: the same #numbers and links with one act in common (merge #109, please merge PR
    #109), or, with none, seven words of ten alike."""
    words = lambda t: set(re.findall(r"[#\w./-]*\w", MARK.sub(" ", t).lower()))  # noqa: E731
    named = lambda t: set(re.findall(r"#\d+|https?://\S*[\w/]", t))  # noqa: E731
    one, two = words(a), words(b)
    if named(a) or named(b):
        return named(a) == named(b) and (one & ACTS) == (two & ACTS)
    return len(one & two) >= 0.7 * len(one | two)


def items_in(text: str) -> list:
    """Each "👉 YOU" line or PLAIN heading with the lines after it, up to a blank line (a heading alone on its line
    takes the paragraph below it), cut at CUT characters. Code blocks are not read."""
    found, lines = [], re.sub(r"```.*?(?:```|\Z)", "", text, flags=re.S).splitlines()
    for i, line in enumerate(lines):
        if not (MARK.search(line) or PLAIN.match(line)):
            continue
        block = [line.strip()]
        rest = lines[i + 1:]
        if line.strip(" *_").endswith(":") and rest[:1] and not rest[0].strip():
            rest = rest[1:]
        for after in rest:
            if not after.strip() or MARK.search(after) or PLAIN.match(after):
                break
            block.append(after.strip())
        item = " ".join(block)
        found.append(item if len(item) <= CUT else item[:CUT - 1] + "…")
    return found


def listed(items: list) -> str:
    return "\n".join(f"{i['n']}. {i['text']}" for i in items)


def reply(ev: dict) -> dict | None:
    top, name = kit.root(ev), str(ev.get("hook_event_name") or "")
    state = kit.load(top, STATE)
    items = state.setdefault("items", [])
    open_items = [i for i in items if not i.get("done")]
    if name == "Stop":
        known, new = [str(i.get("text")) for i in items], []
        for text in items_in(last_reply(ev)):
            if not any(text == old for old in known) and not any(same_ask(text, str(i.get("text"))) for i in open_items) \
                    and not any(same_ask(text, t) for t in new):
                new.append(text)
        for text in new:
            items.append({"n": max([i.get("n", 0) for i in items] + [0]) + 1, "text": text,
                          "date": time.strftime("%Y-%m-%d %H:%M"), "done": False})
        if new:
            kit.save(top, STATE, state)
        return None
    if name == "SessionStart":
        sid, seen = str(ev.get("session_id") or ""), state.setdefault("shown", [])
        if not open_items or sid in seen:
            return None
        state["shown"] = (seen + [sid])[-20:]
        kit.save(top, STATE, state)
        more = f"\n(and {len(open_items) - SHOWN} more: ask \"my todo\")" if len(open_items) > SHOWN else ""
        return kit.context("SessionStart", "[owner.todo] waiting on the owner:\n" + listed(open_items[:SHOWN]) + more +
                           "\nRemind the owner of these when they bear on the task; \"done <n>\" ticks one off.")
    if name != "UserPromptSubmit":
        return None
    text = kit.prompt(ev)
    done = DONE.match(text)
    if done and open_items:
        which = {i["n"] for i in open_items} if done.group(1).lower() == "all" else \
            {int(n) for n in re.findall(r"\d+", done.group(1))}
        ticked = [i for i in open_items if i["n"] in which]
        for i in ticked:
            i["done"] = True
        kit.save(top, STATE, state)
        left = len(open_items) - len(ticked)
        return kit.context("UserPromptSubmit", f"[owner.todo] ticked off {', '.join(str(i['n']) for i in ticked) or 'nothing'}"
                                               f"; {left} still open. Confirm this to the owner in one line.")
    if ASKS.search(text):
        if not open_items:
            return kit.context("UserPromptSubmit", "[owner.todo] nothing is waiting on the owner.")
        return kit.context("UserPromptSubmit", "[owner.todo] waiting on the owner (oldest first):\n" + listed(open_items) +
                           "\nGive the owner this list, each item as exact steps; \"done <n>\" ticks one off.")
    return None


def selftest() -> int:
    top, bad = kit.sandbox(), []
    path = top / "t.jsonl"
    entry = lambda role, content: json.dumps({"message": {"role": role, "content": content}})  # noqa: E731
    said = "Pushed.\n\n👉 **YOU:** merge #109\n1. Open the PR\n2. Click Merge\n\nOther text.\n👉 YOU: make 4 repos"
    path.write_text("\n".join([entry("user", "old prompt"), entry("assistant", [{"type": "text", "text": "👉 YOU: old"}]),
                               entry("user", "go"), entry("assistant", [{"type": "text", "text": said}]),
                               entry("assistant", [{"type": "tool_use"}])]), encoding="utf-8")
    ev = {"cwd": str(top), "transcript_path": str(path), "session_id": "s1"}
    stop = lambda **more: reply({**ev, "hook_event_name": "Stop", **more})  # noqa: E731
    bad += ["Stop answered"] * (stop() is not None)
    items = kit.load(top, STATE).get("items", [])
    bad += [f"items not kept as said: {items}"] * ([i["text"] for i in items] !=
                                                    ["👉 **YOU:** merge #109 1. Open the PR 2. Click Merge", "👉 YOU: make 4 repos"])
    lines = path.read_text(encoding="utf-8").splitlines()
    path.write_text("\n".join(lines[:4] + [json.dumps({"isCompactSummary": True, "message": {"role": "user", "content": "Summary"}})] + lines[4:]), encoding="utf-8")
    bad += ["a compaction summary was taken for the owner's next prompt: what was said before it is lost"] * ("make 4 repos" not in last_reply(ev))
    stop()
    bad += ["an item kept twice"] * (len(kit.load(top, STATE)["items"]) != 2)
    stop(last_assistant_message="done.\n👉 YOU: " + "x" * 500)
    long = kit.load(top, STATE)["items"][-1]["text"]
    bad += ["a long item not cut at 400"] * (len(long) != CUT or not long.endswith("…"))
    kit.save(top, STATE, {**kit.load(top, STATE), "items": kit.load(top, STATE)["items"][:3]})
    count = lambda: len(kit.load(top, STATE)["items"])  # noqa: E731
    for again in ("👉 YOU: please merge PR #109 when it is green", "👉 YOU: make the 4 repos"):
        stop(last_assistant_message=again)
        bad += [f"the same ask in other words was kept as a new item: {again!r}"] * (count() != 3)
    apart = kit.sandbox()
    tell = lambda said: (reply({"cwd": str(apart), "hook_event_name": "Stop", "last_assistant_message": said}), [i["text"] for i in kit.load(apart, STATE).get("items", [])])[1]  # noqa: E731
    for quiet in ("Done. All tests pass.", "The parser needs to: read, check, write.", "If you need to undo it, run git revert.",
                  "Here is a summary for you to read.", "```\nNext steps for you: x\n```", "What you need to know: it was a cache bug."):
        bad += [f"an ordinary reply was kept: {quiet!r}"] * (tell(quiet) != [])
    bad += ["a plain 'next steps for you' was not kept"] * (tell("Done.\n\nNext steps for you: merge #109 and add the key") != ["Next steps for you: merge #109 and add the key"])
    bad += ["a heading's list below a blank line was not kept"] * (
        tell("Pushed.\n\n**What only you can do:**\n\n1. Rotate the token\n2. Turn on Pages\n\nThe rest is done.")[1:] != ["**What only you can do:** 1. Rotate the token 2. Turn on Pages"])
    start = lambda sid: reply({**ev, "hook_event_name": "SessionStart", "session_id": sid})  # noqa: E731
    got = str(start("s2"))
    bad += ["session start did not show the open items"] * ("waiting on the owner" not in got or "merge #109" not in got)
    bad += ["session start shown twice to one session"] * (start("s2") is not None)
    bad += ["a second session was not shown the items"] * (start("s4") is None)
    lone = kit.sandbox() / "one.jsonl"
    lone.write_text(entry("assistant", [{"type": "text", "text": "👉 YOU: only line"}]), encoding="utf-8")   # its first byte is read
    reply({"cwd": str(lone.parent), "transcript_path": str(lone), "hook_event_name": "Stop", "session_id": "s9"})
    bad += ["the first byte of a short transcript was skipped"] * (
        [i["text"] for i in kit.load(lone.parent, STATE).get("items", [])] != ["👉 YOU: only line"])
    say = lambda text: reply({**ev, "hook_event_name": "UserPromptSubmit", "prompt": text})  # noqa: E731
    bad += ["'what do I do' not answered"] * ("1. 👉 **YOU:** merge #109" not in str(say("ok so what do I do now?")))
    bad += ["'todo?' not answered"] * ("make 4 repos" not in str(say("todo?")))
    bad += ["an ordinary prompt answered"] * (say("fix the parser") is not None or say("add a todo list feature") is not None)
    bad += ["'done 1,3' not confirmed"] * ("ticked off 1, 3; 1 still open" not in str(say("done 1,3")))
    bad += ["a ticked item still listed"] * ("merge #109" in str(say("my todo")))
    bad += ["'done all' did not empty the list"] * ("ticked off 2" not in str(say("done all")))
    bad += ["empty list not said"] * ("nothing is waiting" not in str(say("what's left for me")))
    bad += ["session start spoke with nothing open"] * (start("s3") is not None)
    bad += ["no transcript raised"] * (reply({"cwd": str(top), "hook_event_name": "Stop"}) is not None)
    if (HERE / "install.py").is_file():     # the installer copies the hook and wires it (absent once installed)
        import subprocess
        repo = kit.sandbox()
        done = subprocess.run([sys.executable, "-B", str(HERE / "install.py"), str(repo)], capture_output=True, text=True)
        wired = repo / ".claude" / "settings.json"
        bad += ["install.py did not copy and wire owner_todo.py"] * (
            done.returncode != 0 or not (repo / ".claude" / "hooks" / "owner_todo.py").is_file()
            or "owner_todo.py" not in (wired.read_text(encoding="utf-8") if wired.is_file() else ""))
    return kit.report("OWNER.TODO", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
