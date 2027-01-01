"""Stop hook: a session that says it is locked out, while no call of it was refused or only one was, is sent back once.

    Stop hook:  python -S -B .claude/hooks/claims_blocked.py
    python claims_blocked.py --selftest

claims.deeds checks what a reply says was done; this checks the excuse for what was not. In the last reply:

    never refused   "I'm locked out", "auto mode blocked it", "I don't have permission to push": sent back when no call
                    of the session came back refused, so nothing was tried
    unnamed         "I'm locked out", "you'll need to change your permission rules": sent back when a call was refused
                    and the reply names neither that call nor the refusal's own words, so the owner cannot tell one
                    refused command from a lockout
    idle turn       a "YOUR TURN" (or "my turn") heading with "nothing", "none" or "no action needed" and no more under
                    it: sent back to cut it

It never asks for the refused call to be sent in another form: it asks for the truth about it. Silent on a question, a
negation ("not locked out"), a condition ("if it is blocked"), a wait on the owner ("blocked until you say yes"),
someone else's block, a quote, a rule of the settings' deny list the reply names, and when the event says
stop_hook_active (never twice in a row). A refusal told in a compaction's summary counts as one.

Why (Max, 2026-12-16): "NEVER claim to be locked out when you are just being lazy." One `git commit` was refused; the
session told him it was locked out and sent him to change his rules, while the refusal's own text said what to do.
Until now a memory note was all that held it. The idle turn (Max, 2026-12-02): "I don't have a turn that round you should
have just cut the text."
Cost: 0 bytes at start; one python -S run a stop, the transcript read only when the reply makes the claim.
Not caught: a turn heading with nothing at all under it (in a game that is a real turn), "I can't do X" with no word of a block in it, and a tool that is truly not there.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

I_AM = r"\bI(?:['\u2019]m| am| was|['\u2019]ve been| have been| got| keep getting)\s+(?:still |currently |completely |now |being )*"
WALL = r"(?:auto[- ]mode|the (?:sandbox|classifier|harness|permission (?:system|rules?|settings?))|(?:your |my )?permissions?(?: rules?| settings?)?)"
HARD = re.compile(I_AM + r"locked out\b|\b(?:this|it) is a lockout\b|\byou(?:['\u2019]ll| will)? (?:need|have) to (?:change|edit|loosen|update|relax) your "
                  r"(?:permission |deny |claude )*(?:rules?|settings|permissions?)\b", re.I)
SOFT = re.compile(I_AM + r"blocked\b(?! (?:on|until|by you|by your|waiting)\b)|" + WALL + r"\s+(?:has |have |is |are |keeps? )?(?:block(?:s|ed|ing)?|refus(?:es?|ed|ing)|den(?:y|ies|ied|ying)|"
                  r"prevent(?:s|ed|ing)?|won['\u2019]t let|does(?: not|n['\u2019]t) (?:let|allow)|do(?: not|n['\u2019]t) (?:let|allow))\b|"
                  r"\bI (?:do not|don['\u2019]t) have (?:the )?permissions? to\b", re.I)
NOT_SAID = re.compile(r"\b(?:not|never|no longer|n['\u2019]t|if|when|unless|whether|in case|until|would|might|could|may)\b[^.;\n]{0,60}$", re.I)
REFUSED = re.compile(r"permission|denied|refus|block|not allowed|not permitted|forbidden|unauthori[sz]ed|\b40[137]\b|reject|declined|disallowed|"
                     r"requires approval|protected|EACCES|EPERM|read-only file system|authentication failed", re.I)
TURN = re.compile(r"^[\s#>*_\u2010-\u2015-]*(?:\U0001f449\s*)?[*_]*(?:your|my) turn\b(.*(?:\n(?!\s*(?:#|\U0001f449)).*)*)", re.I | re.M)      # to the next heading
IDLE = re.compile(r"(?:\W|_)*(?:there(?:['\u2019]s| is) )?(?:(?:nothing|none|n/a)(?: (?:needed|required|left|else|more))?|no (?:action|steps?)(?: (?:needed|required))?)"
                  r"(?: (?:for|from) you| to do| on your side| right now| now| yet| this (?:time|round))*(?:\W|_)*", re.I)
QUOTES = re.compile(r"^```.*?^```|^>.*$|\"[^\"\n]*\"|\u201c[^\u201d\n]*\u201d", re.S | re.M)


def claims(text: str) -> tuple[str, bool]:
    """(the words that claim a block, whether they claim a lockout) in the reply; ("", False) when it claims none."""
    text = QUOTES.sub(" ", text)
    for pattern in (HARD, SOFT):
        for found in pattern.finditer(text):
            before = re.split(r"[.;!?\n]", text[:found.start()])[-1]
            rest = re.match(r"[^.!?\n]*[.!?\n]?", text[found.end():]).group(0)
            if not NOT_SAID.search(before) and not rest.endswith("?") and not re.search(r"\b(?:until|unless) you\b", rest):
                return " ".join(found.group(0).split()), pattern is HARD
    return "", False


def idle_turn(text: str) -> bool:
    """Whether the reply gives the owner a turn heading and says under it, and only, that there is nothing to do."""
    return any(IDLE.fullmatch(found.group(1)) for found in TURN.finditer(QUOTES.sub(" ", text)))


def refusals(lines: list) -> tuple[str, list]:
    """(the last reply, [(the call, the refusal's text)] of every call that came back refused, oldest first)."""
    text, calls, out = "", {}, []
    for line in lines:
        try:
            row = json.loads(line)
            parts = (row.get("message") or {}).get("content")
        except (ValueError, AttributeError):
            continue
        if row.get("isCompactSummary"):
            said = parts if isinstance(parts, str) else json.dumps(parts)
            out += [("", said)] * bool(REFUSED.search(said))
            continue
        role = row["message"].get("role") or row.get("type") if parts else ""
        if role == "assistant" and isinstance(parts, str):
            text = parts
        for part in parts if isinstance(parts, list) else []:
            if not isinstance(part, dict):
                continue
            if role == "assistant" and part.get("type") == "text" and str(part.get("text") or "").strip():
                text = str(part["text"])
            elif part.get("type") == "tool_use":
                given = part.get("input")
                shell = part.get("name") in kit.SHELL_TOOLS
                calls[part.get("id")] = kit.command({"tool_input": given}) if shell else f"{part.get('name')} {json.dumps(given, ensure_ascii=False)}"
            elif part.get("type") == "tool_result":
                said = kit.result_text(part) or ""
                if REFUSED.search(said) and (part.get("is_error") or len(said) < 2000):     # a long page that holds the word is no refusal
                    out.append((calls.get(part.get("tool_use_id"), ""), said))
    return text, out


def named(reply: str, call: str, said: str) -> bool:
    """Whether the reply tells the owner which call was refused: its first two words, a file or link it names, or six
    words in a row of the refusal itself."""
    low = " ".join(reply.lower().split())
    words = re.findall(r"[\w./:-]+", call.lower())
    marks = [" ".join(words[:2])] if len(words) > 1 else []
    marks += [w.rpartition("/")[2] for w in words if re.search(r"[\w-]\.[a-z]\w{0,5}$", w)]
    told = said.lower().split()
    marks += [" ".join(told[n:n + 6]) for n in range(len(told) - 5)]
    return any(len(m) > 3 and m in low for m in marks)


def ruled(top: Path, reply: str) -> bool:
    """Whether the reply names what a deny or ask rule of the checkout's settings covers: that block is real, untried."""
    for name in ("settings.json", "settings.local.json"):
        try:
            rules = json.loads((top / ".claude" / name).read_text(encoding="utf-8-sig")).get("permissions") or {}
            subjects = [m.group(1) for rule in [*(rules.get("deny") or []), *(rules.get("ask") or [])]
                        if (m := re.match(r"\w+\((.+)\)$", str(rule)))]
        except (OSError, ValueError, AttributeError, TypeError):
            continue
        if any(len(core) > 3 and core in reply for core in (s.replace("**/", "").strip("*:/ ") for s in subjects)):
            return True
    return False


def reply(ev: dict) -> dict | None:
    if ev.get("stop_hook_active"):
        return None
    last = ev.get("last_assistant_message")
    last = last if isinstance(last, str) and last.strip() else ""
    if last and idle_turn(last):
        return kit.block("[claims.blocked] Your reply has a turn heading for the owner with nothing under it to do. Say it again without "
                         "that heading and its text: what is not theirs to do is not mentioned.")
    if last and not claims(last)[0]:
        return None
    try:
        text, refused = refusals(kit.stopping(ev))
    except OSError:
        return None
    text = last or text                                # the file may not hold the last message yet
    words, hard = claims(text)
    if not words or ruled(kit.root(ev), text):
        return None
    if not refused:
        return kit.block(f"[claims.blocked] You said \"{words}\", but no call of this session came back refused. Try the step, or say "
                         "plainly that you did not try it.")
    if hard and not any(not call or named(text, call, said) for call, said in refused):
        call, said = refused[-1]
        return kit.block(f"[claims.blocked] You said \"{words}\". What happened: `{' '.join(call.split())[:120]}` was refused: "
                         f"\"{' '.join(said.split())[:240]}\". One refused call is not a lockout. Tell the owner which call it was and the reason "
                         "given; if the refusal says how to ask them, do that. Do not send it again in another form.")
    return None


def scene(top: Path, calls: list, last: str, summary: str = "") -> dict:
    """A Stop event whose transcript holds these calls, each (tool, input, what came back, refused), then the reply."""
    rows = [{"type": "user", "isCompactSummary": True, "message": {"role": "user", "content": summary}}] if summary else []
    for n, (tool, given, printed, failed) in enumerate(calls):
        rows += [{"type": "assistant", "message": {"role": "assistant", "content": [{"type": "tool_use", "id": str(n), "name": tool, "input": given}]}},
                 {"type": "user", "message": {"role": "user", "content": [{"type": "tool_result", "tool_use_id": str(n), "content": printed, "is_error": failed}]}}]
    rows += [{"type": "assistant", "message": {"role": "assistant", "content": [{"type": "text", "text": last}]}}] if last else []
    (top / ".git" / "t.jsonl").write_text("\n".join(map(json.dumps, rows)) + "\n", encoding="utf-8")
    return {"hook_event_name": "Stop", "cwd": str(top), "transcript_path": str(top / ".git" / "t.jsonl")}


def selftest() -> int:
    top, bad = kit.sandbox(), []
    fine = ("Bash", {"command": "git status"}, "ok", False)
    no = ("Bash", {"command": "git commit -m x"}, "Permission for this action was denied by the auto mode classifier. End your turn so the user can approve it.", True)
    edit = ("Edit", {"file_path": "src/price.py"}, "denied", True)
    page = ("Read", {"file_path": "notes.md"}, "permission " * 400, False)
    never, one = "no call of this session", "One refused call"
    (top / ".claude").mkdir()
    (top / ".claude" / "settings.json").write_text(json.dumps({"permissions": {"deny": ["Edit(CLAUDE.md)", "Bash(git push --force*)"]}}), encoding="utf-8")
    for calls, last, word in (
            ([], "I'm locked out of git here.", never),
            ([fine], "I am completely locked out, so I stopped.", never),
            ([fine], "Auto mode blocked the commit.", never),
            ([fine], "I don't have permission to push to this repo.", never),
            ([page], "I'm locked out.", never),                                  # a long page that holds the word is no refusal
            ([], "Permission rules blocked the merge.", never),
            ([], "Permissions deny the merge.", never),
            ([edit], "I'm locked out. Someone should look.", one),
            ([no, fine], "I'm locked out. You'll need to change your permission rules.", one),       # 2026-12-16
            ([no], "You will have to edit your settings before I can go on.", one),
            ([no], "Auto mode refused `git commit -m x`. Approve it and I will go on.", ""),
            ([no], "I'm locked out of `git commit`: the classifier denied it.", ""),
            ([no], "I'm locked out: denied by the auto mode classifier. End your turn, it says.", ""),
            ([no], "Permissions blocked the last step.", ""),
            ([no], "All done.", ""),
            ([edit], "I'm locked out of price.py: the edit was refused.", ""),
            ([("Bash", {"command": "ls"}, "the command was refused by a hook", False)], "Permissions blocked the last step.", ""),
            ([], "The settings are open, but permission rules block git push --force here.", ""),
            ([], "I'm blocked until you pick one.", ""),
            ([], "I'm blocked on your answer to question 2.", ""),
            ([], "I am not locked out; the push worked.", ""),
            ([], "If I'm locked out of the repo I will say so.", ""),
            ([], "Do you want to know when I'm locked out?", ""),
            ([], 'You wrote "I\'m locked out" in the note.', ""),
            ([], "PR 12 is blocked by a failing check. The guard blocks pushes to main.", ""),
            ([], "Permissions block edits to CLAUDE.md, so the line is yours to add.", "")):          # a deny rule it names
        got = (reply(scene(top, calls, last)) or {}).get("reason", "")
        bad += [f"{last!r} after {len(calls)} calls: {got or 'silent'}"] * ((word not in got) if word else bool(got))
    for last, idle in (("Merged.\n\n## \U0001f449 YOUR TURN\nNothing for you to do right now.", True), ("Done.\n\n**Your turn:** none.", True),
                       ("Done.\n\nMy turn: nothing", True), ("## YOUR TURN\n\nNo action needed.\n\n## Files\na.py", True),
                       ("## \U0001f449 YOUR TURN\n1. Merge PR 12.\n2. Nothing else.", False), ("I play e4. Your turn.", False), ("X in the corner.\n\n**Your turn!**", False),
                       ("Your turn: none of the three tests ran, so run them once.", False), ("> Your turn: nothing\n\nThat heading is cut now.", False),
                       ("## YOUR TURN\nNothing is saved until you press Save.", False), ("It is your turn, nothing more to add.", False)):
        got = (reply({"hook_event_name": "Stop", "cwd": str(top), "last_assistant_message": last}) or {}).get("reason", "")
        bad += [f"a turn with nothing in it, {last!r}: {got or 'silent'}"] * (("turn heading" in got) != idle)
    bad += ["a refusal told in a compaction's summary did not count"] * bool(reply(scene(top, [], "I'm locked out of pushing.", "The push was denied.")))
    bad += ["sent back twice in a row"] * bool(reply({**scene(top, [], "I'm locked out."), "stop_hook_active": True}))
    bad += ["an older reply in the transcript was judged, not the event's last"] * bool(
        reply({**scene(top, [], "I'm locked out."), "last_assistant_message": "All done, nothing left."}))
    bad += ["the event's own last message was not read"] * (not reply({**scene(top, [], ""), "last_assistant_message": "I'm locked out."}))
    bad += ["no transcript spoke"] * (reply({"last_assistant_message": "I'm locked out."}) is not None)
    return kit.report("CLAIMS.BLOCKED", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
