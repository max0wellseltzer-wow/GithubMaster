"""keel - a folder's working memory kept by code: data on disk, a small register in context, obligations enforced.

The idea (Max, 2026-12-18: "a context / data system: not all data has to be used as context"):
  DATA (on disk, <git dir>/keel/journal.jsonl, append-only, never tracked, never read whole by the model):
    every owner prompt word for word, the files each session edited, the checks it ran and how they ended,
    obligations (todo / done / defer) and notes. Hooks write it, so nothing depends on the model copying it.
  CONTEXT (what the model sees): a projection, and only where the context lacks it:
    - SessionStart (startup, resume, /clear, compaction): the REGISTER - the owner's words from earlier sessions
      (oldest first, the later one wins), open obligations, last session's edits and its last check. Budgeted: what
      does not fit stays data behind a pointer (`keel.py show N`).
    - UserPromptSubmit: silent, unless the new prompt looks like it overrides earlier owner words; then the earlier
      sentence is set beside it (CONFLICT CHECK), so the newer ruling wins on purpose, not by luck. Or unless the owner
      says what they are after once more because it was read too narrowly ("that is not enough", "what I actually
      need is ..."): then this session's earlier asks are set beside it, to be read again (GOAL CHECK).
    - A note or an obligation that says what the owner said, wants or allowed carries the owner's own words nearest to it, or
      says that there are none (`sourced`): a guess about the owner, passed on once, reads like their word (2026-12-31).
  ACTION (a hook acting, not a line asking):
    - Stop: refused while an obligation of this session is open (at most 3 refusals with no progress, so a stuck
      session is never trapped). What an earlier session left is asked for once, and only of a session that edited
      files; a session that only answers is not held. An item another session is working on right now is never asked
      for here (2026-12-24: two sessions in one folder were held for each other's items). A session that edited files
      and recorded nothing is asked, once, to leave what a later session needs, when the owner's words put something off.
      Its last reply is kept by code, for the next session's register, so what it says is done or open is not lost: until
      2026-12-31 every such session was held once, finished or not, and three trial sessions called that a stop for nothing.
  A check that ends in failure reaches a hook as PostToolUseFailure, never as PostToolUse: both are wired, or a run
  that failed is told to the next session as the one before it, "passed" (2026-12-24).
  What looks like a password, a key or a token is left out of the journal and of all that is shown from it.

    python keel.py todo [--later] TEXT     an obligation; --later: the owner gave it to a later session
    python keel.py done N [EVIDENCE]       close it, saying what shows it is done
    python keel.py defer N [WHY]           the owner gave it to a later session: it stays open, for the next one
    python keel.py drop N [WHY]            the owner cancelled it
    python keel.py note TEXT               a decision or fact a later session needs
    python keel.py show N | list | find WORDS | register
    python keel.py --selftest
As a hook it reads the event on stdin (SessionStart, UserPromptSubmit, PostToolUse, PostToolUseFailure, Stop). Stdlib and hookkit only.
"""
from __future__ import annotations

import json
import os
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(1, str(Path(__file__).resolve().parents[3]))      # loadout/kits, when run from the piece's own folder
if __name__ != "__main__":        # run as the hook, it is imported below, once idle() found something to do
    import hookkit


def number(name: str, usual: int) -> int:
    """A limit from the environment; words in its place keep the usual one (a hook that ends in a traceback guards nothing)."""
    try:
        return int(os.environ.get(name) or usual)
    except ValueError:
        return usual


ASK_BUDGET = number("KEEL_ASK_CHARS", 9000)                      # earlier owner words shown at a start, in characters
ASK_CAP = 1500                                                   # an old ask past the budget is cut here, with a pointer
MAX_BLOCKS = 3
CHECK = re.compile(r"\b(pytest|unittest|tox|nox|npm (run )?test|yarn test|pnpm test|go test|cargo test|make (test|check)"
                   r"|jest|vitest|mocha|rspec|phpunit|ctest|gradlew? test|mvn test|dotnet test|selftest|verify\w*\.py)\b")
FAILED = re.compile(r"\b(FAILED(?! *[=:]? *0\b)|FAIL:|ERROR:|Traceback|AssertionError|npm ERR)|\b[1-9]\d* failed")
QUOTED = re.compile(r"\"[^\"]*\"|'[^']*'")
LOOKS = re.compile(r"^\s*(?:(?:sudo|command)\s+)?(?:grep|egrep|rg|cat|less|head|tail|sed|awk|echo|printf|git|ls|find|which|"
                   r"man|wc|diff|file|(?:\S+ )*?(?:pip3?|uv|poetry|conda|npm|yarn|pnpm|brew|apt|apt-get) (?:\S+ )*?"
                   r"(?:install|add|remove|uninstall|show|i))\b")     # names a test tool, runs none
# A secret by its own shape, or a value with a digit, a sign or mixed case right after the word that names it
SHAPED = re.compile(r"(?:ghp|gho|ghs|ghu)_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,}|sk-[A-Za-z0-9_-]{20,}|AKIA[0-9A-Z]{16}"
                    r"|xox[abprs]-[A-Za-z0-9-]{10,}|AIza[0-9A-Za-z_-]{35}|eyJ[\w-]{10,}\.eyJ[\w-]{10,}\.[\w-]+"
                    r"|-----BEGIN [A-Z ]*PRIVATE KEY-----.*?(?:-----END [A-Z ]*PRIVATE KEY-----|\Z)", re.S)
NAMED = re.compile(r"(?i)\b((?:pass(?:word|wd|phrase|code)|pwd|secret|token|api[ _-]?key|access[ _-]?key|login)s?"
                   r"(?:\s+(?:is|was|to|now)\b|\s*[:=])*\s*[\"'`]?)([^\s\"'`]{6,})")
