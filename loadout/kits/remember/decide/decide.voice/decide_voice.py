"""decide.voice: keeps the audience's own words (pain, dream, doubt) and scores copy against them.

    UserPromptSubmit hook:  python -S -B .claude/hooks/decide_voice.py --hook     `voice: pain: <their words>`, and
                            once a session, on a prompt that asks for copy: that docs/voice.md is there, and --score
    python -S -B .claude/hooks/decide_voice.py --score <page or copy files...>  which of their words the copy says back
    python decide_voice.py --selftest

Copy that repeats the audience's language back to them is read as "they get me"; copy in the builder's words is
not. A prompt `voice: <kind>: <words>` (kind: pain, dream, doubt; none given is `said`) appends a dated line to
docs/voice.md, word for word: research findings, a customer's message, a forum line. A later prompt that asks for
copy to be written (a headline, a landing page, a post) is told to read that file first and to score the result; a
test, a style or a file to copy is not such a prompt. --score reads the copy (tags
stripped) and counts a phrase as echoed when half or more of its words that carry meaning appear; it prints each
kind's share and the phrases the copy never says back. docs/voice.md is tracked: the owner commits it.
"""

from __future__ import annotations

import datetime
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

FILE = Path("docs") / "voice.md"
STATE = "decide-voice.json"
KINDS = ("pain", "dream", "doubt", "said")
STOP = set("that this with have from they them their what when your just like than then into been were will would "
           "could should about over more most very really want feel make every some only also even still".split())

COPY = re.compile(r"\b(?:re-?)?(?:write|draft|word|phrase|polish|punch up|come up with)\b[^.\n]{0,60}?\b(?:(?:web|sales|ad|marketing|"
                  r"launch|page|site|hero|email)?\s?copy|headlines?|taglines?|slogans?|(?:landing|sales|home|product|pricing)\s?page|"
                  r"hero (?:section|text)|(?:social|linkedin|launch) posts?|tweets?|newsletter|ads?|product description)\b", re.I)
WORK = re.compile(r"\b(?:tests?|specs?|css|scripts?|functions?|components?|handlers?|routes?|endpoints?|quer(?:y|ies)|code|copy (?:of|the|it|this|that|to))\b", re.I)


def meaning(text: str) -> set:
    return {w for w in re.findall(r"[a-z']{4,}", text.lower()) if w not in STOP}


def entries(top: Path) -> list:
    """(kind, words) for each line docs/voice.md holds."""
    try:
        lines = (top / FILE).read_text(encoding="utf-8").splitlines()
    except OSError:
        return []
    found = [re.match(r"- (\w+): (.+?)(?: \(\d{4}-\d\d-\d\d\))?$", x) for x in lines]
    return [(m.group(1), m.group(2)) for m in found if m and m.group(1) in KINDS]


def reminded(ev: dict, text: str) -> dict | None:
    """Once a session, when the prompt asks for copy and their words are kept: where they are, and how to score."""
    if not COPY.search(text) or WORK.search(text):
        return None
    top, sid = kit.root(ev), str(ev.get("session_id") or "")
    kept = entries(top)
    if not kept or (sid and kit.load(top, STATE).get("session") == sid):
        return None
    kit.save(top, STATE, {"session": sid})
    here = Path(__file__).resolve()
    tool = here.relative_to(top).as_posix() if here.is_relative_to(top) else here.as_posix()
    return kit.context("UserPromptSubmit", f"[decide.voice] {FILE.as_posix()} keeps {len(kept)} line(s) in the audience's own words. Read it "
                       f"before you write this copy and say them back; then `python -S -B {tool} --score <file>` names those the copy never says.")


