"""gear: can a session's effort be changed while it runs? No hook output sets effort (DIALS.md); the one route
left is indirect: a hook rewrites the project's settings file and the session, if it reads its settings again,
takes the new level. Every arm starts from `effortLevel` in the project's .claude/settings.json and carries the
same hook (gear_hook.py), which at one tool call rewrites that file: to the level it already had (the arms
left alone) or to the other one (the gear changes). So the arms of a set differ only in the level written.
The first four arms rewrite at the second tool call. That is after the session's main think, so they could not
show a change in thinking; the four `(first call)` arms rewrite at the first tool call, before it.

Three readings say whether the gear changed: the level each tool call's hook was told ($CLAUDE_EFFORT, which the
CLI gives as the level of the current turn), and, in the requests after the rewrite, the thinking tokens and the
other work done (tokens said, requests, tool calls). Until 2026-12-11 the thinking was counted by the length of
its signature. That stand-in has a floor of about 850 characters a block and was not needed: each request's own
count of thinking tokens is in the transcript. Rows keep the earlier counts as thought_before and thought_after.
The job is the harder one (docstring_task.py), in a git repo copy, with no stack.
What is counted: thinking tokens a session, in the requests after the hook's call."""
import json
import sys
from pathlib import Path

KIND = "live dial (a hook that rewrites the settings file)"
DIAL = "intensity"
BET = ("The gearbox does not work in a headless session: after the hook rewrites the settings file, the level "
       "its later calls are told stays what it was at the start, and the thinking a request after the rewrite "
       "is the same in the session geared down as in the session left high.")
MEANS = ("In a headless session of one prompt the gearbox does not turn. A hook rewrote the project's effortLevel to "
         "the other level at the first tool call, before the session's main think, in 20 sessions, and the file is "
         "seen changed in every one. Every later hook (141 calls) was still told the starting level, and the "
         "thinking after the rewrite stayed that of the starting level: geared down 3,909 tokens, against 3,672 "
         "left high and 1,257 left low; geared up 1,289. To change pace, start the next session at the new level; a "
         "later turn of the same session was not tested.")
EDGE = ("the first-call arms, 10 runs each (2026-12-11, CLI 2.1.345). Thinking tokens after the rewrite: high "
        "throughout 3,672 against low throughout 1,257, under 0.001, so the count tells the levels apart. High then "
        "low 3,909: not told apart from high (0.42), told apart from low (under 0.001). Low then high 1,289: not "
        "told apart from low (0.60), told apart from high (under 0.001). Other tokens said after it: 3,303, 3,244, "
        "2,400, 2,260, the same pattern (0.002 against the level sent to, both ways). Runs fully right: 10, 10, 5 "
        "and 3 of 10. The witness of the level is $CLAUDE_EFFORT, the level of the current turn as the CLI gives it "
        "to hooks: a later turn of the same session (a second prompt, or --resume) was not tested, nor an "
        "interactive session, the /effort command, or a settings file given with --settings. The four arms that "
        "rewrite at the second call (6 runs each, earlier the same day) could not show any of this: 89% of their "
        "thinking was done before the rewrite, their count does not tell high from low (945 against 141, 0.16), and "
        "their rows kept no proof of the rewrite; until 2026-12-11 their thinking was counted by the length of its "
        "signature (765 against 1,042). The bet and those first readings entered git in one commit (69c29453), so "
        "git does not show that the bet came first; the first-call arms were added after, to the same bet. Five "
        "pilot sessions are in no reading")

TASK, REPO, AT = "docstring_task", True, 2
COUNTS = ("think_after", "thinking tokens a session, in the requests after the hook's call")
SHOWS = {"think_before": "thinking tokens up to the rewrite", "think_after": "after it",
         "said_after": "other tokens said after it", "calls_after": "tool calls after it"}


def geared(start: str, then: str, at: int = AT) -> dict:
    hook = {"type": "command", "command": f'"{sys.executable}" "{Path(__file__).resolve().parent / "gear_hook.py"}" {at} {then}'}
    return {"project": {"effortLevel": start}, "settings": {"hooks": {"PreToolUse": [{"matcher": "", "hooks": [hook]}]}}}


ARMS = {"high throughout": geared("high", "high"), "high, then low": geared("high", "low"),
        "low throughout": geared("low", "low"), "low, then high": geared("low", "high"),
        "high throughout (first call)": geared("high", "high", 1), "high, then low (first call)": geared("high", "low", 1),
        "low throughout (first call)": geared("low", "low", 1), "low, then high (first call)": geared("low", "high", 1)}
URGENT, GENTLE = "high throughout (first call)", "high, then low (first call)"


def spent(paths: list, at: int = AT) -> dict:
    """What a session's transcripts say it spent on each side of tool call number `at`: thinking tokens up to it
    (`think_before`) and after it (`think_after`), and after it also the other tokens said (`said_after`), the
    requests made (`requests_after`) and the tool calls made (`calls_after`). A request counts as after when `at`
    tool calls had been asked for before it began; each request's own count of thinking tokens is in the stream."""
    order, tools, usage, now = [], {}, {}, None
    for path in paths:
        try:
            lines = Path(path or "").read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            lines = []
        for line in lines:
            try:
                sent = json.loads(line)
            except ValueError:
                continue
            event, message = sent.get("event") or {}, sent.get("message") or {}
            if event.get("type") == "message_start":
                now = (event.get("message") or {}).get("id")
                if now not in tools:
                    order.append(now)
                    tools[now] = set()
            elif event.get("type") == "message_delta" and now:
                usage[now] = event.get("usage") or {}
            if isinstance(message, dict) and message.get("role") == "assistant" and isinstance(message.get("content"), list):
                if message.get("id") not in tools:        # one request comes as several lines, a block each
                    order.append(message.get("id"))
                    tools[message.get("id")] = set()
                tools[message.get("id")].update(
                    block.get("id") for block in message["content"] if block.get("type") == "tool_use")
    got, calls = dict.fromkeys(("think_before", "think_after", "said_after", "requests_after", "calls_after"), 0), 0
    for request in order:
        use, late = usage.get(request) or {}, calls >= at
        thinking = (use.get("output_tokens_details") or {}).get("thinking_tokens") or 0
        got["think_after" if late else "think_before"] += thinking
        if late:
            got["said_after"] += (use.get("output_tokens") or 0) - thinking
            got["requests_after"] += 1
            got["calls_after"] += len(tools[request])
        calls += len(tools[request])
    return got


def after(folder: Path, parts: list) -> dict:
    """What one finished session adds to its row: `note` (the levels its hook was told, in order, then what the
    project's settings file said before the hook reached its call and when the session ended: the proof that the
    rewrite happened), `left` (the level the file held at the end), and what `spent` counts on each side of that
    call."""
    seen, reached = folder.with_name(folder.name + ".gear"), folder.with_name(folder.name + ".gear-at")
    told = seen.read_text(encoding="utf-8").split() if seen.is_file() else []
    try:
        call, was = reached.read_text(encoding="utf-8").split()
    except (OSError, ValueError):
        call, was = 0, ""
    seen.unlink(missing_ok=True)
    reached.unlink(missing_ok=True)
    try:
        left = json.loads((folder / ".claude" / "settings.json").read_text(encoding="utf-8")).get("effortLevel")
    except (OSError, ValueError):
        left = None
    left = left or "no settings file"
    return {"note": (" ".join(told) or "the hook never ran") + (f"; the file said {was} before call {call}, {left} at the end" if call else ""),
            "left": left, **spent([part["usage"].get("transcript") for part in parts], int(call) or AT)}