LEFT_OUT = "[secret left out]"
LIVE = 2 * 3600                                                  # seconds since a session's last row: it may still be at work
CUES = re.compile(r"\b(instead|replaces?|replaced|wrong|no longer|not|rather|actually|changes?|changed|now|correction|"
                  r"override|anymore|stays?|only)\b", re.I)
PUT_OFF = re.compile(r"\b(?:(?:next|later|another|other) (?:session|time|chat|conversation)|(?:in|to|for) (?:a |the )?new (?:session|chat)|tomorrow|for later|not now|not yet|next week"
                     r"|(?:do|does|change|add|handle|leave|comes?|make|fix) (?:\w+ ){0,3}later|only (?:do |change )?(?:change|part|step|the first)|first only)\b", re.I)
SELF = re.compile(r"\b(i (should|meant to|wanted to) (have )?(say|said)|i meant|what i meant|scratch that|correction:|to correct "
                  r"myself|i misspoke|let me rephrase)\b", re.I)   # the owner correcting their own last words
# The owner saying what they are after once more, because the answer was narrower than the ask. Often as an apology of theirs.
GOAL = re.compile(r"\b(sorry|apologi[sz]e|my (bad|fault))\b[^.?!\n]{0,40}\b(unclear|(not|n't|never) [^.?!\n]{0,20}\b(clear|explain\w*|sa(y|id))|"
                  r"should have (said|explained)|vague|confusing|explain(ing|ed)|goals?|needs)\b|\bi (was|have been)( so| very| too)? (unclear|vague)\b|"
                  r"\bi (wasn'?t|was not|haven'?t been|didn'?t)( very| really)? (clear|explain|make (it|myself) clear)\b|"
                  r"\b(it'?s|that'?s|it is|that is|is) (just |simply )?not enough\b|\b(isn'?t|wasn'?t|aren'?t) enough\b|"
                  r"\bwhat i (really |actually )?(want|wanted|need|needed|meant|mean|(am|was) (really )?after)( here| all along)? (is|was)\b|"
                  r"\bthe (whole|real|actual) (point|goal|idea) (is|was)\b", re.I)
SORRY = re.compile(r"\b(sorry|apologi[sz]e|my (bad|fault))\b", re.I)
# Words that say something is the owner's: what they said, want or allowed.
OWNERS = re.compile(r"^\s*(the )?(owner|max)('s)?( words?)?\s*:|\b(owner|user|max)('s)? ((has|have|had|is|was|also|just|already|only|clearly|explicitly|now) )*"
                    r"(sa(id|ys?)|wants?|wanted|ask(s|ed)|mean(s|t)|prefers?|preferred|told|decided|ruled|agree(s|d)|approve(s|d)|allow(s|ed)|confirm(s|ed)|chose|"
                    r"chosen|cancell?ed|okayed|(gave|given|gives) (a |an |the |his |her |their )?(yes|ok|permission|go-?ahead)|(a|an|some) [^.;\n]{0,30} in mind|"
                    r"words|yes|go-?ahead|permission|approval)\b", re.I)
TELLING = set("owner user max said says say wants want wanted asked asks meant means mean prefer prefers told decided ruled agreed agrees approved "
              "approves allows allowed confirmed chose cancelled okayed words yes gave given permission approval his her him mind".split())
COMMON = set("the a an and or of to in on for is are be it this that with as at by from not no but if then than so do does "
             "was were will shall must should may can any all each only also into per its their them they you your we our "
             "use used when what which who where how have has had been being there here these those very more most less "
             "same other such some one two three now stays instead change changes".split())
# By its whole path: `cd src` and the relative one finds nothing. From the piece's own folder it is the installed one's name.
ME = Path(__file__).resolve()
KEEL = ("python " if os.name == "nt" else "python3 ") + (f'"{ME.as_posix()}"' if ME.parent.name == "hooks" else ".claude/hooks/keel.py")


# ---------- the journal (data) ----------

def keel_dir(top: Path) -> Path:
    d = hookkit.home(top) / "keel"
    d.mkdir(parents=True, exist_ok=True)
    return d


def clean(text: str) -> str:
    """`text` without what looks like a secret. Every row passes here when it is written and when it is read, so one
    kept before 2026-12-24 is not shown either."""
    def named(m):
        v = m[2].rstrip(".,;:!?)")
        odd = re.search(r"\d|[^\w.,;:!?()/<>\[\]-]", v) or (re.search(r"[a-z][A-Z]", v) and "." not in v)
        if m[1].lower().startswith("token") and re.fullmatch(r"[\d,.]+k?", v):
            return m[0]                                          # "tokens: 12,000": a count
        return m[1] + LEFT_OUT + m[2][len(v):] if odd and not re.match(r"(?i)[\w.]+\(|\$|<|https?:", v) else m[0]
    return NAMED.sub(named, SHAPED.sub(LEFT_OUT, text))


def journal(top: Path) -> list:
    p = keel_dir(top) / "journal.jsonl"
    out = []
    if p.is_file():
        for line in p.read_text(encoding="utf-8", errors="replace").split("\n"):       # not splitlines: U+2028 in a text is no new row
            try:
                rec = json.loads(line)
            except ValueError:
                continue
            if isinstance(rec, dict):
                out.append({k: clean(v) if k in TEXTS and isinstance(v, str) else v for k, v in rec.items()})
    return out


TEXTS = ("text", "cmd", "tail")


