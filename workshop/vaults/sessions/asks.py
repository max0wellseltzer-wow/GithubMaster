"""Waits-on-Max as a short menu, and Max's one reply line carried back into the vault.

Run from the GithubMaster folder:
  python -B workshop/vaults/sessions/asks.py menu [-n 7] [--from 1]
  python -B workshop/vaults/sessions/asks.py answer "<the line Max typed>" --transcript PATH [--session ID]
  python -B workshop/vaults/sessions/asks.py deck push [-n 7] [--from 1]
  python -B workshop/vaults/sessions/asks.py deck pull
  python -B workshop/vaults/sessions/asks.py --selftest

menu    prints -n [max] bullets of the cards, from place --from of the list, as a decision menu (the shape
        brain's decision-menu lint accepts), made by code: no model writes or shortens anything. One menu holds 99
        items at most; --from reaches the rest, so every waiting bullet is in some menu. Each item says what Max
        does, NOW or LATER, the default, and its kind. "anywhere": any session can act on the answer. "origin
        session only": the act needs things only the asking session's machine holds, so the item prints that
        session's link instead.
answer  takes the line only when it is a whole message that the transcript named marks as sent by the user
        (origin: human). A line found only in a tool result, a skill body or a machine-made prompt is refused. So
        is a call with no transcript, and so is a transcript with no origin marks at all (an older format): there
        a typed message cannot be told from a machine-made prompt, and a check that cannot run is not a pass. The
        app's own canned messages (its "please continue" line) carry the human mark too; they do not start with
        a menu name, so they file nothing.
        This stops accidents and pasted-in text. It does not stop forgery: a session can write its own transcript.
        Accepted answers are added to ANSWERS.tsv; collect.py then moves the bullets. No card is edited.
deck push  makes one ask in Deck (Max's control screens, desktop and phone) for each bullet `menu` would show with
        the same -n and --from. The ask starts with "[vault KEY] ", then holds the whole bullet (cut at a word only
        when it does not fit in the 400 letters Deck keeps), offers the bullet's own reply words and then later,
        done, forget (only those three for an origin-session-only bullet), and falls to `later` after 7 days.
        A bullet with an open ask is not asked twice; one Max answered `later` is not asked again for 7 days.
        While Deck holds a press by Max that pull has not filed, push asks nothing and says to pull first: each
        new ask takes a place in Deck's log of 100 cards, and pull needs the reply card that log holds.
deck pull  reads Deck's asks and files an answer in ANSWERS.tsv only when Deck's own card log shows a person
        pressed it: a reply card for that ask that went through, was not undone, and is by `max`, which Deck
        writes for a person and never for a session. The ask must be the one push makes for that bullet, letter
        for letter and button for button, and the answer one of its buttons. An ask that only ran out of time
        files nothing. A reply undone in Deck after it was filed here is taken back with an `undo` row when this
        Deck's log holds the undone card of the filed moment. Run twice, pull adds nothing new.
        That is as strong as Deck's rule that a session may not reply, and no stronger.
        Deck is looked for as: the command in GHM_DECK, else `deck` on PATH, else `python -m deck` in the checkout
        DECK_SRC names or a deck folder beside this repo. Not found: one line, exit 0, nothing written. A Deck
        call that fails, runs over 60 seconds or prints something else, a file of the vault that cannot be read
        (a card, ANSWERS.tsv), or an ANSWERS.tsv that cannot be written: one line, exit 2, nothing written.

The reply line:   ask-3fa2c1: 1 remove archived; 2 01 yes; 3 later
  ask-3fa2c1  names the menu (6 hex made from the bullets it shows). No bullet holds such a word, so a line
              without it ("01 yes") is never read as a reply. A line for a menu that has since changed is refused.
              Capital letters in the name are read as small ones: a phone keyboard starts a message with one.
  N words     pieces end at ";" or at a new line, never at a comma. N is the menu number with no leading zero;
              every word after it is the answer, so "2 01 yes" answers item 2 with "01 yes". A reply where a comma,
              a menu number and a word follow an answer ("1 yes, 3 later") is refused whole. Items left out stay.
  later       ask me again: the bullet keeps waiting at the back of the list for 7 days, then returns to its place.
  done / forget I did it / forget the bullet (nothing it names is done). Anything else is passed on as the answer.
              One full stop or exclamation mark right after later, done, forget or undo is not part of the word.
  ask-3fa2c1: undo   takes back every answer that the reply to that menu filed; those bullets wait again.
"""
import datetime
import contextlib
import hashlib
import importlib.util
import io
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import collect  # noqa: E402  (the cards, PR states, answers and the origin-only rule all come from collect.py)
from collect import load, parse, pr_refs, pr_states  # noqa: E402

LINT_AT = ("skill-library", "decision-menu", "menu_lint.py")
OWNER = "max0wellseltzer-wow"                    # the GitHub account both repos sit under (as in SWEEP.md)
TSV_HEAD = ("# key\tanswer\tby\tat\tvia\tmenu\t(rows added by asks.py answer; for one key the latest `at` wins; "
            "the answer `undo` takes the one before it back)\n")
FIXED = ("later", "done", "forget")
UNDO = "undo"                                    # `ask-xxxxxx: undo` takes a whole reply back
LATER_DAYS = 7                                   # a `later` answer keeps its bullet at the back this many days
QUOTES = "\"'\u201c\u201d"
SAYS = re.compile(r"\b(?:reply|say|type|answer|tell (?:it|the session))\b[^`\"'\u201c.;]{0,30}", re.I)
WORD = re.compile(r"`([^`]+)`|\"([^\"]+)\"|\u201c([^\u201d]+)\u201d|(?<![A-Za-z0-9])'([^']+)'")
MORE = re.compile(r"\s*,?\s*(?:or|and)\s+(?:(?:say|type|reply)\s+)?", re.I)
NAMED = re.compile(r"\s+to\s+(?=[`\"\u201c'])")       # tell the session "its name" to "the answer": skip the name
STEP2 = re.compile(r"(?:after|once|when|then)\b[^,:.;(]*", re.I)
ENDS = re.compile(r"[.!?](?=\s|$)")              # what the lint counts as the end of a sentence
REPLY = re.compile(r"(ask-[0-9a-f]{6}):\s*(\S.*)", re.S | re.I)
PIECE = re.compile(r"([1-9]\d?)\s+(\S.*)")
NEXT_ITEM = re.compile(r",\s*([1-9]\d?)\s+\S")   # inside one answer: a comma used where ";" was meant
STAMP = re.compile(r"\d{4}-\d\d-\d\dT[\d:.]+(?:Z|[+-]\d\d:\d\d)?")
SESSION_ID = re.compile(r"[\w.-]{1,80}")
CUT_NOTE = " (cut; the rest is in the card)"
# ---- Deck (github.com/max0wellseltzer-wow/deck): the shapes read here are cited where the selftest's stand-in copies them
DECK_TAG = re.compile(r"\[vault (\S+)\] ")       # a Deck ask made here starts with this; it carries the bullet's key
DECK_ID = re.compile(r"(A\d+): asked")           # the line `deck ask-max` prints for a new ask
DECK_TIME = re.compile(r"(\d{4}-\d\d-\d\d) (\d\d:\d\d:\d\d)")    # Deck's stamps are UTC, a space between day and time
DECK_WAIT = 60                                   # seconds one Deck call may take
ASK_MOST = 400                                   # Deck keeps this many letters of an ask
DECK_CARDS = "1000"                              # `deck cards N`: more than Deck keeps (its newest 100), so all of them
ASK_KEYS = {"id": str, "status": str, "text": str, "options": list}                 # what is read of `deck asks --json`
CARD_KEYS = {"id": str, "t": str, "verb": str, "params": dict, "by": str, "ok": bool}   # and of `deck cards N --json`
NO_DECK = ("Deck was not found on this machine (no GHM_DECK, no `deck` on PATH, no checkout at DECK_SRC or beside this "
           "repo): nothing was sent, read or written. Set GHM_DECK to the command that runs Deck, or DECK_SRC to a Deck "
           "checkout.")


def squash(text):
    """One line, single spaces, no quotes around it: how a typed message and the line given are compared."""
    return " ".join(str(text).split()).strip(QUOTES).strip()


def short_title(text):
    """A bullet's words as a heading of at most 60 letters."""
    title = re.sub(r"[`*#]", "", text)
    return (title[:60].rsplit(" ", 1)[0] if len(title) > 60 else title).rstrip(" .,;:(")


def reply_words(text):
    """The answers a bullet itself offers: quoted words right after reply / say / type, and those joined by 'or'."""
    out = []
    for m in SAYS.finditer(text):
        pos = m.end()
        while (w := WORD.match(text, pos)):
            pos = w.end()
            skip = NAMED.match(text, pos)
            if skip:
                pos = skip.end()
                continue
            word = " ".join(next(g for g in w.groups() if g).split())
            if word not in out and word.lower() not in FIXED + (UNDO,) and len(word) <= 60 and not re.search(r"[;\t`]", word):
                out.append(word)
            more = MORE.match(text, pos)
            if not more:
                break
            pos = more.end()
    return out


def put_off(answer, today):
    """True while a `later` answer keeps its bullet at the back: until LATER_DAYS days after the date of the answer."""
    if not answer or answer["answer"].strip().lower() != "later":
        return False
    try:
        return today < datetime.date.fromisoformat(answer["at"][:10]) + datetime.timedelta(days=LATER_DAYS)
    except ValueError:
        return False                                 # no date that can be read: ask again now


def waiting(here=HERE, today=None):
    """Every bullet that waits on Max, in menu order: those that name their own reply words, then newest card
    first. A bullet Max answered `later` is at the back for LATER_DAYS days, so the menu moves on; then it is
    back in its place. `menu --from` reaches the back, so no bullet is out of every menu."""
    return vault(here, today)[0]


def vault(here=HERE, today=None):
    """-> (the waiting bullets in menu order, the answers in ANSWERS.tsv that match no bullet now).
    today: a date (UTC today when not given); the selftest gives one so the order does not hang on the clock."""
    today = today or datetime.datetime.now(datetime.timezone.utc).date()
    said, meta = collect.answers(here), collect.session_meta(here) or {}
    cards = load(here / "cards")
    rows = [r for r in collect.undone(cards, pr_states(here), said, meta) if r["group"] == "max"]
    for i, r in enumerate(rows):
        r.update(words=reply_words(r["text"]), order=i, unpushed=meta.get(r["card"]["id"], [""] * 4)[3] == "true",
                 off=put_off(r["answer"], today))
    rows.sort(key=lambda r: (r["off"], not r["words"], r["order"]))
    return rows, collect.lost_answers(cards, said)


def menu_code(keys):
    return "ask-" + hashlib.sha1("\n".join(keys).encode("utf-8")).hexdigest()[:6]


def find_menu(keys, code):
    """-> every (first place counted from 0, how many items) of the list whose menu carries this name. One is the
    rule. None: the list changed. Two: the 6 letters clash, which the caller refuses and does not guess."""
    return [(s, n) for s in range(len(keys)) for n in range(1, min(99, len(keys) - s) + 1)
            if menu_code(keys[s:s + n]) == code]


def brain_lint(here=HERE):
    """brain's menu_lint module, loaded by path (BRAIN_HOME, else a brain folder beside GithubMaster), or None.
    here: the folder this file is in, inside GithubMaster (the selftest gives a made-up one)."""
    for home in (os.environ.get("BRAIN_HOME"), here.parents[3] / "brain"):
        f = Path(home).joinpath(*LINT_AT) if home else None
        if f and f.is_file():
            spec = importlib.util.spec_from_file_location("brain_menu_lint", f)
            mod = importlib.util.module_from_spec(spec)
            keep, sys.dont_write_bytecode = sys.dont_write_bytecode, True       # leave no __pycache__ in brain
            try:
                spec.loader.exec_module(mod)
            finally:
                sys.dont_write_bytecode = keep
            return mod
    return None


def cut(text, most=300):
    """A bullet as the menu's Meaning line: at most `most` letters and two sentences (more fails the lint)."""
    text, note = " ".join(text.split()), ""
    if len(text) > most:
        text, note = text[:most].rsplit(" ", 1)[0], CUT_NOTE
    ends = [m.end() for m in ENDS.finditer(text)]
    if len(ends) > 2:
        text, note = text[:ends[1]], CUT_NOTE
    return text + note


def live_state(repo, num):
    """A PR's state as GitHub gives it now, in PR-STATE.tsv's words; "" when GitHub does not answer (no gh, no network)."""
    try:
        from hookkit import gh
        pr = json.loads(gh(["api", f"repos/{OWNER}/{repo}/pulls/{num}"]) or "{}")
    except (ImportError, ValueError):
        return ""
    return "merged" if pr.get("merged_at") else "open-draft" if pr.get("draft") and pr.get("state") == "open" else pr.get("state") or ""


def dated_states(here, shown, look):
    """{(repo, number): "its state (when that was seen)"} for the PRs the shown bullets name: asked now through
    `look`, else PR-STATE.tsv's word with the day it was fetched. The first ask without an answer ends the asking."""
    saved, out = pr_states(here), {}
    day = re.search(r"fetched (\d{4}-\d\d-\d\d)", (here / "PR-STATE.tsv").read_text(encoding="utf-8")) if saved else None
    for ref in dict.fromkeys(ref for r in shown for ref in pr_refs(r["text"]) if ref in saved and not r["held"]):
        now = look(*ref) if look else ""
        look = look if now else None
        out[ref] = f"{now} (checked now)" if now else f"{saved[ref]} (saved copy{f' of {day.group(1)}' if day else ''}, not looked up now)"
    return out


def menu_item(i, r, states):
    """One waiting bullet -> its block of menu lines."""
    c, text, words = r["card"], r["text"], r["words"]
    link = collect.SESSION_URL + c["id"] if c["id"] else "no session id on its card, find it by title"
    if r["held"]:
        do = (f"open the session that asked: {link} (Claude app or a browser). Type your answer there"
              + (f", for example `{words[0]}`" if words else "") + f". A new session cannot do it: the bullet says "
              f"\"{r['held']}\"" + ("" if collect.HELD.search(text) else " and its session reports unpushed work")
              + ", so the act needs what only that session's machine holds.")
        kind = "origin session only"
    else:
        do = "reply in this chat: " + (" or ".join(f"`{i} {w}`" for w in words) if words
                                       else f"`{i}` and then your decision in your own words") + "."
        for repo, num in pr_refs(text):
            if (repo, num) in states:
                do += f" {repo}#{num} is {states[(repo, num)]}: https://github.com/{OWNER}/{repo}/pull/{num}"
        if collect.MAX_PC.search(text):
            do += f" The bullet names your PC: that part is yours to do there, then `{i} done`."
        kind = "anywhere (any session can act on your answer)"
        if r["unpushed"]:
            kind = f"anywhere, but its session reports unpushed work; if the act needs those files, answer there: {link}"
    step = STEP2.match(text)
    when = "NOW"
    if step:
        when = f"LATER (the bullet starts \"{step.group(0).strip()}\": it follows another step; `{i} later` until then)"
    return [f"## {i}. {short_title(text)}", f"- Meaning: {cut(text)}", f"- You do: {do}", f"- When: {when}",
            f"- Default: `{i} later` (it keeps waiting, at the back of the list; asked again after {LATER_DAYS} days).",
            f"- Kind: {kind}",
            f"- From: {c['title']}, {c['dates'].split(' to ')[0]} (cards/{c['file']})", ""]


def menu_rows(rows, n, start):
    """The waiting bullets one menu shows -> (the place of the first counted from 0, those bullets, or the line that
    says why there are none). n: 1 to 99, where the reply grammar and the lint stop."""
    first = max(1, start) - 1
    shown = rows[first:first + min(max(1, n), 99)]
    return first, shown, "" if shown else (f"No item at place {start}: {len(rows)} wait on Max." if rows
                                           else "Nothing waits on Max in the session cards.")


