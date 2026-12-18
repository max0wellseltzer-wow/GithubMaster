"""Waits-on-Max as a short menu, and Max's one reply line carried back into the vault.

Run from the GithubMaster folder:
  python -B workshop/vaults/sessions/asks.py menu [-n 7] [--from 1]
  python -B workshop/vaults/sessions/asks.py answer "<the line Max typed>" --transcript PATH [--session ID]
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

The reply line:   ask-3fa2c1: 1 remove archived; 2 01 yes; 3 later
  ask-3fa2c1  names the menu (6 hex made from the bullets it shows). No bullet holds such a word, so a line
              without it ("01 yes") is never read as a reply. A line for a menu that has since changed is refused.
  N words     pieces end at ";" or at a new line, never at a comma. N is the menu number with no leading zero;
              every word after it is the answer, so "2 01 yes" answers item 2 with "01 yes". A reply where a comma,
              a menu number and a word follow an answer ("1 yes, 3 later") is refused whole. Items left out stay.
  later       ask me again: the bullet keeps waiting at the back of the list for 7 days, then returns to its place.
  done / forget I did it / forget the bullet (nothing it names is done). Anything else is passed on as the answer.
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
REPLY = re.compile(r"(ask-[0-9a-f]{6}):\s*(\S.*)", re.S)
PIECE = re.compile(r"([1-9]\d?)\s+(\S.*)")
NEXT_ITEM = re.compile(r",\s*([1-9]\d?)\s+\S")   # inside one answer: a comma used where ";" was meant
STAMP = re.compile(r"\d{4}-\d\d-\d\dT[\d:.]+(?:Z|[+-]\d\d:\d\d)?")
SESSION_ID = re.compile(r"[\w.-]{1,80}")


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


def brain_lint():
    """brain's menu_lint module, loaded by path (BRAIN_HOME, else a brain folder beside GithubMaster), or None."""
    for home in (os.environ.get("BRAIN_HOME"), HERE.parents[3] / "brain"):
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
        text, note = text[:most].rsplit(" ", 1)[0], " (cut; the rest is in the card)"
    ends = [m.end() for m in ENDS.finditer(text)]
    if len(ends) > 2:
        text, note = text[:ends[1]], " (cut; the rest is in the card)"
    return text + note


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


def ask_menu(here=HERE, n=7, start=1, today=None):
    """-> (menu text, the lint verdict or None when no brain checkout is found). start: the place in the list of
    the first item shown, counted from 1; the items are numbered from 1 in every menu."""
    rows, lost = vault(here, today)
    if not rows:
        return "Nothing waits on Max in the session cards.", None
    first = max(1, start) - 1
    shown, states = rows[first:first + min(max(1, n), 99)], pr_states(here)      # the reply grammar and the lint stop at 99
    if not shown:
        return f"No item at place {start}: {len(rows)} wait on Max.", None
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
    lint, note, verdict = brain_lint(), "menu_lint skipped: no brain checkout found (set BRAIN_HOME).", None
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


def read_reply(text):
    """The message as typed -> (menu name, {number: answer}), or (menu name, None) for `ask-xxxxxx: undo`.
    An item ends at ";" or at a new line. ValueError says in plain words what is wrong."""
    m = REPLY.fullmatch(str(text).strip().strip(QUOTES).strip())
    if not m:
        raise ValueError('the line must start with the menu\'s name (ask- and 6 letters or digits, then ":"); without it a '
                         'line is not read as a reply')
    code, got = m.group(1), {}
    if squash(m.group(2)).lower() == UNDO:
        return code, None
    for part in filter(None, (" ".join(p.split()) for p in re.split(r"[;\n]", m.group(2)))):
        p = PIECE.fullmatch(part)
        if not p:
            raise ValueError(f'"{part}" must start with a menu number (1 to 99, no leading zero) and then the answer')
        i, word = int(p.group(1)), p.group(2).strip()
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
    at = hit[-1][1] if STAMP.fullmatch(hit[-1][1]) else datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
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
            said = f"{i} `{word}` for \"{short_title(r['text'])}\""
            if r["held"] and word.lower() not in FIXED:
                picks.append((None, word, said, f"NOT written. Only the asking session can act on \"{word}\": answer it there, "
                              f"{collect.SESSION_URL}{r['card']['id']}"))
                continue
            risky = collect.NO_UNDO.search(word) or collect.NO_UNDO.search(r["text"])
            picks.append((r["key"], word, said, {
                "later": f"stays in Waits on Max, at the back of the list; asked again after {LATER_DAYS} days",
                "done": "Max says done", "forget": "Forgotten by Max: the bullet is forgotten, nothing it names is done"}.get(
                    word.lower(), "Max answered: a session can do it now" + (" (it must re-confirm with Max before the act)" if risky else ""))))
    new, out = [], []
    for key, word, said, means in picks:
        if key and key in have and have[key]["at"] >= at:      # an old line run again must not read as newly filed
            means = f"NOT written. A row with the same or a newer time ({have[key]['at']}) is already filed for it"
        elif key:
            new.append("\t".join((key, word, "Max", at, f"{rule}:{sid}", code)))
        out.append(f"{said} -> {means}")
    f = here / "ANSWERS.tsv"
    old = f.read_text(encoding="utf-8") if f.exists() else TSV_HEAD
    with f.open("w", encoding="utf-8", newline="\n") as h:
        h.write(old + ("" if old.endswith("\n") else "\n") + "".join(row + "\n" for row in new))
    return 0, out + [f"{len(new)} rows added to ANSWERS.tsv. Next: python -B workshop/vaults/sessions/collect.py, then commit "
                     "ANSWERS.tsv and UNDONE.md. Other sessions see the answers once that commit is merged."
                     + (f' Filed wrong? Max types "{code}: {UNDO}" as one whole message and these rows are taken back.'
                        if new and got is not None else "")]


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


