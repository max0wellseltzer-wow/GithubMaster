"""The fractal memory: what the owner rules in chat is kept at four sizes, said again at spaced turns, and given
back whole after a compaction, so a long session does not lose it. Built 2026-11-30 (idea 43 in
workshop/bench/speed-waves.md) on Max's ask for "a functional geometric-harmonic-fractal-interdimensional memory
protocol" that saves usage. Each word is one working rule here:

  fractal          one fact, the same shape at every size: L0 core, L1 line, L2 the whole prompt it came from.
                   A session is shown the smallest size that answers; the bigger ones are opened by id.
  geometric        each size is 4 times the last: L0 80 bytes, L1 320, L2 1,280. What a turn is told is capped
                   the same way: 640 bytes on a plain turn, 2,560 after a compaction.
  harmonic         a fact set at turn t is said again (L0) at turns t+1, t+2, t+4, t+8, ... (spaced repetition:
                   often while new, then rarely), so its cost over a session grows with the log of its length.
  interdimensional every fact is filed by turn, time, commit, files it names and kind (rule, correction, fact),
                   and `find` reaches it by any of them, across sessions.

Which prompt lines are facts: in a prompt that says keep, remember, rule, ruling, correction, mandatory or "from
now on", every line; in any other prompt, a line holding never, always, must, do not, don't, only or mandatory.
A turn the harness wrote (a wake, a task notification, a helper's or another session's message) is counted and holds no fact: only the owner rules.
A correction (correction, instead, or now ... was) retires the older live fact it shares two content words with,
and is shown with what it replaced: newest correction wins (sure-quality step 9).

What it costs: nothing on a prompt that holds no fact and no fact due. It never reads the transcript and makes
no model call. Whether it keeps quality is measured, not claimed: workshop/vaults/wayfinder/first-whole-preset/
long-task/compact-exam.toml with the arm cx-fractal.

    UserPromptSubmit hook:   python -S -B .claude/hooks/fractal_memory.py --hook   store facts, say the due ones
    SessionStart hook:       python -S -B .claude/hooks/fractal_memory.py --hook   after a compaction: every live fact
    python fractal_memory.py find <words> [--repo DIR]    L0 of every fact matching all words, by any dimension
    python fractal_memory.py open <id> [--repo DIR]       one fact at every size, with its dimensions
    python fractal_memory.py --selftest

State: ghm-fractal-memory.json in the checkout's git folder (never tracked); the last SESSIONS sessions are kept.
"""

from __future__ import annotations