def ask_menu(here=HERE, n=7, start=1, today=None, lint_here=HERE, look=None):
    """-> (menu text, the lint verdict or None when no brain checkout is found). start: the place in the list of
    the first item shown, counted from 1; the items are numbered from 1 in every menu. lint_here: the folder
    brain_lint starts from; it is this file's own, whichever vault `here` names (the selftest gives a made-up one).
    look: (repo, number) -> a PR's state now (live_state); without one the menu dates the saved state."""
    rows, lost = vault(here, today)
    first, shown, none = menu_rows(rows, n, start)
    if none:
        return none, None
    states = dated_states(here, shown, look)
    head = [f"# Waits on Max: {len(shown)} of {len(rows)} shown"
            + (f" (places {first + 1} to {first + len(shown)} of the list; answer with the numbers printed here)" if first else ""),
            f"Each item also takes `N later` (ask me again in {LATER_DAYS} days), `N done` (you did it) or `N forget` "
            "(forget the item; nothing it names is done). Leave an item out and nothing changes for it.",
            "An answer that holds discard, delete, remove or drop is re-confirmed with you by the session that acts.",
            "Session: give Max's line, as he typed it, to `asks.py answer \"<line>\" --transcript <this session's transcript>`.", ""]
    body = [ln for i, r in enumerate(shown, 1) for ln in menu_item(i, r, states)]
    after, off = first + len(shown), sum(r["off"] for r in rows)
    if len(rows) > len(shown):
        body.append(f"Not shown: {len(rows) - len(shown)} more wait on Max (" + (
            f"next: `asks.py menu --from {after + 1}`; a menu holds 99 at most)." if after < len(rows)
            else "these are the last in the list)."))
    if off:
        body.append(f"{off} bullets you answered `later` in the last {LATER_DAYS} days are at the back, from place {len(rows) - off + 1}; "
                    f"each returns to its place {LATER_DAYS} days after its answer.")
    if lost:
        body.append(f"{len(lost)} answers match no bullet now (the card changed); they are listed at the end of UNDONE.md.")
    unread = collect.answer_rows(here)[1]
    if unread:
        body.append(f"{len(unread)} rows in ANSWERS.tsv cannot be read (fewer than 5 fields); they are listed at the end of UNDONE.md.")
    code = menu_code([r["key"] for r in shown])
    body += ["", f'Reply now: "{code}: ' + "; ".join(f"{i} later" for i in range(1, len(shown) + 1)) + '"']
    lint, note, verdict = brain_lint(lint_here), "menu_lint skipped: no brain checkout found (set BRAIN_HOME).", None
    if lint:
        res = lint.lint("\n".join(head + body))
        verdict = res["verdict"]
        bad = [f"item {it['n']} {' '.join(it['problems'])}" for it in res["items"] if it["problems"]] + res["menu_problems"]
        note = f"menu_lint: {verdict}" + (" (" + "; ".join(bad) + ")" if bad else "") + "."
    head.insert(1, "Made by code from the session cards in workshop/vaults/sessions. " + note)
    return "\n".join(head + body), verdict


def typed_by_user(path):
    """Transcript file -> ([(text, at, session id)] of whole messages the user sent, the rule that picked them).
    Typed = a user record that is not a tool result, not a skill body (isMeta), not a side chain, and whose origin
    mark says human (the app's canned "please continue" message carries that mark as well). A transcript with no
    origin marks at all (an older format) gives ([], "unmarked"): nothing in it can be told from a machine-made
    prompt, so nothing in it counts as typed."""
    human, marks = [], False
    with Path(path).open(encoding="utf-8", errors="replace") as f:
        for raw in f:
            try:
                r = json.loads(raw)
            except ValueError:
                continue
            if not isinstance(r, dict):
                continue
            kind = r["origin"].get("kind") if isinstance(r.get("origin"), dict) else None
            turn = r.get("turnOrigin")
            marks = marks or bool(kind or turn)
            if (r.get("type") != "user" or r.get("isMeta") or r.get("isSidechain") or r.get("isCompactSummary")
                    or "toolUseResult" in r):
                continue
            text = (r.get("message") or {}).get("content")
            if isinstance(text, list) and text and all(isinstance(b, dict) and b.get("type") == "text" for b in text):
                text = "\n".join(str(b.get("text", "")) for b in text)
            if not isinstance(text, str):
                continue
            if (kind or turn) == "human":
                human.append((text, str(r.get("timestamp") or ""), str(r.get("sessionId") or Path(path).stem)))
    return (human, "typed") if marks else ([], "unmarked")


def bare_word(word):
    """`later.` or `Done!` -> `later`, `Done`: one full stop or exclamation mark right after a fixed word or undo is
    the end of a sentence, not part of the answer. Every other answer is handed back as typed."""
    bare = word[:-1] if word[-1:] in (".", "!") else word
    return bare if bare.lower() in FIXED + (UNDO,) else word


def read_reply(text):
    """The message as typed -> (menu name, {number: answer}), or (menu name, None) for `ask-xxxxxx: undo`.
    An item ends at ";" or at a new line. ValueError says in plain words what is wrong."""
    m = REPLY.fullmatch(str(text).strip().strip(QUOTES).strip())
    if not m:
        raise ValueError('the line must start with the menu\'s name (ask- and 6 letters or digits, then ":"); without it a '
                         'line is not read as a reply')
    code, got = m.group(1).lower(), {}
    if bare_word(squash(m.group(2))).lower() == UNDO:
        return code, None
    for part in filter(None, (" ".join(p.split()) for p in re.split(r"[;\n]", m.group(2)))):
        p = PIECE.fullmatch(part)
        if not p:
            raise ValueError(f'"{part}" must start with a menu number (1 to 99, no leading zero) and then the answer')
        i, word = int(p.group(1)), bare_word(p.group(2).strip())
        if i in got:
            raise ValueError(f"item {i} is answered twice")
        if word.lower() == UNDO:
            raise ValueError(f'`{UNDO}` takes back a whole reply, not one item: type "{code}: {UNDO}" with the name of the menu '
                             'that reply answered')
        if len(word) > 120 or "`" in word or "\t" in word:
            raise ValueError(f"the answer for item {i} is over 120 letters or holds a backtick or a tab")
        mixed = NEXT_ITEM.search(word)
        if mixed:
            raise ValueError(f'the answer for item {i} holds a comma and then "{mixed.group(1)} ...", which reads like the next '
                             'item: end each item with ";" or a new line (if it is one answer, leave the comma out)')
        got[i] = word
    if not got:
        raise ValueError("the line answers no item")
    return code, got


def filing_time():
    """Now, UTC, in the form the `at` of a row takes when the answer itself carries no time."""
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def weigh(r, word):
    """Max's `word` for the waiting bullet r -> (True, what filing it means) or (False, why it is not written)."""
    if r["held"] and word.lower() not in FIXED:
        return False, (f"NOT written. Only the asking session can act on \"{word}\": answer it there, "
                       f"{collect.SESSION_URL}{r['card']['id']}")
    risky = collect.NO_UNDO.search(word) or collect.NO_UNDO.search(r["text"])
    return True, {
        "later": f"stays in Waits on Max, at the back of the list; asked again after {LATER_DAYS} days",
        "done": "Max says done", "forget": "Forgotten by Max: the bullet is forgotten, nothing it names is done"}.get(
            word.lower(), "Max answered: a session can do it now" + (" (it must re-confirm with Max before the act)" if risky else ""))


def add_rows(here, new):
    """Add rows to a vault's ANSWERS.tsv (no rows: the file is left as it is) -> the line that says what comes next.
    The new file is written beside the old one and then put in its place, so a write that fails leaves the old whole."""
    f = here / "ANSWERS.tsv"
    old = f.read_text(encoding="utf-8") if f.exists() else TSV_HEAD
    if new:
        beside = f.with_name(f.name + ".new")
        try:
            with beside.open("w", encoding="utf-8", newline="\n") as h:
                h.write(old + ("" if old.endswith("\n") else "\n") + "".join(row + "\n" for row in new))
            os.replace(beside, f)
        except OSError:
            with contextlib.suppress(OSError):
                beside.unlink()
            raise
    return (f"{len(new)} rows added to ANSWERS.tsv. Next: python -B workshop/vaults/sessions/collect.py, then commit "
            "ANSWERS.tsv and UNDONE.md. Other sessions see the answers once that commit is merged.")


def take_answer(line, transcript, here=HERE, session=None, today=None):
    """-> (exit code, lines to print). Writes ANSWERS.tsv rows only when the line is Max's own and fits a menu."""
    line, end = squash(line), " Nothing was written."
    if transcript is None:
        found = sorted(Path.home().joinpath(".claude", "projects").glob("*/*.jsonl"), key=lambda f: f.stat().st_mtime)
        hint = f"newest on this machine: {found[-1]}" if found else "none found on this machine"
        return 2, ["REFUSED: no transcript given, so the line cannot be checked against what the user typed." + end
                   + f" Give --transcript PATH ({hint})."]
    if not Path(transcript).is_file():
        return 2, [f"REFUSED: transcript not found: {transcript}." + end]
    typed, rule = typed_by_user(transcript)
    if rule != "typed":
        return 2, [f"REFUSED: {Path(transcript).name} carries no origin marks (an older transcript format), so a message the "
                   "user typed cannot be told from a machine-made prompt." + end + " Max answers in a session whose "
                   "transcript marks who sent each message."]
    hit = [t for t in typed if squash(t[0]) == line]
    if not hit:
        return 2, [f"REFUSED: that line is not a whole message the user typed in {Path(transcript).name} (a tool result, a skill "
                   "body, a machine-made prompt or part of a longer message does not count)." + end]
    sid = re.sub(r"^cse_", "session_", str(session or os.environ.get("CLAUDE_CODE_REMOTE_SESSION_ID") or hit[-1][2]))
    if not SESSION_ID.fullmatch(sid):                          # it becomes part of a row: no space, tab or new line
        return 2, ["REFUSED: the session id may hold only letters, digits, `.`, `_` and `-` (give --session ID)." + end]
    try:
        code, got = read_reply(hit[-1][0])                     # the message itself, so its new lines still end items
    except ValueError as e:
        return 2, [f"REFUSED: {e}." + end]
    at = hit[-1][1] if STAMP.fullmatch(hit[-1][1]) else filing_time()
    have = collect.answer_rows(here)[0]                        # the latest row for each key, an `undo` row too
    if got is None:
        texts = {r["key"]: r["text"] for r in collect.undone(load(here / "cards"))}
        picks = [(key, UNDO, f"`{a['answer']}` for \"{short_title(texts.get(key, key))}\"", "taken back: it waits on Max again")
                 for key, a in have.items() if a["menu"] == code and a["answer"].strip().lower() != UNDO]
        if not picks:
            return 2, [f"REFUSED: no answer filed under {code} stands, so there is nothing to take back." + end]
    else:
        rows = waiting(here, today)
        found = find_menu([r["key"] for r in rows], code)
        if not found:
            return 2, ["REFUSED: this line answers a menu that is no longer the current one (the list changed, or the line "
                       "was used already)." + end + " Print the menu again."]
        if len(found) > 1:
            return 2, [f"REFUSED: the name {code} fits {len(found)} menus of this list, and guessing one could file an answer "
                       "on the wrong bullet." + end + " Print the menu again with another -n."]
        first, n = found[0]
        if max(got) > n:
            return 2, [f"REFUSED: there is no item {max(got)} in that menu (it shows {n})." + end]
        picks = []
        for i, word in sorted(got.items()):
            r = rows[first + i - 1]
            ok, means = weigh(r, word)
            picks.append((r["key"] if ok else None, word, f"{i} `{word}` for \"{short_title(r['text'])}\"", means))
    new, out = [], []
    for key, word, said, means in picks:
        if key and key in have and collect.at_moment(have[key]["at"]) >= collect.at_moment(at):    # an old line run again is not newly filed
            means = f"NOT written. A row with the same or a newer time ({have[key]['at']}) is already filed for it"
        elif key:
            new.append("\t".join((key, word, "Max", at, f"{rule}:{sid}", code)))
        out.append(f"{said} -> {means}")
    return 0, out + [add_rows(here, new) + (f' Filed wrong? Max types "{code}: {UNDO}" as one whole message and these rows '
                                            "are taken back." if new and got is not None else "")]


# ---- Deck: the same bullets as asks on Max's Deck screens, and his answers there carried back into the vault -----

class DeckFault(Exception):
    """A Deck call that failed, ran too long or printed something else than expected. Its words go to the user."""


def find_deck():
    """-> (the command that runs Deck as a list, the folder to run it in or None for this one), or (None, None).
    GHM_DECK wins (split the way a shell splits it), then `deck` on PATH, then `python -m deck` in a Deck checkout:
    the one DECK_SRC names, else a deck folder beside this repo."""
    named = os.environ.get("GHM_DECK", "").strip()
    if named:
        try:
            argv = shlex.split(named, posix=os.name != "nt")
        except ValueError as e:
            raise DeckFault(f"Deck: GHM_DECK cannot be read as a command ({e})") from None
        return ([a.strip('"') for a in argv] if os.name == "nt" else argv), None     # Windows: a \ stays, and so do the quotes
    on_path = shutil.which("deck")
    if on_path:
        return [on_path], None
    for src in (os.environ.get("DECK_SRC"), HERE.parents[3] / "deck"):
        if src and Path(src, "deck", "__main__.py").is_file():
            return [sys.executable, "-B", "-m", "deck"], str(src)
    return None, None


def deck_run(deck, *args):
    """One Deck command, DECK_WAIT seconds at most -> what it printed. The environment goes through untouched, so
    Deck sees a session as a session and holds it to a session's rights."""
    name = f"`deck {args[0]}`"
    try:
        p = subprocess.run(deck[0] + list(args), cwd=deck[1], stdin=subprocess.DEVNULL, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=DECK_WAIT)
    except subprocess.TimeoutExpired:
        raise DeckFault(f"Deck: {name} did not end in {DECK_WAIT} seconds") from None
    except OSError as e:
        raise DeckFault(f"Deck: {name} could not be run ({e})") from None
    if p.returncode:
        said = " ".join((p.stdout.strip() or p.stderr.strip()).split())[:200].rstrip(".")
        raise DeckFault(f"Deck: {name} failed with exit code {p.returncode}" + (f": {said}" if said else ""))
    return p.stdout


def deck_list(deck, *args, keys):
    """A Deck command run with --json -> the list of records it printed, each holding `keys` (name: type)."""
    try:
        rows = json.loads(deck_run(deck, *args, "--json"))
    except ValueError:
        rows = None
    if not isinstance(rows, list) or not all(isinstance(r, dict) and all(isinstance(r.get(k), kind) for k, kind in keys.items())
                                             for r in rows):
        raise DeckFault(f"Deck: `deck {' '.join(args)} --json` did not print the list of records expected")
    return rows


def deck_at(stamp):
    """Deck's time stamp (`2026-12-18 09:30:00`, UTC) -> the form the rows of ANSWERS.tsv use
    (`2026-12-18T09:30:00Z`), or "" when it is not such a stamp."""
    m = DECK_TIME.fullmatch(str(stamp))
    return f"{m.group(1)}T{m.group(2)}Z" if m else ""


def deck_ask(r):
    """One waiting bullet -> (the words of its Deck ask, its options). The words: the tag that carries the bullet's
    key, the bullet, and for a bullet only its own session can act on a note that names that session. ASK_MOST
    letters in all, the most Deck keeps: the bullet gets every letter the tag and the note leave, and is cut at a
    word only when it still does not fit (the menu's two-sentence rule is the lint's, not Deck's). A key is made
    from the bullet's words, so the ask of a key changes only with who can act. A held bullet offers the fixed
    words only. A reply word that is empty, all digits or starts with -- is left out (Deck drops an empty option,
    reads a number as the place of an option and -- as one of its switches); so is one that differs from an
    earlier word only in capitals."""
    c, words, tag = r["card"], [] if r["held"] else r["words"], f"[vault {r['key']}] "
    note = (" (only the session that asked can act: " + (collect.SESSION_URL + c["id"] if c["id"] else "see its card") + ")"
            if r["held"] else "")
    said, room = " ".join(r["text"].split()), ASK_MOST - len(tag) - len(note)
    if len(said) > room:
        said = said[:max(0, room - len(CUT_NOTE))].rsplit(" ", 1)[0] + CUT_NOTE
    return (tag + said + note)[:ASK_MOST], [w for i, w in enumerate(words) if w and not w.isdigit() and not w.startswith("--")
                                            and w.lower() not in [x.lower() for x in words[:i]]] + list(FIXED)


def deck_state(deck):
    """What Deck holds, read in two calls -> ([(bullet key, ask)] for the asks that carry a vault tag, the reply cards)."""
    return ([(m.group(1), a) for a in deck_list(deck, "asks", "--all", keys=ASK_KEYS) if (m := DECK_TAG.match(a["text"]))],
            [c for c in deck_list(deck, "cards", DECK_CARDS, keys=CARD_KEYS) if c["verb"] == "reply"])