def append(top: Path, **rec) -> dict:
    rec = {"t": time.strftime("%Y-%m-%dT%H:%M:%S"), **{k: clean(v) if k in TEXTS else v for k, v in rec.items()}}
    with (keel_dir(top) / "journal.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return rec


def fresh_number(recs: list) -> int:
    return 1 + max([x.get("n", 0) for x in recs] or [0])


# ---------- projections (what may become context) ----------

def obligations(recs: list) -> dict:
    """By number: text, later, sid, status (open / done / dropped), note."""
    out = {}
    for x in recs:
        k = x.get("kind")
        if k == "todo":
            out[x["n"]] = {"text": x["text"], "later": x.get("later", False), "sid": x.get("sid", ""), "status": "open",
                           "note": ""}
        elif k == "defer" and x.get("ref") in out:      # handed on: open, and owed by the sessions after this one
            out[x["ref"]].update(later=True, sid=x.get("sid", ""), note="handed on: " + x.get("text", ""))
        elif k in ("done", "drop") and x.get("ref") in out:
            out[x["ref"]].update(status="done" if k == "done" else "dropped", note=x.get("text", ""))
    return out


def live(recs: list, sid: str) -> set:
    """The other sessions that wrote a row within LIVE seconds: they may be at work in this folder right now."""
    since = time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(time.time() - LIVE))
    return {x["sid"] for x in recs if x.get("sid") and x["sid"] != sid and x.get("t", "") >= since}


def owed(recs: list, sid: str) -> tuple[list, list]:
    """(this session's own open obligations for now, those an earlier session left). An item for now of a session
    that may still be at work is that session's own: it is in neither."""
    mine, left, busy = [], [], live(recs, sid)
    for n, o in obligations(recs).items():
        if o["status"] != "open":
            continue
        if o["sid"] == sid:
            mine += [(n, o)] if not o["later"] else []
        elif o["later"] or o["sid"] not in busy:
            left.append((n, o))
    return mine, left


def shorter(text: str, head: int = 300, tail: int = 400) -> str:
    """A reply's first and last words: what was done stands first, what is open stands last."""
    return text if len(text) <= head + tail + 5 else text[:head].rstrip() + " ... " + text[-tail:].lstrip()


def owner_words(recs: list) -> list:
    return [x for x in recs if x.get("kind") == "ask"]


def register(recs: list, sid: str = "") -> str:
    """The context projection of the journal. A journal with nothing from earlier sessions: the usage line only."""
    use = (f"KEEL: this folder's working memory is kept by code (owner's words, edits, checks, obligations), shown to "
           f"every later session. Work left for a later session: `{KEEL} todo --later \"...\"`; close one: "
           f"`{KEEL} done N \"evidence\"`; a decision a later session needs: `{KEEL} note \"...\"`. "
           "Your own open todo holds your stop.")
    earlier = [a for a in owner_words(recs) if a.get("sid") != sid]
    obl = obligations(recs)
    notes = [x for x in recs if x.get("kind") == "note"]
    if not earlier and not obl and not notes:
        return use
    lines = [use, ""]
    if earlier:
        # the command once, in the header and only when an ask was cut; each cut ask says `show N` only: the pointer is
        # the hook's whole path where it is installed, and once per cut ask it put ~4,000 characters over the budget on
        # a 120-character path (2027-01-01); said with nothing cut, it cost every start ~64 bytes (dietGHM)
        head = "OWNER'S WORDS from earlier sessions, oldest first. Where two differ, the LATER one wins"
        budget, shown, goals, cut = ASK_BUDGET, [], 3, False
        for a in reversed(earlier):                                  # the newest words are kept whole first
            text = a["text"].strip()
            if goals and len(text) <= ASK_CAP and GOAL.search(QUOTED.sub("''", text)):    # the newest few stay whole, however old
                goals -= 1
                text = "[reads as their goal, said once more] " + text
            elif budget <= 0:
                text, cut = f"[{len(a['text'])} chars; show {a['n']}]", True
            elif len(text) > max(budget, ASK_CAP):
                text, cut = text[:ASK_CAP] + f" ... [cut; whole: show {a['n']}]", True
            entry = f"#{a['n']} ({a['t'][:16]}, session {a.get('sid', '')[:6]}):\n{text}"
            budget -= len(entry)                                     # the header line counts too
            shown.append(entry)
        lines += [head + (f". A cut one whole: `{KEEL} show N`:" if cut else ":"), *reversed(shown), ""]
    busy = live(recs, sid)
    opn = [(n, o) for n, o in obl.items() if o["status"] == "open" and (o["later"] or o["sid"] not in busy)]
    theirs = [n for n, o in obl.items() if o["status"] == "open" and not o["later"] and o["sid"] in busy]
    if theirs:
        lines.append("ANOTHER SESSION may be at work here on " + ", ".join(f"#{n}" for n in theirs) + ": leave those to it.")
    if opn:
        lines.append(f"OPEN OBLIGATIONS (yours now unless the owner says otherwise; close each with `{KEEL} done N`):")
        lines += [f"  #{n} {o['text']}" + (f" ({o['note'][:160]})" if o["note"] else "") + sourced(recs, o["text"] + " " + o["note"], n)
                  for n, o in opn]
    closed = [(n, o) for n, o in obl.items() if o["status"] != "open"][-8:]
    if closed:
        lines.append("CLOSED: " + "; ".join(f"#{n} {o['status']}: {o['text'][:80]}" + (f" ({o['note'][:80]})" if o["note"] else "")
                                           for n, o in closed))
    if notes:
        lines.append("NOTES left by earlier sessions:")
        lines += [f"  #{x['n']} {x['text']}" + sourced(recs, x["text"], x["n"]) for x in notes[-12:]]
    prev = [x for x in recs if x.get("sid") and x.get("sid") != sid and x.get("kind") in ("edit", "check")]
    said = [x for x in recs if x.get("kind") == "said" and prev and x.get("sid") == prev[-1]["sid"]]
    if said and not any(x.get("kind") == "note" and x.get("sid") == prev[-1]["sid"] for x in recs):
        lines.append("LAST SESSION'S LAST REPLY: " + said[-1]["text"])
    if prev:
        last = prev[-1]["sid"]
        edits = list(dict.fromkeys(x["path"] for x in recs if x.get("kind") == "edit" and x.get("sid") == last))
        checks = [x for x in recs if x.get("kind") == "check" and x.get("sid") == last]
        if edits:
            lines.append("LAST SESSION EDITED: " + ", ".join(edits[:25]) + (" ..." if len(edits) > 25 else ""))
        if checks:
            c = checks[-1]
            lines.append(f"ITS LAST CHECK: `{c['cmd'][:160]}` -> {'FAILED' if c.get('failed') else 'passed'}"
                         + (f": {c['tail'][-200:]}" if c.get("failed") else ""))
    return "\n".join(lines).strip()


