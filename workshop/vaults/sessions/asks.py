"""Waits-on-Max as a short menu, and Max's one reply line carried back into the vault.

Run from the GithubMaster folder:
  python -B workshop/vaults/sessions/asks.py menu [-n 7]
  python -B workshop/vaults/sessions/asks.py answer "<the line Max typed>" --transcript PATH [--session ID]
  python -B workshop/vaults/sessions/asks.py --selftest

menu    prints the top [max] bullets of the cards as a decision menu (the shape brain's decision-menu lint
        accepts), made by code: no model writes or shortens anything. Each item says what Max does, NOW or LATER,
        the default, and its kind. "anywhere": any session can act on the answer. "origin session only": the act
        needs things only the asking session's machine holds, so the item prints that session's link instead.
answer  takes the line only when it is a whole message the user typed in the transcript named. A line found
        only in a tool result, a skill body or a machine-made prompt is refused; so is a call with no transcript.
        This stops accidents and pasted-in text. It does not stop forgery: a session can write its own transcript.
        Accepted answers are added to ANSWERS.tsv; collect.py then moves the bullets. No card is edited.

The reply line:   ask-3fa2c1: 1 remove archived; 2 01 yes; 3 later
  ask-3fa2c1  names the menu (6 hex made from the bullets it shows). No bullet holds such a word, so a line
              without it ("01 yes") is never read as a reply. A line for a menu that has since changed is refused.
  N words     pieces are split at ";" only. N is the menu number with no leading zero; every word after it is
              the answer, so "2 01 yes" answers item 2 with "01 yes". Items left out stay as they are.
  later / done / drop   alone, they mean: ask me again / I did it / forget it. Anything else is passed on.
"""
import datetime
import hashlib
import importlib.util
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
TSV_HEAD = "# key\tanswer\tby\tat\tvia\t(rows added by asks.py answer; for one key the latest `at` wins)\n"
FIXED = ("later", "done", "drop")
SAYS = re.compile(r"\b(?:reply|say|type|answer|tell (?:it|the session))\b[^`\"'\u201c.;]{0,30}", re.I)
WORD = re.compile(r"`([^`]+)`|\"([^\"]+)\"|\u201c([^\u201d]+)\u201d|(?<![A-Za-z0-9])'([^']+)'")
MORE = re.compile(r"\s*,?\s*(?:or|and)\s+(?:(?:say|type|reply)\s+)?", re.I)
NAMED = re.compile(r"\s+to\s+(?=[`\"\u201c'])")       # tell the session "its name" to "the answer": skip the name
STEP2 = re.compile(r"(?:after|once|when|then)\b[^,:.;(]*", re.I)
ENDS = re.compile(r"[.!?](?=\s|$)")              # what the lint counts as the end of a sentence
REPLY = re.compile(r"(ask-[0-9a-f]{6}):\s*(\S.*)")
PIECE = re.compile(r"([1-9]\d?)\s+(\S.*)")


def squash(text):
    """One line, single spaces, no quotes around it: how a typed message and the line given are compared."""
    return " ".join(str(text).split()).strip("\"'\u201c\u201d").strip()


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
            if word not in out and word.lower() not in FIXED and len(word) <= 60 and not re.search(r"[;\t`]", word):
                out.append(word)
            more = MORE.match(text, pos)
            if not more:
                break
            pos = more.end()
    return out


def waiting(here=HERE):
    """Every bullet that waits on Max, in menu order: never answered first, then those that name their own reply
    words, then newest card first. Bullets Max answered `later` go to the back, so the menu moves on."""
    return vault(here)[0]


def vault(here=HERE):
    """-> (the waiting bullets in menu order, the answers in ANSWERS.tsv that match no bullet now)."""
    said, meta = collect.answers(here), collect.session_meta(here) or {}
    cards = load(here)
    rows = [r for r in collect.undone(cards, pr_states(here), said, meta) if r["group"] == "max"]
    for i, r in enumerate(rows):
        r.update(words=reply_words(r["text"]), order=i, unpushed=meta.get(r["card"]["id"], [""] * 4)[3] == "true")
    rows.sort(key=lambda r: (r["answer"] is not None, not r["words"], r["order"]))
    return rows, collect.lost_answers(cards, said)