def deck_proof(mine):
    """The reply cards Deck holds for one ask -> (when a person answered it, "") or ("", why that is not shown).
    Proof is the newest reply card that went through and was not undone, when it is by a person: Deck writes
    `max`, or `max (phone)`, `max (desktop)` and the like there, and `claude LABEL` for a session, which it never
    lets reply."""
    good = [c for c in mine if c["ok"] and not c.get("undone")]
    if not good:
        return "", ("its reply card was undone or did not go through" if mine else
                    "no reply card for it is in Deck's card log (Deck keeps its newest 100 cards)")
    by, at = good[-1]["by"], deck_at(good[-1]["t"])
    if not (by == "max" or by.startswith("max (")):
        return "", f"its reply card is by `{by}`, and Deck writes `max` for a person"
    return at, "" if at else f"the time on its reply card ({good[-1]['t']}) cannot be read"


def named_lately(at, today):
    """True for LATER_DAYS days from the date in `at`, and when `at` holds no date: how long pull goes on naming an
    answer it does not file. Deck never removes an ask, so without an end the line would never stop."""
    try:
        return today < datetime.date.fromisoformat(at[:10]) + datetime.timedelta(days=LATER_DAYS)
    except ValueError:
        return True


def deck_answers(asks, cards, out, here, today):
    """What Deck holds -> the rows pull files now, each only with a card of this Deck's own log as proof: a person's
    reply card for an answer, the undone reply card of the filed moment for an `undo`. Reads only; a line for each
    ask that has something to say goes on `out`, then one line that counts the rest."""
    today = today or datetime.datetime.now(datetime.timezone.utc).date()
    have, rows = collect.answer_rows(here)[0], {r["key"]: r for r in waiting(here, today)}
    texts, order = {r["key"]: r["text"] for r in collect.undone(load(here / "cards"))}, collect.at_moment
    new, quiet = [], dict.fromkeys(("open", "defaulted", "old", "stale"), 0)
    for key, a in asks:
        aid, r, filed = a["id"], rows.get(key), have.get(key)
        via, mine = f"deck:{aid}", [c for c in cards if c["params"].get("id") == aid]
        name = f'"{short_title(texts[key])}"' if key in texts else f"the bullet {key}"
        took_back = bool(filed) and filed["answer"].strip().lower() == UNDO
        if a["status"] != "answered":
            quiet["defaulted" if a["status"] == "defaulted" else "open"] += 1
            if not filed or took_back or filed["via"] != via:
                continue
            # an answer filed from an ask with this id, and the ask is not answered here. `via` names an id, not which
            # Deck, and every Deck counts its asks from 1: only the undone reply card of that very moment takes it back.
            took = [deck_at(c["undone"].get("t")) for c in mine
                    if c["ok"] and isinstance(c.get("undone"), dict) and deck_at(c["t"]) == filed["at"]]
            if not took:
                if a["status"] == "open":
                    out.append(f"{aid} is open in this Deck, and `{filed['answer']}` for {name} is filed as {via} -> nothing is "
                               f"taken back: this Deck's card log holds no undone reply card of {filed['at']} for it (the answer "
                               "came from another Deck, or the card has left the log)")
                continue
            word, at = UNDO, max((t for t in took if order(t) >= order(filed["at"])), default=filing_time())
            out.append(f"{aid} is not answered in Deck any more (the reply was undone there): `{filed['answer']}` for {name} "
                       "-> taken back: it waits on Max again")
        else:
            word, (at, why) = str(a.get("answer", "")), deck_proof(mine)
            when = at or deck_at(a.get("at"))
            again = took_back and filed["via"] == via                 # answered again after its undo: the same second is newer
            if filed and when and order(filed["at"]) >= order(when) and not (again and order(filed["at"]) == order(when)):
                quiet["old"] += 1                                     # filed by an earlier pull, or a newer row is
                continue
            ok, means = False, ""
            if why:
                means = f"NOT written. Deck's card log does not show that a person answered: {why}"
            elif not r and filed and not took_back and filed["answer"].strip().lower() == word.strip().lower():
                quiet["old"] += 1                                     # the same answer stands already
                continue
            elif not r and filed and not took_back and key in texts:
                means = (f"NOT written. Two answers from Max: `{filed['answer']}`, filed at {filed['at']} ({filed['via']}), "
                         f"stands; this one, pressed in Deck at {when}, is newer. Ask Max which one holds before any act on "
                         "that bullet")
            elif not r:
                means = "NOT written. That bullet no longer waits on Max"
            elif (a["text"], a["options"]) not in [deck_ask({**r, "held": held}) for held in ("", "held")]:
                means = ("NOT written. The ask is not the one push makes for that bullet (its words or its buttons differ), so "
                         "what Max answered may not be what the bullet asks")
            elif word not in a["options"] or not SESSION_ID.fullmatch(aid):
                means = "NOT written. The answer is not one of the ask's buttons (or the ask's id is one no row takes)"
            else:
                ok, means = weigh(r, word)
            if not ok and not named_lately(when, today):
                quiet["stale"] += 1
                continue
            out.append(f"{aid} `{' '.join(word.split())[:120]}` for {name} -> {means}")
            if not ok:
                continue
        new.append("\t".join((key, word, "Max", at, via, "deck")))
        have[key] = {"answer": word, "by": "Max", "at": at, "via": via, "menu": "deck"}
    out.append(f"Deck asks with a vault tag: {len(asks)} ({quiet['open']} open, {quiet['defaulted']} ran out of time (nothing "
               f"filed), {quiet['old']} answered that add nothing to what is filed, {quiet['stale']} answered over {LATER_DAYS} "
               "days ago and not filed (not named again)).")
    return new


def deck_push(deck, out, here, today, n=7, start=1):
    """One Deck ask for each bullet the menu with the same -n and --from shows. A line for each goes on `out`.
    Nothing is asked while Deck holds an answer (or an undo) that pull would file: each new ask takes one place in
    Deck's log of 100 cards, and an answer whose reply card has left the log can never be filed."""
    rows = waiting(here, today)
    first, shown, none = menu_rows(rows, n, start)
    if none:
        out.append(none)
        return
    asks, cards = deck_state(deck)
    unfiled = [row.split("\t")[4].partition(":")[2] for row in deck_answers(asks, cards, [], here, today)]
    if unfiled:
        out.append(f"Nothing was asked: what Max pressed in Deck is not filed yet ({', '.join(unfiled)}). Run `asks.py deck "
                   "pull` first, then push again. Each new ask takes one place in Deck's log of 100 cards, and an answer "
                   "whose reply card has left that log cannot be filed.")
        return
    asked = {key: a["id"] for key, a in asks if a["status"] == "open"}
    for place, r in enumerate(shown, first + 1):
        head = f'{place}. "{short_title(r["text"])}" -> '
        if r["key"] in asked:
            out.append(head + f"already open as {asked[r['key']]}")
        elif r["off"]:
            out.append(head + f"not asked: Max answered `later` on {r['answer']['at'][:10]}; asked again {LATER_DAYS} days after that")
        else:
            text, options = deck_ask(r)
            made = DECK_ID.match(deck_run(deck, "ask-max", text, *(x for o in options for x in ("--option", o)),
                                          "--default", FIXED[0], "--minutes", str(LATER_DAYS * 24 * 60)))      # later, as the menu's default
            if not made:
                raise DeckFault("Deck: `deck ask-max` did not print the id of a new ask")
            asked[r["key"]] = made.group(1)
            out.append(head + f"pushed as {made.group(1)}")


def deck_pull(deck, out, here, today):
    """Deck's answers to the asks push made -> rows in ANSWERS.tsv. Both Deck calls end before anything is written."""
    new = deck_answers(*deck_state(deck), out, here, today)
    try:
        out.append(add_rows(here, new))
    except OSError as e:
        raise DeckFault(f"ANSWERS.tsv could not be written ({e}): none of the {len(new)} rows named above was added, and "
                        "the file is as it was") from None


def deck_job(job, here=HERE, today=None, **span):
    """Run deck_push or deck_pull -> (exit code, lines). No Deck on this machine: one line, 0. A Deck call that
    fails, a file of the vault that cannot be read, or an ANSWERS.tsv that cannot be written: 2, with one line that
    says so after the lines already made."""
    out = []
    try:
        deck = find_deck()
        if not deck[0]:
            return 0, [NO_DECK]
        job(deck, out, here, today, **span)
    except DeckFault as e:
        return 2, out + [f"{e}. Nothing was written to the vault."]
    except OSError as e:                             # the one write is caught where it is made: this is a read
        return 2, out + [f"The vault could not be read ({e}). Nothing was written to the vault."]
    return 0, out


# ---- selftest: a 7-bullet vault and two transcripts in a temp folder ---------------------------------------------

DAY = datetime.date(2026, 12, 10)                # the selftest's today: the order of the list must not hang on the clock

FIX_CARDS = {
    "2026-12-04_wfqtkYSX.md": ("Compression algorithm meta-test", "session_fixA", [
        "[max] Reply `discard` so the stash is dropped (master already has leanp.py and preset.txt).",
        "[max] Reply `remove archived` if you still want workshop/archived (158 MB, 7,799 files) taken out.",
        "[claude] Rerun the coroner selftest on Windows."]),
    "2026-12-04_nUS8AtJ4.md": ("Neural lace for Claude Code sessions", "session_fixB", [
        "[max] Ticket 01: defs-where hook on every prompt (recommended yes; +45 ms on other prompts). Reply `01 yes` or `01 no`.",
        "[max] Ticket 02: repoint the environment's Stop hook to the ask-once patch (changes environment settings).",
        "[max] Merge #7 when green."]),
    "2026-12-04_ny29zuTk.md": ("AI memory architecture planning", "session_fixC", [
        "[max] Merge brain#35 (click Ready for review, Merge pull request, Confirm merge); Vercel red is unrelated.",
        "[max] After merge on your PC: cd to the brain folder (maybe C:\\brain), `git pull`, `python fractal-memory/wal.py pending`."]),
    "2026-12-01_dDyxYNQN.md": ("Stop hook nags", "session_fixD", [
        "[max] Reply `yes` to commit three `.claude` files and revert `error-atlas.jsonl` (or say otherwise); until then they stay uncommitted."]),
}
FIX_META = {"session_fixA": "true", "session_fixB": "true", "session_fixC": "", "session_fixD": "true"}
FIX_END = "2026-12-09"                           # every fixture session ended this day; its card's name holds the day it started
# the same bullet on three cards: session A reports unpushed work, B does not, C has no row in SESSION-META.tsv
WHO_CARDS = {
    "2026-12-06_whoAAAAA.md": ("Push helper", "session_whoA", ["[max] Say `go` to push the branch.", "[max] Pick a name for the tool."]),
    "2026-12-05_whoBBBBB.md": ("Clean helper", "session_whoB", ["[max] Say `go` to push the branch.",
                                                                "[max] Merge brain#35 and Autotrade#7 on your PC."]),
    "2026-12-04_whoCCCCC.md": ("No record", "session_whoC", ["[max] Say `go` to push the branch."]),
}
WHO_META = {"session_whoA": "true", "session_whoB": ""}
# A stand-in for the `deck` command. The selftest writes it into its temp folder and names it through GHM_DECK; it
# keeps asks and cards in deck.json beside itself and prints what Deck prints. Each shape was copied from Deck's code
# (github.com/max0wellseltzer-wow/deck at commit f73934b); the file and line are beside it. No case runs the real Deck.
STAND_IN = r'''import json
import sys
import time
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")                    # as asks.py reads it: Windows' own encoding holds no U+2028
book = Path(__file__).with_name("deck.json")
s = json.loads(book.read_text(encoding="utf-8")) if book.exists() else {"asks": {}, "cards": [], "seq": 0}
a = [x for x in sys.argv[1:] if x != "--json"]              # deck/base/cli.py:275: --json is taken out wherever it stands
now = time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime())     # deck/base/store.py:75-76: Deck's stamps are UTC
mode = s.get("mode", "")                                    # set by the selftest: how this Deck is broken
if mode == "slow":
    time.sleep(20)
if mode == "fail":                                          # deck/base/cli.py:237-238: a dead live link, exit 4
    print(f"deck {a[0]}: the live link is not reachable (timed out). Open the Deck window, or run: deck live")
    sys.exit(4)
if mode in ("rubbish", "shape"):                            # no JSON at all; JSON that is not a list of records
    print("[1, 2]" if mode == "shape" else "Deck: words no command prints")
    sys.exit(0)


def take(name, many=False):                                 # deck/base/args.py:9-16: every `name VALUE` leaves argv
    vals = []
    while name in a:
        i = a.index(name)
        vals.append(a[i + 1] if i + 1 < len(a) else "")
        del a[i:i + 2]
    return vals if many else (vals[-1] if vals else None)


if a[:1] == ["ask-max"]:                                    # deck/interfaces/controlcli.py:40-54
    opts, dflt, mins = take("--option", True), take("--default") or "", take("--minutes") or 30
    text = " ".join(" ".join(a[1:]).split())                # deck/interfaces/control.py:86
    if dflt and opts and dflt not in opts:                  # control.py:90-91, printed with exit 2 (controlcli.py:53-54)
        print(f"default {dflt!r} is not one of the options {opts}")
        sys.exit(2)
    s["seq"] += 2                                           # control.py:56-59: asks and cards count on one number
    aid = f"A{s['seq'] - 1}"
    s["asks"][aid] = {"text": text[:400], "options": opts, "default": dflt or (opts[0] if opts else ""),   # control.py:93-94
                      "minutes": float(mins), "who": "claude stand-in", "sid": "", "tid": "", "t": now, "status": "open"}
    said = f"{aid}: asked the user (deck ask-max status {aid}; past the deadline the default holds)"       # control.py:490
    s["cards"].append({"id": f"C{s['seq']}", "t": now, "verb": "ask_max", "by": "claude stand-in", "from": "agent",   # control.py:68-70
                       "params": {"text": text[:200], "options": str(opts)[:200], "default": dflt, "minutes": str(mins), "task": ""},
                       "result": said[:300], "ok": True})   # control.py:585-586: every value of params is text
    del s["cards"][:-100]                                   # control.py:30 and :71: Deck keeps its newest 100 cards
    print(said if mode != "no id" else "asked the user")    # controlcli.py:53
elif a[:1] == ["asks"]:                                     # controlcli.py:57-65; one row is {"id": ..., **the ask} (control.py:231)
    rows = [{"id": k, **v} for k, v in s["asks"].items() if "--all" in a or v["status"] == "open"]
    print(json.dumps(rows, indent=1, ensure_ascii=False))   # deck/base/args.py:43-44
elif a[:1] == ["cards"]:                                    # controlcli.py:86-88: the newest N cards, 15 when no N
    print(json.dumps(s["cards"][-int(a[1] if a[1:] and a[1].isdigit() else 15):], indent=1, ensure_ascii=False))
else:
    print(f"deck: unknown command {' '.join(a[:1])}. deck help")      # deck/base/cli.py:282-283
    sys.exit(2)
book.write_text(json.dumps(s), encoding="utf-8")
'''


def fixture(folder, extra=0, cards=FIX_CARDS, meta=FIX_META):
    """Write a vault into folder (the 7-bullet fixture, or the cards and session records given); extra adds that
    many plain [max] bullets on one older card."""
    (folder / "cards").mkdir(parents=True, exist_ok=True)
    cards = dict(cards)
    if extra:
        cards["2026-11-01_padding0.md"] = ("Old session", "session_fixE", [f"[max] Decide old item number {i}." for i in range(extra)])
    for name, (title, sid, bullets) in cards.items():
        text = f"# {title}\n- id: {sid}\n- dates: {name[:10]} to {FIX_END} | status: BLOCKED | kind: k\n- repo: GithubMaster\n\n"
        (folder / "cards" / name).write_text(text + "## Left undone\n" + "".join(f"- {b}\n" for b in bullets), encoding="utf-8")
    (folder / "SESSION-META.tsv").write_text("# id\trepos\tbranches\tunpushed_work\n" + "".join(
        f"{sid}\tGithubMaster\tb\t{flag}\t\t\t\t\t\n" for sid, flag in meta.items()), encoding="utf-8")
    (folder / "PR-STATE.tsv").write_text("# repo\tpr\tstate\nbrain\t35\topen-draft\nGithubMaster\t7\tmerged\n", encoding="utf-8")
    (folder / "ANSWERS.tsv").write_text(TSV_HEAD, encoding="utf-8", newline="\n")