def reply(ev: dict) -> dict | None:
    text = kit.prompt(ev).strip()
    if not text.lower().startswith("voice:"):
        return reminded(ev, text)
    body = text[6:].strip()
    kind, _, rest = body.partition(":")
    kind, body = (kind.strip().lower(), rest.strip()) if kind.strip().lower() in KINDS and rest.strip() else ("said", body)
    if not body:
        return None
    path = kit.root(ev) / FILE
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.is_file():
        path.write_text("# The audience's own words\n\nPains, dreams and doubts, word for word. Copy says these back.\n\n",
                        encoding="utf-8")
    with path.open("a", encoding="utf-8", errors="replace") as out:
        out.write(f"- {kind}: {' '.join(body.split())} ({datetime.date.today().isoformat()})\n")
    return kit.context("UserPromptSubmit", f"[decide.voice] kept as {kind} in {FILE.as_posix()}. Use their words in copy.")


def score(top: Path, files: list) -> list:
    """(kind, echoed, total, the phrases never said back) per kind that has entries."""
    copy = " ".join(re.sub(r"<[^>]+>", " ", Path(f).read_text(encoding="utf-8", errors="replace")) for f in files)
    said, out = meaning(copy), []
    for kind in KINDS:
        phrases = [words for k, words in entries(top) if k == kind]
        missed = [p for p in phrases if len(meaning(p) & said) * 2 < max(1, len(meaning(p)))]
        out += [(kind, len(phrases) - len(missed), len(phrases), missed)] if phrases else []
    return out


def main(argv: list) -> int:
    files = [a for a in argv if not a.startswith("--")]
    top = kit.root({})
    if not files or not entries(top):
        print(f"Needs copy files and entries in {FILE.as_posix()} (a prompt `voice: pain: <their words>` adds one).")
        return 2
    for kind, echoed, total, missed in score(top, files):
        print(f"{kind}: {echoed} of {total} said back")
        for phrase in missed:
            print(f"   never said back: \"{phrase}\"")
    return 0


def selftest() -> int:
    top = kit.sandbox()
    ev = lambda text: {"hook_event_name": "UserPromptSubmit", "cwd": str(top), "prompt": text}
    bad = ["spoke on a plain prompt"] * (reply(ev("write the hero copy")) is not None)
    bad += ["did not keep"] * ("kept as pain" not in str(reply(ev("voice: pain: I hit a wall at mile 18 every time"))))
    reply(ev("voice: dream: qualify for Boston before I turn 50"))
    reply(ev("voice: recovery takes days now"))
    reply(ev("voice: doubt: sounds like another gadget that does nothing"))
    got = entries(top)
    bad += [f"entries wrong: {got}"] * ([k for k, _ in got] != ["pain", "dream", "said", "doubt"])
    page = top / "index.html"
    page.write_text("<h1>No more <b>wall</b> at mile 18</h1><p>Recovery in hours, not days.</p>", encoding="utf-8")
    rows = {kind: (echoed, total, missed) for kind, echoed, total, missed in score(top, [str(page)])}
    bad += ["pain not echoed"] * (rows["pain"][:2] != (1, 1))
    bad += ["dream echoed wrongly"] * (rows["dream"][:2] != (0, 1) or "Boston" not in rows["dream"][2][0])
    bad += ["said not echoed"] * (rows["said"][0] != 1)
    ask = lambda text, sid: str(reply({**ev(text), "session_id": sid}) or "")
    told = ask("Write the landing page copy", "new")
    bad += ["a later session that writes copy was not told of their words"] * ("docs/voice.md" not in told or "--score" not in told)
    bad += ["told twice in one session"] * bool(ask("Now draft the headline", "new"))
    for n, text in enumerate(("write a test for the landing page", "copy the landing page to dist", "fix the hero headline's colour",
                              "write a post-commit hook", "rewrite the store so it is faster", "write the README")):
        bad += [f"spoke on work that is not copy: {text}"] * bool(ask(text, f"o{n}"))
    (top / FILE).unlink()
    bad += ["spoke of a file that is not there"] * bool(ask("Write the landing page copy", "none"))
    return kit.report("decide.voice", bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    sys.exit(main(sys.argv[2:]) if sys.argv[1:2] == ["--score"] else kit.run(reply))