def menu_code(keys):
    return "ask-" + hashlib.sha1("\n".join(keys).encode("utf-8")).hexdigest()[:6]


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
    title = re.sub(r"[`*#]", "", text)
    title = (title[:60].rsplit(" ", 1)[0] if len(title) > 60 else title).rstrip(" .,;:(")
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
    return [f"## {i}. {title}", f"- Meaning: {cut(text)}", f"- You do: {do}", f"- When: {when}",
            f"- Default: `{i} later` (nothing changes; it is asked again).", f"- Kind: {kind}",
            f"- From: {c['title']}, {c['dates'].split(' to ')[0]} (cards/{c['file']})", ""]


def ask_menu(here=HERE, n=7):
    """-> (menu text, the lint verdict or None when no brain checkout is found)."""
    rows, lost = vault(here)
    if not rows:
        return "Nothing waits on Max in the session cards.", None
    shown, states = rows[:min(max(1, n), 99)], pr_states(here)        # the reply grammar and the lint stop at 99
    head = [f"# Waits on Max: {len(shown)} of {len(rows)} shown",
            "Each item also takes `N later` (ask me again), `N done` (you did it) or `N drop` (forget it). "
            "Leave an item out and nothing changes for it.",
            "An answer that holds discard, delete, remove or drop is re-confirmed with you by the session that acts.",
            "Session: give Max's line, as he typed it, to `asks.py answer \"<line>\" --transcript <this session's transcript>`.", ""]
    body = [ln for i, r in enumerate(shown, 1) for ln in menu_item(i, r, states)]
    if len(rows) > len(shown):
        body.append(f"Not shown: {len(rows) - len(shown)} more wait on Max (`asks.py menu -n 20` shows more).")
    if lost:
        body.append(f"{len(lost)} answers match no bullet now (the card changed); they are listed at the end of UNDONE.md.")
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
    """Transcript file -> ([(text, at, session id)] of whole messages the user typed, the rule that picked them).
    Typed = a user record that is not a tool result, not a skill body (isMeta), not a side chain, and whose origin
    mark says human. A transcript with no origin marks at all (an older format) falls back to: plain text that
    does not start with "<"; the rule is then named typed-unmarked, and it is written into the row."""
    human, plain, marks = [], [], False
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
            rec = (text, str(r.get("timestamp") or ""), str(r.get("sessionId") or Path(path).stem))
            if (kind or turn) == "human":
                human.append(rec)
            elif not kind and not turn and not text.lstrip().startswith("<"):
                plain.append(rec)
    return (human, "typed") if marks else (plain, "typed-unmarked")


def read_reply(line):
    """'ask-xxxxxx: 1 words; 2 words' -> (code, {number: answer}). ValueError says in plain words what is wrong."""
    m = REPLY.fullmatch(squash(line))
    if not m or len(squash(line)) > 400:
        raise ValueError('the line must be at most 400 letters and start with the menu\'s name (ask- and 6 letters or digits, '
                         'then ":"); without it a line is not read as a reply')
    got = {}
    for part in filter(None, (p.strip() for p in m.group(2).split(";"))):
        p = PIECE.fullmatch(part)
        if not p:
            raise ValueError(f'"{part}" must start with a menu number (1 to 99, no leading zero) and then the answer')
        i, word = int(p.group(1)), p.group(2).strip()
        if i in got:
            raise ValueError(f"item {i} is answered twice")
        if len(word) > 120 or "`" in word or "\t" in word:
            raise ValueError(f"the answer for item {i} is over 120 letters or holds a backtick or a tab")
        got[i] = word
    return m.group(1), got