def fixture_talk(path, line, typed, at="2026-12-10T08:00:00.000Z"):
    """A transcript where `line` sits in a tool result, a skill body, two machine-made prompts, an assistant
    message and inside a longer typed message, and in five records that carry the human mark but are a skill body,
    a side chain, a compaction summary, a tool result or an assistant's; with typed=True it is also one whole
    message typed at `at`."""
    human = {"type": "user", "origin": {"kind": "human"}, "turnOrigin": "human", "sessionId": "fix-talk", "timestamp": at}
    rows = [
        {**human, "message": {"role": "user", "content": "what waits on me?"}},
        {"type": "assistant", "message": {"role": "assistant", "content": [{"type": "text", "text": line}]}},
        {"type": "user", "toolUseResult": {"stdout": line},
         "message": {"role": "user", "content": [{"type": "tool_result", "tool_use_id": "t1", "content": line}]}},
        {"type": "user", "isMeta": True, "message": {"role": "user", "content": [{"type": "text", "text": line}]}},
        {"type": "user", "turnOrigin": "sdk", "promptSource": "sdk", "message": {"role": "user", "content": line}},
        {"type": "user", "origin": {"kind": "task-notification"}, "turnOrigin": "task_notification",
         "message": {"role": "user", "content": line}},
        {**human, "message": {"role": "user", "content": f"is this right?\n{line}\nplease check"}},
        {**human, "isMeta": True, "message": {"role": "user", "content": line}},
        {**human, "isSidechain": True, "message": {"role": "user", "content": line}},
        {**human, "isCompactSummary": True, "message": {"role": "user", "content": line}},
        {**human, "toolUseResult": {"stdout": line}, "message": {"role": "user", "content": line}},
        {**human, "type": "assistant", "message": {"role": "assistant", "content": line}},
    ]
    if typed:
        rows.append({**human, "message": {"role": "user", "content": f"  {line}\n"}})
    path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")


def group_sizes(und):
    return {m.group(1): int(m.group(2)) for m in re.finditer(r"(?m)^## (.+?) \((\d+)\)", und)}


def filed(here):
    """The rows of a vault's ANSWERS.tsv, each as its list of fields."""
    return [ln.split("\t") for ln in (here / "ANSWERS.tsv").read_text(encoding="utf-8").splitlines() if not ln.startswith("#")]