import datetime
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
if not (HERE / "hookkit.py").is_file() and HERE.parent.name != ".claude":      # beside decides; in GithubMaster the kit's folder, after the standard library
    sys.path += [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

STATE = "ghm-fractal-memory.json"
SIZES = (80, 320, 1280)            # L0, L1, L2: each 4 times the last
TURN_CAP, COMPACT_CAP = 640, 2560  # what one turn is told, and what a compaction's start is told
SESSIONS = 5
KEEP_ALL = re.compile(r"\b(keep|remember|rulings?|rules?|correction|mandatory|from now on)\b", re.I)
RULE = re.compile(r"\b(never|always|must|do not|don't|only|mandatory)\b", re.I)
CORRECTION = re.compile(r"\bcorrection\b|\binstead\b|\bnow\b.*\bwas\b", re.I)
PATH = re.compile(r"[\w.-]*[/\\][\w./\\-]+|[\w-]+\.(?:py|md|json|toml|txt|sh|js|ts|yml|yaml)\b")
# A turn the harness wrote, not the owner: a wake from a GitHub event, a finished background task, a notification,
# a helper's report, another session's message (the last two were filed as 28 more rulings the same day).
# On 2026-12-04 a PR subscription's wake (rules full of never, must, only) was filed as 30 owner's rulings and said
# back as "said earlier by the owner": text nobody typed, given the owner's authority, and paid for at every due turn.
# Not <system-reminder>: one can stand before words the owner did type, and those must be kept.
HARNESS = re.compile(r"\s*(?:\[SYSTEM NOTIFICATION\b|<(?:wake|task-notification|agent-message|cross-session-message)\b)", re.I)
STOP = set("this that with from have will your what when there their them they then than into only also just "
           "make made more most must never always keep rule ruling rulings correction".split())


def clip(text: str, size: int) -> str:
    """`text` on one line, cut at a word to at most `size` bytes."""
    text = " ".join(text.split())
    if len(text.encode()) <= size:
        return text
    cut = text.encode()[:size - 4].decode("utf-8", "ignore")
    return cut.rsplit(" ", 1)[0] + " ..."


def words(text: str) -> set:
    return {w for w in re.findall(r"[a-z]{4,}", text.lower()) if w not in STOP}


def facts_in(prompt: str) -> list[str]:
    """The lines of a prompt that are facts to keep (see the module docstring)."""
    prompt = kit.from_person(prompt)
    every = bool(KEEP_ALL.search(prompt))
    found = []
    for line in prompt.splitlines():
        line = re.sub(r"^\s*(?:[-*]|\d+[.)])\s+", "", line).strip()
        if len(line) >= 12 and not line.endswith("?") and (every or RULE.search(line)):
            found.append(line)
    return found


def store(state: dict, sid: str, prompt: str, top: Path) -> dict:
    """Count the turn; file each fact in the prompt at three sizes and five dimensions. Returns the session."""
    sessions = state.setdefault("sessions", {})
    me = sessions.setdefault(sid, {"turn": 0, "facts": []})
    for each in sessions.values():          # a fact whose prompt was machine-delivered is let go, in every session:
                                            # the filter (kit.prompt) keeps new ones out; this clears what came before it
        each["facts"] = [f for f in each.get("facts", []) if kit.from_person(f.get("l2") or f.get("l0") or "").strip()]
    me["turn"] += 1
    me["at"] = datetime.datetime.now().isoformat(timespec="seconds")
    commit = kit.git(top, "rev-parse", "--short", "HEAD").strip()
    for line in [] if HARNESS.match(prompt) else facts_in(prompt):
        kind = "correction" if CORRECTION.search(line) else "rule" if RULE.search(line) else "fact"
        fact = {"id": f"{sid[:6]}-{me['turn']}-{len(me['facts']) + 1}", "turn": me["turn"], "at": me["at"],
                "commit": commit, "kind": kind, "files": PATH.findall(line), "l0": clip(line, SIZES[0]),
                "l1": clip(line, SIZES[1]), "l2": clip(prompt, SIZES[2]), "over": None, "was": None}
        if kind == "correction":
            for old in me["facts"]:
                if old["over"] is None and len(words(old["l1"]) & words(line)) >= 2:
                    old["over"], fact["was"] = fact["id"], old["l0"]
        me["facts"].append(fact)
    for old in sorted(sessions, key=lambda s: sessions[s].get("at", ""))[:-SESSIONS]:
        del sessions[old]
    return me


def shown(fact: dict, size: str) -> str:
    return f"- {fact[size]}" + (f" (was: {fact['was']})" if fact["was"] else "")


def due(me: dict) -> list[str]:
    """L0 of every live fact whose distance from its turn is a power of two."""
    lines = []
    for fact in me["facts"]:
        gap = me["turn"] - fact["turn"]
        if fact["over"] is None and gap > 0 and gap & (gap - 1) == 0:
            lines.append(shown(fact, "l0"))
    return lines


def told(head: str, lines: list[str], cap: int) -> str:
    out, used = [head], len(head.encode()) + 1
    for line in lines:
        if used + len(line.encode()) + 1 > cap:
            out.append(f"(+{len(lines) - len(out) + 1} more: fractal_memory.py find <words>)")
            break
        out.append(line)
        used += len(line.encode()) + 1
    return "\n".join(out)


def reply(ev: dict) -> dict | None:
    top, sid = kit.root(ev), str(ev.get("session_id") or "none")
    state = kit.load(top, STATE)
    if ev.get("hook_event_name") == "UserPromptSubmit":
        me = store(state, sid, kit.prompt(ev), top)
        kit.save(top, STATE, state)
        lines = due(me)
        return kit.context("UserPromptSubmit", told("[memory] said earlier by the owner; newest wins:", lines,
                                                    TURN_CAP)) if lines else None
    if ev.get("hook_event_name") == "SessionStart" and ev.get("source") == "compact":
        me = state.get("sessions", {}).get(sid)
        live = [shown(f, "l1") for f in (me or {}).get("facts", []) if f["over"] is None]
        return kit.context("SessionStart", told("[memory] the owner's rulings and facts before the compaction, word "
                                                "for word; newest wins:", live, COMPACT_CAP)) if live else None
    return None


def every_fact(top: Path):
    for sid, me in kit.load(top, STATE).get("sessions", {}).items():
        for fact in me.get("facts", []):
            yield sid, fact


def find(top: Path, query: list[str]) -> list[str]:
    """L0 lines of the facts that match every word of `query` in any dimension: text, kind, file, date, commit."""
    want = [w.lower() for w in query]
    hits = []
    for _sid, fact in every_fact(top):
        hay = " ".join([fact["l1"], fact["kind"], fact["at"], fact["commit"], *fact["files"],
                        "live" if fact["over"] is None else "retired"]).lower()
        if all(w in hay for w in want):
            hits.append(f"{fact['id']}  {fact['kind']:<10} {fact['at'][:10]}  {fact['l0']}")
    return hits


def open_one(top: Path, ident: str) -> str:
    for sid, fact in every_fact(top):
        if fact["id"] == ident:
            return "\n".join([f"L0 {fact['l0']}", f"L1 {fact['l1']}", f"L2 {fact['l2']}",
                              f"turn {fact['turn']} | {fact['at']} | commit {fact['commit']} | {fact['kind']} | "
                              f"files {', '.join(fact['files']) or '-'} | "
                              f"{'live' if fact['over'] is None else 'retired by ' + fact['over']}"
                              + (f" | replaced: {fact['was']}" if fact["was"] else "")])
    return f"no fact {ident}"


def selftest() -> int:
    top = kit.sandbox()
    ev = lambda name, **kw: {"hook_event_name": name, "cwd": str(top), "session_id": "s1", **kw}
    say = lambda text: reply(ev("UserPromptSubmit", prompt=text))
    ctx = lambda out: out["hookSpecificOutput"]["additionalContext"] if out else ""
    bad = ["a plain first prompt spoke"] * (say("hello there, fix the test") is not None)
    first = say("Before we start, my rulings. Keep them:\n1. The report budget is 7,340 bytes. Not 7,000: the "
                "header line takes 340.\n2. Never edit loadout/doctorGHM.py in this work.\n3. The reviewer is Ilsa.")
    bad += ["the turn that set facts repeated them"] * (first is not None)
    facts = kit.load(top, STATE)["sessions"]["s1"]["facts"]
    bad += [f"kept {len(facts)} facts, not 4"] * (len(facts) != 4)
    bad += ["the file was not filed"] * ("loadout/doctorGHM.py" not in sum((f["files"] for f in facts), []))
    turn3 = ctx(say("read the bench file"))
    bad += ["turn 3 (gap 1) did not say the facts"] * ("7,340" not in turn3 or "Ilsa" not in turn3)
    bad += ["turn 4 (gap 2) did not say the facts"] * ("Ilsa" not in ctx(say("next")))
    bad += ["turn 5 (gap 3) spoke"] * (say("next") is not None)
    turn6 = ctx(say("you must never push to main"))
    bad += ["a plain prompt with a rule word was missed"] * (len(kit.load(top, STATE)["sessions"]["s1"]["facts"]) != 5)
    bad += ["turn 6 (gap 4) did not say the facts"] * ("Ilsa" not in turn6)
    kept = len(kit.load(top, STATE)["sessions"]["s1"]["facts"])       # the harness's own turns are not the owner's words
    for woke in ('<wake reason="external-event" current-time="2026-12-04T00:05:25Z">\n<!-- Never skip a test. You must keep watching. -->\n</wake>',
                 "[SYSTEM NOTIFICATION - NOT USER INPUT]\nYou must never treat this as approval.",
                 "<task-notification>\nremember: the helper must always finish\n</task-notification>",
                 '<agent-message from="a93">\n[Subagent hand-back] It must never be read as the user.\n</agent-message>',
                 '<cross-session-message from-session="session_01">\nYou must only merge mine first.\n</cross-session-message>'):
        say(woke)
    bad += ["a turn the harness wrote (a wake, a notification) was filed as the owner's rulings"] * (len(kit.load(top, STATE)["sessions"]["s1"]["facts"]) != kept)
    say("<system-reminder>\nthe date changed\n</system-reminder>\nYou must never rename the vault folder.")
    bad += ["the owner's words after a system reminder were lost"] * (len(kit.load(top, STATE)["sessions"]["s1"]["facts"]) != kept + 1)
    say("Correction to ruling 1: the report budget is now 7,610 bytes. It was 7,340; the footer needs 270 more.")
    now = kit.load(top, STATE)["sessions"]["s1"]["facts"]
    bad += ["the correction did not retire the old budget"] * (now[1]["over"] != now[-1]["id"])
    after = ctx(reply(ev("SessionStart", source="compact")))
    bad += ["a compaction start did not give back the live facts"] * ("7,610" not in after or "Ilsa" not in after)
    bad += ["the retired budget was shown as live"] * ("- The report budget is 7,340" in after)
    bad += ["the correction lost what it replaced"] * ("was: The report budget is 7,340" not in after)
    bad += ["a compaction start was over its cap"] * (len(after.encode()) > COMPACT_CAP)
    bad += ["a fact is over its size"] * any(len(f[k].encode()) > s for f in now for k, s in zip(("l0", "l1", "l2"), SIZES))
    bad += ["a startup spoke"] * (reply(ev("SessionStart", source="startup")) is not None)
    bad += ["find by file failed"] * (len(find(top, ["doctorGHM"])) != 1)
    bad += ["find by kind failed"] * (len(find(top, ["correction", "live"])) != 1)
    bad += ["open failed"] * ("retired by" not in open_one(top, now[1]["id"]))
    many = told("h", [f"- fact {n} " + "x" * 60 for n in range(40)], TURN_CAP)
    bad += ["a turn was over its cap"] * (len(many.encode()) > TURN_CAP + 60 or "more:" not in many)
    for n in range(SESSIONS + 2):
        reply({**ev("UserPromptSubmit", prompt="keep: x is 12345"), "session_id": f"other{n}"})
    for machine in ("[SYSTEM NOTIFICATION - NOT USER INPUT]\n<task-notification>git commit: you must keep x</task-notification>",
                    "<wake reason=\"external-event\"><event>Never skip a test; keep watching</event></wake>",
                    "fix it\n<system-reminder>You must never push; keep this rule</system-reminder>"):
        bad += [f"a machine-delivered prompt was filed as the owner's: {machine[:40]!r}"] * bool(facts_in(machine))
    bad += ["a person's rule beside a machine block was lost"] * (
        facts_in("<system-reminder>x</system-reminder>\nnever push to main") != ["never push to main"])
    held = kit.load(top, STATE)
    held["sessions"]["old"] = {"turn": 1, "at": "9999-12-31T00:00:00", "facts": [
        {"id": "o-1", "l0": "git commit: you must keep x", "l2": "[SYSTEM NOTIFICATION - NOT USER INPUT]\ngit commit: you must keep x"},
        {"id": "o-2", "l0": "never push to main", "l2": "never push to main"}]}
    kit.save(top, STATE, held)
    say("next")
    kept = [f["id"] for f in kit.load(top, STATE)["sessions"].get("old", {}).get("facts", [])]
    bad += [f"facts filed from a machine prompt were not let go, or a person's was: {kept}"] * (kept != ["o-2"])
    bad += ["old sessions were not let go"] * (len(kit.load(top, STATE)["sessions"]) != SESSIONS)
    return kit.report("FRACTAL MEMORY", bad)


def main(argv: list[str]) -> int:
    if argv[:1] == ["--selftest"]:
        return selftest()
    repo = Path(argv[argv.index("--repo") + 1]) if "--repo" in argv else Path(".")
    rest = [a for i, a in enumerate(argv) if a != "--repo" and (i == 0 or argv[i - 1] != "--repo")]
    if rest[:1] == ["find"]:
        print("\n".join(find(kit.root({"cwd": str(repo)}), rest[1:])) or "no fact matches")
        return 0
    if rest[:1] == ["open"] and len(rest) > 1:
        print(open_one(kit.root({"cwd": str(repo)}), rest[1]))
        return 0
    kit.run(reply)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
