"""chorus.five: Haiku helps by itself in five ways that share one page and one off switch.

    SessionStart (startup, clear, compact), UserPromptSubmit, PostToolUseFailure (Bash, PowerShell), Stop:
                                    python -S -B .claude/hooks/chorus_five.py --hook
    python chorus_five.py --try     real calls on the cases in cases.json: right answers, seconds, dollars (`ghm haiku try`)
    python chorus_five.py --gate    prompts on stdin, a line each: which voice each would wake (no call is made)
    python chorus_five.py --selftest

    voice    wakes when                                          says, once
    thread   a session opens where one worked, or is compacted   where the work stopped, what comes next, and a haiku of it
    hint     the person's words describe a trouble with Claude   the one GithubMaster piece made for it, and its install line
    lesson   the person corrects the last reply                  the correction as one rule to hold from here on
    spark    one command failed twice in a turn, and at four     one cause that the tries so far did not look at
    ends     a message with two asks or more was answered        the asks the reply does not mention, and what it put off

They work as one. All write on the same page, so `thread` tells tomorrow what `lesson` and `ends` heard today, and
nothing is said twice. A lesson the person has to give a second time is handed to `hint`, which looks for a piece that
enforces it. A prompt wakes one voice at most.
Nothing waits for Haiku: fixed words (no call) decide whether a voice wakes, the call runs in a process of its own, and
the answer is told at the next prompt or failure. It only tells: Claude hears each line marked as Haiku's guess, and
nothing is installed, run or written to a tracked file.
No cap on calls or money (Max, 2026-12-26: "stop with the spending caps ... delete all of them"). Each call is a row of
~/.githubmaster/haiku-calls.tsv; `ghm haiku` sums today's up and `ghm haiku off` stops them all. After two failed calls in
a row (not signed in, no network) it tries again ten minutes later.
What a voice reads (your words, the end of a reply, an error) goes to Haiku by your own `claude`, nowhere else.
Silent without `claude`, in helper agents, and on every prompt that wakes no voice. Standard library only.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]   # any kind: kits, guards, checks
import hookkit as kit  # noqa: E402

FOLDER, TURNS = "ghm-chorus", 12                                          # in the git folder; turns kept on a page
AWAY = 30 * 60                                                            # seconds an earlier session has been quiet
PAUSE = 10 * 60                                                           # seconds without a call after two failed in a row
WHO = r"\b(you|claude|(every|each|new|other|your|claude|all) (sessions?|chats?)|sessions|chats|(the |sub)?agents?|helpers?|the bot)\b"
TROUBLE = re.compile(
    WHO + r"[^.?!\n]{0,30}\b(keeps?|kept|always|never|forg[eo]ts?|constantly|every time|ignor\w+|invent\w*|nuked?|deleted?|wiped|lost|lose|broke|lied?|"
    r"mak(e|es|ing) up|made up|wast\w+|re-?reads?|starts? over|cut off|come back with|the same thing)\b"
    r"|\bit (keeps? (saying|asking|editing|forgetting|making|reading|trying|deleting|doing)|forgot|says? (it'?s |it is )?(done|it )|tries things|"
    r"should ask me|goes round|made a second|writes comments|(edited|deleted|leaked|lost|changed) my|will break)"
    r"|\b(sick of|tired of|fed up|over and over|again and again|round in circles|i wish|i'?m (scared|worried)|(don'?t|do not|can'?t) trust|"
    r"(is there|if there'?s?( is)?) (a|any) way to (stop|keep|make|prevent)|how (do|can) (i|we|you) (stop|prevent) (you|claude|it)|"
    r"(can|could) (you|we|i) (stop|make sure|prevent)|make sure (you|claude|we|it) (never|don'?t)|why (do|does|are|is) (you|claude)|"
    r"(burn|eat|wast)(s|ing|ed|e)? (through )?(so many |all |my |the )*(tokens|usage|limit|money)|wasteful|cost(s|ing)? (me )?so much|"
    r"(too|so) (many|much) (tokens|usage|text|output)|(context|usage) (window|limit)|compaction|without (me )?asking( me)?|"
    r"(lost|lose|loose|losing) (my|any of|all|the|this|a day)|behind my back|prevent (future|other|new) )\b", re.I)
CORRECTION = re.compile(
    r"^\W*(no|nope|wrong|stop|don'?t|incorrect)\b(?! (problem|worries|need|rush|idea))"
    r"|\b(i (already )?(said|told you|asked (you )?(for|to|not)|meant)|(thats|that'?s|this is|that is) (not (what|how|right|it)|wrong)|"
    r"not what i|actually,? i (wanted|meant|asked for)|op+osite of what|you (ignored|misread|misunderstood|skipped|missed|forgot|should(n'?t)? have|were supposed)|from now on|"
    r"why (did|are|would|must|do) you|next time|i (don'?t|never) (want|need|asked?|like)|didn'?t (ask|want|say|mean)|"
    r"(too|so) (long|short|vague|wordy|complicated)|still (not|wrong|broken|there)|stop (doing|saying|asking|using|being)|again\?)", re.I)
KEPT = "One plain line of at most 30 words. No preamble, no markdown."
ASKS = {
    "lesson": "A person corrects their assistant. State what the correction means from here on, as one rule the assistant can follow in "
              "any later task: concrete, true to the person's words, no wider than they meant. If it repeats a rule on the list "
              "of earlier ones, answer AGAIN and that rule's number. If it is no correction, or holds for this one moment only, answer NONE. " + KEPT,
    "spark": "One command keeps failing. Read the tries and their errors as someone who sees them for the first time. Name "
             "the most likely cause that the tries did NOT look at, and the one quick check that would show it. If you see none, answer NONE. " + KEPT,
    "ends": "Below are a person's message and the end of the reply to it. Write one line for each thing the person asked for, in their own "
            "words, with one of these marks in front:\nDONE: the reply says or shows it did this\nTOLD: the reply says it could not or "
            "will not do this\nOPEN: the reply says nothing about this\nThen one line for each thing the reply itself promises to do "
            "later, in its words; an offer that waits for the person's yes is no promise:\nLATER: what it promises\nOnly these lines, nothing else.",
    "thread": "Below is the page of one working session: what the person asked, how each reply ended, and what was noted. Answer in five "
              "lines and nothing else.\nWas: what was being done and how far it got, one sentence.\nNext: the one thing to do first now, "
              "one sentence.\nthen a haiku of three lines (5, 7, 5 syllables) about what was really made or found there: concrete, no cliches."}
SAID = {"thread": "Where the work here stopped. Open your reply by showing the person these lines as they are, then answer them",
        "hint": "GithubMaster has something for what the person described. Offer it in one sentence at the end of your reply; do not install or run it unasked",
        "lesson": "The person's correction as a rule. Hold to it for the rest of this session",
        "spark": "A cause the last tries did not look at. Check it before trying the same thing again",
        "ends": "Asks of an earlier message that the reply did not mention, or put off. Check each: do it, or say why not, unless it is done or the person has moved on"}


def store() -> Path:
    return Path(os.environ.get("GHM_DATA") or Path.home() / ".githubmaster")


def calls_today() -> list:
    """Today's rows of the ledger: [time, voice, tokens in, tokens out, dollars, ok or failed]."""
    try:
        rows = [line.split("\t") for line in (store() / "haiku-calls.tsv").read_text(encoding="utf-8").splitlines()]
    except OSError:
        return []
    return [row for row in rows if len(row) == 6 and row[0].startswith(time.strftime("%Y-%m-%d"))]