def fixture(folder, extra=0):
    """Write the fixture vault into folder; extra adds that many plain [max] bullets on one older card."""
    (folder / "cards").mkdir(parents=True, exist_ok=True)
    cards = dict(FIX_CARDS)
    if extra:
        cards["2026-11-01_padding0.md"] = ("Old session", "session_fixE", [f"[max] Decide old item number {i}." for i in range(extra)])
    for name, (title, sid, bullets) in cards.items():
        text = f"# {title}\n- id: {sid}\n- dates: {name[:10]} to {name[:10]} | status: BLOCKED | kind: k\n- repo: GithubMaster\n\n"
        (folder / "cards" / name).write_text(text + "## Left undone\n" + "".join(f"- {b}\n" for b in bullets), encoding="utf-8")
    (folder / "SESSION-META.tsv").write_text("# id\trepos\tbranches\tunpushed_work\n" + "".join(
        f"{sid}\tGithubMaster\tb\t{flag}\t\t\t\t\t\n" for sid, flag in FIX_META.items()), encoding="utf-8")
    (folder / "PR-STATE.tsv").write_text("# repo\tpr\tstate\nbrain\t35\topen-draft\nGithubMaster\t7\tmerged\n", encoding="utf-8")
    (folder / "ANSWERS.tsv").write_text(TSV_HEAD, encoding="utf-8")


def fixture_talk(path, line, typed, at="2026-12-10T08:00:00.000Z"):
    """A transcript where `line` sits in a tool result, a skill body, two machine-made prompts, an assistant
    message and inside a longer typed message; with typed=True it is also one whole message typed at `at`."""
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
        reply99 = ask_menu(wide, 99, today=DAY)[0].splitlines()[-1].split('"')[1]
        assert len(reply99) > 900 and reply99.count(" later") == 99, reply99[:80]
        rc, out = say(wide, reply99, "2026-12-10T09:00:00Z")
        assert rc == 0 and len(filed(wide)) == 99 and "99 rows added" in out[-1], out[-1]
        assert places(wide)[:8] == [r["key"] for r in line0[99:]] and places(wide, 7) == [r["key"] for r in line0]
        print(f"(7) the 99-item menu's own reply line ({len(reply99)} letters) was filed: 99 rows")

        # (8) one answer per line is read as typed; a comma between items is refused; `undo` takes a reply back
        nl = Path(tmp) / "nl"
        fixture(nl)
        a, b, c = num["remove archived"], num["Ticket 01"], num["Ticket 02"]
        for bad, why in ((f"{code}: {a} remove archived, {b} 01 yes, {c} later", "comma"), (f"{code}: ;", "answers no item"),
                         (f"{code}: ; ;", "answers no item"), (f"{code}: {b} undo", "whole reply"),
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
        print("(8) three answers typed one per line: 3 rows; a comma between items, a reply with no item and `N undo`: "
              "refused; `ask-xxxxxx: undo` took the 3 rows back and the menu could be answered again")

        # (8b) `drop` is an answer to the bullet (an act), never the word that forgets it: the stash bullet says "dropped"
        dr = Path(tmp) / "dr"
        fixture(dr)
        st, c = num["stash"], num["Ticket 02"]
        rc, out = say(dr, f"{code}: {st} drop; {c} drop", "2026-12-10T09:00:00Z")
        assert rc == 0 and "answer it there" in out[0] and "NOT written" in out[0], out      # the held stash: only its session
        assert {r[0]: r[1] for r in filed(dr)} == {rows[c - 1]["key"]: "drop"}, filed(dr)
        und_dr = und_now(dr)
        assert group_sizes(und_dr).get("Forgotten by Max", 0) == 0, und_dr
        assert "[Max answered `drop` on 2026-12-10 in session s9: re-confirm with Max before the act]" in und_dr, und_dr
        print("(8b) `N drop` is filed as an answer to re-confirm, not as forget; on a held bullet it is not written")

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
    print("asks selftest ok")
    return 0


def main(argv):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass
    if "--selftest" in argv:
        return selftest()
    if argv[:1] == ["menu"]:
        try:
            n, start = (int(argv[argv.index(flag) + 1]) if flag in argv else std for flag, std in (("-n", 7), ("--from", 1)))
        except (ValueError, IndexError):
            print("menu: -n and --from each take a whole number, as in `asks.py menu -n 20 --from 8`.")
            return 2
        text, verdict = ask_menu(HERE, n, start)
        print(text)
        return 1 if verdict == "FAIL" else 0
    if argv[:1] == ["answer"] and len(argv) > 1:
        path = Path(argv[argv.index("--transcript") + 1]) if "--transcript" in argv[:-1] else None
        session = argv[argv.index("--session") + 1] if "--session" in argv[:-1] else None
        rc, out = take_answer(argv[1], path, HERE, session)
        print("\n".join(out))
        return rc
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
