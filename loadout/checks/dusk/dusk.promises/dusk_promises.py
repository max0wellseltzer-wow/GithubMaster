"""dusk.promises: keeps the promises the last reply made ("I will", "I'll", "still need to"); shows up to three at start.

Card 262, bred from sleep.handoff x decide.log (crossover: decide.log keeps what was chosen, the handoff keeps state,
the child keeps what the assistant said it would do next).

    Stop hook:          python -S -B .claude/hooks/dusk_promises.py --hook    drops the kept promises, adds the new ones
    SessionStart hook:  python -S -B .claude/hooks/dusk_promises.py --hook    prints the three newest, if any
    python dusk_promises.py --selftest

A promise is KEPT, and dropped, when a later reply says it is done: a sentence with a done word (ran, updated, passed)
that shares most of the promise's telling words and does not say "not", "still" or "will". It is a word match, so a
promise reported in quite other words stays, and one is let go after it was shown at three starts. Offers ("I will, if
you want"), refusals ("I will not"), questions, quotes and code are no promises.
Retired 2026-12-18 because it "writes files nothing reads" (its own start hook read them) and brought back 2026-12-24
on Max's yes, with the kept ones dropped: before that a done promise was shown until a 50-line cap pushed it out.
State: dusk-promises.json in the git folder, never tracked. Silent when there is nothing to carry.
Cost every session: at most 400 bytes at start; one transcript read a turn.
Measured: not measured. Dies if half of the shown promises are already done or never needed.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

STORE = "dusk-promises.json"
SHOW, KEEP, CUT, STARTS, SAME = 3, 20, 100, 3, 0.6
PROMISE = re.compile(r"\b(i will|i'll|(i )?(still|also) (need|have) to|next,? i)\b", re.I)
NO_PROMISE = re.compile(r"\b(i will|i'll|need to|have to) (not|never)\b|\b(if you|let me know|want me to|unless you|once you|when you)\b|\?\s*$", re.I)
NOT_DONE = re.compile(r"\b(not|never|cannot|can't|\w+n't|still|will|i'll|failed|skipped|todo|remains?|without)\b", re.I)
ODD = {"ran": "run", "wrote": "write", "written": "write", "built": "build", "sent": "send", "made": "make", "did": "do",
       "done": "do", "read": "read", "put": "put", "found": "find", "split": "split", "cut": "cut", "took": "take",
       "gave": "give", "kept": "keep", "brought": "bring", "drew": "draw", "began": "begin", "got": "get", "set": "set"}
STATE = {"pass", "green", "merged", "finished", "complete"}      # done words that are not the promised verb itself
STOP = set("""a an and are as at be been but by can could do does for from had has have how i i'll if in into is it its
just me my need next now of off on once or our out over so still that the them then there these they this to too up us
was we were what when which while will with you your also after before again all any both each more most some first
later soon rest finally""".split())


def stem(word: str) -> str:
    word = ODD.get(word, word)
    for end in ("ing", "ed", "es", "s", "e"):
        if word.endswith(end) and len(word) - len(end) >= 3:
            word = word[:-len(end)]
            break
    return word[:-1] if len(word) > 3 and word[-1] == word[-2] else word


def telling(text: str) -> set:
    """The words that say what a sentence is about: a file name whole, any other word by its stem."""
    return {stem(w) for w in re.findall(r"[a-z0-9_][\w./'-]*\w", text.lower()) if w not in STOP}


def sentences(text: str) -> list:
    """The reply's own sentences: no code blocks, no quoted lines, list marks and bold taken off."""
    out, fenced = [], False
    for line in text.replace("\u2019", "'").splitlines():
        if line.lstrip().startswith("```"):
            fenced = not fenced
        elif not fenced and not line.lstrip().startswith(">"):
            line = re.sub(r"^\s*([-*+]|\d+[.)]|#+)\s+", "", line).replace("**", "").replace("`", "")
            out += [s.strip() for s in re.split(r"(?<=[.!?])\s+", line) if s.strip()]
    return out


def promised(text: str) -> list:
    return [s for s in sentences(text) if PROMISE.search(s) and not NO_PROMISE.search(s) and telling(PROMISE.sub(" ", s))]


def is_done(sentence: str) -> bool:
    words = re.findall(r"[a-z']+", sentence.lower())
    return not NOT_DONE.search(sentence) and any(w in ODD or w in STATE or stem(w) in STATE or w.endswith("ed") for w in words)


def kept(promise: str, said: list) -> bool:
    """Whether one of the sentences said since reports this promise done."""
    want = telling(PROMISE.sub(" ", promise))
    return any(is_done(s) and len(want & telling(s)) >= max(min(2, len(want)), SAME * len(want)) for s in said)


