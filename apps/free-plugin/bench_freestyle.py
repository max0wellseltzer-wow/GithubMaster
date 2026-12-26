"""Free play: a simulated person, with a goal and habits of their own, chats unscripted with Claude running ghm-free.
Nothing is scored here; the transcripts are read afterwards to find what went wrong or felt off.

    python -B apps/free-plugin/bench_freestyle.py [--personas all|name,name] [--turns 14] [-j 3] [--out DIR]
        [--personas-file FILE.json] [--plugin DIR] [--prefix "ghm "] [--marker "ghm continue"] [--check]

Any plugin can be played: --plugin DIR is the plugin under test, --personas-file a JSON object
{"name": {"who": "...", "copies": true, "ignore_first": false}}, --prefix what message 1 starts with ("" for none),
--marker the text that means a handoff block was offered. --check only loads the personas (no usage).
`--scan DIR` reads saved transcripts (no usage) and prints, per person, what code can see on Claude's side:
blocks, one-line reminders, Remember lines, closing offers, lead-ins, lost-work phrases, the longest reply, and
each suspect line with its turn, as a starting list for the `play-read` block. `--selftest` checks the scanner.
The `free-play` flow block (loadout/skills/flow/flow-blocks) runs this and reads the transcripts.

The person is Claude too (no plugin, no tools), told who they are, what they want and how they behave, and shown
only what a chat-app user sees. When a reply ends with the "ghm continue" block, a person who copies blocks starts
a new chat with it (the harness re-attaches files the block names); one who ignores blocks just carries on.
Costs real usage: about $3-6 per person.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import bench_design as bd

PERSONAS: dict[str, tuple[str, bool]] = {
    "novelist": ("Dana, writing a cosy mystery novel. You want help outlining chapters 1-3 and drafting the opening "
                 "scene. You have firm taste: British spelling, no adverbs ending in -ly in dialogue tags, the "
                 "detective (a retired beekeeper named Agnes Holloway) never swears. You change your mind once about "
                 "the victim's name. You copy the handoff block into a new chat when Claude gives one.", True),
    "shopowner": ("Raj, who runs a tiny online tea shop called Leaf & Lantern. You want a simple logo (ask for SVG), "
                  "then three Instagram captions, then a price list. Colours: jade #2E7D5B and ivory #FFF8EC. You "
                  "hate emoji in captions. Halfway you ask for a second logo idea, then go back to the first. You "
                  "never use the handoff block; you just keep chatting.", False),
    "youtuber": ("Mia, planning a 6-minute YouTube video on making sourdough. You want a hook, a shot list with "
                 "timecodes, and a script for the intro. You like fast cuts and hate the phrase 'in this video'. You "
                 "copy the handoff block into a new chat when offered, and later ask what you decided earlier.", True),
    "student": ("Sam, revising for a biology exam on cell respiration. You paste a long block of messy lecture notes "
                "early on (make them about 1,500 words, realistic, with some errors), ask for a summary, then "
                "flashcards, then quiz yourself. You say you're on the free plan and keep running out. You ignore "
                "the handoff block the first time, then use it the second time.", True),
    "gamedev": ("Leo, a hobbyist making a small Python snake game with pygame. You paste your code (about 60 lines, "
                "with a bug where the snake can reverse into itself), ask for the fix, then add a score display, "
                "then a speed-up every 5 points. You prefer short answers and only the changed lines. You copy the "
                "handoff block into a new chat when offered.", True),
}
SIM = """You are role-playing a real person using the Claude chat app. Stay in character.
WHO YOU ARE AND WHAT YOU WANT: {persona}
Write ONLY your next message to Claude: no labels, no quotes, no stage directions. Be natural: short or long as a
real person would be; react to what Claude just said; pursue your goal; now and then state a preference, change
your mind, ask something off to the side, or ask what was decided earlier. If your goal is done, write DONE.
The chat so far (you are USER):
{chat}"""


def sim_next(persona: str, chat: list[tuple[str, str]], model: str) -> str:
    shown = "\n\n".join(f"{who}: {text}" for who, text in chat[-12:]) or "(nothing yet: write your first message)"
    room = tempfile.mkdtemp(prefix="free-sim-")  # its own empty folder: never /tmp itself
    data = bd.claude_json(SIM.format(persona=persona, chat=shown[-24000:]), None, model, room, False)
    shutil.rmtree(room, ignore_errors=True)
    return data.get("result", "").strip()


IGNORE_FIRST = {"student"}


def load_personas(path: str) -> None:
    """Replace the built-in people with a JSON file's; a bad file stops the run before any usage is spent."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not data:
        raise SystemExit(f"{path}: want a JSON object of name -> {{who, copies, ignore_first}}")
    PERSONAS.clear()
    IGNORE_FIRST.clear()
    for name, p in data.items():
        if not isinstance(p, dict) or not str(p.get("who", "")).strip():
            raise SystemExit(f"{path}: persona {name!r} needs a non-empty \"who\"")
        PERSONAS[name] = (p["who"], bool(p.get("copies", True)))
        if p.get("ignore_first"):
            IGNORE_FIRST.add(name)