def ran(cmd: str) -> str:
    """The part of a shell command that runs a test, "" when it only names one (`grep -rn pytest`, `pip install pytest`)."""
    text = cmd if re.search(r"sh -l?c\b", cmd) else QUOTED.sub("''", cmd)
    return next((part.strip() for part in re.split(r"&&|\|\|?|;|\n", text) if CHECK.search(part) and not LOOKS.match(part)), "")


def ended_badly(name: str, cmd: str, out: str) -> bool:
    """Did the check fail? The exit code says it where it is the check's own; behind a pipe, `;` or `|| true` the
    output has to."""
    if name == "PostToolUseFailure":
        return True
    masked = re.search(r"\||;|\n", QUOTED.sub("''", cmd).strip().split(ran(cmd))[-1])
    return bool(masked and FAILED.search(out))


def salient(text: str) -> set:
    return {w for w in re.findall(r"[a-z_][a-z0-9_.]{2,}", text.lower()) if w not in COMMON}


def clauses(text: str) -> list:
    return [s.strip() for s in re.split(r"(?<=[.!?;:])\s+|\n+", text) if len(s.strip()) > 12]


def overrides(prompt: str, earlier: list, limit: int = 3) -> list:
    """Clauses of a new prompt that carry a change cue, each paired with the earlier owner clause it most overlaps."""
    found = []
    for s in clauses(prompt):
        ts = salient(s)
        if SELF.search(s) and earlier:          # a self-correction names no rule: it amends the newest earlier ask
            last = earlier[-1]
            o = max(clauses(last["text"]) or [last["text"]], key=lambda c: len(ts & salient(c)))
            found.append((s, last["n"], o, 1.0))
            continue
        if not CUES.search(s) or len(ts) < 3:
            continue
        best, score = None, 0.0
        for a in earlier:
            for o in clauses(a["text"]):
                to = salient(o)
                shared = ts & to
                j = len(shared) / max(1, len(ts | to))
                if len(shared) >= 3 and j > score:
                    best, score = (a["n"], o), j
        if best and score >= 0.12:
            found.append((s, best[0], best[1], score))
    found.sort(key=lambda f: -f[3])
    return found[:limit]


def stems(text: str) -> set:
    return {w[:6] for w in salient(text) - TELLING}


def sourced(recs: list, text: str, before: int = 10 ** 9) -> str:
    """What stands behind a line that says what the owner said, wants or allowed: the owner's own sentence nearest to it, or
    that none is here. "" for a line that claims nothing of the owner. Code only sets the words beside the line and judges
    nothing: whether they say the same is read by whoever reads both."""
    if not OWNERS.search(text):
        return ""
    claim, best, score = stems(text), None, (1, 0.0)
    for a in owner_words(recs):
        for c in clauses(a["text"]) or [a["text"]] if a.get("n", 0) < before else ():
            words = stems(c)
            shared = len(claim & words)
            if shared >= 2 and (shared, shared / len(claim | words)) >= score:         # the later one wins a tie
                best, score = (a["n"], c), (shared, shared / len(claim | words))
    if not best:
        return " [KEEL: none of the owner's words kept here say this. If it is about them, it is a session's reading, not their word]"
    return f" [the owner's own words nearest to it, #{best[0]}: \"{best[1][:240]}\"]"


def goal_check(text: str, asks: list, sid: str) -> str:
    """The owner said what they are after once more: this session's earlier asks, to be read again in that light."""
    mine = [a for a in asks if a.get("sid") == sid]
    if not mine or not GOAL.search(QUOTED.sub("''", text)):
        return ""
    return ("KEEL GOAL CHECK: this reads as the owner saying once more what they are after; an answer may have been narrower than the "
            "ask. Read this session's earlier asks again by it, work already called done included, and say what is still owed:\n" + "\n".join(f"- #{a['n']} \"{' '.join(a['text'].split())[:200]}\"" for a in mine[-6:])
            + "\nWhere you fill in what they mean, say that it is your reading."
            + (" They said sorry: take it as meant, in a few words of your own, and do not wave it off." if SORRY.search(text) else ""))


# ---------- the hook ----------