def selftest():
    with tempfile.TemporaryDirectory() as tmp:
        here = Path(tmp) / "vault"
        fixture(here)
        cards_before = {f.name: f.read_bytes() for f in (here / "cards").iterdir()}
        assert parse((here / "cards" / "2026-12-01_dDyxYNQN.md").read_text(encoding="utf-8"))["id"] == "session_fixD"

        def und_now(v=here):
            return collect.build(load(v / "cards"), pr_states(v), collect.answers(v), collect.session_meta(v))[1]

        def say(v, text, at, given=None, session="s9"):
            """Max types `text` at `at` as one whole message; a session hands it (or `given`) to answer. -> (rc, lines)"""
            fixture_talk(Path(tmp) / "say.jsonl", text, typed=True, at=at)
            return take_answer(given or text, Path(tmp) / "say.jsonl", here=v, session=session, today=DAY)

        def places(v, days=0):
            return [r["key"] for r in waiting(v, DAY + datetime.timedelta(days=days))]

        rows = waiting(here, DAY)
        assert len(rows) == 7 and not any("Merge #7" in r["text"] or "coroner" in r["text"] for r in rows), rows
        num = {word: next(i for i, r in enumerate(rows, 1) if word in r["text"])
               for word in ("stash", "remove archived", "Ticket 01", "Ticket 02", "brain#35", "After merge", "uncommitted")}
        assert reply_words(rows[num["Ticket 01"] - 1]["text"]) == ["01 yes", "01 no"], rows
        assert reply_words("Reply `yes` to commit three `.claude` files") == ["yes"]
        assert reply_words('say "twin allowed", or say "rename the fallback".') == ["twin allowed", "rename the fallback"]
        assert reply_words("came after no reply from the bot") == [] and reply_words("Merge brain#35") == []
        assert reply_words("Reply `" + "y" * 60 + "` or `" + "n" * 61 + "`") == ["y" * 60]         # 60 letters are offered, 61 are not
        # the words that offer an answer, one line for each: tell it / tell the session, the kinds of quote, `and`, a named session
        for text, offered in (
                ('Tell the session "go ahead".', ["go ahead"]), ("Tell it `stop` when the run ends.", ["stop"]),
                ("Type \u201ckeep both\u201d to keep them.", ["keep both"]), ("Answer 'ship it' when ready.", ["ship it"]),
                ("Say it's fine and that's all.", []),                                     # an apostrophe opens no quote
                ("Reply `merge` and `close`.", ["merge", "close"]), ("Type `one`, and type `two`.", ["one", "two"]),
                ("Say `a` or say `b` or reply `c`.", ["a", "b", "c"]), ("Reply `yes` OR `no`.", ["yes", "no"]),
                ('Tell the session "Push helper" to "go".', ["go"]),                       # the session's name is no answer
                ("Tell the session `Push helper` to `go` or `stop`.", ["go", "stop"]),
                ("Tell it `go` to end the wait.", ["go"]),                                 # `to` with no quoted word after it names nothing
                ("Reply `Later`, or `done`, or `forget`, or `undo`, or `Yes`.", ["Yes"]),      # the fixed words are in every menu already
                ("reply " + "x" * 29 + "`near`", ["near"]), ("reply " + "x" * 30 + "`far`", [])):     # 30 letters between at most
            assert reply_words(text) == offered, (text, reply_words(text))
        # a heading holds 60 letters at most, cut at a word; a Meaning line holds 300 letters and two sentences at most
        w11, w59, note = " ".join(["abcd"] * 11), " ".join(["abcd"] * 59), " (cut; the rest is in the card)"
        assert short_title(w11 + " abcde") == w11 + " abcde" and short_title(w11 + " abcdef") == w11 == short_title(w11 + " abcde tail")
        assert short_title("Reply `yes` (now).") == "Reply yes (now)"
        assert cut(w59 + " abcde") == w59 + " abcde" and cut(w59 + " abcde tail") == w59 + note and cut("a\n  b") == "a b"
        assert cut("One. Two! Three?") == "One. Two!" + note and cut("One. Two.") == "One. Two."

        # (1) the menu passes brain's decision-menu lint
        menu, verdict = ask_menu(here, 7, today=DAY)
        code = menu_code([r["key"] for r in rows])
        last = menu.rstrip("\n").splitlines()[-1]
        assert last.startswith(f'Reply now: "{code}: 1 later; 2 later;') and menu.count("Reply now:") == 1, last
        assert verdict in ("PASS", None), (verdict, menu)
        print("(1) menu_lint verdict: " + (verdict or "skipped, no brain checkout found (set BRAIN_HOME)"))

        # (5) an origin-session-only item carries its session link and offers no act a fresh session could do
        held = [i for i, r in enumerate(rows, 1) if r["held"]]
        assert sorted(held) == sorted([num["stash"], num["uncommitted"]]), [(r["held"], r["text"]) for r in rows]
        for i in held:
            block = menu.split(f"## {i}. ")[1].split("\n## ")[0]
            assert "origin session only" in block and collect.SESSION_URL + rows[i - 1]["card"]["id"] in block, block
            assert f"`{i} discard`" not in block and f"`{i} yes`" not in block, block
        block = menu.split(f"## {num['Ticket 01']}. ")[1].split("\n## ")[0]
        assert f"`{num['Ticket 01']} 01 yes`" in block and "Kind: anywhere" in block, block
        assert "When: LATER" in menu.split(f"## {num['After merge']}. ")[1].split("\n## ")[0]

        # (3) bytes: the menu beside UNDONE.md, and the menu does not grow when the vault does
        und0 = und_now()
        big = Path(tmp) / "big"
        fixture(big, extra=60)
        big_menu, _ = ask_menu(big, 7, today=DAY)
        big_und = collect.build(load(big / "cards"), pr_states(big), collect.answers(big), collect.session_meta(big))[1]
        assert abs(len(big_menu.encode()) - len(menu.encode())) < 120 and len(big_und) > len(und0) + 3000
        assert "7 of 67" in big_menu and "60 more" in big_menu, big_menu[:300]
        print(f"(3) menu {len(menu.encode())} bytes beside UNDONE.md {len(und0.encode())} bytes (7 bullets wait); with 67 waiting: "
              f"menu {len(big_menu.encode())}, UNDONE.md {len(big_und.encode())}")

        # (4) the line is taken only as a whole typed message
        said = {"stash": "later", "remove archived": "remove archived", "Ticket 01": "01 yes", "Ticket 02": "later",
                "brain#35": "done", "After merge": "forget", "uncommitted": "yes"}
        line = f"{code}: " + "; ".join(f"{num[w]} {a}" for w, a in said.items())
        talk = Path(tmp) / "talk.jsonl"
        fixture_talk(talk, line, typed=False)
        empty = (here / "ANSWERS.tsv").read_bytes()
        for args, why in (((line, None), "no transcript"), ((line, Path(tmp) / "none.jsonl"), "not found"),
                          ((line, talk), "not a whole message")):
            rc, out = take_answer(*args, here=here, session="s9", today=DAY)
            assert rc == 2 and len(out) == 1 and out[0].startswith("REFUSED") and why in out[0], (why, out)
        assert (here / "ANSWERS.tsv").read_bytes() == empty and und_now() == und0
        fixture_talk(talk, line, typed=True)
        for bad, why in ((f"{num['Ticket 01']} yes", "ask-"), ("01 yes", "ask-"), (line.replace(code, "ask-000000"), "no longer"),
                         (f"{code}: 01 yes", "number"), (f"{code}: 1 later; 1 done", "twice"), (f"{code}: 9 later", "no item 9")):
            fixture_talk(Path(tmp) / "bad.jsonl", bad, typed=True)
            rc, out = take_answer(bad, Path(tmp) / "bad.jsonl", here=here, session="s9", today=DAY)
            assert rc == 2 and out[0].startswith("REFUSED") and why in out[0], (bad, out)
        assert (here / "ANSWERS.tsv").read_bytes() == empty
        rc, out = take_answer(f'"{line}"', talk, here=here, session="s9", today=DAY)
        assert rc == 0, out
        print("(4) refused: no transcript, missing transcript, line only in a tool result / skill body / machine prompt / "
              "longer message, and 6 malformed lines; accepted: the same line as one whole typed message")

        # (2) one reply line moved bullets between groups; no card changed
        und1 = und_now()
        g0, g1 = group_sizes(und0), group_sizes(und1)
        assert g0["Waits on Max"] == 7 and g1["Waits on Max"] == 3, (g0, g1)
        assert g1["Max answered: a session can do it now"] == 2 and g1["Max says done"] == 1 and g1["Forgotten by Max"] == 1
        assert "[Max answered `01 yes` on 2026-12-10 in session s9]" in und1, und1
        assert "[Max answered `remove archived` on 2026-12-10 in session s9: re-confirm with Max before the act]" in und1
        assert {f.name: f.read_bytes() for f in (here / "cards").iterdir()} == cards_before
        written = (here / "ANSWERS.tsv").read_text(encoding="utf-8").splitlines()[1:]
        assert len(written) == 6 and all(w.split("\t")[2:] == ["Max", "2026-12-10T08:00:00.000Z", "typed:s9", code] for w in written)
        gone = next(o for o in out if "`forget`" in o)              # `forget` forgets the bullet; it does not do what the bullet says
        assert "Forgotten by Max" in gone and "forgotten, nothing it names is done" in gone, gone
        assert f'"{code}: undo"' in out[-1], out[-1]
        assert any("answer it there" in o and "session_fixD" in o for o in out), out      # the act answer for a held item
        assert "(it must re-confirm with Max before the act)" in next(o for o in out if "`remove archived`" in o), out
        assert "re-confirm" not in next(o for o in out if "`01 yes`" in o), out
        print(f"(2) one typed line: {g0['Waits on Max'] - g1['Waits on Max']} of 7 bullets left Waits on Max "
              f"(2 answered, 1 done, 1 forgotten; 2 `later` and 1 origin-only stayed), 0 card bytes changed")

        # (5) again: even a row put in ANSWERS.tsv by hand never lists a held bullet as doable by a fresh session
        stash = rows[num["stash"] - 1]
        with (here / "ANSWERS.tsv").open("a", encoding="utf-8") as f:
            f.write(f"{stash['key']}\tdiscard\tMax\t2026-12-11T00:00:00Z\ttyped:s9\n")
        und2 = und_now()
        doable = und2.split("## Max answered: a session can do it now")[1].split("\n## ")[0]
        assert "stash" not in doable and "uncommitted" not in doable and group_sizes(und2)["Waits on Max"] == 3
        assert "only the asking session can act: https://claude.ai/code/session_fixA" in und2
        print("(5) origin-session-only items: shown with their session link, never under 'a session can do it now'")

        # the same line again answers a menu that no longer exists; an older transcript format is still read
        rc, out = take_answer(line, talk, here=here, session="s9", today=DAY)
        assert rc == 2 and "no longer" in out[0], out
        assert [t for t, _, _ in typed_by_user(talk)[0]][-1].strip() == line and typed_by_user(talk)[1] == "typed"

        # (6) `later` puts no bullet out of reach: 107 wait and one menu holds 99, yet the bullet is in a menu, and it returns
        far = Path(tmp) / "far"
        fixture(far, extra=100)
        line0 = waiting(far, DAY)
        pick, title = line0[1], short_title(line0[1]["text"])
        assert len(line0) == 107 and "remove archived" in pick["text"] and not pick["held"], pick
        rc, out = say(far, menu_code(places(far)[:7]) + ": 2 later", "2026-12-10T09:00:00Z")
        assert rc == 0 and title in out[0] and "at the back" in out[0], out
        assert places(far) == [r["key"] for r in line0 if r is not pick] + [pick["key"]]
        most, last7 = ask_menu(far, 500, today=DAY)[0], ask_menu(far, 7, start=101, today=DAY)[0]
        assert "99 of 107 shown" in most and title not in most and "--from 100" in most and "from place 107" in most, most[-400:]
        assert f"## 7. {title}" in last7 and "places 101 to 107" in last7 and "the last in the list" in last7, last7[:200]
        assert places(far, 6) == places(far) and places(far, 7) == [r["key"] for r in line0]        # back in its place
        rc, out = say(far, last7.splitlines()[-1].split('"')[1].split(":")[0] + ": 7 remove archived", "2026-12-11T09:00:00Z")
        assert rc == 0 and pick["key"] not in places(far) and group_sizes(und_now(far))["Max answered: a session can do it now"] == 1
        assert ask_menu(far, 7, start=500, today=DAY) == ("No item at place 500: 106 wait on Max.", None)
        with contextlib.redirect_stdout(io.StringIO()) as shown:
            assert main(["menu", "-n", "abc"]) == 2 and main(["menu", "-n"]) == 2 and main(["menu", "--from", "x"]) == 2
        assert shown.getvalue().count("whole number") == 3
        keep = globals()["menu_code"]
        globals()["menu_code"] = lambda keys: "ask-aaaaaa"          # every menu gets one name: the 6 letters clash
        try:
            rc, out = say(far, "ask-aaaaaa: 1 later", "2026-12-12T09:00:00Z")
        finally:
            globals()["menu_code"] = keep
        assert rc == 2 and "fits" in out[0] and "Nothing was written" in out[0] and len(filed(far)) == 2, out
        print("(6) `later` with 107 waiting: the bullet went to place 107, past the 99 one menu holds; `menu --from 101` "
              "showed it and took its answer; unanswered, it is back in its place after 7 days")

        # (7) the reply line the largest menu prints is one `answer` takes
        wide = Path(tmp) / "wide"
        fixture(wide, extra=100)
        for span in (slice(0, 100), slice(7, 107)):      # places 1 to 100 and 8 to 107: no menu holds 100, so none printed that name
            rc, out = say(wide, menu_code(places(wide)[span]) + ": 1 later", "2026-12-10T08:30:00Z")
            assert rc == 2 and "no longer" in out[0] and "Nothing was written" in out[0] and not filed(wide), (span, out)
        reply99 = ask_menu(wide, 99, today=DAY)[0].splitlines()[-1].split('"')[1]
        assert len(reply99) > 900 and reply99.count(" later") == 99, reply99[:80]
        rc, out = say(wide, reply99, "2026-12-10T09:00:00Z")
        assert rc == 0 and len(filed(wide)) == 99 and "99 rows added" in out[-1], out[-1]
        assert places(wide)[:8] == [r["key"] for r in line0[99:]] and places(wide, 7) == [r["key"] for r in line0]
        print(f"(7) the 99-item menu's own reply line ({len(reply99)} letters) was filed: 99 rows; the name 100 places would make "
              "is no menu's and filed nothing")

        # (8) one answer per line is read as typed; a comma between items is refused; `undo` takes a reply back
        nl = Path(tmp) / "nl"
        fixture(nl)
        a, b, c = num["remove archived"], num["Ticket 01"], num["Ticket 02"]
        for bad, why in ((f"{code}: {a} remove archived, {b} 01 yes, {c} later", "comma"), (f"{code}: ;", "answers no item"),
                         (f"{code}: ; ;", "answers no item"), (f"{code}: {b} undo", "whole reply"),
                         (f"{code}: {b} `01 yes`", "holds a backtick"), (f"{code}: {b} " + "y" * 121, "over 120 letters"),
                         (f"{code}: undo", "nothing to take back")):
            rc, out = say(nl, bad, "2026-12-10T09:00:00Z")
            assert rc == 2 and out[0].startswith("REFUSED") and why in out[0] and not filed(nl), (bad, out)
        typed3 = f"{code}:\n{a} remove archived\n{b} 01 yes\n{c} later"
        rc, out = say(nl, typed3, "2026-12-10T09:00:00Z", given=" ".join(typed3.split()))     # the session flattened the lines
        assert rc == 0 and {r[0]: r[1] for r in filed(nl)} == {
            rows[a - 1]["key"]: "remove archived", rows[b - 1]["key"]: "01 yes", rows[c - 1]["key"]: "later"}, (out, filed(nl))
        assert all(short_title(rows[i - 1]["text"]) in o for i, o in zip((a, b, c), out)), out       # each line names its bullet
        assert group_sizes(und_now(nl))["Waits on Max"] == 5
        rc, out = say(nl, f"{code}: undo", "2026-12-10T09:05:00Z")
        assert rc == 0 and sum("taken back" in o for o in out) == 3 and "3 rows added" in out[-1], out
        assert places(nl) == [r["key"] for r in rows] and group_sizes(und_now(nl)) == group_sizes(und0), und_now(nl)
        rc, out = say(nl, typed3, "2026-12-10T09:00:00Z")                   # the old message run again: older than the undo
        assert rc == 0 and all("NOT written" in o for o in out[:3]) and "0 rows added" in out[-1] and len(filed(nl)) == 6, out
        rc, out = say(nl, f"{code}: {b} 01 no", "2026-12-10T09:10:00Z")     # the same menu again, answered right this time
        assert rc == 0 and "[Max answered `01 no` on 2026-12-10 in session s9]" in und_now(nl), out
        code2 = menu_code(places(nl))                                      # Ticket 01 left the list: the 6 that wait make a menu with a new name
        rc, out = say(nl, f"{code2}: 1 done", "2026-12-10T09:20:00Z")
        assert rc == 0 and code2 != code and "Max says done" in out[0], out
        rc, out = say(nl, f"{code}: undo", "2026-12-10T09:30:00Z")          # takes back what stands under its own menu (`01 no`), nothing else
        assert rc == 0 and len(out) == 2 and "`01 no`" in out[0] and "taken back" in out[0] and "1 rows added" in out[1], out
        assert group_sizes(und_now(nl))["Waits on Max"] == 6 and group_sizes(und_now(nl))["Max says done"] == 1, und_now(nl)
        rc, out = say(nl, f"{code}: undo", "2026-12-10T09:40:00Z")          # undo again: nothing under that menu stands
        assert rc == 2 and "nothing to take back" in out[0] and len(filed(nl)) == 9, out
        print("(8) three answers typed one per line: 3 rows; a comma between items, a reply with no item, `N undo`, a "
              "backtick and 121 letters: refused; `ask-xxxxxx: undo` took the 3 rows back and the menu could be answered again; "
              "a later undo took back its own menu's answer and left the answer to another menu standing")

        # (8b) `drop` is an answer to the bullet (an act), never the word that forgets it: the stash bullet says "dropped"
        dr = Path(tmp) / "dr"
        fixture(dr)
        st, c = num["stash"], num["Ticket 02"]
        rc, out = say(dr, f"{code}: {st} drop; {c} drop", "2026-12-10T09:00:00Z")
        assert rc == 0 and "answer it there" in out[0] and "NOT written" in out[0], out      # the held stash: only its session
        assert "(it must re-confirm with Max before the act)" in out[1], out                   # the word alone makes it risky
        assert {r[0]: r[1] for r in filed(dr)} == {rows[c - 1]["key"]: "drop"}, filed(dr)
        und_dr = und_now(dr)
        assert group_sizes(und_dr).get("Forgotten by Max", 0) == 0, und_dr
        assert "[Max answered `drop` on 2026-12-10 in session s9: re-confirm with Max before the act]" in und_dr, und_dr
        print("(8b) `N drop` is filed as an answer to re-confirm, not as forget; on a held bullet it is not written")

        # (8c) one full stop or exclamation mark right after later, done, forget or undo is not part of the word
        fs = Path(tmp) / "fs"
        fixture(fs)
        a, b = num["remove archived"], num["Ticket 01"]
        rc, out = say(fs, f"{code}: {st} later.; {a} Done!; {b} forget.; {c} later", "2026-12-10T09:00:00Z")
        assert rc == 0 and {r[0]: r[1] for r in filed(fs)} == {rows[st - 1]["key"]: "later", rows[a - 1]["key"]: "Done",
                                                               rows[b - 1]["key"]: "forget", rows[c - 1]["key"]: "later"}, (out, filed(fs))
        assert "NOT written" not in "".join(out) and "Max says done" in next(o for o in out if o.startswith(f"{a} `Done`")), out
        assert group_sizes(und_now(fs)).get("Max answered: a session can do it now", 0) == 0, und_now(fs)     # none is a free answer
        assert read_reply("ask-0a1b2c: 1 later..; 2 done?; 3 later .; 4 no.; 5 forget.!; 6 later!") == (
            "ask-0a1b2c", {1: "later..", 2: "done?", 3: "later .", 4: "no.", 5: "forget.!", 6: "later"})
        rc, out = say(fs, f"{code}: {b} undo.", "2026-12-10T09:05:00Z")
        assert rc == 2 and "whole reply" in out[0] and len(filed(fs)) == 4, out
        rc, out = say(fs, f"{code}: Undo.", "2026-12-10T09:06:00Z")
        assert rc == 0 and sum("taken back" in o for o in out) == 4 and group_sizes(und_now(fs)) == group_sizes(und0), out
        print("(8c) `later.`, `Done!` and `forget.` were filed as later, Done and forget (on a held bullet too) and `undo.` took "
              "a reply back; two marks, a question mark or a space before the mark stay part of a free answer")

        # (8d) the same reply line handed in twice at the same time is filed once: a row with the same time is not a newer one
        eq = Path(tmp) / "eq"
        fixture(eq)
        all_later = ask_menu(eq, 7, today=DAY)[0].splitlines()[-1].split('"')[1]      # all 7 go to the back: the menu keeps its name
        rc, out = say(eq, all_later, "2026-12-10T09:00:00Z")
        assert rc == 0 and len(filed(eq)) == 7 and "7 rows added" in out[-1], out
        once = (eq / "ANSWERS.tsv").read_bytes()
        for same in ("2026-12-10T09:00:00Z", "2026-12-10T10:00:00+01:00", "2026-12-10T08:59:59Z"):     # the same moment twice, then an older one
            rc, out = say(eq, all_later, same)
            assert rc == 0 and len(out) == 8 and all("NOT written. A row with the same or a newer time" in o for o in out[:7]), (same, out)
            assert "0 rows added" in out[-1] and (eq / "ANSWERS.tsv").read_bytes() == once and len(filed(eq)) == 7, (same, out)
        rc, out = say(eq, all_later, "2026-12-10T09:00:01Z")                           # one second on: a newer answer, filed
        assert rc == 0 and "7 rows added" in out[-1] and len(filed(eq)) == 14, out
        print("(8d) the same line handed in again at the same time (written two ways) or an older one: 0 rows, the 7 filed stay; "
              "one second later: filed")

        # (8e) `done` and `forget` on a bullet only its session can act on are written, as `later` is: none of them is the act
        hf = Path(tmp) / "hf"
        fixture(hf)
        unc = num["uncommitted"]
        rc, out = say(hf, f"{code}: {st} forget; {unc} Done", "2026-12-10T09:00:00Z")
        assert rc == 0 and "NOT written" not in "".join(out) and "2 rows added" in out[-1], out
        assert {r[0]: r[1] for r in filed(hf)} == {rows[st - 1]["key"]: "forget", rows[unc - 1]["key"]: "Done"}, filed(hf)
        g = group_sizes(und_now(hf))
        assert (g["Waits on Max"], g["Forgotten by Max"], g["Max says done"]) == (5, 1, 1) and len(g) == 6, g
        assert [weigh(rows[st - 1], w)[0] for w in ("later", "done", "forget", "LATER", "Forget", "yes", "discard", "drop")] == [
            True] * 5 + [False] * 3
        print("(8e) `forget` and `done` on a held bullet: 2 rows, the bullets left Waits on Max; an act word there is not written")

        # (9) a transcript with no origin marks is refused whole; the session id is checked before it becomes part of a row
        solo = Path(tmp) / "solo"
        fixture(solo)
        old, reply = Path(tmp) / "old.jsonl", f"{code}: {b} 01 yes"
        for rec in ({"type": "user", "sessionId": "o1", "promptSource": "sdk", "message": {"content": reply}},
                    {"type": "user", "message": {"content": reply}},
                    {"type": "user", "sessionId": "o1", "message": {"content": [{"type": "text", "text": reply}]}}):
            old.write_text(json.dumps({"type": "user", "isMeta": True, "message": {"content": "a skill body"}}) + "\n"
                           + json.dumps(rec) + "\n", encoding="utf-8")
            assert typed_by_user(old) == ([], "unmarked")
            rc, out = take_answer(reply, old, here=solo, session="s9", today=DAY)
            assert rc == 2 and "no origin marks" in out[0] and "Nothing was written" in out[0] and not filed(solo), out
        rc, out = say(solo, reply, "2026-12-10T09:00:00Z", session="s1\nFORGED:00000000\tyes\tMax\t2026-12-19T00:00:00Z\ttyped:x")
        assert rc == 2 and "session id" in out[0] and not filed(solo), out
        keep = os.environ.get("CLAUDE_CODE_REMOTE_SESSION_ID")
        os.environ["CLAUDE_CODE_REMOTE_SESSION_ID"] = "cse_fixZ"
        try:
            rc, out = say(solo, reply, "2026-12-10T09:00:00Z", session=None)
        finally:
            os.environ.pop("CLAUDE_CODE_REMOTE_SESSION_ID") if keep is None else os.environ.update(CLAUDE_CODE_REMOTE_SESSION_ID=keep)
        assert rc == 0 and filed(solo) == [[rows[b - 1]["key"], "01 yes", "Max", "2026-12-10T09:00:00Z", "typed:session_fixZ", code]]
        assert "in session session_fixZ]" in und_now(solo)
        print("(9) refused: 3 shapes of transcript with no origin marks, and a session id holding a new line; a cloud "
              "session's cse_ id is filed as session_, the form cards and links use")

        # (10) who can act, read from the session's own record: one bullet on three cards
        who = Path(tmp) / "who"
        fixture(who, cards=WHO_CARDS, meta=WHO_META)
        wrows, wm = waiting(who, DAY), ask_menu(who, today=DAY)[0]
        item = {i: wm.split(f"## {i}. ")[1].split("\n## ")[0] for i in range(1, 6)}
        assert [r["card"]["id"][-1] + str(len(r["words"])) for r in wrows] == ["A1", "B1", "C1", "A0", "B0"], wrows
        assert wm.count("\n## 1. Say go to push the branch\n") == 1, wm
        assert "- From: Push helper, 2026-12-06 (cards/2026-12-06_whoAAAAA.md)\n" in item[1], item[1]      # the day it started
        assert "Kind: origin session only" in item[1] and 'the bullet says "push" and its session reports unpushed work' in item[1], item[1]
        assert collect.SESSION_URL + "session_whoA (" in item[1] and "for example `go`" in item[1] and "`1 go`" not in item[1], item[1]
        for i in (2, 3):                                               # B: its record says no unpushed work; C: it has no record
            assert f"- You do: reply in this chat: `{i} go`.\n" in item[i], item[i]
            assert "- Kind: anywhere (any session can act on your answer)\n" in item[i], item[i]
        assert ("- Meaning: Pick a name for the tool.\n- You do: reply in this chat: `4` and then your decision in your own words.\n"
                "- When: NOW\n") in item[4], item[4]
        assert ("- Kind: anywhere, but its session reports unpushed work; if the act needs those files, answer there: "
                + collect.SESSION_URL + "session_whoA\n") in item[4], item[4]
        assert (f" brain#35 is open-draft (saved copy, not looked up now): https://github.com/{OWNER}/brain/pull/35 The bullet names your PC: that part is yours "
                "to do there, then `5 done`.\n") in item[5] and "- Kind: anywhere (any session" in item[5], item[5]
        # a saved state is never said as today's: the pull request can have merged since
        asked = []
        fresh = ask_menu(who, today=DAY, look=lambda *ref: asked.append(ref) or "merged")[0]
        assert "brain#35 is merged (checked now): https" in fresh and asked == [("brain", 35)], (asked, fresh)
        table = (who / "PR-STATE.tsv").read_text(encoding="utf-8")
        (who / "PR-STATE.tsv").write_text(table.replace("\tstate\n", "\tstate\t(fetched 2026-12-05; refresh)\n"), encoding="utf-8")
        assert "brain#35 is open-draft (saved copy of 2026-12-05, not looked up now): " in ask_menu(who, today=DAY, look=lambda *ref: "")[0]
        assert "Autotrade#7 is" not in wm and wm.count("names your PC") == 1, wm          # a PR with no known state gets no line
        wcode = wm.splitlines()[-1].split('"')[1].split(":")[0]
        rc, out = say(who, f"{wcode}: 1 go; 2 go; 4 Forge", "2026-12-10T09:00:00Z")
        assert rc == 0 and "NOT written" in out[0] and "session_whoA" in out[0], out
        assert "a session can do it now" in out[1] and "re-confirm" not in out[1], out
        assert {r[0]: r[1] for r in filed(who)} == {wrows[1]["key"]: "go", wrows[3]["key"]: "Forge"}, filed(who)
        # rows put in ANSWERS.tsv by hand: a `later` whose date cannot be read keeps its bullet in place; the menu counts the other two
        with (who / "ANSWERS.tsv").open("a", encoding="utf-8") as f:
            f.write(f"{wrows[0]['key']}\tlater\tMax\tsoon\ttyped:s9\ngone:00000000\tyes\tMax\t2026-12-10T08:00:00Z\ttyped:s9\n"
                    "no tabs in this row\n")
        wm2 = ask_menu(who, today=DAY)[0]
        assert places(who) == [wrows[i]["key"] for i in (0, 2, 4)] and "3 of 3 shown" in wm2 and "at the back, from place" not in wm2, wm2
        assert "\n1 answers match no bullet now (the card changed); they are listed at the end of UNDONE.md.\n" in wm2, wm2
        assert "\n1 rows in ANSWERS.tsv cannot be read (fewer than 5 fields); they are listed at the end of UNDONE.md.\n" in wm2, wm2
        assert "match no bullet" not in wm and "cannot be read" not in wm                 # a clean vault's menu says neither
        print("(10) one bullet on three cards: origin-only where the session's record says unpushed work, any session's "
              "where it says none or there is no record; the menu names a PR's state, Max's PC and the day the session started")

        # (11) the smallest menu, the empty vault, a name that fits exactly two menus, an answer that is risky only by its bullet
        one, bare = Path(tmp) / "one", Path(tmp) / "bare"
        fixture(one)
        fixture(bare, cards={"2026-12-03_bareAAAA.md": ("Nothing for Max", "session_bare", ["[claude] Rerun the tests."])}, meta={})
        assert ask_menu(bare, today=DAY) == ("Nothing waits on Max in the session cards.", None)
        m1, code1 = ask_menu(one, 1, today=DAY)[0], menu_code(places(one)[:1])
        assert m1.startswith("# Waits on Max: 1 of 7 shown\n") and m1.endswith(f'\nReply now: "{code1}: 1 later"'), m1
        assert "Not shown: 6 more" in m1 and ask_menu(one, 0, today=DAY)[0] == m1 == ask_menu(one, -5, today=DAY)[0], m1
        rc, out = say(one, f"{code1.upper()}: 1 Done", "2026-12-10T09:00:00Z")     # typed in capitals, as a phone keyboard may
        assert rc == 0 and "Max says done" in out[0] and [r[1::4] for r in filed(one)] == [["Done", code1]], (out, filed(one))
        assert group_sizes(und_now(one))["Max says done"] == 1 and read_reply("Ask-0A1b2c: 2 x") == ("ask-0a1b2c", {2: "x"})
        keep = globals()["menu_code"]
        globals()["menu_code"] = lambda keys: "ask-bbbbbb" if len(keys) == 5 else keep(keys)     # 6 wait: places 1 to 5 and 2 to 6 share a name
        try:
            rc, out = say(one, "ask-bbbbbb: 1 later", "2026-12-10T09:10:00Z")
        finally:
            globals()["menu_code"] = keep
        assert rc == 2 and "fits 2 menus" in out[0] and len(filed(one)) == 1, out
        rc, out = say(one, menu_code(places(one)[:1]) + ": 1 yes please", "2026-12-10T09:20:00Z")
        assert rc == 0 and "remove archived" in out[0] and "(it must re-confirm with Max before the act)" in out[0], out
        print("(11) a menu of 1 item took its reply, typed in capitals; an empty vault says nothing waits; a name that fits 2 menus was refused; "
              "`yes please` to a bullet that says remove must be re-confirmed")

        # (12) the lint and the command line: where menu_lint is looked for, what its verdict does, what each command prints
        def cli(*argv, here):
            with contextlib.redirect_stdout(io.StringIO()) as shown:
                rc = main(list(argv), here)
            return rc, shown.getvalue()

        def stub_lint(home, verdict):
            """A stand-in for brain's menu_lint.py under `home`: every menu gets `verdict`."""
            lint_file = Path(home).joinpath(*LINT_AT)
            lint_file.parent.mkdir(parents=True, exist_ok=True)
            res = {"verdict": verdict, "items": [{"n": 1, "problems": ["no default"] * (verdict == "FAIL")}],
                   "menu_problems": ["no reply line"] * (verdict == "FAIL")}
            lint_file.write_text(f"def lint(text):\n    return {res!r}\n", encoding="utf-8")

        keep_home = os.environ.pop("BRAIN_HOME", None)
        pc = Path(tmp) / "pc" / "GithubMaster" / "workshop" / "vaults" / "sessions"     # where this file sits in a made-up checkout
        try:
            assert brain_lint(pc) is None                                  # no BRAIN_HOME and no brain folder beside the repo
            os.environ["BRAIN_HOME"] = str(Path(tmp) / "nobrain")           # a BRAIN_HOME that holds no lint
            skipped = ask_menu(big, today=DAY, lint_here=pc)
            assert brain_lint(pc) is None and skipped[1] is None, skipped[1]
            assert skipped[0].splitlines()[1].endswith("menu_lint skipped: no brain checkout found (set BRAIN_HOME)."), skipped[0][:300]
            stub_lint(Path(tmp) / "pc" / "brain", "PASS")                   # a brain folder beside the repo
            assert brain_lint(pc).lint("")["verdict"] == "PASS"
            passed = ask_menu(big, today=DAY, lint_here=pc)
            assert passed[1] == "PASS" and passed[0].splitlines()[1] == (
                "Made by code from the session cards in workshop/vaults/sessions. menu_lint: PASS."), passed[0][:300]
            os.environ["BRAIN_HOME"] = str(Path(tmp) / "pc" / "brain")      # the command line reads the lint BRAIN_HOME names
            rc, text = cli("menu", here=big)
            assert rc == 0 and text == passed[0] + "\n" and text.startswith("# Waits on Max: 7 of 67 shown\n"), text[:200]
            rc, text = cli("menu", "-n", "20", "--from", "8", here=big)
            assert rc == 0 and text.startswith("# Waits on Max: 20 of 67 shown (places 8 to 27 of the list;"), text[:200]
            rc, text = cli("menu", "--from", "66", "-n", "3", here=big)
            assert rc == 0 and text.startswith("# Waits on Max: 2 of 67 shown (places 66 to 67 of the list;"), text[:200]
            assert "(these are the last in the list)" in text and cli("menu", "--from", "0", here=big) == cli("menu", here=big)
            assert cli("menu", here=bare) == (0, "Nothing waits on Max in the session cards.\n")
            stub_lint(Path(tmp) / "strict", "FAIL")                         # BRAIN_HOME is looked in first
            os.environ["BRAIN_HOME"] = str(Path(tmp) / "strict")
            failed = ask_menu(big, today=DAY, lint_here=pc)                  # the made-up checkout still has its PASS lint beside it
            assert failed[1] == "FAIL", failed[1]
            assert failed[0].splitlines()[1].endswith("menu_lint: FAIL (item 1 no default; no reply line)."), failed[0][:300]
            rc, text = cli("menu", here=big)
            assert rc == 1 and text == failed[0] + "\n", text[:200]           # the menu is still printed; the exit code says FAIL
        finally:
            os.environ.pop("BRAIN_HOME", None) if keep_home is None else os.environ.update(BRAIN_HOME=keep_home)
        cmd, cmd2, said_file = Path(tmp) / "cmd", Path(tmp) / "cmd2", Path(tmp) / "said.jsonl"
        fixture(cmd)
        fixture(cmd2)
        fixture_talk(said_file, reply, typed=True, at="2026-12-10T09:00:00Z")
        for argv in (("answer", reply), ("answer", reply, "--transcript"), ("answer", reply, "--session", "s7")):
            rc, text = cli(*argv, here=cmd)
            assert rc == 2 and text.startswith("REFUSED: no transcript given") and not filed(cmd), (argv, text)
        rc, text = cli("answer", reply, "--session", "s7", "--transcript", str(said_file), here=cmd)
        assert rc == 0 and "1 rows added to ANSWERS.tsv" in text, text
        assert filed(cmd) == [[rows[b - 1]["key"], "01 yes", "Max", "2026-12-10T09:00:00Z", "typed:s7", code]], filed(cmd)
        rc, text = cli("answer", reply, "--transcript", str(said_file), "--session", "s8", here=cmd2)       # the flags the other way round
        assert rc == 0 and filed(cmd2)[0][4] == "typed:s8", text
        for argv in ((), ("answer",), ("menus",)):
            rc, text = cli(*argv, here=cmd)
            assert rc == 2 and "asks.py answer" in text and "REFUSED" not in text and len(filed(cmd)) == 1, (argv, text)
        print("(12) menu_lint: looked for in BRAIN_HOME, then beside the repo; its verdict is on line 2 and FAIL is the exit "
              "code of `menu`; `menu` shows 7 from place 1 unless -n and --from say otherwise; `answer` reads --transcript and "
              "--session in either order; anything else prints the help and exits 2")

        # (13) which records count as typed, and where the session id, the time and the transcript hint come from
        marks = Path(tmp) / "marks.jsonl"
        for mark in ({"origin": {"kind": "human"}}, {"turnOrigin": "human"}):                    # either mark alone is enough
            marks.write_text(json.dumps({"type": "user", **mark, "message": {"content": "hello"}}) + "\n", encoding="utf-8")
            assert typed_by_user(marks) == ([("hello", "", "marks")], "typed"), mark             # no id on the record: the file's name
        odd = [{"type": "user", "origin": "human", "message": {"content": "x"}}, {"type": "user", "turnOrigin": "human", "message": None},
               {"type": "user", "turnOrigin": "human", "message": {"content": ["a bare string"]}},
               {"type": "user", "turnOrigin": "human", "message": {"content": []}},
               {"type": "user", "turnOrigin": "human", "sessionId": "s-odd", "timestamp": "2026-12-10T09:00:00Z",
                "message": {"content": [{"type": "text", "text": "two"}, {"type": "text", "text": "blocks"}]}}]
        marks.write_text("not json\n[1, 2]\n\"words\"\n\n" + "".join(json.dumps(r) + "\n" for r in odd), encoding="utf-8")
        assert typed_by_user(marks) == ([("two\nblocks", "2026-12-10T09:00:00Z", "s-odd")], "typed")       # odd lines: passed over, no crash
        ids, late = Path(tmp) / "ids", Path(tmp) / "late"
        fixture(ids)
        fixture(late)
        keep = os.environ.pop("CLAUDE_CODE_REMOTE_SESSION_ID", None)
        try:
            rc, out = say(ids, reply, "2026-12-10T09:00:00Z", session=None)       # no --session and no cloud id: the id on the typed record
        finally:
            os.environ.update({} if keep is None else {"CLAUDE_CODE_REMOTE_SESSION_ID": keep})
        assert rc == 0 and filed(ids)[0][3:5] == ["2026-12-10T09:00:00Z", "typed:fix-talk"], filed(ids)
        rc, out = say(late, f"{code}: {b} " + "y" * 120, "yesterday")            # 120 letters are an answer; "yesterday" is no timestamp:
        assert rc == 0 and filed(late)[0][1] == "y" * 120 and STAMP.fullmatch(filed(late)[0][3]), filed(late)       # the time of filing is used
        home, keep = Path(tmp) / "home", {k: os.environ.get(k) for k in ("HOME", "USERPROFILE")}
        logs = home / ".claude" / "projects" / "p"
        logs.mkdir(parents=True)
        os.environ.update(HOME=str(home), USERPROFILE=str(home))
        try:
            none = take_answer(reply, None, here=ids, session="s9", today=DAY)
            for name, age in (("new.jsonl", 100), ("old.jsonl", 300), ("mid.jsonl", 200)):
                (logs / name).write_text("{}\n", encoding="utf-8")
                os.utime(logs / name, (1_800_000_000 - age,) * 2)
            some = take_answer(reply, None, here=ids, session="s9", today=DAY)
        finally:
            for k, v in keep.items():
                os.environ.pop(k, None) if v is None else os.environ.update({k: v})
        assert none[0] == 2 and "(none found on this machine)" in none[1][0], none
        assert some[0] == 2 and f"(newest on this machine: {logs / 'new.jsonl'})" in some[1][0] and len(filed(ids)) == 1, some
        print("(13) typed: a record with either human mark, text blocks joined; 4 odd lines and 4 odd records passed over; the "
              "session id comes from --session, the cloud id, the typed record, then the file name; with no transcript given "
              "the refusal names the newest one on the machine")

        # (14) `collect.py --selftest` runs collect's selftest and builds no page: a broken switch would rebuild the vault's pages
        #      and still exit 0, so the exit code alone cannot show it
        with contextlib.redirect_stdout(io.StringIO()) as shown:
            collect.main(["--selftest"], bare)
        assert shown.getvalue() == "collect selftest ok\n", shown.getvalue()
        assert sorted(p.name for p in bare.iterdir()) == ["ANSWERS.tsv", "PR-STATE.tsv", "SESSION-META.tsv", "cards"]
        print("(14) collect.py --selftest ran collect's selftest and wrote no page")

        # (15) to (27): Deck. Every Deck call goes to the stand-in above, named through GHM_DECK.
        box, dk = Path(tmp) / "deckbox", Path(tmp) / "dk"
        box.mkdir()
        fixture(dk)
        (box / "deck_stand_in.py").write_text(STAND_IN, encoding="utf-8")
        stand_in = f'"{sys.executable}" -I -S -B "{box / "deck_stand_in.py"}"'
        keep_env = {k: os.environ.get(k) for k in ("GHM_DECK", "DECK_SRC", "PATH")}
        os.environ.pop("DECK_SRC", None)
        os.environ["GHM_DECK"] = stand_in

        def book(edit=None):
            """The stand-in's deck.json as a dict; `edit` changes it first."""
            got = json.loads((box / "deck.json").read_text(encoding="utf-8"))
            if edit:
                edit(got)
                (box / "deck.json").write_text(json.dumps(got), encoding="utf-8")
            return got

        def press(aid, choice, at, by="max (phone)", **card):
            """What a reply leaves in Deck, written straight into the stand-in's book: the ask answered (deck/interfaces/
            control.py:121) and one control card (control.py:68-70, :449-454, :585-586). card=None: no card is left."""
            def edit(s):
                s["asks"][aid].update(status="answered", answer=choice, by=by, at=at)
                s["cards"] = [c for c in s["cards"] if not (c["verb"] == "reply" and c["params"]["id"] == aid and c["t"] == at)]
                if card.get("card", True) is not None:
                    s["seq"] += 1
                    s["cards"].append({"id": f"C{s['seq']}", "t": at, "verb": "reply", "params": {"id": aid, "choice": choice},
                                       "by": by, "from": "phone", "result": f"{aid} answered: {choice}", "ok": True,
                                       "undo": {"op": "ask_reopen", "args": {"aid": aid}}, **card})
                    del s["cards"][:-100]
            book(edit)

        def unpress(aid, at, keep_card=True):
            """What undoing a reply leaves in Deck: its card marked undone (control.py:76-80) and the ask open again
            (control.py:127-134). keep_card=False: the card has since left Deck's log."""
            def edit(s):
                card = next(c for c in s["cards"] if c["verb"] == "reply" and c["params"]["id"] == aid and not c.get("undone"))
                card["undone"] = {"t": at, "who": "max (phone)"}
                if not keep_card:
                    s["cards"].remove(card)
                s["asks"][aid] = {k: v for k, v in s["asks"][aid].items() if k not in ("answer", "by", "at")} | {"status": "open"}
            book(edit)

        def use_deck(name):
            """Name the stand-in Deck in folder `name` through GHM_DECK from here on; a new name is a new, empty Deck."""
            nonlocal box
            box = Path(tmp) / name
            box.mkdir(exist_ok=True)
            (box / "deck_stand_in.py").write_text(STAND_IN, encoding="utf-8")
            os.environ["GHM_DECK"] = f'"{sys.executable}" -I -S -B "{box / "deck_stand_in.py"}"'

        def ask_ids():
            """bullet key -> the id of its ask in the stand-in's book (the last made, when there are two)."""
            return {DECK_TAG.match(v["text"]).group(1): k for k, v in book()["asks"].items()}

        def typed(v, key, word, at):
            """A row as `answer` files it for a typed line."""
            with (v / "ANSWERS.tsv").open("a", encoding="utf-8", newline="\n") as h:
                h.write("\t".join((key, word, "Max", at, "typed:s9", "ask-0a0a0a")) + "\n")

        def tsv(v):
            return (v / "ANSWERS.tsv").read_bytes()

        def pull(v=dk, days=0):
            return deck_job(deck_pull, v, DAY + datetime.timedelta(days=days))

        try:
            # (15) push: one ask for each bullet the menu shows, with its tag, options, default and minutes
            rc, out = deck_job(deck_push, dk, DAY)
            aid = {DECK_TAG.match(v["text"]).group(1): k for k, v in book()["asks"].items()}       # bullet key -> ask id
            assert rc == 0 and len(out) == 7 and list(aid) == [r["key"] for r in rows], (out, aid)
            for i, r in enumerate(rows):
                v = book()["asks"][aid[r["key"]]]
                assert out[i] == f'{i + 1}. "{short_title(r["text"])}" -> pushed as {aid[r["key"]]}', out[i]
                assert (v["text"], v["options"]) == deck_ask(r) and len(v["text"]) <= ASK_MOST, v           # Deck holds the ask as push made it
                assert v["text"].startswith(f"[vault {r['key']}] {' '.join(r['text'].split())}"), v["text"]     # the whole bullet, not cut
                assert (v["default"], v["status"], v["minutes"]) == ("later", "open", LATER_DAYS * 24 * 60) and v["minutes"] == 10080, v
                assert v["options"] == ([] if r["held"] else r["words"]) + ["later", "done", "forget"], v     # (16) a held bullet: the three fixed words
                assert v["text"].endswith(f"(only the session that asked can act: {collect.SESSION_URL}{r['card']['id']})") == bool(r["held"]), v
            t01, t02, arch, stash = (aid[rows[num[w] - 1]["key"]] for w in ("Ticket 01", "Ticket 02", "remove archived", "stash"))
            assert book()["asks"][t01]["options"][:2] == ["01 yes", "01 no"] and len(book()["asks"][stash]["options"]) == 3
            odd = {"key": "k:00000000", "text": "x" * 500, "held": "", "card": {"id": ""}, "words": ["2", "Yes", "yes", "--json", "", "no"]}
            tag, origin = "[vault k:00000000] ", " (only the session that asked can act: see its card)"
            assert deck_ask(odd) == (tag + "x" * (ASK_MOST - len(tag) - len(CUT_NOTE)) + CUT_NOTE, ["Yes", "no", "later", "done", "forget"])
            assert deck_ask({**odd, "held": "stash"}) == (
                tag + "x" * (ASK_MOST - len(tag) - len(origin) - len(CUT_NOTE)) + CUT_NOTE + origin, list(FIXED))
            three = " ".join(["Decide this thing now."] * 15)             # 344 letters, 15 sentences: the menu cuts it, its ask does not
            assert cut(three).endswith(CUT_NOTE) and deck_ask({**odd, "text": three})[0] == tag + three
            wide_ask = deck_ask({**odd, "text": three, "held": "stash"})[0]   # with the origin note it is over 400: cut at a word
            assert wide_ask.endswith("thing" + CUT_NOTE + origin) and ASK_MOST - 6 <= len(wide_ask) <= ASK_MOST, wide_ask
            assert all(len(deck_ask({**odd, "text": "y " * n, "held": h})[0]) <= ASK_MOST for n in range(150, 200) for h in ("", "x"))
            rc, again = deck_job(deck_push, dk, DAY)
            assert rc == 0 and len(book()["asks"]) == 7 and again == [o.replace("pushed as", "already open as") for o in out], again
            rc, part = deck_job(deck_push, dk, DAY, n=2, start=3)
            assert rc == 0 and part == again[2:4] and len(book()["asks"]) == 7, part
            assert deck_job(deck_push, dk, DAY, start=9) == (0, ["No item at place 9: 7 wait on Max."])
            assert deck_job(deck_push, bare, DAY) == (0, ["Nothing waits on Max in the session cards."])
            print("(15) deck push: 7 asks, each with its [vault KEY] tag, the whole bullet (cut only past Deck's 400 letters), the "
                  "bullet's own reply words and then later, done, forget, default later, 10080 minutes; pushed again: none new; "
                  "-n and --from pick the menu's rows")
            print("(16) a held bullet's ask offers only later, done, forget and names the session that must act")

            # (17) pull files nothing for an open ask or one that ran out of time, and nothing without a person's reply card
            empty = (dk / "ANSWERS.tsv").read_bytes()
            rc, out = pull()
            assert rc == 0 and len(out) == 2 and "7 (7 open, 0 ran out" in out[0] and out[1].startswith("0 rows added"), out
            book(lambda s: s["asks"][t02].update(status="defaulted", answer="later", at="2026-12-10 09:30:00"))     # control.py:149
            rc, out = pull()
            assert rc == 0 and len(out) == 2 and "7 (6 open, 1 ran out of time (nothing filed), 0 answered" in out[0], out
            assert (dk / "ANSWERS.tsv").read_bytes() == empty
            m35, after, unc = (aid[rows[num[w] - 1]["key"]] for w in ("brain#35", "After merge", "uncommitted"))
            for shape, why in (({"by": "claude fix-1"}, "is by `claude fix-1`"), ({"undone": {"t": "2026-12-10 10:01:00", "who": "max"}}, "was undone"),
                               ({"ok": False}, "did not go through"), ({"card": None}, "no reply card"), ({"by": "maxine"}, "is by `maxine`")):
                press(m35, "done", "2026-12-10 10:00:00", **shape)
                rc, out = pull()
                assert rc == 0 and len(out) == 3 and out[0].startswith(f'{m35} `done` for "Merge brain') and "NOT written" in out[0], out
                assert why in out[0] and "does not show that a person answered" in out[0] and (dk / "ANSWERS.tsv").read_bytes() == empty, (why, out)
            print("(17) deck pull filed nothing for 6 open asks, for 1 that ran out of time, or for an answered ask whose reply "
                  "card is by a session, undone, failed, missing or by another name than max")

            # (18) an answered ask with a person's reply card is filed, with the care `answer` takes; pull twice adds nothing
            press(m35, "done", "2026-12-10 10:00:00", by="max")
            press(t01, "01 yes", "2026-12-10 10:02:00")
            press(arch, "remove archived", "2026-12-10 10:03:00", by="max (desktop)")
            press(stash, "forget", "2026-12-10 10:04:00")                       # held: a fixed word is taken
            free = deck_ask({**rows[num["uncommitted"] - 1], "held": ""})        # the ask as pushed before its session's record said
            book(lambda s: s["asks"][unc].update(text=free[0], options=free[1]))     # unpushed work: it offers the act word `yes`
            press(unc, "yes", "2026-12-10 10:05:00")                            # held now: an act word is not taken

            def more(s):                                                        # two asks no push made, each with a person's card
                for n, text in ((90, "[vault gone:00000000] A bullet that is on no card"),
                                (91, f"[vault {rows[num['After merge'] - 1]['key']}] Shall I tidy the notes?")):
                    s["asks"][f"A{n}"] = {**s["asks"][after], "text": text}
            book(more)
            press("A90", "done", "2026-12-10 10:06:00")
            press("A91", "done", "2026-12-10 10:07:00")
            rc, out = pull()
            line = {o.split(" ")[0]: o for o in out}
            assert rc == 0 and len(out) == 9 and out[-1].startswith("4 rows added to ANSWERS.tsv. Next: python -B workshop"), out
            assert len(filed(dk)) == 4 and {r[0]: r[1:] for r in filed(dk)} == {
                rows[num["Ticket 01"] - 1]["key"]: ["01 yes", "Max", "2026-12-10T10:02:00Z", f"deck:{t01}", "deck"],
                rows[num["remove archived"] - 1]["key"]: ["remove archived", "Max", "2026-12-10T10:03:00Z", f"deck:{arch}", "deck"],
                rows[num["stash"] - 1]["key"]: ["forget", "Max", "2026-12-10T10:04:00Z", f"deck:{stash}", "deck"],
                rows[num["brain#35"] - 1]["key"]: ["done", "Max", "2026-12-10T10:00:00Z", f"deck:{m35}", "deck"]}, filed(dk)
            assert line[t01].endswith("-> Max answered: a session can do it now") and "Max says done" in line[m35], out
            assert line[arch].endswith("(it must re-confirm with Max before the act)") and "Forgotten by Max" in line[stash], out
            assert "NOT written. Only the asking session can act on \"yes\"" in line[unc] and "session_fixD" in line[unc], out
            assert line["A90"] == "A90 `done` for the bullet gone:00000000 -> NOT written. That bullet no longer waits on Max", out
            assert "NOT written. The ask is not the one push makes for that bullet" in line["A91"], out
            und_dk = und_now(dk)
            assert f"[Max answered `01 yes` on 2026-12-10 in Deck (ask {t01})]" in und_dk, und_dk
            assert f"[Max answered `remove archived` on 2026-12-10 in Deck (ask {arch}): re-confirm with Max before the act]" in und_dk
            g = group_sizes(und_dk)
            assert (g["Waits on Max"], g["Max answered: a session can do it now"], g["Max says done"], g["Forgotten by Max"]) == (3, 2, 1, 1), g
            once = (dk / "ANSWERS.tsv").read_bytes()
            rc, out = pull()
            assert rc == 0 and (dk / "ANSWERS.tsv").read_bytes() == once and out[-1].startswith("0 rows added"), out
            assert ("9 (1 open, 1 ran out of time (nothing filed), 4 answered that add nothing to what is filed, 0 answered over 7 "
                    "days ago and not filed (not named again))") in out[-2], out                                # the 4 filed are not named again
            assert len(out) == 5 and sorted(o.split(" ")[0] for o in out[:3]) == sorted(["A90", "A91", unc]), out
            rc, text = cli("deck", "pull", here=dk)                             # the command line, with the real day
            assert rc == 0 and text.endswith("once that commit is merged.\n") and (dk / "ANSWERS.tsv").read_bytes() == once, text
            # the bullet whose ask ran out of time is asked again, and after `later` not for 7 days
            rc, out = deck_job(deck_push, dk, DAY)                              # 3 still wait: the refused one, Ticket 02, After merge
            new02 = next(o for o in out if "Ticket 02" in o).rsplit(" ", 1)[1]
            assert rc == 0 and sorted(o.split(" -> ")[1] for o in out if "Ticket 02" not in o) == sorted(
                [f"already open as {after}", f"pushed as A{int(new02[1:]) - 2}"]), out
            assert len(out) == 3 and new02 not in aid.values() and f"-> pushed as {new02}" in "".join(out), out
            press(new02, "later", "2026-12-10 10:10:00")
            assert pull()[1][-1].startswith("1 rows added") and filed(dk)[-1][1:] == ["later", "Max", "2026-12-10T10:10:00Z", f"deck:{new02}", "deck"]
            rc, out = deck_job(deck_push, dk, DAY)
            assert rc == 0 and len(out) == 3 and "Ticket 02" in out[-1] and "not asked: Max answered `later` on 2026-12-10" in out[-1], out
            asks_then = len(book()["asks"])
            rc, out = deck_job(deck_push, dk, DAY + datetime.timedelta(days=LATER_DAYS))
            assert rc == 0 and "pushed as" in next(o for o in out if "Ticket 02" in o) and len(book()["asks"]) == asks_then + 1, out
            print("(18) deck pull filed 4 answers that carry a person's reply card (by Max, at the card's time, via deck:ID): one "
                  "to re-confirm, one fixed word on a held bullet; not an act word on a held bullet, a bullet that no longer "
                  "waits, or an ask with other words than push writes; pulled again: 0 rows; `later` in Deck: not asked for 7 days")

            # (19) a reply undone in Deck after it was filed here: one `undo` row, once; answered again, it is filed again
            def undo(s):                                                        # control.py:76-80 and :127-134
                next(c for c in s["cards"] if c["verb"] == "reply" and c["params"]["id"] == t01)["undone"] = {"t": "2026-12-10 10:12:00", "who": "max (phone)"}
                s["asks"][t01] = {k: v for k, v in s["asks"][t01].items() if k not in ("answer", "by", "at")} | {"status": "open"}
            book(undo)
            k01 = rows[num["Ticket 01"] - 1]["key"]
            rc, out = pull()
            assert rc == 0 and out[-1].startswith("1 rows added") and f"{t01} is not answered in Deck any more" in out[0], out
            assert '`01 yes` for "Ticket 01: defs-where hook' in out[0], out[0]         # by its title, though it no longer waits
            assert "`01 yes`" in out[0] and "taken back" in out[0] and filed(dk)[-1] == [k01, "undo", "Max", "2026-12-10T10:12:00Z", f"deck:{t01}", "deck"]
            assert k01 in places(dk) and "Max answered `01 yes`" not in und_now(dk)
            twice = (dk / "ANSWERS.tsv").read_bytes()
            assert pull()[1][-1].startswith("0 rows added") and (dk / "ANSWERS.tsv").read_bytes() == twice
            press(t01, "01 no", "2026-12-10 10:13:00")
            rc, out = pull()
            assert rc == 0 and out[-1].startswith("1 rows added") and filed(dk)[-1][1:4] == ["01 no", "Max", "2026-12-10T10:13:00Z"], out
            assert f"[Max answered `01 no` on 2026-12-10 in Deck (ask {t01})]" in und_now(dk)
            print("(19) the reply undone in Deck: one `undo` row and the bullet waits again; pulled again: 0 rows; answered again: filed")

            # (20) no Deck on the machine: one line, exit 0, nothing written; and the order Deck is looked for in
            was, calm = (dk / "ANSWERS.tsv").read_bytes(), (box / "deck.json").read_bytes()
            nowhere, bin_dir, src = Path(tmp) / "nowhere", Path(tmp) / "bin", Path(tmp) / "src"
            for d in (nowhere, bin_dir, src / "deck", Path(tmp) / "pc" / "deck" / "deck"):
                d.mkdir(parents=True)
            del os.environ["GHM_DECK"]
            os.environ["PATH"] = str(nowhere)
            keep_here = HERE
            globals()["HERE"] = Path(tmp) / "pc" / "GithubMaster" / "workshop" / "vaults" / "sessions"
            try:
                assert find_deck() == (None, None)
                for job in (deck_push, deck_pull):
                    assert deck_job(job, dk, DAY) == (0, [NO_DECK])
                assert cli("deck", "push", here=dk) == (0, NO_DECK + "\n") == cli("deck", "pull", here=dk)
                assert (dk / "ANSWERS.tsv").read_bytes() == was and (box / "deck.json").read_bytes() == calm
                (Path(tmp) / "pc" / "deck" / "deck" / "__main__.py").write_text(STAND_IN, encoding="utf-8")
                assert find_deck() == ([sys.executable, "-B", "-m", "deck"], str(Path(tmp) / "pc" / "deck"))      # beside the repo
                (src / "deck" / "__main__.py").write_text(STAND_IN, encoding="utf-8")
                os.environ["DECK_SRC"] = str(src)
                assert find_deck() == ([sys.executable, "-B", "-m", "deck"], str(src))                          # DECK_SRC before that
                rc, out = deck_job(deck_push, dk, DAY, n=1)                     # `python -m deck` run in that checkout
                made = json.loads((src / "deck" / "deck.json").read_text(encoding="utf-8"))["asks"]
                assert rc == 0 and out[0].endswith("pushed as A1") and len(made) == 1 and (box / "deck.json").read_bytes() == calm, out
                for name in ("deck", "deck.cmd"):
                    (bin_dir / name).write_text("", encoding="utf-8")
                    (bin_dir / name).chmod(0o755)
                os.environ["PATH"] = str(bin_dir)
                assert find_deck() == ([shutil.which("deck")], None) and Path(find_deck()[0][0]).parent == bin_dir      # PATH before DECK_SRC
                os.environ["GHM_DECK"] = stand_in
                assert find_deck() == ([sys.executable, "-I", "-S", "-B", str(box / "deck_stand_in.py")], None)           # GHM_DECK before all
            finally:
                globals()["HERE"] = keep_here
            print("(20) no Deck found: push and pull each print one line, exit 0 and write nothing; Deck is looked for in "
                  "GHM_DECK, then on PATH, then as python -m deck in DECK_SRC, then beside the repo")

            # (21) Deck fails, hangs or prints something else: one line, exit 2, nothing written
            fresh = Path(tmp) / "fresh"
            fixture(fresh, cards=WHO_CARDS, meta=WHO_META)                      # bullets with no ask yet, so push must ask
            keep_wait = DECK_WAIT
            for mode, why in (("rubbish", "Deck: `deck asks --all --json` did not print the list of records expected"),
                              ("shape", "did not print the list"),
                              ("fail", "failed with exit code 4: deck asks: the live link is not reachable"),
                              ("slow", "did not end in 0.5 seconds"), ("no id", "did not print the id of a new ask")):
                book(lambda s: s.update(mode=mode))
                globals()["DECK_WAIT"] = 0.5 if mode == "slow" else keep_wait
                try:
                    got = [deck_job(deck_push, fresh, DAY)] + [pull()] * (mode != "no id")
                finally:
                    globals()["DECK_WAIT"] = keep_wait
                for rc, out in got:
                    assert rc == 2 and len(out) == 1 and why in out[0] and out[0].endswith(". Nothing was written to the vault."), (mode, out)
                assert (dk / "ANSWERS.tsv").read_bytes() == was and filed(fresh) == [], mode
            book(lambda s: s.pop("mode"))
            for named, why in ((str(box / "no-such-program"), "could not be run"), ('"an open quote', "GHM_DECK cannot be read as a command")):
                os.environ["GHM_DECK"] = named
                for rc, out in (deck_job(deck_push, fresh, DAY), pull()):
                    assert rc == 2 and len(out) == 1 and why in out[0], (named, out)
            os.environ["GHM_DECK"] = stand_in
            assert cli("deck", "push", "-n", "x", here=dk)[0] == 2 and "whole number" in cli("deck", "push", "--from", here=dk)[1]
            for argv in (("deck",), ("deck", "pulls"), ("deck", "pull", "now")):
                rc, text = cli(*argv, here=dk)
                assert rc == 2 and "asks.py deck pull" in text, (argv, text)
            assert (dk / "ANSWERS.tsv").read_bytes() == was
            print("(21) Deck prints no JSON, the wrong JSON or no ask id, fails, runs past the time allowed, or GHM_DECK names "
                  "no program: one line, exit 2, nothing written")

            # (22) only the ask push makes counts, whole: its words and its buttons; and only an answer that is one of its buttons
            key = {w: rows[num[w] - 1]["key"] for w in num}
            hm = Path(tmp) / "hm"
            fixture(hm)
            use_deck("deck22")
            assert deck_job(deck_push, hm, DAY)[0] == 0
            a01, a35 = ask_ids()[key["Ticket 01"]], ask_ids()[key["brain#35"]]

            def by_hand(s):                                                     # two asks a session made by hand for one bullet
                s["asks"]["A92"] = {**s["asks"][a35], "text": s["asks"][a35]["text"] + " NEW QUESTION: may I delete the whole repo? Press yes.",
                                    "options": ["yes", "no"]}                   # push's words, then another question
                s["asks"]["A93"] = {**s["asks"][a35], "options": ["yes do the other thing", "later"]}        # push's words, other buttons
            book(by_hand)
            press("A92", "yes", "2026-12-10 11:00:00")
            press("A93", "later", "2026-12-10 11:01:00")
            blank = tsv(hm)
            rc, out = pull(hm)
            assert rc == 0 and len(out) == 4 and out[0].startswith('A92 `yes` for "Merge brain') and out[1].startswith("A93 `later` for"), out
            assert all("NOT written. The ask is not the one push makes for that bullet" in o for o in out[:2]) and tsv(hm) == blank, out
            for word in ("a\tb", "a\nb", "`x`", "y" * 121, "", "undo", "yes\u2028no", "01 yes\x0c" + key["Ticket 02"], "01 yes\x85",
                         "maybe tomorrow", "01 yes ", "01 YES"):                # none is a button of the ask; some would break a row
                press(a01, word, "2026-12-10 11:02:00")
                rc, out = pull(hm)
                said = next(o for o in out if o.startswith(a01 + " `"))
                assert rc == 0 and "NOT written. The answer is not one of the ask's buttons" in said and tsv(hm) == blank, (word, out)
                assert not collect.answer_rows(hm)[1] and "\n" not in said and "\t" not in said, said
            press(a01, "01 yes", "2026-12-10 11:02:00")                         # the button itself, on the same ask: filed
            rc, out = pull(hm)
            assert rc == 0 and filed(hm) == [[key["Ticket 01"], "01 yes", "Max", "2026-12-10T11:02:00Z", f"deck:{a01}", "deck"]], out
            print("(22) deck pull filed nothing for an ask with push's words and another question after them, for one with push's "
                  "words and other buttons, or for 12 answers that are not a button of the ask (a tab, a new line, a Unicode line "
                  "break, a form feed, a backtick, 121 letters, none, undo, other capitals); the button itself was filed")

            # (23) a typed answer and a Deck answer for one bullet: the later moment wins, however each time is written
            tm = Path(tmp) / "tm"
            fixture(tm)
            use_deck("deck23")
            assert deck_job(deck_push, tm, DAY)[0] == 0
            aid = ask_ids()
            typed(tm, key["Ticket 01"], "later", "2026-12-10T10:02:00.900Z")    # typed 0.9 s after the press: read as text, its
            press(aid[key["Ticket 01"]], "01 yes", "2026-12-10 10:02:00")       # stamp would sort before the press
            typed(tm, key["Ticket 02"], "later", "2026-12-10T12:00:00.000Z")
            press(aid[key["Ticket 02"]], "done", "2026-12-10 10:03:00")
            was = tsv(tm)
            rc, out = pull(tm)
            assert rc == 0 and len(out) == 2 and "5 open, 0 ran out of time (nothing filed), 2 answered that add nothing" in out[0], out
            assert tsv(tm) == was and collect.answer_rows(tm)[0][key["Ticket 01"]]["answer"] == "later"
            typed(tm, key["remove archived"], "later", "2026-12-10T09:00:00.000Z")       # typed before the press: the press is filed
            press(aid[key["remove archived"]], "remove archived", "2026-12-10 10:04:00")
            rc, out = pull(tm)
            assert rc == 0 and out[-1].startswith("1 rows added") and collect.answer_rows(tm)[0][key["remove archived"]] == {
                "answer": "remove archived", "by": "Max", "at": "2026-12-10T10:04:00Z", "via": f"deck:{aid[key['remove archived']]}", "menu": "deck"}
            typed(tm, key["brain#35"], "done", "2026-12-10T09:00:00.000Z")      # answered by a typed line; the ask stayed on Max's screens
            press(aid[key["brain#35"]], "forget", "2026-12-10 10:05:00")        # and he pressed something else there later
            typed(tm, key["After merge"], "done", "2026-12-10T09:00:00.000Z")
            press(aid[key["After merge"]], "done", "2026-12-10 10:06:00")       # the same answer again: nothing to say
            was = tsv(tm)
            rc, out = pull(tm)
            assert rc == 0 and len(out) == 3 and tsv(tm) == was and out[0] == (
                f'{aid[key["brain#35"]]} `forget` for "Merge brain35 (click Ready for review, Merge pull request" -> NOT written. Two '
                "answers from Max: `done`, filed at 2026-12-10T09:00:00.000Z (typed:s9), stands; this one, pressed in Deck at "
                "2026-12-10T10:05:00Z, is newer. Ask Max which one holds before any act on that bullet"), out
            assert "4 answered that add nothing to what is filed, 0 answered over 7 days ago" in out[1], out[1]
            assert pull(tm, days=6)[1][0] == out[0] and tsv(tm) == was          # named for 7 days from the press, then counted
            rc, out = pull(tm, days=7)
            assert rc == 0 and len(out) == 2 and "1 answered over 7 days ago and not filed (not named again)" in out[0] and tsv(tm) == was, out
            a_st, k_st = aid[key["stash"]], key["stash"]                        # undone and pressed again in one second: the new press is filed
            press(a_st, "done", "2026-12-10 10:07:00")
            assert pull(tm)[1][-1].startswith("1 rows added")
            unpress(a_st, "2026-12-10 10:08:00")
            assert pull(tm)[1][-1].startswith("1 rows added") and filed(tm)[-1][:4] == [k_st, "undo", "Max", "2026-12-10T10:08:00Z"]
            press(a_st, "forget", "2026-12-10 10:08:00")
            rc, out = pull(tm)
            assert rc == 0 and out[-1].startswith("1 rows added") and collect.answers(tm)[k_st]["answer"] == "forget", (out, filed(tm))
            was = tsv(tm)
            assert pull(tm)[1][-1].startswith("0 rows added") and tsv(tm) == was
            a_un, k_un = aid[key["uncommitted"]], key["uncommitted"]            # `later` pressed in Deck, then a typed line half a second on
            press(a_un, "later", "2026-12-10 10:09:00")
            assert pull(tm)[1][-1].startswith("1 rows added")
            now7 = places(tm)[:7]
            rc, out = say(tm, f"{menu_code(now7)}: {now7.index(k_un) + 1} done", "2026-12-10T10:09:00.500Z")
            assert rc == 0 and "Max says done" in out[0] and collect.answers(tm)[k_un]["via"] == "typed:s9", out
            print("(23) a typed answer newer than the press in Deck (by 0.9 s too): nothing filed; older: the press is filed; an "
                  "older typed answer that says something else: not written, both named with their times, for 7 days; undone "
                  "and pressed again in one second: filed; a line typed half a second after a press in Deck: filed")

            # (24) two Decks and one vault: an answer filed from another Deck's ask is not taken back by an open ask with the same id
            va, vb = Path(tmp) / "va", Path(tmp) / "vb"
            fixture(va)
            fixture(vb)
            use_deck("deck24a")
            assert deck_job(deck_push, va, DAY)[0] == 0
            a01 = ask_ids()[key["Ticket 01"]]
            press(a01, "01 yes", "2026-12-10 10:02:00")
            assert pull(va)[1][-1].startswith("1 rows added")
            use_deck("deck24b")                                                 # another machine's Deck: the same menu gets the same ids
            assert deck_job(deck_push, vb, DAY)[0] == 0 and ask_ids()[key["Ticket 01"]] == a01
            shutil.copyfile(va / "ANSWERS.tsv", vb / "ANSWERS.tsv")             # the commit with the answer is merged
            was = tsv(vb)
            for more in (None, lambda: (press(a01, "01 no", "2026-12-10 10:01:00"), unpress(a01, "2026-12-10 10:01:30"))):
                if more:
                    more()                                                      # an undone reply card of another moment is no proof either
                rc, out = pull(vb)
                assert rc == 0 and len(out) == 3 and tsv(vb) == was and collect.answers(vb)[key["Ticket 01"]]["answer"] == "01 yes", out
                assert out[0].startswith(f'{a01} is open in this Deck, and `01 yes` for "Ticket 01: defs-where hook') and (
                    f"is filed as deck:{a01} -> nothing is taken back: this Deck's card log holds no undone reply card of "
                    "2026-12-10T10:02:00Z for it") in out[0], out[0]
            use_deck("deck24a")                                                 # the first Deck: the reply undone, its card gone from the log
            unpress(a01, "2026-12-10 10:04:00", keep_card=False)
            was = tsv(va)
            rc, out = pull(va)
            assert rc == 0 and len(out) == 3 and "nothing is taken back" in out[0] and tsv(va) == was, out
            print("(24) two Decks, one vault: an open ask with the id of an answer filed from the other Deck took nothing back; "
                  "nor did an undone card of another moment, or an undo whose card has left the log")

            # (25) push asks nothing while Deck holds a press by Max that is not filed: each ask takes a place in Deck's card log
            pv = Path(tmp) / "pv"
            fixture(pv)
            use_deck("deck25")
            rc, out = deck_job(deck_push, pv, DAY, n=3)
            a0 = ask_ids()[rows[0]["key"]]
            assert rc == 0 and len(book()["asks"]) == 3 and out[0].endswith(f"pushed as {a0}"), out
            press(a0, "done", "2026-12-10 10:02:00")
            for span in ({}, {"n": 3}, {"n": 2, "start": 4}):
                rc, out = deck_job(deck_push, pv, DAY, **span)
                assert rc == 0 and len(out) == 1 and len(book()["asks"]) == 3 and not filed(pv), (span, out)
                assert out[0].startswith(f"Nothing was asked: what Max pressed in Deck is not filed yet ({a0}). Run `asks.py "
                                         "deck pull` first"), out
            assert pull(pv)[1][-1].startswith("1 rows added")
            rc, out = deck_job(deck_push, pv, DAY)                              # filed: the 6 that wait are asked
            assert rc == 0 and [o.split(" -> ")[1].rsplit(" ", 1)[0] for o in out] == ["already open as"] * 2 + ["pushed as"] * 4, out
            assert len(book()["asks"]) == 7
            unpress(a0, "2026-12-10 10:03:00")                                  # an undo that is not filed stops push too
            rc, out = deck_job(deck_push, pv, DAY)
            assert rc == 0 and len(out) == 1 and out[0].startswith(f"Nothing was asked: what Max pressed in Deck is not filed yet ({a0})"), out
            assert len(book()["asks"]) == 7
            assert pull(pv)[1][-1].startswith("1 rows added") and filed(pv)[-1][1] == "undo"
            rc, out = deck_job(deck_push, pv, DAY)
            assert rc == 0 and len(out) == 7 and out[0].endswith(f"already open as {a0}") and len(book()["asks"]) == 7, out
            print("(25) deck push with a press by Max (an answer, or an undo) that is not filed: one line, no ask made; after "
                  "deck pull it asks")

            # (26) ANSWERS.tsv cannot be written: the lines, one line that says so, exit 2, and the file is as it was
            press(next(k for k, v in book()["asks"].items() if v["status"] == "open" and k != a0), "later", "2026-12-10 10:10:00")
            (pv / "ANSWERS.tsv.new").mkdir()                                    # the place the new file is written to is taken
            was = tsv(pv)
            rc, out = pull(pv)
            assert rc == 2 and len(out) == 3 and "at the back of the list" in out[0] and tsv(pv) == was, out
            assert out[2] == next(o for o in out if o.startswith("ANSWERS.tsv could not be written (")) and out[2].endswith(
                "none of the 1 rows named above was added, and the file is as it was. Nothing was written to the vault."), out
            (pv / "ANSWERS.tsv.new").rmdir()
            rc, out = pull(pv)
            assert rc == 0 and out[-1].startswith("1 rows added") and tsv(pv).startswith(was) and not (pv / "ANSWERS.tsv.new").exists(), out
            print("(26) ANSWERS.tsv could not be written: exit 2, the rows named and one line that none was added; the file as "
                  "it was; written at the next pull")

            # (27) a file of the vault that cannot be read (a card, ANSWERS.tsv): one line, exit 2, no ask made, nothing written
            rv = Path(tmp) / "rv"
            fixture(rv)
            use_deck("deck27")
            rc, out = deck_job(deck_push, rv, DAY, n=2)
            a1 = ask_ids()[rows[0]["key"]]
            assert rc == 0 and len(book()["asks"]) == 2, out
            press(a1, "later", "2026-12-10 10:02:00")                           # so pull has a row to file
            good, asked, names = tsv(rv), (box / "deck.json").read_bytes(), sorted(p.name for p in rv.iterdir())
            for bad in (rv / "cards" / "2026-12-09_unread00.md", rv / "ANSWERS.tsv"):
                if bad.exists():
                    bad.unlink()
                bad.mkdir()                                                     # a folder where a file is read: no system reads it
                try:
                    got = [deck_job(deck_push, rv, DAY), pull(rv), cli("deck", "push", here=rv), cli("deck", "pull", here=rv)]
                finally:
                    bad.rmdir()
                    (rv / "ANSWERS.tsv").write_bytes(good)
                for rc, out in got:
                    lines = out if isinstance(out, list) else out.splitlines()      # the job's lines; what the command printed
                    assert rc == 2 and len(lines) == 1 and lines[0].startswith("The vault could not be read ("), (bad.name, out)
                    assert bad.name in lines[0] and lines[0].endswith("). Nothing was written to the vault."), (bad.name, out)
                assert (box / "deck.json").read_bytes() == asked and sorted(p.name for p in rv.iterdir()) == names, bad.name
            rc, out = pull(rv)                                                  # readable again: the press is filed
            assert rc == 0 and out[-1].startswith("1 rows added") and tsv(rv).startswith(good) and len(filed(rv)) == 1, out
            print("(27) a card or an ANSWERS.tsv that cannot be read: deck push and deck pull each print one line and exit 2; "
                  "no ask made, nothing written; readable again, pull filed the answer")
        finally:
            for k, v in keep_env.items():
                os.environ.pop(k, None) if v is None else os.environ.update({k: v})
    print("asks selftest ok")
    return 0