def play(name: str, turns: int, model: str, out: Path, prefix: str = "ghm ", marker: str = "ghm continue") -> str:
    persona, copies = PERSONAS[name]
    out.mkdir(parents=True, exist_ok=True)
    cwd = Path(tempfile.mkdtemp(prefix=f"free-{name}-"))
    session, chat, log, carry, chats, cost, ignored = None, [], [], "", 1, 0.0, 0
    for t in range(1, turns + 1):
        msg = sim_next(persona, chat, model)
        if not msg or msg.strip().upper().startswith("DONE"):
            break
        text = (prefix + msg) if t == 1 else msg
        if carry:
            text, carry = carry + "\n\n" + msg, ""
        data = bd.claude_json(text, session, model, str(cwd), True)
        session, cost = data["session_id"], cost + data["added_usd"]
        reply = data.get("result", "")
        chat += [("USER", text), ("CLAUDE", reply)]
        log.append(f"### turn {t} (chat {chats})\nUSER:\n{text}\n\nCLAUDE:\n{reply}\n")
        if marker and marker in reply:
            use = copies and not (name in IGNORE_FIRST and ignored == 0)
            ignored += not use
            log.append(f"[block offered: person {'copies it to a new chat' if use else 'ignores it'}]\n")
            if use:
                block = bd.handover(reply)
                made = {q.name: q.read_bytes() for q in cwd.rglob("*") if q.is_file()}
                shutil.rmtree(cwd, ignore_errors=True)
                cwd = Path(tempfile.mkdtemp(prefix=f"free-{name}-"))
                for fname, b in made.items():
                    if fname in block:
                        (cwd / fname).write_bytes(b)
                session, chat, carry, chats = None, [], block, chats + 1
    shutil.rmtree(cwd, ignore_errors=True)
    head = f"# {name}: {len(log)} entries, {chats} chats, Claude side ${cost:.2f}\n{persona}\n\n"
    (out / f"{name}.md").write_text(head + "\n".join(log), encoding="utf-8")
    return f"{name}: {chats} chats, ${cost:.2f}"


SIGNS = {
    "offer": re.compile(r"(?:^|[.!?]\s+)(?:I can (?:also|make|write|do|add|turn|convert|draft|tighten|mark|swap)\b|"
                        r"Shall I\b|Want me to\b|Would you like me to\b|Let me know if\b|If you(?:'d)? (?:like|want), I\b)", re.M),
    "lead-in": re.compile(r"\A\s*(?:Here(?:'s| is| are)\b|Great question|Sure[,!]|Of course[,!]|Absolutely[,!]|Certainly[,!])"),
    "lost": re.compile(r"(?:can't|cannot|don't|do not|no longer) (?:see|have|find) (?:the|your|that|it)\b.{0,60}"
                       r"(?:earlier|previous|last|other) chat|never saved|was lost", re.I),
}


def turns_of(text: str) -> list[tuple[int, str]]:
    """(turn, Claude's reply) for each turn of a saved transcript."""
    out = []
    for m in re.finditer(r"^### turn (\d+)[^\n]*\nUSER:\n.*?\n\nCLAUDE:\n(.*?)(?=^### turn |^\[block offered|\Z)", text, re.S | re.M):
        out.append((int(m.group(1)), m.group(2)))
    return out