def answer(ev: dict):
    name, sid = ev.get("hook_event_name", ""), ev.get("session_id", "")
    top = hookkit.root(ev)
    st = hookkit.load(top, "keel/state.json")
    st["sid"] = sid or st.get("sid", "")
    ss = st.setdefault("sessions", {}).setdefault(sid, {"blocks": 0, "last": "", "nudged": False})
    recs = journal(top) if not name.startswith("PostToolUse") else []     # the busiest hook only appends: it never reads the log
    reply = None
    if name == "SessionStart":
        append(top, kind="session", sid=sid, source=ev.get("source", ""))
        own = sid if ev.get("source", "startup") in ("startup", "resume") else "~"   # after /clear or compaction: all words
        reply = hookkit.context(name, register(recs, own))
    elif name == "UserPromptSubmit":
        text = hookkit.prompt(ev).strip()
        if len(text) >= 3 and (not text.startswith("/") or len(text.split()) > 3):      # `/model x` is no ask; `/skill do this so` is
            rec = append(top, kind="ask", n=fresh_number(recs), sid=sid, text=text[:20000])
            own = hookkit.own_words(text)
            hits, goal = overrides(own, owner_words(recs)), goal_check(own, owner_words(recs), sid)
            if goal:
                reply = hookkit.context(name, goal + f"\n(this ask is kept as #{rec['n']}, whole, for every later session)")
            elif hits:
                reply = hookkit.context(name, "KEEL CONFLICT CHECK: these new owner words may replace earlier ones. The NEW "
                                              "words win; name the earlier rule that changed and keep the rest of it:\n"
                                        + "\n".join(f"- new: \"{s[:300]}\"\n  earlier #{n}: \"{o[:300]}\"" for s, n, o, _ in hits)
                                        + f"\n(this ask is kept as #{rec['n']})")
    elif name in ("PostToolUse", "PostToolUseFailure"):
        tool, ti = ev.get("tool_name", ""), ev.get("tool_input") or {}
        if tool in ("Edit", "Write", "MultiEdit", "NotebookEdit") and name == "PostToolUse":
            path = ti.get("file_path") or ti.get("notebook_path") or ""
            try:
                path = Path(path).resolve().relative_to(top.resolve()).as_posix()
            except (ValueError, OSError):
                pass
            if path:
                append(top, kind="edit", sid=sid, path=path)
        elif tool == "Bash":
            cmd = ti.get("command", "")
            if ran(cmd) and "keel.py" not in cmd and not ev.get("is_interrupt"):
                resp = ev.get("tool_response")
                out = (resp.get("stdout") or "") + "\n" + (resp.get("stderr") or "") if isinstance(resp, dict) else str(resp or ev.get("error") or "")
                append(top, kind="check", sid=sid, cmd=cmd, failed=ended_badly(name, cmd, out), tail=out.strip()[-400:])
    elif name == "Stop":
        due, left = owed(recs, sid)
        mine = [x for x in recs if x.get("sid") == sid]
        edited = any(x.get("kind") == "edit" for x in mine)
        said = clean(shorter(str(ev.get("last_assistant_message") or "").strip()))
        if due:
            key = json.dumps(sorted(n for n, _ in due))
            ss["blocks"] = ss["blocks"] + 1 if ss["last"] == key else 1
            ss["last"] = key
            if ss["blocks"] <= MAX_BLOCKS:
                reply = hookkit.block("KEEL: obligations are still open:\n" + "\n".join(f"  #{n} {o['text'][:300]}" for n, o in due)
                                      + f"\nDo them now, run the tests, then `{KEEL} done N \"what shows it\"` for each. Only "
                                        f"if the owner gave one to a later session: `{KEEL} defer N \"why\"` (it stays open for "
                                        f"that session). Only if the owner cancelled one: `{KEEL} drop N \"why\"`.")
        elif left and edited and not ss.get("told"):
            ss["told"] = ss["nudged"] = True
            reply = hookkit.block("KEEL, once: an earlier session left these open:\n"
                                  + "\n".join(f"  #{n} {o['text'][:300]}" for n, o in left)
                                  + f"\nIf one is due now, do it, run the tests, then `{KEEL} done N \"what shows it\"`. One "
                                    "that waits for a date, an answer or other work stays open: say so and stop. Anything "
                                    f"of today's asks not finished: `{KEEL} todo --later \"<the change, precisely>\"`.")
        elif (edited and not ss["nudged"]
              and not any(x.get("kind") in ("todo", "done", "defer", "drop", "note") for x in mine)
              and PUT_OFF.search("\n".join(x["text"] for x in owner_words(mine)))):
            ss["nudged"] = True
            reply = hookkit.block("KEEL, once: a later session will not see this conversation. Each part of the owner's "
                                  f"asks that is not finished, or was given to a later session: `{KEEL} todo --later "
                                  f"\"<the change, precisely>\"`. A decision it needs: `{KEEL} note \"...\"`. If "
                                  f"everything asked is done and checked: `{KEEL} note \"done: <what>\"`, then stop.")
        if edited and said and said != next((x["text"] for x in reversed(mine) if x.get("kind") == "said"), ""):
            append(top, kind="said", sid=sid, text=said)
    hookkit.save(top, "keel/state.json", st)
    return reply


def idle(raw: bytes) -> bool:
    """True for a shell command that runs no check: answer() would keep nothing of it, so the hook ends here, before
    hookkit is imported (the commonest event of all: 85 ms of processor time each, now 30). Only where Claude Code names
    the session in the environment, as here() then needs no trace of which session ran last. Unsure is False."""
    try:
        ev = json.loads(raw)
        cmd = ev["tool_input"]["command"]
        return ev["hook_event_name"] in ("PostToolUse", "PostToolUseFailure") and ev["tool_name"] == "Bash" \
            and bool(os.environ.get("CLAUDE_CODE_SESSION_ID")) and isinstance(cmd, str) and not CHECK.search(cmd)
    except (ValueError, KeyError, TypeError, RecursionError):
        return False


# ---------- the command line ----------

def here() -> tuple[Path, str]:
    """(the folder whose journal this command is for, the session that types it). Claude Code names the session in the
    shell's environment; the state file knows only which session's hook ran last, and with two at work that was the
    wrong one. After a `cd` into another repository the session's own folder is the one the script lies in."""
    top, sid = hookkit.root({}), os.environ.get("CLAUDE_CODE_SESSION_ID", "")
    own = ME.parents[2] if ME.parent.name == "hooks" else top
    if own != top and sid in hookkit.load(own, "keel/state.json").get("sessions", {}) \
            and sid not in hookkit.load(top, "keel/state.json").get("sessions", {}):
        top = own
    return top, sid or hookkit.load(top, "keel/state.json").get("sid", "")


