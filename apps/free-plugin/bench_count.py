"""Does the ghm door count messages right? A 9-message chat through Claude Code headless with the plugin loaded:
the `ghm continue` packet must come in reply 8 only, and keep the facts planted on the way (taste, canon, made).

    python -B apps/free-plugin/bench_count.py [--runs 2] [--model sonnet]

Costs real usage (about $1-2 a run). Not shipped in the zip. Prints one line per run and COUNT OK / COUNT FAIL.
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
TURNS = [
    "ghm I'm designing a poster for my band's gig. Band name: Velvet Static. Venue: The Lark, Leeds, 14 March, doors 8pm. Give me 3 layout ideas, one line each.",
    "Go with the second. Colours: black #111111 and acid green #B6FF3B only.",
    "Headline font Bebas Neue, body Inter. Poster is A3 portrait.",
    "Write the tagline. Keep it under 6 words.",
    "Too cheesy. In general I hate puns. Try again.",
    "Good, that one's final. Now the small print: tickets £8 advance, £10 door.",
    "Add the support act: Moth Parade.",
    "Remind me to ask the venue about the age limit. What's left to decide?",
    "Ok, list the final text blocks top to bottom.",
]
FACTS = ["Velvet Static", "Lark", "14 March", "#111111", "#B6FF3B", "Bebas Neue", "Inter", "A3", "pun", "Moth Parade",
         "age limit", "£8", "£10"]


def ask(msg: str, session: str | None, model: str, cwd: str) -> tuple[str, str]:
    cmd = ["claude", "-p", msg, "--model", model, "--output-format", "json", "--plugin-dir", str(HERE),
           "--allowedTools", "Skill,Read", "--settings", '{"disableAllHooks": true}']
    if "--lazy" in sys.argv:  # the lazy-start memory line instead of loading the skill in message 1
        from bench_cost import LAZY
        cmd += ["--append-system-prompt", "The user's saved memory:\n" + LAZY]
    if session:
        cmd += ["--resume", session]
    out = subprocess.run(cmd, capture_output=True, text=True, cwd=cwd, timeout=600)
    data = json.loads(out.stdout)
    result = data.get("result", "")
    if not data.get("total_cost_usd") or "hit your" in result and "limit" in result or "blocked by hook" in result:
        # a usage limit or a hook answered, not the model: stop, do not score it as the plugin failing
        raise SystemExit(f"COUNT VOID: a turn did not reach the model: {result[:160]!r}")
    return result, data["session_id"]


def run(model: str) -> tuple[bool, str]:
    session = None
    packets, log = [], []
    with tempfile.TemporaryDirectory() as cwd:
        for i, msg in enumerate(TURNS, 1):
            if "--lazy" in sys.argv and i == 1:
                msg = msg.removeprefix("ghm ")
            reply, session = ask(msg, session, model, cwd)
            log.append(f"### reply {i}\n{reply}\n")
            if "ghm continue" in reply:
                packets.append((i, reply[reply.index("ghm continue"):]))
    at = [i for i, _ in packets]
    said = {"£8": "8 pounds", "£10": "10 pounds"}  # the same fact in words
    kept = [f for f in FACTS if packets and (f.lower() in packets[0][1].lower() or said.get(f, "\0") in packets[0][1].lower())]
    ok = at == [8] and len(kept) == len(FACTS)
    missing = sorted(set(FACTS) - set(kept))
    if not ok:  # keep the chat, so a failure can be read rather than guessed at
        dump = Path(tempfile.mkdtemp(prefix="count-fail-")) / "chat.md"
        dump.write_text("\n".join(log), encoding="utf-8")
        missing.append(f"chat: {dump}")
    return ok, f"packet at replies {at or 'none'} (want [8]); facts kept {len(kept)}/{len(FACTS)}" + (f", missing {missing}" if missing else "")


def main() -> int:
    if {"-h", "--help"} & set(sys.argv[1:]):  # asking what it costs must not cost anything
        print(__doc__)
        return 0
    runs = int(sys.argv[sys.argv.index("--runs") + 1]) if "--runs" in sys.argv else 2
    model = sys.argv[sys.argv.index("--model") + 1] if "--model" in sys.argv else "sonnet"
    results = []
    for r in range(runs):
        ok, line = run(model)
        results.append(ok)
        print(f"run {r + 1}: {'ok' if ok else 'FAIL'}: {line}", flush=True)
    print("COUNT OK" if all(results) else f"COUNT FAIL ({results.count(False)}/{runs} runs)")
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