def take_answer(line, transcript, here=HERE, session=None):
    """-> (exit code, lines to print). Writes ANSWERS.tsv rows only when the line is Max's own and fits the menu."""
    line, end = squash(line), " Nothing was written."
    if transcript is None:
        found = sorted(Path.home().joinpath(".claude", "projects").glob("*/*.jsonl"), key=lambda f: f.stat().st_mtime)
        hint = f"newest on this machine: {found[-1]}" if found else "none found on this machine"
        return 2, ["REFUSED: no transcript given, so the line cannot be checked against what the user typed." + end
                   + f" Give --transcript PATH ({hint})."]
    if not Path(transcript).is_file():
        return 2, [f"REFUSED: transcript not found: {transcript}." + end]
    typed, rule = typed_by_user(transcript)
    hit = [t for t in typed if squash(t[0]) == line]
    if not hit:
        return 2, [f"REFUSED: that line is not a whole message the user typed in {Path(transcript).name} (a tool result, a skill "
                   "body, a machine-made prompt or part of a longer message does not count)." + end]
    try:
        code, got = read_reply(line)
    except ValueError as e:
        return 2, [f"REFUSED: {e}." + end]
    rows = waiting(here)
    keys = [r["key"] for r in rows]
    n = next((k for k in range(1, len(keys) + 1) if menu_code(keys[:k]) == code), None)
    if n is None:
        return 2, ["REFUSED: this line answers a menu that is no longer the current one (the list changed, or the line was "
                   "used already)." + end + " Print the menu again."]
    if max(got) > n:
        return 2, [f"REFUSED: there is no item {max(got)} in that menu (it shows {n})." + end]
    at = hit[-1][1] or datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    via = f"{rule}:{session or os.environ.get('CLAUDE_CODE_REMOTE_SESSION_ID') or hit[-1][2]}"
    new, out = [], []
    for i, word in sorted(got.items()):
        r = rows[i - 1]
        if r["held"] and word.lower() not in FIXED:
            out.append(f"{i}: NOT written. Only the asking session can act on \"{word}\": answer it there, "
                       f"{collect.SESSION_URL}{r['card']['id']}")
            continue
        new.append("\t".join((r["key"], word, "Max", at, via)))
        risky = collect.NO_UNDO.search(word) or collect.NO_UNDO.search(r["text"])
        out.append(f"{i}: `{word}` -> " + {"later": "stays in Waits on Max, asked again later", "done": "Max says done",
                                           "drop": "Dropped by Max"}.get(word.lower(), "Max answered: a session can do it now"
                                           + (" (it must re-confirm with Max before the act)" if risky else "")))
    f = here / "ANSWERS.tsv"
    old = f.read_text(encoding="utf-8") if f.exists() else TSV_HEAD
    with f.open("w", encoding="utf-8", newline="\n") as h:
        h.write(old + ("" if old.endswith("\n") else "\n") + "".join(row + "\n" for row in new))
    return 0, out + [f"{len(new)} rows added to ANSWERS.tsv. Next: python -B workshop/vaults/sessions/collect.py, then commit "
                     "ANSWERS.tsv and UNDONE.md. Other sessions see the answers once that commit is merged."]


# ---- selftest: a 7-bullet vault and two transcripts in a temp folder ---------------------------------------------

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


def fixture_talk(path, line, typed):
    """A transcript where `line` sits in a tool result, a skill body, two machine-made prompts, an assistant
    message and inside a longer typed message; with typed=True it is also one whole typed message."""
    human = {"type": "user", "origin": {"kind": "human"}, "turnOrigin": "human", "sessionId": "fix-talk",
             "timestamp": "2026-12-10T08:00:00.000Z"}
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