def replies(ev: dict) -> list:
    """The texts of the assistant's replies since the person last spoke, oldest first."""
    out = []
    for row in kit.transcript(ev):
        if kit.person_row(row):
            out = []
            continue
        msg = row.get("message") if isinstance(row.get("message"), dict) else {}
        if msg.get("role") != "assistant" or row.get("isSidechain"):
            continue
        body = msg.get("content")
        parts = [body] if isinstance(body, str) else [p.get("text") or "" for p in body or []
                                                      if isinstance(p, dict) and p.get("type") == "text"]
        out += ["\n".join(parts)] if any(p.strip() for p in parts) else []
    return out


def reply(ev: dict) -> dict | None:
    top = kit.root(ev)
    before = kit.load(top, STORE, [])
    rows = [r for r in before if isinstance(r, dict) and isinstance(r.get("said"), str) and isinstance(r.get("shown"), int)]
    if ev.get("hook_event_name") == "Stop":
        texts = replies(ev)
        said = [s for t in texts for s in sentences(t)]
        rows = [r for r in rows if not kept(r["said"], said)]
        have = {r["said"] for r in rows}
        rows += [{"said": s, "shown": 0} for s in dict.fromkeys(promised(texts[-1]) if texts else [])
                 if s not in have and not kept(s, sentences(texts[-1]))]
        if rows[-KEEP:] != before:
            kit.save(top, STORE, rows[-KEEP:])
        return None
    if not rows:
        return None
    shown = rows[-SHOW:]
    for r in shown:
        r["shown"] += 1
    kit.save(top, STORE, [r for r in rows if r["shown"] < STARTS])
    text = "[dusk.promises] earlier replies said they would do these, and no later one said it was done; check first:\n"
    return kit.context("SessionStart", text + "\n".join("- " + r["said"][:CUT] for r in shown))


def selftest() -> int:
    import json
    top, bad = kit.sandbox(), []
    transcript = top / "t.jsonl"

    def fire(name: str) -> str:
        said = reply({"hook_event_name": name, "cwd": str(top), "transcript_path": str(transcript)})
        return said["hookSpecificOutput"]["additionalContext"] if said else ""

    def turn(*texts: str) -> None:
        rows = [{"type": "user", "message": {"role": "user", "content": "go"}}]
        rows += [{"message": {"role": "assistant", "content": [{"type": "text", "text": t}]}} for t in texts]
        with transcript.open("a", encoding="utf-8") as f:
            f.write("".join(json.dumps(r) + "\n" for r in rows))
        fire("Stop")

    def held() -> list:
        return [r["said"] for r in kit.load(top, STORE, [])]

    bad += ["spoke at a start with nothing carried"] * bool(fire("SessionStart"))
    for promise, done in (("I will run the importer.", "Finished running the importer."),       # "running" is "run"
                          ("I will rename the config loader.", "Renamed the loader.")):        # two of three words are enough
        turn(promise)
        turn(done)
        bad += [f"{done!r} did not keep {promise!r}: {held()}"] * bool(held())
    turn("Fixed the parser. I will run the parser tests next.\n- Still need to update docs/guide.md.\nAll else fine.")
    text = fire("SessionStart")
    bad += ["'I will' was not carried"] * ("run the parser tests" not in text)
    bad += ["'still need to' was not carried"] * ("update docs/guide.md" not in text)
    bad += ["a plain sentence was carried"] * ("All else" in text or "Fixed" in text)
    turn("I have not run the parser tests yet.", "The parser tests failed to run.")
    bad += [f"a promise said to be not done was dropped: {held()}"] * (len(held()) != 2)
    turn("Updated the parser.")
    bad += [f"another job on the same thing dropped a promise: {held()}"] * (len(held()) != 2)
    turn("Ran the parser tests: 40 passed.", "Anything else?")
    bad += [f"a kept promise stayed, or an open one went: {held()}"] * (held() != ["Still need to update docs/guide.md."])
    turn("I updated docs/guide.md.")
    bad += [f"the last kept promise stayed: {held()}"] * bool(held() or fire("SessionStart"))
    turn("I\u2019ll rename the config loader tomorrow. I will not touch main. I'll merge it if you want. Will I'll do?\n"
         "> I will quote this line\n```\nI will be code here\n```")
    bad += [f"a refusal, offer, question, quote or code was taken as a promise: {held()}"] * (
        held() != ["I'll rename the config loader tomorrow."])
    shows = [bool(fire("SessionStart")) for _ in range(STARTS + 1)]
    bad += [f"not let go after {STARTS} starts: {shows}"] * (shows != [True] * STARTS + [False])
    turn("\n".join(f"I will paint wall{n} blue." for n in range(30)))
    bad += ["more than the cap was kept"] * (len(held()) != KEEP)
    bad += ["more than three were shown"] * (fire("SessionStart").count("\n- ") != SHOW)
    (kit.home(top) / STORE).write_text('[5, {"said": 1}, {"said": "x"}]', encoding="utf-8")
    bad += ["a spoiled store was read as promises"] * bool(fire("SessionStart"))
    return kit.report("DUSK PROMISES", bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    kit.run(reply)