def resting() -> bool:
    """Whether no call may be made now: switched off, inside a voice's own call, no `claude`, or two failed in a row just now."""
    if (store() / "haiku-off").is_file() or os.environ.get("GHM_CHORUS") == "off":
        return True
    if not shutil.which("claude") and "GHM_ASK_STUB" not in os.environ:
        return True
    rows = calls_today()
    if [row[5] for row in rows[-2:]] != ["failed"] * 2:
        return False
    return time.time() - time.mktime(time.strptime(rows[-1][0], "%Y-%m-%dT%H:%M:%S")) < PAUSE


def call(voice: str, text: str, system: str) -> str:
    """One call to Haiku, written in the ledger with what it really used. "" when it failed."""
    os.environ["GHM_CHORUS"] = "off"                    # whatever this call starts wakes no voice of its own
    got = kit.ask(text, system, timeout=90, more=("--output-format", "json", "--effort", "low"))
    said, used, cost = got or "", {}, 0
    try:
        whole = json.loads(said)
        said, used, cost = "" if whole.get("is_error") else str(whole.get("result") or ""), whole.get("usage") or {}, whole.get("total_cost_usd") or 0
    except (ValueError, AttributeError):
        pass
    read = sum(used.get(k) or 0 for k in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"))
    row = (time.strftime("%Y-%m-%dT%H:%M:%S"), voice, read, used.get("output_tokens") or 0, f"{cost:.6f}", "ok" if said else "failed")
    note("\t".join(map(str, row)) + "\n")
    return said.strip()


def note(row: str) -> None:
    """Add a row to the ledger, one writer at a time: on Windows two that append at once lose a row (27 calls left 26,
    2026-12-31). A turn is a folder only one can make; one older than 5 s was left by a process that died."""
    store().mkdir(parents=True, exist_ok=True)
    turn, end = store() / "haiku-calls.turn", time.monotonic() + 10
    mine = False
    while not mine and time.monotonic() < end:
        try:
            turn.mkdir()
            mine = True
        except OSError:                                  # taken; Windows says "denied" while one is being removed
            try:
                if time.time() - turn.stat().st_mtime > 5:
                    turn.rmdir()
            except OSError:
                pass
            time.sleep(0.01)
    try:
        with open(store() / "haiku-calls.tsv", "a", encoding="utf-8") as ledger:
            ledger.write(row)
    finally:
        if mine:
            turn.rmdir()


def left(said: str) -> str:
    """What an `ends` answer marks as not mentioned or put off. Haiku marks every ask, done ones too: asked only for the
    missing ones, it listed finished work as missing in 3 of 6 cases (a real run, 2026-12-31)."""
    return "; ".join(re.findall(r"^\W*(?:OPEN|LATER)\W+(\w.*?)\s*$", said, re.M))


def shorten(said: str, room: int) -> str:
    """`said` in at most `room` characters, cut at the strongest stop that fits (a line, a sentence, a clause, a word)
    and saying how much was left out. A stop in the first tenth would keep next to nothing and does not count."""
    if len(said) <= room:
        return said
    head = said[:room - 24]
    for stop in ("\n", ". ", "! ", "? ", "\u3002", "; ", ", ", " "):
        if (at := head.rfind(stop)) >= room // 10:
            head = head[:at + len(stop.rstrip())].rstrip(";,")
            break
    return f"{head} (+{len(said) - len(head)} characters)"


# ---------------------------------------------------------------- which voice wakes (fixed words, no call)

def wakes(words: str, answered: bool) -> str:
    """The voice a prompt wakes, or "". `answered`: there is a reply to correct. A long message is a task, not a remark."""
    if not 3 <= len(words.split()) <= 90:
        return ""
    return "lesson" if answered and CORRECTION.search(words) else "hint" if TROUBLE.search(words) else ""


def several(words: str) -> bool:
    """Two asks or more: list lines, sentences and what `and then` or `also` joins, of three words or more each."""
    parts = re.split(r"[.?!;](?=\s|$)|\n|,? and (?:then|also)\b|\balso\b", words)
    return 40 <= len(words) <= 6000 and sum(len(part.split()) >= 3 for part in parts) >= 2


# ---------------------------------------------------------------- a voice at work, in a process of its own

def loadout() -> Path | None:
    """GithubMaster's loadout/ on this computer, or None: the hint needs its list of pieces."""
    pointer = store() / "home.txt"
    spots = [os.environ.get("GHM_HOME") or "", pointer.read_text(encoding="utf-8").strip() if pointer.is_file() else "",
             str(store() / "home"), *map(str, HERE.parents)]
    return next((Path(s) / "loadout" for s in spots if s and (Path(s) / "loadout" / "hearGHM.py").is_file()), None)


def hint(words: str, top: Path, given: list) -> str:
    """The first piece Haiku picks that is not here yet and was not named before, with the line that installs it."""
    tools = loadout()
    if not tools:
        return ""
    sys.path.insert(0, str(tools))
    import hearGHM
    here = {p.name for p in (top / ".claude" / "hooks").glob("*.py")}
    for pick in hearGHM.by_meaning(words, lambda text: call("hint", text, hearGHM.JUDGE)) or []:
        own = {p.name for p in (tools / pick["path"]).glob("*.py")} - {"install.py"} if pick["kind"] == "piece" else set()
        if pick["name"] not in given and not own & here:
            does = f"to install: {hearGHM.installs(pick, top)}" if pick["kind"] == "piece" else "a command to type"
            return f"{pick['name']}: {pick['says']} ({does})"
    return ""


def work(job: Path) -> None:
    """Ask, and leave the answer beside the job as a .say file for the next hook that runs. The job goes last."""
    task = json.loads(job.read_text(encoding="utf-8"))
    try:
        voice, said = answered(task)
        if said and not re.match(r"\W*none\b", said, re.I):
            ready = job.with_suffix(".tmp")
            ready.write_text(json.dumps({"voice": voice, "said": shorten(said, 900)}), encoding="utf-8")
            ready.replace(job.with_suffix(".say"))
    finally:
        job.unlink(missing_ok=True)


def answered(task: dict) -> tuple:
    """(the voice that speaks, what it says): a lesson given a second time is passed on to the hint."""
    voice, top = task["voice"], Path(task["top"])
    if voice == "hint":
        return voice, hint(task["words"], top, task["hinted"])
    said = call(voice, task["text"], ASKS[voice])
    if voice == "ends":
        return voice, left(said)
    again = re.match(r"AGAIN\D{0,3}(\d+)", said) if voice == "lesson" else None
    if not again:                                        # Haiku sometimes numbers the new rule like those on the list
        return voice, re.sub(r"^\d+[.):]?\s+", "", said) if voice == "lesson" else said
    old = task["lessons"][int(again[1]) - 1] if 0 < int(again[1]) <= len(task["lessons"]) else ""
    return "hint", hint(f"{task['words']} (said before: {old})", top, task["hinted"]) if old and not resting() else ""


def send(voice: str, top: Path, sid: str, **task) -> None:
    """Start a voice on its own and come straight back."""
    if resting():
        return
    job = kit.own_home(top) / FOLDER / f"{sid}.{voice}.{time.time_ns()}.job"
    job.parent.mkdir(exist_ok=True)
    job.write_text(json.dumps({"voice": voice, "top": str(top), **task}), encoding="utf-8")
    apart = {"creationflags": 0x08000000 | 0x00000200} if os.name == "nt" else {"start_new_session": True}   # no window, its own group
    subprocess.Popen([sys.executable, "-S", "-B", str(Path(__file__).resolve()), "--voice", str(job)], cwd=str(top),
                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **apart)


# ---------------------------------------------------------------- the page, and what is told from it

def heard_back(top: Path, sid: str, page: dict, kept: dict) -> str:
    """What the voices of this session have answered since the last look, noted on the page and told once."""
    out = []
    for file in sorted((kit.own_home(top) / FOLDER).glob(f"{sid}.*.say")):
        got = json.loads(file.read_text(encoding="utf-8"))
        file.unlink()
        voice, said = got["voice"], got["said"]
        if voice == "lesson":
            kept["lessons"] = (kept["lessons"] + [said])[-30:]
        if voice == "hint":
            kept["hinted"] = (kept["hinted"] + [said.split(":")[0]])[-60:]
        if voice != "thread":
            page["notes"] = (page["notes"] + [f"{voice}: {said}"])[-10:]
        out.append(f"[chorus {voice}] {SAID[voice]}. Haiku's guess, not the person's words:\n{said}")
    return "\n".join(out)


def as_text(page: dict) -> str:
    return "\n".join([f"Asked: {t['ask'][:400]}\nReply ended: {t.get('did', '(no reply)')[-500:]}" for t in page["turns"]]
                     + [f"Noted, {note}" for note in page["notes"]])


def earlier(top: Path, sid: str, quiet: int = AWAY) -> str:
    """The page of the last session here that did some work and has been quiet for so many seconds, as text; "" when there
    is none. Pages older than a month are cleared away."""
    pages = []
    for file in (kit.own_home(top) / FOLDER).glob("*.page.json"):
        age = time.time() - file.stat().st_mtime
        if age > 30 * 86400:
            file.unlink()
        elif age >= quiet and file.name != f"{sid}.page.json":
            pages.append((age, file.name))
    for _, name in sorted(pages)[:1]:
        page = kit.load(top, f"{FOLDER}/{name}")
        if len(page.get("turns", [])) >= 3 and not page.get("told"):
            kit.save(top, f"{FOLDER}/{name}", {**page, "told": True})
            return as_text(page)
    return ""


def reply(ev: dict) -> dict | None:
    if ev.get("agent_id") or os.environ.get("GHM_CHORUS") == "off":
        return None
    top, event = kit.root(ev), ev.get("hook_event_name")
    sid = re.sub(r"[^\w-]", "", str(ev.get("session_id") or ""))[:60] or "none"
    name, shared = f"{FOLDER}/{sid}.page.json", f"{FOLDER}/kept.json"
    page = {"turns": [], "notes": [], "fails": {}, **kit.load(top, name)}
    kept = {"lessons": [], "hinted": [], **kit.load(top, shared)}
    before, told = json.dumps([page, kept]), ""
    if event == "SessionStart":
        source = ev.get("source")                       # /clear: the page of a moment ago; a compaction: this session's own
        if not resting() and (text := (as_text(page) if len(page["turns"]) >= 3 else "") if source == "compact"
                              else earlier(top, sid, 0 if source == "clear" else AWAY)):
            send("thread", top, sid, text=text)
    elif event == "UserPromptSubmit" and (words := kit.asked(ev).strip()):
        told = heard_back(top, sid, page, kept)
        did = page["turns"][-1].get("did", "") if page["turns"] else ""
        voice = wakes(words, bool(did))
        rules = "\n".join(f"{at}. {rule}" for at, rule in enumerate(kept["lessons"], 1)) or "(none)"
        if voice:
            send(voice, top, sid, words=words, hinted=kept["hinted"], lessons=kept["lessons"],
                 text=f"Earlier rules:\n{rules}\n\nThe reply ended:\n{did[-1500:]}\n\nThe person answers:\n{words}")
        page["turns"] = (page["turns"] + [{"ask": kit.prompt(ev).strip()[:6000]}])[-TURNS:]
        page["fails"] = {}
    elif event == "PostToolUseFailure" and not ev.get("is_interrupt"):
        told = heard_back(top, sid, page, kept)
        line = str((ev.get("tool_input") or {}).get("command") or "")
        key = " ".join(line.split()[:2])
        tries = page["fails"].setdefault(key, [])
        tries.append(f"$ {line[:400]}\n{str(ev.get('error') or '')[-900:]}")
        if key and len(tries) in (2, 4):
            send("spark", top, sid, text="\n\n".join(tries))
    elif event == "Stop" and page["turns"] and not ev.get("stop_hook_active"):
        turn, did = page["turns"][-1], str(ev.get("last_assistant_message") or "").strip()
        if did and "did" not in turn and several(turn["ask"]) and not did.endswith("?"):
            send("ends", top, sid, text=f"The message:\n{turn['ask']}\n\nThe reply (its end):\n{did[-6000:]}")
        turn["ask"], turn["did"] = turn["ask"][:600], did[-1500:]
    if json.dumps([page, kept]) != before:
        kit.save(top, name, page)
        if kept["lessons"] or kept["hinted"]:
            kit.save(top, shared, kept)
    return kit.context(event, told) if told else None


def tried() -> int:
    """Every case of cases.json put to Haiku for real, four at a time: whether the answer holds what it must, and the bill."""
    from concurrent.futures import ThreadPoolExecutor
    cases, tools = json.loads((HERE / "cases.json").read_text(encoding="utf-8")), loadout()
    if not shutil.which("claude"):
        print("REFUSED: no `claude` on this computer to ask Haiku with")
        return 1
    print(f"asking Haiku {len(cases)} times, about one cent in all ...", flush=True)
    if tools:
        sys.path.insert(0, str(tools))
        import hearGHM
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    count = len(calls_today())

    def one(case: dict) -> tuple:
        began, voice = time.monotonic(), case["voice"]
        said = call("try", hearGHM.put(case["text"]), hearGHM.JUDGE) if voice == "hint" and tools else call("try", case["text"], ASKS.get(voice, KEPT))
        return case, left(said) or "NONE" if said and voice == "ends" else said, time.monotonic() - began

    done = [one(cases[0])]                               # one alone first: signed out, the rest would only fail too
    if not done[0][1]:
        print(f"REFUSED: Haiku did not answer: {kit.ask.why or 'claude gave an empty answer'}")
        return 1
    with ThreadPoolExecutor(4) as pool:
        done += pool.map(one, cases[1:])
    right = 0
    for case, said, took in done:
        good = bool(said) and re.search(case["want"], said, re.I | re.S) is not None and not re.search(case.get("not", r"(?!)"), said, re.I)
        right += good
        print(f"{'ok  ' if good else 'MISS'} {case['voice']:7}{took:5.1f} s  {case['about']}: {' / '.join(said.split(chr(10)))[:300] or '(no answer)'}")
    rows = calls_today()[count:]
    paid, slow = sum(float(row[4]) for row in rows), sorted(took for _, _, took in done)
    print(f"HAIKU {right} of {len(cases)} as meant; ${paid:.4f} in all, ${paid / len(cases):.5f} a call, {slow[len(slow) // 2]:.1f} s in the middle")
    return 0


def selftest() -> int:
    import tempfile
    top, data, bad, waited = kit.sandbox(), tempfile.mkdtemp(prefix="chorus-"), [], ("GHM_DATA", "GHM_ASK_STUB", "GHM_CHORUS", "GHM_HOME")
    before = {name: os.environ.pop(name, None) for name in waited}

    def fire(name: str, sid: str = "one", **more) -> str:
        got = reply({"hook_event_name": name, "cwd": str(top), "session_id": sid, **more})
        return got["hookSpecificOutput"]["additionalContext"] if got else ""

    def turn(ask: str, did: str, sid: str = "one", stub: str = "NONE") -> str:
        """One prompt and its reply, with every voice it wakes answering `stub`, and time for them to finish."""
        os.environ["GHM_ASK_STUB"] = stub
        told = fire("UserPromptSubmit", sid, prompt=ask)
        fire("Stop", sid, last_assistant_message=did)
        settle()
        return told

    def settle() -> None:
        for _ in range(1200):
            if not [p for p in (top / ".git" / FOLDER).glob("*") if p.suffix == ".job"]:
                return
            time.sleep(0.025)

    try:
        os.environ["GHM_DATA"] = data
        turn("add a page for the prices", "Added prices.html.")
        bad += ["ordinary work called Haiku"] * bool(calls_today())
        turn("no, I said the prices go on the front page", "Moved.", stub="Prices belong on the front page.")
        told = turn("now make the title bigger", "Bigger.")
        bad += [f"the lesson was not told: {told!r}"] * ("[chorus lesson]" not in told or "front page" not in told)
        bad += ["a lesson was told twice"] * bool(turn("and the footer smaller please", "Smaller."))
        turn("Fix the menu on the phone. Then write the help page for it. Also check that every link works.", "The menu is fixed.", stub="DONE: the menu\nOPEN: the help page\nLATER: the links")
        told = turn("thank you", "Welcome.")
        bad += [f"the loose ends were not told: {told!r}"] * ("[chorus ends]" not in told or "the help page; the links" not in told or "the menu" in told)
        os.environ["GHM_ASK_STUB"] = "The port is taken: look who listens on it."
        told = ""
        for at in range(3):
            told += fire("PostToolUseFailure", tool_input={"command": f"npm test -- {at}"}, error="exit 1")
        settle()
        told += turn("go on", "ok")
        bad += [f"no fresh eyes on a command that keeps failing: {told!r}"] * ("[chorus spark]" not in told)
        turn("no, I said the front page", "Sorry.", stub="AGAIN 1")
        bad += ["a lesson given twice was told as a lesson"] * ("[chorus lesson]" in turn("go on then", "ok"))
        file = top / ".git" / FOLDER / "one.page.json"
        bad += ["a session still at work was taken for an earlier one"] * bool(earlier(top, "two"))
        os.utime(file, (time.time() - 7200,) * 2)
        os.environ["GHM_ASK_STUB"] = "Was: the menu.\nNext: the help page."
        fire("SessionStart", "two", source="startup")
        settle()
        told = turn("hello again my friend", "Hello.", "two")
        bad += [f"the thread was not picked up: {told!r}"] * ("[chorus thread]" not in told or "Next: the help page" not in told)
        os.environ["GHM_ASK_STUB"] = "Was: compacted.\nNext: go on."
        for ask in ("make a list", "sort the list", "print the list"):
            turn(ask, "Done.", "long", stub="NONE")
        os.environ["GHM_ASK_STUB"] = "Was: compacted.\nNext: go on."
        fire("SessionStart", "long", source="compact")
        settle()
        told = turn("and what now then", "ok", "long")
        bad += [f"a compacted session lost its thread: {told!r}"] * ("Was: compacted" not in told)
        bad += ["an earlier session was told of twice"] * bool(earlier(top, "three"))
        cases = json.loads((HERE / "cases.json").read_text(encoding="utf-8")) if (HERE / "cases.json").is_file() else []
        bad += [f"cases.json: {case['about']} is for no voice, or its rule takes an empty answer" for case in cases
                if case["voice"] not in SAID or re.search(case["want"], "", re.I | re.S)]
        long = "the help page is not written; " * 40
        got = shorten(long, 900)
        bad += [f"a long answer was cut inside an item: {got[-60:]!r}"] * (len(got) > 900 or not re.search(r"written \(\+\d+ characters\)$", got))
        bad += ["a short answer was changed"] * (shorten("two. lines", 900) != "two. lines")
        bad += ["a sentence end is the strongest stop"] * (not shorten("It is done. " + "and, " * 40, 80).startswith("It is done. (+"))
        bad += ["the voices wrote nothing in the ledger"] * (len(calls_today()) < 4)
        if tools := loadout():
            sys.path.insert(0, str(tools))
            import hearGHM
            pick = next(name for name, entry in hearGHM.choices("you keep deleting my files").items() if entry["kind"] == "piece")
            turn("you keep deleting my files", "Sorry.", "four", stub=pick)
            told = turn("carry on please", "ok", "four")
            bad += [f"the hint was not told: {told!r}"] * (f"{pick}: " not in told or "to install" not in told)
            os.environ["GHM_ASK_STUB"] = pick
            bad += ["a piece was offered twice"] * bool(hint("you keep deleting my files", top, [pick]))
            os.environ.pop("GHM_CHORUS", None)
        from concurrent.futures import ThreadPoolExecutor
        had = len(calls_today())
        with ThreadPoolExecutor(8) as pool:
            list(pool.map(lambda n: note(time.strftime("%Y-%m-%dT%H:%M:%S") + f"\ttry\t{n}\t1\t0\tok\n"), range(80)))
        bad += [f"80 rows written at once left {len(calls_today()) - had}"] * (len(calls_today()) - had != 80)
        ledger, off = Path(data) / "haiku-calls.tsv", Path(data) / "haiku-off"
        stamp = lambda ago: time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(time.time() - ago))  # noqa: E731
        for name, row, rests in (("after two failures", f"{stamp(0)}\thint\t0\t0\t0\tfailed\n" * 2, True),
                                 ("long after two failures", f"{stamp(PAUSE + 60)}\thint\t0\t0\t0\tfailed\n" * 2, False),
                                 ("after a thousand calls", f"{stamp(0)}\thint\t9\t9\t1\tok\n" * 1000, False)):
            ledger.write_text(row, encoding="utf-8")
            bad += [f"{name}: resting is {resting()}"] * (resting() != rests)
        off.write_text("off", encoding="utf-8")
        bad += ["a voice would call when switched off"] * (not resting())
        off.unlink()
        for words, answered, voice in (("no, that's wrong", True, "lesson"), ("no problem, go on", True, ""),
                                       ("actually I wanted tabs", True, "lesson"), ("actually, I meant the other file", True, "lesson"),
                                       ("actually that works, go on", True, ""), ("no, that's wrong", False, ""),
                                       ("you keep forgetting what I told the last session", False, "hint"), ("fix the login bug in auth.py", True, ""),
                                       ("why does the build fail on CI but not locally", True, "")):
            bad += [f"{words!r} woke {wakes(words, answered)!r}, not {voice!r}"] * (wakes(words, answered) != voice)
    finally:
        for name, value in before.items():
            os.environ.pop(name, None) if value is None else os.environ.update({name: value})
        shutil.rmtree(top, ignore_errors=True)
        shutil.rmtree(data, ignore_errors=True)
    return kit.report("chorus.five", bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    if sys.argv[1:2] == ["--try"]:
        sys.exit(tried())
    if sys.argv[1:2] == ["--voice"]:
        work(Path(sys.argv[2]))
    elif sys.argv[1:2] == ["--gate"]:
        for said in sys.stdin.read().splitlines():
            print(wakes(said, True) or "-", "ends" if several(said) else "-", said, sep="\t")
    else:
        kit.run(reply)
