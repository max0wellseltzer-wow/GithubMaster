"""Stop hook: a question the owner asked this turn, mid-turn ones too, that the replies never touched is sent back.

    Stop hook:  python -S -B .claude/hooks/claims_answers.py
    python claims_answers.py --selftest

claims.files' sibling: that one checks a claimed file, this one checks the owner's questions. The turn starts at
the owner's last typed prompt; messages sent while the session worked (queued_command in the transcript) join
it. Each sentence ending in "?" is a question. Its words of 4 or more letters, less common ones (what, that,
this, have, does, should...), are its subject; a word counts as said when the session's text this turn holds
its first 5 letters. A question none of whose subject words was said: sent back with the question. A question
with no subject word ("hello?", "now?") needs only some text this turn. Silent when the event says
stop_hook_active (never blocks twice in a row) or the transcript cannot be read.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
if not (HERE / "hookkit.py").is_file() and HERE.parent.name != ".claude":      # beside decides; in GithubMaster the kit's folder, after the standard library
    sys.path += [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

COMMON = set("""what when where which while that this then than them they there their these those have does
should would could will with from your yours about into just like also only some more most very really
hello okay sure please thanks thank still been being were want need make made here now right yes""".split())
QUESTION = re.compile(r"[^?.!\n]*\?")


def human(entry: dict) -> str:
    """The owner's words in one transcript line, or ''."""
    att = entry.get("attachment") or {}
    if entry.get("type") == "attachment" and att.get("type") == "queued_command":
        return str(att.get("prompt") or "") if (att.get("origin") or {}).get("kind", "human") == "human" else ""
    msg = entry.get("message") or {}
    if entry.get("type") != "user" or entry.get("isMeta") or entry.get("isCompactSummary") or msg.get("role") != "user":
        return ""
    content = msg.get("content")
    if isinstance(content, list):
        content = " ".join(str(p.get("text") or "") for p in content if isinstance(p, dict) and p.get("type") == "text")
    text = str(content or "").strip()
    return "" if text.startswith("<") else text


def turn(lines: list) -> tuple:
    """(the owner's words this turn, the session's text this turn)."""
    asked, said, started = [], [], False
    for line in lines:
        try:
            entry = json.loads(line)
        except ValueError:
            continue
        if not isinstance(entry, dict):
            continue
        words = human(entry)
        typed = words and entry.get("type") == "user"
        if typed:                       # a typed prompt starts a new turn
            asked, said, started = [words], [], True
        elif words and started:
            asked.append(words)
        msg = entry.get("message") or {}
        if started and msg.get("role") == "assistant" and isinstance(msg.get("content"), list):
            said += [str(p.get("text") or "") for p in msg["content"] if isinstance(p, dict) and p.get("type") == "text"]
    return asked, "\n".join(said)


def unanswered(asked: list, said: str) -> list:
    low, out = said.lower(), []
    for question in dict.fromkeys(q.strip() for words in asked for q in QUESTION.findall(words)):
        subject = [w for w in re.findall(r"[a-z]{4,}", question.lower()) if w not in COMMON]
        if not low.strip() or (subject and not any(w[:5] in low for w in subject)):
            out.append(question)
    return out


def reply(ev: dict) -> dict | None:
    if ev.get("stop_hook_active"):
        return None
    try:
        lines = Path(str(ev.get("transcript_path") or "")).read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return None
    left = unanswered(*turn(lines))
    if left:
        return kit.block("[claims.answers] The owner asked, and no reply this turn answered: "
                         + " | ".join(f'"{q[:120]}"' for q in left[:4]) + ". Answer each, plainly, before you stop.")
    return None


def selftest() -> int:
    top, bad = kit.sandbox(), []
    user = lambda t: json.dumps({"type": "user", "message": {"role": "user", "content": t}})  # noqa: E731
    queued = lambda t: json.dumps({"type": "attachment", "attachment": {"type": "queued_command", "prompt": t,  # noqa
                                                                       "origin": {"kind": "human"}}})
    says = lambda t: json.dumps({"type": "assistant", "message": {"role": "assistant",  # noqa: E731
                                                                  "content": [{"type": "text", "text": t}]}})
    tool = json.dumps({"type": "user", "message": {"role": "user", "content": [{"type": "tool_result"}]}})
    cases = {"answered": ([user("Do I merge PR 87 now?"), says("Yes, merge it.")], False),
             "mid-turn question missed": ([user("build it"), queued("do I merge PR 87?"), tool,
                                           says("Built the plugins.")], True),
             "mid-turn answered": ([user("build it"), queued("do I merge PR 87?"), says("Built. Merge: yes.")], False),
             "greeting, some text": ([user("hello?"), says("Hi.")], False),
             "greeting, no text": ([user("hello?"), tool], True),
             "old turn ignored": ([user("what about graphs?"), says("x"), user("fix the bug"), says("Fixed.")], False),
             "a summary's question is not the owner's": ([user("fix the bug"), json.dumps({"type": "user", "isCompactSummary": True, "message": {
                 "role": "user", "content": "Summary: the owner asked: do I merge PR 87 now?"}}), says("Fixed.")], False),
             "no question": ([user("fix the bug"), says("Done.")], False)}
    for name, (lines, blocked) in cases.items():
        path = top / "t.jsonl"
        path.write_text("\n".join(lines), encoding="utf-8")
        got = reply({"transcript_path": str(path)})
        bad += [f"{name}: blocked={got is not None}"] * ((got is not None) != blocked)
        bad += [f"{name}: blocked twice"] * (reply({"transcript_path": str(path), "stop_hook_active": True}) is not None)
    path.write_text("\n".join([user("go"), queued("do I merge PR 87?"), says("Built.")]), encoding="utf-8")
    bad += ["question not quoted"] * ("merge PR 87" not in str(reply({"transcript_path": str(path)})))
    bad += ["no transcript spoke"] * (reply({}) is not None)
    other = json.dumps({"type": "attachment", "attachment": {"type": "hook_additional_context", "prompt": "do I merge PR 87?"}})
    path.write_text("\n".join([user("go"), other, says("Built.")]), encoding="utf-8")
    bad += ["another kind of attachment was read as the owner's question"] * (reply({"transcript_path": str(path)}) is not None)
    long = "do I merge " + "zebra " * 30 + "now?"
    path.write_text("\n".join([user(f"{long} is the aardvark fed? has the buffalo left? can the cheetah swim? does the dolphin sing?"),
                               says("Built.")]), encoding="utf-8")
    reason = (reply({"transcript_path": str(path)}) or {}).get("reason", "")
    bad += [f"four questions at most are quoted: {reason}"] * ("cheetah" not in reason or "dolphin" in reason)
    bad += [f"a long question is quoted cut at 120: {reason}"] * (f'"{long[:120]}"' not in reason)
    return kit.report("CLAIMS.ANSWERS", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