def main(argv, here=HERE):
    """here: the vault folder (the selftest gives a made-up one)."""
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass
    if "--selftest" in argv:
        return selftest()
    push = argv[:2] == ["deck", "push"]
    if argv[:1] == ["menu"] or push:
        try:
            n, start = (int(argv[argv.index(flag) + 1]) if flag in argv else std for flag, std in (("-n", 7), ("--from", 1)))
        except (ValueError, IndexError):
            print(("deck push" if push else "menu") + ": -n and --from each take a whole number, as in `asks.py menu -n 20 --from 8`.")
            return 2
        if push:
            rc, out = deck_job(deck_push, here, n=n, start=start)
            print("\n".join(out))
            return rc
        text, verdict = ask_menu(here, n, start, look=live_state if here == HERE else None)     # a made-up vault asks no one
        print(text)
        return 1 if verdict == "FAIL" else 0
    if argv == ["deck", "pull"]:
        rc, out = deck_job(deck_pull, here)
        print("\n".join(out))
        return rc
    if argv[:1] == ["answer"] and len(argv) > 1:
        path = Path(argv[argv.index("--transcript") + 1]) if "--transcript" in argv[:-1] else None
        session = argv[argv.index("--session") + 1] if "--session" in argv[:-1] else None
        rc, out = take_answer(argv[1], path, here, session)
        print("\n".join(out))
        return rc
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