def selftest():
    with tempfile.TemporaryDirectory() as tmp:
        here = Path(tmp) / "vault"
        fixture(here)
        cards_before = {f.name: f.read_bytes() for f in (here / "cards").iterdir()}
        assert parse((here / "cards" / "2026-12-01_dDyxYNQN.md").read_text(encoding="utf-8"))["id"] == "session_fixD"

        def und_now():
            return collect.build(load(here), pr_states(here), collect.answers(here), collect.session_meta(here))[1]

        rows = waiting(here)
        assert len(rows) == 7 and not any("Merge #7" in r["text"] or "coroner" in r["text"] for r in rows), rows
        num = {word: next(i for i, r in enumerate(rows, 1) if word in r["text"])
               for word in ("stash", "remove archived", "Ticket 01", "Ticket 02", "brain#35", "After merge", "uncommitted")}
        assert reply_words(rows[num["Ticket 01"] - 1]["text"]) == ["01 yes", "01 no"], rows
        assert reply_words("Reply `yes` to commit three `.claude` files") == ["yes"]
        assert reply_words('say "twin allowed", or say "rename the fallback".') == ["twin allowed", "rename the fallback"]
        assert reply_words("came after no reply from the bot") == [] and reply_words("Merge brain#35") == []

        # (1) the menu passes brain's decision-menu lint
        menu, verdict = ask_menu(here, 7)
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
        big_menu, _ = ask_menu(big, 7)
        big_und = collect.build(load(big), pr_states(big), collect.answers(big), collect.session_meta(big))[1]
        assert abs(len(big_menu.encode()) - len(menu.encode())) < 120 and len(big_und) > len(und0) + 3000
        assert "7 of 67" in big_menu and "60 more" in big_menu, big_menu[:300]
        print(f"(3) menu {len(menu.encode())} bytes beside UNDONE.md {len(und0.encode())} bytes (7 bullets wait); with 67 waiting: "
              f"menu {len(big_menu.encode())}, UNDONE.md {len(big_und.encode())}")

        # (4) the line is taken only as a whole typed message
        said = {"stash": "later", "remove archived": "remove archived", "Ticket 01": "01 yes", "Ticket 02": "later",
                "brain#35": "done", "After merge": "drop", "uncommitted": "yes"}
        line = f"{code}: " + "; ".join(f"{num[w]} {a}" for w, a in said.items())
        talk = Path(tmp) / "talk.jsonl"
        fixture_talk(talk, line, typed=False)
        empty = (here / "ANSWERS.tsv").read_bytes()
        for args, why in (((line, None), "no transcript"), ((line, Path(tmp) / "none.jsonl"), "not found"),
                          ((line, talk), "not a whole message")):
            rc, out = take_answer(*args, here=here, session="s9")
            assert rc == 2 and len(out) == 1 and out[0].startswith("REFUSED") and why in out[0], (why, out)
        assert (here / "ANSWERS.tsv").read_bytes() == empty and und_now() == und0
        fixture_talk(talk, line, typed=True)
        for bad, why in ((f"{num['Ticket 01']} yes", "ask-"), ("01 yes", "ask-"), (line.replace(code, "ask-000000"), "no longer"),
                         (f"{code}: 01 yes", "number"), (f"{code}: 1 later; 1 done", "twice"), (f"{code}: 9 later", "no item 9")):
            fixture_talk(Path(tmp) / "bad.jsonl", bad, typed=True)
            rc, out = take_answer(bad, Path(tmp) / "bad.jsonl", here=here, session="s9")
            assert rc == 2 and out[0].startswith("REFUSED") and why in out[0], (bad, out)
        assert (here / "ANSWERS.tsv").read_bytes() == empty
        rc, out = take_answer(f'"{line}"', talk, here=here, session="s9")
        assert rc == 0, out
        print("(4) refused: no transcript, missing transcript, line only in a tool result / skill body / machine prompt / "
              "longer message, and 6 malformed lines; accepted: the same line as one whole typed message")

        # (2) one reply line moved bullets between groups; no card changed
        und1 = und_now()
        g0, g1 = group_sizes(und0), group_sizes(und1)
        assert g0["Waits on Max"] == 7 and g1["Waits on Max"] == 3, (g0, g1)
        assert g1["Max answered: a session can do it now"] == 2 and g1["Max says done"] == 1 and g1["Dropped by Max"] == 1
        assert "[Max answered `01 yes` on 2026-12-10 in session s9]" in und1, und1
        assert "[Max answered `remove archived` on 2026-12-10 in session s9: re-confirm with Max before the act]" in und1
        assert {f.name: f.read_bytes() for f in (here / "cards").iterdir()} == cards_before
        written = (here / "ANSWERS.tsv").read_text(encoding="utf-8").splitlines()[1:]
        assert len(written) == 6 and all(w.split("\t")[2:] == ["Max", "2026-12-10T08:00:00.000Z", "typed:s9"] for w in written)
        assert any("answer it there" in o and "session_fixD" in o for o in out), out      # the act answer for a held item
        print(f"(2) one typed line: {g0['Waits on Max'] - g1['Waits on Max']} of 7 bullets left Waits on Max "
              f"(2 answered, 1 done, 1 dropped; 2 `later` and 1 origin-only stayed), 0 card bytes changed")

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
        rc, out = take_answer(line, talk, here=here, session="s9")
        assert rc == 2 and "no longer" in out[0], out
        old = Path(tmp) / "old.jsonl"
        old.write_text("".join(json.dumps(r) + "\n" for r in (
            {"type": "user", "sessionId": "o1", "message": {"content": "<command-name>x</command-name>"}},
            {"type": "user", "sessionId": "o1", "isMeta": True, "message": {"content": [{"type": "text", "text": "a skill body"}]}},
            {"type": "user", "sessionId": "o1", "toolUseResult": {}, "message": {"content": "a tool result"}},
            {"type": "user", "sessionId": "o1", "message": {"content": [{"type": "tool_result", "content": "another"}]}},
            {"type": "user", "sessionId": "o1", "message": {"content": "hello there"}})), encoding="utf-8")
        assert typed_by_user(old) == ([("hello there", "", "o1")], "typed-unmarked")
        assert [t for t, _, _ in typed_by_user(talk)[0]][-1].strip() == line and typed_by_user(talk)[1] == "typed"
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
        n = int(argv[argv.index("-n") + 1]) if "-n" in argv else 7
        text, verdict = ask_menu(HERE, n)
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