def scan_transcript(name: str, text: str, marker: str = "ghm continue") -> list[str]:
    replies = turns_of(text)
    count = {k: 0 for k in SIGNS}
    lines = []
    for turn, reply in replies:
        for kind, rx in SIGNS.items():
            for m in rx.finditer(reply):
                line = reply[reply.rfind("\n", 0, m.start()) + 1:].split("\n", 1)[0].strip()
                entry = f"  turn {turn} {kind}: {line[:160]}"
                if entry not in lines:  # two matches on one line are one finding
                    count[kind] += 1
                    lines.append(entry)
    blocks = sum(r.count(marker) for _, r in replies)
    short = sum("A fresh chat would save" in r for _, r in replies)
    remember = sum("Remember:" in r for _, r in replies)
    longest = max(((len(r), t) for t, r in replies), default=(0, 0))
    head = (f"{name}: {len(replies)} replies, {blocks} blocks, {short} one-line reminders, {remember} Remember lines, "
            + ", ".join(f"{v} {k}" for k, v in count.items()) + f"; longest reply {longest[0]} chars (turn {longest[1]})")
    return [head] + lines


def scan(folder: Path, marker: str) -> int:
    files = sorted(folder.glob("*.md"))
    if not files:
        print(f"no transcripts in {folder}")
        return 2
    for f in files:
        print("\n".join(scan_transcript(f.stem, f.read_text(encoding="utf-8"), marker)))
    return 0


def selftest() -> int:
    t = ("### turn 1 (chat 1)\nUSER:\nI can do it, Shall I go?\n\nCLAUDE:\nHere's the logo. I can also make a dark one.\n\n"
         "### turn 2 (chat 1)\nUSER:\nok\n\nCLAUDE:\nI can't see the draft from the earlier chat.\n"
         "*A fresh chat would save usage: say \"handoff\" for the block.*\n")
    got = scan_transcript("x", t)
    bad = [f"missed {k}" for k in ("1 offer", "1 lead-in", "1 lost", "1 one-line") if k not in got[0]]
    bad += ["read the user's side"] * ("Shall I" in "\n".join(got))
    totals, real = iter((0.01, 0.03, 0.06, 0.02)), subprocess.run     # one session's three turns, then a new session's first
    subprocess.run = lambda cmd, **k: subprocess.CompletedProcess(cmd, 0, json.dumps(
        {"result": "ok", "session_id": "old" if "new" not in cmd else "fresh", "total_cost_usd": next(totals)}), "")
    try:
        turns = [bd.claude_json(m, s, "m", ".", False) for m, s in (("a", None), ("b", "old"), ("c", "old"), ("new", None))]
    finally:
        subprocess.run = real
    added = [round(d.get("added_usd", d["total_cost_usd"]), 6) for d in turns]
    bad += [f"turns are billed {added}: a resumed turn's total holds the turns before it"] * (added != [0.01, 0.02, 0.03, 0.02])
    print("\n".join(bad) or "FREESTYLE SCAN SELFTEST OK")
    return 1 if bad else 0


def main() -> int:
    if {"-h", "--help"} & set(sys.argv):    # asked how, not to spend: every other start is paid model runs
        print(__doc__)
        return 0
    arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d  # noqa: E731
    if "--selftest" in sys.argv:
        return selftest()
    if "--scan" in sys.argv:
        return scan(Path(arg("--scan", ".")), arg("--marker", "ghm continue"))
    if "--personas-file" in sys.argv:
        load_personas(arg("--personas-file", ""))
    names = list(PERSONAS) if arg("--personas", "all") == "all" else arg("--personas", "").split(",")
    turns, jobs, model = int(arg("--turns", "14")), int(arg("-j", "3")), arg("--model", "sonnet")
    unknown = [n for n in names if n not in PERSONAS]
    if unknown:
        raise SystemExit(f"no such persona: {', '.join(unknown)} (have: {', '.join(PERSONAS)})")
    if "--check" in sys.argv:
        print(f"FREESTYLE OK ({len(names)} personas: {', '.join(names)}; plugin {bd.HERE})")
        return 0
    prefix, marker = arg("--prefix", "ghm "), arg("--marker", "ghm continue")
    root = Path(arg("--out", "") or tempfile.mkdtemp(prefix="freestyle-"))
    with ThreadPoolExecutor(jobs) as pool:
        for line in pool.map(lambda n: play(n, turns, model, root, prefix, marker), names):
            print(line, flush=True)
    print(f"transcripts: {root}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