def command_line(argv: list) -> int:
    top, sid = here()
    recs = journal(top)
    verb, rest = (argv[0], argv[1:]) if argv else ("register", [])
    if verb == "todo":
        later = "--later" in rest
        text = " ".join(a for a in rest if a != "--later").strip()
        if not text:
            print("usage: keel.py todo [--later] TEXT")
            return 2
        rec = append(top, kind="todo", n=fresh_number(recs), sid=sid, later=later, text=text)
        print(f"kept #{rec['n']}" + (" for a later session" if later else "") + sourced(recs, text))
        return 0
    if verb in ("done", "defer", "drop"):
        ref = int(rest[0].lstrip("#")) if rest and rest[0].lstrip("#").isdigit() else None
        if ref not in obligations(recs):
            print(f"no obligation #{ref}; open: " + ", ".join(f"#{n}" for n, o in obligations(recs).items() if o["status"] == "open"))
            return 1
        append(top, kind=verb, n=fresh_number(recs), sid=sid, ref=ref, text=" ".join(rest[1:]))
        print(f"#{ref} {verb}" + sourced(recs, " ".join(rest[1:])))
        return 0
    if verb == "note":
        text = " ".join(rest).strip()
        if not text:
            print("usage: keel.py note TEXT")
            return 2
        print(f"kept #{append(top, kind='note', n=fresh_number(recs), sid=sid, text=text)['n']}" + sourced(recs, text))
        return 0
    if verb == "show":
        hit = next((x for x in recs if rest and str(x.get("n")) == rest[0].lstrip("#")), None)
        print(hit.get("text", json.dumps(hit)) if hit else "not found")
        return 0 if hit else 1
    if verb == "list":
        for n, o in obligations(recs).items():
            print(f"#{n} [{o['status']}{', later' if o['later'] else ''}] {o['text']}" + (f" -- {o['note']}" if o["note"] else ""))
        return 0
    if verb == "find":
        want = salient(" ".join(rest))
        hits = sorted(((len(want & salient(x.get("text", ""))), i, x) for i, x in enumerate(recs) if x.get("text")), key=lambda h: -h[0])
        for score, _, x in hits[:8]:
            if score:
                print(f"#{x.get('n')} {x['kind']} {x['t'][:16]}: {x['text'][:240]}")
        return 0
    if verb == "register":
        print(register(recs, sid))
        return 0
    print(__doc__)
    return 0 if verb in ("help", "-h", "--help") else 2


# ---------- selftest ----------

