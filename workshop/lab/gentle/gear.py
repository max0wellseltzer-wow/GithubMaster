"""gear: can a session's effort be changed while it runs? No hook output sets effort (DIALS.md); the one route
left is indirect: a hook rewrites the project's settings file and the session, if it reads its settings again,
takes the new level. Every arm starts from `effortLevel` in the project's .claude/settings.json and carries the
same hook (gear_hook.py), which at the second tool call rewrites that file: to the level it already had (the
two arms left alone) or to the other one (the two gear changes). So the arms differ only in the level written.

Two readings say whether the gear changed. The level each tool call's hook was told ($CLAUDE_EFFORT), and the
size of the thinking in each request after the rewrite. The thinking text is not in a headless transcript; its
signature is, and its length grows with the thinking, so that length is the proxy counted here.
The job is the harder one (docstring_task.py), in a git repo copy, with no stack.
What is counted: signature characters of thinking a request, after the second tool call."""
import json
import sys
from pathlib import Path

KIND = "live dial (a hook that rewrites the settings file)"
DIAL = "intensity"
BET = ("The gearbox does not work in a headless session: after the hook rewrites the settings file, the level "
       "its later calls are told stays what it was at the start, and the thinking a request after the rewrite "
       "is the same in the session geared down as in the session left high.")
MEANS = ("The gearbox does not turn in a headless session. In 12 sessions whose hook rewrote the project's "
         "effortLevel at the second tool call, every later hook was still told the level the session started "
         "with, and the thinking after the rewrite was not told apart from a session left alone. Effort is read "
         "at launch; to change pace mid-task, end the session and start the next one at the new level.")
EDGE = ("the level told to the hooks never changed in 24 of 24 sessions. Thinking a request after the rewrite: high "
        "then low 765 against high throughout 1,042 (0.44); low then high 484 against low throughout 534 (0.85). "
        "Whole-session thinking tokens: 3,890 against 3,639, and 1,378 against 1,238. Not tested: an interactive "
        "session, the /effort command, or a settings file given with --settings")

TASK, REPO, AT = "docstring_task", True, 2
COUNTS = ("thought_after", "signature characters of thinking a request, after the second tool call")
SHOWS = {"thought_before": "thinking a request up to the rewrite (signature characters)", "thought_after": "after it"}


def geared(start: str, then: str) -> dict:
    hook = {"type": "command", "command": f'"{sys.executable}" "{Path(__file__).resolve().parent / "gear_hook.py"}" {AT} {then}'}
    return {"project": {"effortLevel": start}, "settings": {"hooks": {"PreToolUse": [{"matcher": "", "hooks": [hook]}]}}}


ARMS = {"high throughout": geared("high", "high"), "high, then low": geared("high", "low"),
        "low throughout": geared("low", "low"), "low, then high": geared("low", "high")}
URGENT, GENTLE = "high throughout", "high, then low"


def after(folder: Path, parts: list) -> dict:
    """What one finished session adds to its row: `note` (the levels its hook was told, in order) and
    `thought_before` / `thought_after` (mean signature characters of thinking a request, up to and after tool
    call number AT; a request with no thinking counts as 0)."""
    seen = folder.with_name(folder.name + ".gear")
    told = seen.read_text(encoding="utf-8").split() if seen.is_file() else []
    seen.unlink(missing_ok=True)
    calls, sizes, requests = 0, {False: [], True: []}, {}
    for part in parts:
        try:
            lines = Path(part["usage"].get("transcript") or "").read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            lines = []
        for line in lines:
            try:
                message = json.loads(line).get("message") or {}
            except ValueError:
                continue
            if message.get("role") != "assistant" or not isinstance(message.get("content"), list):
                continue
            if message.get("id") not in requests:       # one request comes as several lines, a block each
                requests[message.get("id")] = [calls >= AT, 0]
            for block in message["content"]:
                if block.get("type") == "thinking":
                    requests[message.get("id")][1] += len(block.get("signature") or "")
                calls += block.get("type") == "tool_use"
    for late, size in requests.values():
        sizes[late].append(size)
    mean = lambda numbers: sum(numbers) / len(numbers) if numbers else 0.0      # noqa: E731
    return {"note": " ".join(told) or "the hook never ran", "thought_before": mean(sizes[False]), "thought_after": mean(sizes[True])}
