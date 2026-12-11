"""gear: can a session's effort be changed while it runs? No hook output sets effort (DIALS.md); the one route
left is indirect: a hook rewrites the project's settings file and the session, if it reads its settings again,
takes the new level. Every arm starts from `effortLevel` in the project's .claude/settings.json and carries the
same hook (gear_hook.py), which at the second tool call rewrites that file: to the level it already had (the
two arms left alone) or to the other one (the two gear changes). So the arms differ only in the level written.

Three readings say whether the gear changed: the level each tool call's hook was told ($CLAUDE_EFFORT, which the
CLI gives as the level of the current turn), and, in the requests after the rewrite, the thinking tokens and the
other work done (tokens said, requests, tool calls). Until 2026-12-11 the thinking was counted by the length of
its signature. That stand-in has a floor of about 850 characters a block and was not needed: each request's own
count of thinking tokens is in the transcript. Rows keep the earlier counts as thought_before and thought_after.
The job is the harder one (docstring_task.py), in a git repo copy, with no stack.
What is counted: thinking tokens a session, in the requests after the second tool call."""
import json
import sys
from pathlib import Path

KIND = "live dial (a hook that rewrites the settings file)"
DIAL = "intensity"
BET = ("The gearbox does not work in a headless session: after the hook rewrites the settings file, the level "
       "its later calls are told stays what it was at the start, and the thinking a request after the rewrite "
       "is the same in the session geared down as in the session left high.")
MEANS = ("In a headless session of one prompt, a hook that rewrites the project's effortLevel does not change the "
         "level the session reports: in 12 of 12 sessions whose file was rewritten to the other level, every later "
         "hook (78 calls) was still told the level the session started with. Whether the model's work changed is "
         "not settled. Thinking after the rewrite cannot tell high from low even between sessions never rewritten; "
         "the other work after it (tokens said, tool calls) stayed with the starting level, which may be the plan "
         "made before the rewrite carrying on. To be sure of a change of pace, start the next session at the new "
         "level.")
EDGE = ("the witness is $CLAUDE_EFFORT, the level of the current turn as the CLI gives it to hooks: a later turn of "
        "the same session (a second prompt, or --resume) was not tested, nor an interactive session, the /effort "
        "command, or a settings file given with --settings. 12 more sessions were rewritten to the level they "
        "already had, and can show nothing. No row of these 24 kept the settings file as the session left it (the "
        "hook now keeps it, `left`): that the rewrite happened rests on the hook's exit, and was seen in 1 of the 12 "
        "sessions, which printed the file. Thinking tokens a session after the rewrite: high throughout 945, high "
        "then low 411, low throughout 141, low then high 138. High against low throughout is itself not called "
        "(0.16), so this count can show a gear change neither way; 89% of a geared session's thinking came before "
        "the rewrite, and one high-throughout session (3,363) holds a third of that arm's count. Other tokens said "
        "after the rewrite: 3,081, 2,714, 1,328, 1,808. High against low throughout 0.004; each geared arm is told "
        "apart from the level it was sent to (0.019 and 0.024) and not from the level it started at (0.43 and "
        "0.37). Tool calls after: 7.2, 6.3, 2.3, 4.0. These are several looks at 6 runs an arm, with no bar set "
        "beforehand, and a full change is what they speak against, not a partial one. CLI 2.1.345. The bet and the "
        "readings entered git in one commit (69c29453), so git does not show that the bet came first. Four pilot "
        "sessions (one an arm) are in no reading")

TASK, REPO, AT = "docstring_task", True, 2
COUNTS = ("think_after", "thinking tokens a session, in the requests after the second tool call")
SHOWS = {"think_before": "thinking tokens up to the rewrite", "think_after": "after it",
         "said_after": "other tokens said after it", "calls_after": "tool calls after it"}


def geared(start: str, then: str) -> dict:
    hook = {"type": "command", "command": f'"{sys.executable}" "{Path(__file__).resolve().parent / "gear_hook.py"}" {AT} {then}'}
    return {"project": {"effortLevel": start}, "settings": {"hooks": {"PreToolUse": [{"matcher": "", "hooks": [hook]}]}}}


ARMS = {"high throughout": geared("high", "high"), "high, then low": geared("high", "low"),
        "low throughout": geared("low", "low"), "low, then high": geared("low", "high")}
URGENT, GENTLE = "high throughout", "high, then low"


def spent(paths: list) -> dict:
    """What a session's transcripts say it spent on each side of tool call number AT: thinking tokens up to it
    (`think_before`) and after it (`think_after`), and after it also the other tokens said (`said_after`), the
    requests made (`requests_after`) and the tool calls made (`calls_after`). A request counts as after when AT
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
        use, late = usage.get(request) or {}, calls >= AT
        thinking = (use.get("output_tokens_details") or {}).get("thinking_tokens") or 0
        got["think_after" if late else "think_before"] += thinking
        if late:
            got["said_after"] += (use.get("output_tokens") or 0) - thinking
            got["requests_after"] += 1
            got["calls_after"] += len(tools[request])
        calls += len(tools[request])
    return got


def after(folder: Path, parts: list) -> dict:
    """What one finished session adds to its row: `note` (the levels its hook was told, in order), `left` (the
    effortLevel the project's settings file held when the session ended: the proof that the rewrite happened), and
    what `spent` counts on each side of the rewrite."""
    seen = folder.with_name(folder.name + ".gear")
    told = seen.read_text(encoding="utf-8").split() if seen.is_file() else []
    seen.unlink(missing_ok=True)
    try:
        left = json.loads((folder / ".claude" / "settings.json").read_text(encoding="utf-8")).get("effortLevel")
    except (OSError, ValueError):
        left = None
    return {"note": " ".join(told) or "the hook never ran", "left": left or "no settings file",
            **spent([part["usage"].get("transcript") for part in parts])}