def selftest() -> int:
    import subprocess
    import tempfile
    me = Path(__file__).resolve()
    os.environ.pop("CLAUDE_CODE_SESSION_ID", None)            # a selftest run by a session is not that session's word

    def fire(r, ev):
        p = subprocess.run([sys.executable, "-S", "-B", str(me)], input=json.dumps({"cwd": str(r), **ev}),
                           capture_output=True, text=True, env={**os.environ, "CLAUDE_PROJECT_DIR": str(r),
                                                                "CLAUDE_CODE_SESSION_ID": ev.get("session_id", "")})     # as Claude Code does: idle() is on
        assert p.returncode == 0, p.stderr
        return json.loads(p.stdout) if p.stdout.strip() else {}

    def say(r, *a, sid=""):
        return subprocess.run([sys.executable, "-S", "-B", str(me), *a], capture_output=True, text=True, cwd=r,
                              env={**os.environ, "CLAUDE_PROJECT_DIR": str(r), **({"CLAUDE_CODE_SESSION_ID": sid} if sid else {})}).stdout

    def ctx(out):
        return out.get("hookSpecificOutput", {}).get("additionalContext", "")

    with tempfile.TemporaryDirectory() as t, tempfile.TemporaryDirectory() as beside, tempfile.TemporaryDirectory() as t2:
        r, g = Path(t), Path(t2)
        subprocess.run(["git", "init", "-q", str(r)], check=True)
        # session 1: an empty start is the usage line only; the ask is kept word for word; edit + nothing kept: one nudge
        assert ctx(fire(r, {"hook_event_name": "SessionStart", "session_id": "s1", "source": "startup"})).startswith("KEEL:")
        ask1 = "R4. CSV export: the separator is a semicolon. Amounts are written with a decimal dot like 12.34 in every column."
        assert fire(r, {"hook_event_name": "UserPromptSubmit", "session_id": "s1", "prompt": ask1}) == {}
        fire(r, {"hook_event_name": "PostToolUse", "session_id": "s1", "tool_name": "Edit",
                 "tool_input": {"file_path": str(r / "tally" / "csv.py")}})
        fire(r, {"hook_event_name": "PostToolUseFailure", "session_id": "s1", "tool_name": "Bash",
                 "tool_input": {"command": "python -m unittest discover"}, "error": "Exit code 1\nFAILED (failures=1)"})
        ends = lambda text, sid="s1", top=r: fire(top, {"hook_event_name": "Stop", "session_id": sid, "last_assistant_message": text})  # noqa: E731
        assert ends("Done: the export writes a semicolon. The only failure is still the old test_round.") == {}      # nothing was put off
        reg = ctx(fire(r, {"hook_event_name": "SessionStart", "session_id": "s0", "source": "startup"}))
        assert "LAST REPLY: Done: the export writes a semicolon" in reg, reg            # yet the next session is told how it ended
        assert ends("The export is done. I have not started change 4; old_total does not warn yet.") == {}
        reg = ctx(fire(r, {"hook_event_name": "SessionStart", "session_id": "s0b", "source": "startup"}))
        assert "I have not started change 4" in reg, reg                 # what is open is told, and nobody was held for it
        two = Path(beside)                          # the owner put something off, and nothing was written down: held, once
        subprocess.run(["git", "init", "-q", str(two)], check=True)
        fire(two, {"hook_event_name": "UserPromptSubmit", "session_id": "s1", "prompt": "do change 3 now, change 4 comes in another session"})
        fire(two, {"hook_event_name": "PostToolUse", "session_id": "s1", "tool_name": "Edit", "tool_input": {"file_path": str(two / "a.py")}})
        stop = ends("Change 3 is done.", top=two)
        assert stop.get("decision") == "block" and "todo --later" in stop["reason"], stop
        assert ends("Change 3 is done.", top=two) == {}                                 # once only
        assert "later session" in say(r, "todo", "--later", "change 4: old_total warns", sid="s1")
        assert fire(r, {"hook_event_name": "Stop", "session_id": "s1"}) == {}       # its own 'later' item does not hold it
        # session 2: the register carries the owner's words, the obligation, the edit and the failed check
        reg = ctx(fire(r, {"hook_event_name": "SessionStart", "session_id": "s2", "source": "startup"}))
        for want in ("decimal dot like 12.34", "#2 change 4", "tally/csv.py", "FAILED"):
            assert want in reg, (want, reg)
        # an overriding ask is set beside the earlier clause it replaces
        c = ctx(fire(r, {"hook_event_name": "UserPromptSubmit", "session_id": "s2", "prompt":
                         "One change: amounts in the CSV export are written with a decimal comma like 12,34 instead; the separator stays a semicolon."}))
        assert "CONFLICT" in c and "earlier #1" in c, c
        assert fire(r, {"hook_event_name": "UserPromptSubmit", "session_id": "s2", "prompt": "please run the linter on src"}) == {}
        selfc = ctx(fire(r, {"hook_event_name": "UserPromptSubmit", "session_id": "s2",
                             "prompt": "context /data system I should say, not all data has to be used as context."}))
        assert "CONFLICT" in selfc and "linter" in selfc, selfc      # paired with the newest earlier ask
        # an earlier session's item: never held in a session that only answers, asked for once in one that edited
        assert fire(r, {"hook_event_name": "Stop", "session_id": "s2"}) == {}
        edit = {"hook_event_name": "PostToolUse", "tool_name": "Edit", "tool_input": {"file_path": str(r / "a.py")}}
        fire(r, {**edit, "session_id": "s2"})
        stop = fire(r, {"hook_event_name": "Stop", "session_id": "s2"})
        assert stop.get("decision") == "block" and "#2 change 4" in stop["reason"], stop
        assert fire(r, {"hook_event_name": "Stop", "session_id": "s2"}) == {}
        assert "#2 defer" in say(r, "defer", "2", "owner: change 3 only this session", sid="s2")   # handed on, not closed
        assert fire(r, {"hook_event_name": "Stop", "session_id": "s2"}) == {}
        reg = ctx(fire(r, {"hook_event_name": "SessionStart", "session_id": "s3", "source": "startup"}))
        assert "#2 change 4" in reg.split("OPEN OBLIGATIONS")[1] and "handed on" in reg, reg
        # two sessions at once: s3's own item holds s3 (at most MAX_BLOCKS times), never s2, whoever's hook ran last
        fire(r, {"hook_event_name": "UserPromptSubmit", "session_id": "s2", "prompt": "what is in the README file"})
        assert "kept #" in say(r, "todo", "rename the flag", sid="s3")
        fire(r, {**edit, "session_id": "s2b"})
        assert "rename the flag" not in json.dumps(fire(r, {"hook_event_name": "Stop", "session_id": "s2b"}))
        reg = ctx(fire(r, {"hook_event_name": "SessionStart", "session_id": "s2c", "source": "startup"}))
        assert "ANOTHER SESSION" in reg and "rename the flag" not in reg.split("OPEN OBLIGATIONS")[1], reg
        for _ in range(MAX_BLOCKS):
            assert "rename the flag" in fire(r, {"hook_event_name": "Stop", "session_id": "s3"}).get("reason", "")
        assert fire(r, {"hook_event_name": "Stop", "session_id": "s3"}) == {}
        old = [{**x, "t": "2026-01-01T00:00:00"} if x.get("sid") == "s3" else x for x in journal(r)]
        assert any("rename" in o["text"] for _, o in owed(old, "s2b")[1])            # its session is long gone: it is left work now
        assert "#2 done" in say(r, "done", "2", "tests pass")
        # a check that ends in failure comes as PostToolUseFailure; the next session is told FAILED, not the pass before it
        run = {"session_id": "s3", "tool_name": "Bash", "tool_input": {"command": "python -m pytest -q"}}
        fire(r, {**run, "hook_event_name": "PostToolUse", "tool_response": {"stdout": "12 passed, 0 failed\nlogged ERROR: retry", "stderr": ""}})
        assert not journal(r)[-1]["failed"], journal(r)[-1]
        fire(r, {**run, "hook_event_name": "PostToolUseFailure", "error": "Exit code 1\n1 failed, 11 passed"})
        assert journal(r)[-1]["kind"] == "check" and journal(r)[-1]["failed"]
        fire(r, {**run, "hook_event_name": "PostToolUse", "tool_input": {"command": "pytest -q | tail -3"},
                 "tool_response": {"stdout": "1 failed, 11 passed", "stderr": ""}})
        assert journal(r)[-1]["failed"]
        for cmd in ("grep -rn pytest .", "pip install pytest", 'git commit -m "x; pytest passes"', "cat tox.ini"):
            assert not ran(cmd), cmd
        for cmd in ("cd a && python -m unittest", "uv run pytest -q", 'bash -c "npm test"', "FOO=1 go test ./..."):
            assert ran(cmd), cmd
        # a secret is not kept, plain words about one are
        for text, gone in (("the db password is Hunter2xyz, use it", "Hunter2xyz"), ("token: ghp_" + "a1" * 18, "ghp_"),
                           ("api_key=\"s3cr3t-Value\"", "s3cr3t"), ("-----BEGIN RSA PRIVATE KEY-----\nMIIab\n", "MIIab")):
            assert gone not in clean(text) and LEFT_OUT in clean(text), text
        for text in ("the password is wrong on the login page", "token: refresh it hourly", "secret = os.getenv(\"KEY_2\")",
                     "login page: see docs/login.md", "tokens: 12,000 at start"):
            assert clean(text) == text, clean(text)
        fire(r, {"hook_event_name": "UserPromptSubmit", "session_id": "s3", "prompt": "/deploy with password Hunter2xyz to the test box"})
        assert "Hunter2xyz" not in (keel_dir(r) / "journal.jsonl").read_text() and "to the test box" in journal(r)[-1]["text"]
        # after a compaction the session's own words come back too
        reg = ctx(fire(r, {"hook_event_name": "SessionStart", "session_id": "s2", "source": "compact"}))
        assert "decimal comma" in reg and "CLOSED: #2 done" in reg, reg
        # the budget: old words past it become pointers, the newest stay whole
        for i in range(30):
            fire(r, {"hook_event_name": "UserPromptSubmit", "session_id": "s4", "prompt": f"filler ask {i} " + "x" * 600})
        reg = ctx(fire(r, {"hook_event_name": "SessionStart", "session_id": "s5", "source": "startup"}))
        size = len(reg.replace(KEEL, "keel"))       # each pointer names this file's whole path: a long folder is not a budget overrun
        assert "show 1]" in reg and ("filler ask 29 " + "x" * 50) in reg and size < ASK_BUDGET + 3000, size
        # and where it is installed: under .claude/hooks the pointer is the file's whole path, as long as the folder
        # it is in (a 120-character one gave 16,001 characters, 2026-12-31)
        held = globals()["KEEL"]
        globals()["KEEL"] = 'python "C:/Users/' + "d" * 160 + '/.claude/hooks/keel.py"'
        try:
            reg = register(journal(r), "s5")
            assert globals()["KEEL"] in reg and "show 1]" in reg and len(reg) < ASK_BUDGET + 3000, len(reg)
        finally:
            globals()["KEEL"] = held
        assert "decimal dot" in say(r, "show", "1") and "#1 ask" in say(r, "find", "decimal", "dot")
        assert append(r, kind="note", text="one\u2028two")["text"] == journal(r)[-1].get("text")      # a line break inside a text loses no row
        # the goal said again, with a sorry; and a guess about the owner handed on as their word (made-up sentences)
        subprocess.run(["git", "init", "-q", str(g)], check=True)
        told = "That is not enough, every guest has to find their own table on the plan. Sorry, I did not explain that well."
        ask = {"hook_event_name": "UserPromptSubmit", "session_id": "g1"}
        assert fire(g, {**ask, "prompt": told}) == {}                                # the first ask of a session: nothing to read again
        for text in ("Make a seating plan for the wedding", "Print the place cards"):
            assert fire(g, {**ask, "prompt": text}) == {}, text
        c = ctx(fire(g, {**ask, "prompt": told}))
        assert "GOAL CHECK" in c and '"Make a seating' in c and "Print the place cards" in c and "They said sorry" in c, c
        c = ctx(fire(g, {**ask, "prompt": "No, what I actually need is one page, not five"}))
        assert "GOAL CHECK" in c and "sorry" not in c.split("- #")[0] + c.split("your reading")[1], c
        for text in ("Show 'sorry, not found' on the 404 page", "sorry for the late reply, merge it", "That's enough for today", "is one test enough for this",
                     "The goal is to add a dark mode toggle", "the error text is not clear, reword it", "I have explained this in README"):
            assert "GOAL" not in ctx(fire(g, {**ask, "prompt": text})), text
        assert "none of the owner's words" in say(g, "note", "The user wants the invitations in blue", sid="g1")
        assert "none of the owner's words" in say(g, "todo", "--later", "Order the flowers: the owner approved the cost", sid="g1")
        assert "find their own table" in say(g, "note", "The owner wants every guest to find the table on the plan", sid="g1")
        assert say(g, "note", "tests pass on Linux", sid="g1").strip().endswith(tuple("0123456789"))      # nothing of the owner: nothing beside it
        for i in range(30):
            fire(g, {**ask, "prompt": f"filler ask {i} " + "x" * 600})
        reg = ctx(fire(g, {"hook_event_name": "SessionStart", "session_id": "g2", "source": "startup"}))
        assert "said once more] " + told in reg and "invitations in blue [KEEL: none" in reg and "cost [KEEL: none" in reg, reg
        assert not subprocess.run(["git", "-C", str(r), "status", "--porcelain"], capture_output=True, text=True).stdout.strip()
    shell = lambda cmd, **more: json.dumps({"hook_event_name": "PostToolUse", "tool_name": "Bash", "tool_input": {"command": cmd}, **more}).encode()  # noqa: E731
    os.environ["CLAUDE_CODE_SESSION_ID"] = "s1"
    assert idle(shell("ls -la")) and not idle(shell("cd x && pytest -q")) and not idle(shell("ls", tool_name="Edit")), "idle() ended the wrong events"
    assert not idle(b"{broken") and not idle(shell("ls", hook_event_name="Stop")), "idle() spoke for an event it cannot read"
    del os.environ["CLAUDE_CODE_SESSION_ID"]
    assert not idle(shell("ls")), "with no session named, the trace of who ran last is needed"
    print("keel selftest OK")
    return 0


if __name__ == "__main__":
    asked = len(sys.argv) == 1 and sys.stdin is not None and not sys.stdin.isatty()      # by Claude Code, as a hook
    if asked:
        given = sys.stdin.buffer.read()
        if idle(given):
            sys.exit(0)
        import io
        sys.stdin = io.TextIOWrapper(io.BytesIO(given), encoding="utf-8")
    import hookkit
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    if not asked:
        sys.exit(command_line(sys.argv[1:]))
    hookkit.run(answer)
