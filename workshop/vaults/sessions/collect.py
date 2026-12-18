"""Build INDEX.md and UNDONE.md from the session cards in cards/.

Run from the GithubMaster folder:  python -B workshop/vaults/sessions/collect.py
--ids  prints the session ids already carded (the weekly sweep skips them).
--lessons  groups the cards' Lessons lines by shared words, names each group with hookkit.ask (one line, haiku),
  writes LESSONS.md: groups seen in 5+ sessions become proposals for Max (a rule or a fix ticket), never applied.
--selftest  checks the parser on a made-up card.

Max's answers: ANSWERS.tsv (rows added by asks.py) is joined the way PR-STATE.tsv is. An answered [max] bullet
leaves "Waits on Max" for its own group; no card is edited. A row that cannot be read is listed at the end of
UNDONE.md and counted in the line this prints.
"""
import datetime
import hashlib
import itertools
import re
import sys
import tempfile
from collections import defaultdict
from pathlib import Path, PurePath

HERE = Path(__file__).resolve().parent
CARDS = HERE / "cards"
SESSION_URL = "https://claude.ai/code/"
sys.path[:0] = [str(p / "loadout" / "kits") for p in HERE.parents if (p / "loadout" / "kits" / "hookkit.py").exists()][:1]
try:
    from hookkit import ask
except ImportError:                                   # no hookkit here: groups keep their shared words as names
    ask = lambda *a, **k: None  # noqa: E731

PROPOSE = 5        # a lesson group seen in this many sessions is proposed to Max
GROUP_MIN = 3      # smaller groups are not listed
STOP = set("""a an the and or of to in on at by for with from into onto as is are was were be been being it its this that
these those not no do does did done has have had can could would should will may might must than then so but if when while
where which who what how all any each every one two only also just still even more most less very same other another own both
after before over under out up off about again once too there here they them their he she his her you your we our us me my
him via per eg ie session sessions""".split())

# Words that say the act needs things only the asking session's machine holds. HELD counts by itself; HELD_IF counts
# only when SESSION-META.tsv says that session has unpushed work; MAX_PC (his own computer) and FREED undo both.
HELD = re.compile(r"\bstash|uncommitted|not committed|untracked|\bnot pushed|(?<!nothing )(?<!no )unpushed|commit it\b|"
                  r"cloud machine|/home/user/|in (?:its|the|that|this) container|session is blocked|"
                  r"so the session can|force-push|\bworktree\b|saved patch", re.I)
HELD_IF = re.compile(r"\bcommit\b|\bpush\b|\bproceed\b|\bapprove\b|permission prompt", re.I)
MAX_PC = re.compile(r"\bPC\b|\bC:[\\/]|powershell", re.I)
FREED = re.compile(r"a new (?:one|session) (?:must|can|should)|that session is finished|any session", re.I)
# An answer (or a bullet) holding one of these cannot be taken back: the acting session re-confirms (article 12).
NO_UNDO = re.compile(r"\b(?:discard|delet|remov|drop|wipe|eras|purg|overwrit|forc)\w*", re.I)


def parse(text):
    """Card text -> dict: title, id, dates, status, repo, sections{name: [bullets]}."""
    card = {"title": "", "id": "", "dates": "", "status": "", "repo": "", "sections": {}}
    section = None
    for line in text.splitlines():
        if line.startswith("# ") and not card["title"]:
            card["title"] = line[2:].strip()
        elif line.startswith("## "):
            section = line[3:].strip().lower()
            card["sections"][section] = []
        elif line.startswith("- ") and section is None:
            m = re.match(r"- (id|dates|repo): (.*)", line)
            if m:
                key, val = m.groups()
                if key == "dates":
                    card["dates"], _, rest = val.partition("|")
                    st = re.search(r"status: (\w+)", rest)
                    card["status"] = st.group(1) if st else ""
                else:
                    card[key] = val.strip()
        elif line.startswith("- ") and section is not None:
            card["sections"][section].append(line[2:].strip())
        elif line.startswith("  ") and line.strip() and section is not None and card["sections"][section]:
            card["sections"][section][-1] += " " + line.strip()      # a wrapped bullet's next line
    card["dates"] = card["dates"].strip()
    return card


def is_none(bullet):
    return bullet.lower().strip(" .") in ("none seen", "none", "unclear")


def pr_states(here=HERE):
    """PR-STATE.tsv -> {("GithubMaster"|"brain", number): state}."""
    f = here / "PR-STATE.tsv"
    out = {}
    if f.exists():
        for line in f.read_text(encoding="utf-8").splitlines():
            parts = line.split("\t")
            if len(parts) >= 3 and not line.startswith("#"):
                out[(parts[0], int(parts[1]))] = parts[2]
    return out


def pr_refs(text):
    """PR refs named in a bullet: brain#N -> brain; #N, PR #N, GithubMaster#N -> GithubMaster;
    another repo (Autotrade#N) -> (that repo, N), which PR-STATE.tsv does not hold, so it is never called done."""
    refs = []
    for m in re.finditer(r"(?<![\w#])(?:([\w.-]+/)?([\w.-]+))?#(\d+)\b", text):
        name = (m.group(2) or "").lower()
        repo = "brain" if name == "brain" else "GithubMaster" if name in ("", "githubmaster", "pr") else m.group(2)
        refs.append((repo, int(m.group(3))))
    return refs


def cell(text):
    """Text safe inside a markdown table cell."""
    return str(text).replace("|", "/").replace("\n", " ")


def session_meta(here=HERE):
    """SESSION-META.tsv -> {session id: its 9 columns} (None if no meta file)."""
    f = here / "SESSION-META.tsv"
    if not f.exists():
        return None
    rows = (line.split("\t") for line in f.read_text(encoding="utf-8").splitlines() if not line.startswith("#"))
    return {p[0]: p for p in rows if len(p) >= 9}


def at_moment(at):
    """The `at` of a row as what rows are ordered by: its moment, whichever way the time is written (`10:02:00Z`,
    `10:02:00.900Z`, `11:02:00+01:00`; no zone reads as UTC). Words that are no time come before every time, so a
    row with a time always beats a row without one."""
    try:
        t = datetime.datetime.fromisoformat(str(at).strip().replace("Z", "+00:00"))
    except ValueError:
        return 0, str(at)
    return 1, (t if t.tzinfo else t.replace(tzinfo=datetime.timezone.utc)).astimezone(datetime.timezone.utc)


def answer_rows(here=HERE):
    """ANSWERS.tsv -> ({bullet key: its latest row as {answer, by, at, via, menu}}, [the lines that cannot be read]).
    Two rows for one key: the later `at` wins (a merge may reorder rows, so the order in the file is not trusted).
    A line with fewer than 5 tab-separated fields cannot be read; it is handed back so it is shown, not dropped.
    A row ends at a new line and nowhere else: a form feed or a Unicode line break inside an answer does not end it."""
    f = here / "ANSWERS.tsv"
    out, unread = {}, []
    if f.exists():
        for line in f.read_text(encoding="utf-8").split("\n"):
            p = line.split("\t")
            if not line.strip() or line.startswith("#"):
                continue
            if len(p) < 5:
                unread.append(line)
            elif p[0] not in out or at_moment(p[3]) >= at_moment(out[p[0]]["at"]):
                out[p[0]] = {"answer": p[1], "by": p[2], "at": p[3], "via": p[4], "menu": p[5] if len(p) > 5 else ""}
    return out, unread


def answers(here=HERE):
    """ANSWERS.tsv -> {bullet key: {answer, by, at, via, menu}}: the answers that stand. A key whose latest row is
    `undo` (asks.py: Max took the reply back) has no answer."""
    return {k: a for k, a in answer_rows(here)[0].items() if a["answer"].strip().lower() != "undo"}


def ask_key(file, text):
    """The name an answer is filed under: card file name (no .md) + 8 hex of the bullet's words."""
    return f"{file.removesuffix('.md')}:{hashlib.sha1(' '.join(text.split()).encode('utf-8')).hexdigest()[:8]}"


def origin_only(text, unpushed=False):
    """The words in a bullet that say only the asking session can act on it ("" when any session can)."""
    if MAX_PC.search(text) or FREED.search(text):
        return ""
    m = HELD.search(text) or (unpushed and HELD_IF.search(text))
    return m.group(0).strip().lower() if m else ""


def lost_answers(cards, said):
    """Keys in ANSWERS.tsv that match no bullet in any section of any card (a bullet moved to Done still matches)."""
    known = {ask_key(c["file"], re.sub(r"^\[(?:max|claude)\]\s*", "", b, flags=re.I))
             for c in cards for bullets in c["sections"].values() for b in bullets}
    return sorted(set(said or {}) - known)


def at_risk(cards, here=HERE):
    """SESSION-META.tsv rows with unpushed_work=true -> AT-RISK.md text (None if no meta file)."""
    meta = session_meta(here)
    if meta is None:
        return None
    by_id = {c["id"]: c for c in cards}
    rows = []
    for p in meta.values():
        if p[3] != "true":
            continue
        c = by_id.get(p[0], {"title": "?", "file": "", "dates": ""})
        link = f"[card](cards/{c['file']})" if c.get("file") else ""
        note = cell(p[6] or p[8])[:160]
        rows.append((c["dates"].split(" to ")[-1], f"| {cell(c['title'])} | {cell(p[2] or '-')} | {cell(p[4] or '-')} | {note} | {link} |"))
    rows.sort(reverse=True)
    head = ["# Sessions that report work left in their container (generated by collect.py, do not hand-edit)", "",
            f"{len(rows)} sessions have `unpushed_work: true` in their session record (SESSION-META.tsv).",
            "Means: files changed or commits made in that session's machine that were not pushed. Often trivial",
            "(a local settings file). Real work is only safe once on GitHub. Newest first.",
            "To save one: open the session in the Claude app, type: commit and push all your work, then open a draft PR.", "",
            "| Session | Branches | Machine | Last summary | Card |", "|---|---|---|---|---|"]
    return "\n".join(head + [r for _, r in rows]) + "\n"


def load(folder=CARDS):
    out = []
    # by name as text: Windows compares paths without case, so a sort of the paths put 2026-12-04_Zc6rYxBr.md before
    # 2026-12-04_yoBsCps3.md there and after it on Linux, and every Windows run rewrote INDEX.md and UNDONE.md
    for f in sorted((f for f in folder.glob("*.md") if f.name != "README.md"), key=lambda f: f.name, reverse=True):   # README.md: the home's rule
        c = parse(f.read_text(encoding="utf-8", errors="replace"))
        c["file"] = f.name
        out.append(c)
    return out


def undone(cards, states=None, said=None, meta=None):
    """Every 'Left undone' bullet -> {card, text, tag, group, key, held, answer}, cards in the order given.
    group: max / claude / other / done? and, for a [max] bullet Max answered: answered / says done / forgotten."""
    states, said, meta = states or {}, said or {}, meta or {}
    out = []
    for c in cards:
        for b in c["sections"].get("left undone", []):
            if is_none(b):
                continue
            m = re.match(r"\[(max|claude)\]\s*(.*)", b, re.I)
            key, text = (m.group(1).lower(), m.group(2)) if m else ("other", b)
            named = pr_refs(text)
            refs = [r for r in named if r in states]
            tag = ""
            if refs:
                tag = " [now: " + ", ".join(f"{'brain' if r[0] == 'brain' else ''}#{r[1]} {states[r]}" for r in refs) + "]"
                if len(refs) == len(named) and all(states[r] in ("merged", "closed") for r in refs):
                    key = "done?"
            row = {"card": c, "text": text, "key": ask_key(c["file"], text), "held": "", "answer": None}
            if key == "max":
                row["held"] = origin_only(text, meta.get(c["id"], [""] * 4)[3] == "true")
                row["answer"] = a = said.get(row["key"])
                word = a["answer"].strip().lower() if a else "later"
                if word != "later":                                  # "later" moves nothing
                    how, _, where = a["via"].partition(":")             # typed:SESSION from asks.py answer, deck:ASK from asks.py deck pull
                    note = (f"Max answered `{a['answer']}` on {a['at'][:10]} in "
                            + (f"Deck (ask {where})" if how == "deck" else f"session {where or a['via']}"))
                    if word in ("done", "forget"):
                        key = "says done" if word == "done" else "forgotten"
                    elif row["held"]:                                # stays: a fresh session cannot do it
                        note += f"; only the asking session can act: {SESSION_URL}{c['id']}"
                    else:
                        key = "answered"
                        if NO_UNDO.search(word) or NO_UNDO.search(text):
                            note += ": re-confirm with Max before the act"
                    tag += f" [{note}]"
            out.append({**row, "tag": tag, "group": key})
    return out


def build(cards, states=None, said=None, meta=None, unread=()):
    idx = ["# Session cards: index (generated by collect.py, do not hand-edit)", "",
           f"{len(cards)} cards, newest first. One card = one past Claude session.", "",
           "| Started | Status | Repo | Title | Card |", "|---|---|---|---|---|"]
    for c in cards:
        start = c["dates"].split(" to ")[0]
        idx.append(f"| {start} | {cell(c['status'])} | {cell(c['repo'])} | {cell(c['title'])} | [card](cards/{c['file']}) |")

    groups = {k: [] for k in ("answered", "max", "claude", "other", "done?", "says done", "forgotten")}
    rows = undone(cards, states, said, meta)
    for r in rows:
        c = r["card"]
        groups[r["group"]].append(f"- {r['text']}{r['tag']} ([{c['title']}](cards/{c['file']}), {c['dates'].split(' to ')[0]})")
    lost = lost_answers(cards, said)                                 # the card changed under the answer: shown, not dropped
    und = ["# Undone work from past sessions (generated by collect.py, do not hand-edit)", "",
           "Every 'Left undone' bullet from every card, newest session first.",
           "Done one? Edit its card: move the bullet to Done. Then rerun collect.py.",
           "[now: #N state] = that PR's state in PR-STATE.tsv. Items whose every PR is merged/closed sit in the last group.", ""]
    for key, head in (("answered", "Max answered: a session can do it now"),
                      ("max", "Waits on Max"), ("claude", "A session could do it"), ("other", "Not sorted"),
                      ("done?", "Probably done: every PR it names is merged or closed (check, then move to Done)"),
                      ("says done", "Max says done"), ("forgotten", "Forgotten by Max")):
        if groups[key] or key in ("max", "claude", "other", "done?"):         # an answer group shows only when it holds one
            und += [f"## {head} ({len(groups[key])})", ""] + (groups[key] or ["- none"]) + [""]
    if lost:
        und += [f"## Answers that match no bullet now ({len(lost)}): the card changed; if it still waits, ask again", ""]
        und += [f"- {k}: `{said[k]['answer']}` on {said[k]['at'][:10]}" for k in lost] + [""]
    if unread:
        und += [f"## Rows in ANSWERS.tsv that cannot be read ({len(unread)}): fewer than 5 tab-separated fields; "
                "they answer nothing until fixed or deleted by hand", ""]
        und += [f"- `{cell(' '.join(u.split()))[:160]}`" for u in unread] + [""]
    return "\n".join(idx) + "\n", "\n".join(und)


def group_of(und, head):
    """UNDONE.md text -> the lines of the one group whose heading starts with `head`."""
    return und.split(f"## {head}")[1].split("\n## ")[0]


def selftest():
    sample = ("# T\n- id: session_x\n- dates: 2026-12-01 to 2026-12-02 | status: BLOCKED | kind: k\n"
              "- repo: GithubMaster\n\n## Left undone\n- [max] click merge\n- [claude] fix y\n- none seen\n")
    c = parse(sample)
    assert c["id"] == "session_x" and c["status"] == "BLOCKED", c
    assert (c["title"], c["dates"], c["repo"]) == ("T", "2026-12-01 to 2026-12-02", "GithubMaster"), c
    assert c["sections"]["left undone"][0] == "[max] click merge"
    c["file"] = "t.md"
    idx, und = build([c])
    assert "Waits on Max (1)" in und and "A session could do it (1)" in und and "Not sorted (0)" in und, und
    # a card's row in INDEX.md and a bullet's line in UNDONE.md carry the day the session started, not the day it ended
    assert "1 cards, newest first." in idx and idx.endswith("| 2026-12-01 | BLOCKED | GithubMaster | T | [card](cards/t.md) |\n"), idx
    assert "- click merge ([T](cards/t.md), 2026-12-01)\n" in und, und
    c["sections"]["left undone"].append("[max] merge #5 and brain#6")
    _, und = build([c], {("GithubMaster", 5): "merged", ("brain", 6): "closed"})
    assert "Waits on Max (1)" in und and "Probably done" in und and "[now: #5 merged, brain#6 closed]" in und, und
    assert pr_refs("merge #5, brain#6, Autotrade#7, step x#2") == [("GithubMaster", 5), ("brain", 6), ("Autotrade", 7), ("x", 2)]
    c["sections"]["left undone"] = ["[max] merge #5 and Autotrade#7"]
    _, und = build([c], {("GithubMaster", 5): "merged"})
    assert "Probably done" in und and "Waits on Max (1)" in und, und       # an untracked ref keeps it open
    assert parse("## Left undone\n- [max] a\n  b\n")["sections"]["left undone"] == ["[max] a b"]
    assert cell("a|b") == "a/b"
    assert at_risk([]) is None or at_risk([]).startswith("# Sessions")
    # Max's answers (ANSWERS.tsv rows) move [max] bullets to new groups; the card text is never touched
    c["sections"]["left undone"] = ["[max] say yes to A", "[max] B waits", "[max] C old", "[max] remove D?",
                                    "[max] Reply `discard` so the stash is dropped", "[max] E"]
    row = {"by": "Max", "at": "2026-12-10T08:00:00Z", "via": "typed:s9"}
    said = {ask_key("t.md", "say yes to A"): {**row, "answer": "yes"}, ask_key("t.md", "B waits"): {**row, "answer": "later"},
            ask_key("t.md", "C old"): {**row, "answer": "forget"}, ask_key("t.md", "remove D?"): {**row, "answer": "remove it"},
            ask_key("t.md", "Reply `discard` so the stash is dropped"): {**row, "answer": "discard"},
            ask_key("t.md", "E"): {**row, "answer": "done"}, "zeta.md:00000000": {**row, "answer": "no"},
            "gone.md:00000000": {**row, "answer": "yes"}, "alpha.md:ffffffff": {**row, "answer": "go"}}
    _, und = build([c], {}, said)
    assert "Max answered: a session can do it now (2)" in und and "Waits on Max (2)" in und, und     # later stays
    assert "Forgotten by Max (1)" in und and "Max says done (1)" in und, und
    assert "- E [Max answered `done`" in group_of(und, "Max says done"), und                 # `done` and `forget` are not swapped
    assert "- C old [Max answered `forget`" in group_of(und, "Forgotten by Max"), und
    assert "- say yes to A [Max answered `yes` on 2026-12-10 in session s9] (" in und, und
    via_deck = build([c], {}, {ask_key("t.md", "say yes to A"): {**row, "answer": "yes", "via": "deck:A7"}})[1]
    assert "- say yes to A [Max answered `yes` on 2026-12-10 in Deck (ask A7)] (" in via_deck, via_deck     # a row asks.py deck pull filed
    assert "- remove D? [Max answered `remove it` on 2026-12-10 in session s9: re-confirm with Max before the act]" in und
    held = [ln for ln in und.split("## Waits on Max")[1].split("## ")[0].splitlines() if "stash" in ln]
    assert held and "only the asking session can act: https://claude.ai/code/session_x" in held[0], und   # never 'a session can do it'
    # an answer that matches no bullet is shown, not dropped; three of them come in a-z order of their keys
    assert "match no bullet now (3)" in und and und.endswith(
        "\n\n- alpha.md:ffffffff: `go` on 2026-12-10\n- gone.md:00000000: `yes` on 2026-12-10\n- zeta.md:00000000: `no` on 2026-12-10\n"), und
    orphans = [f"{name}.md:{i:08x}" for i, name in enumerate(("kilo", "bravo", "tango", "echo", "papa", "delta", "yankee", "golf"))]
    assert lost_answers([c], dict.fromkeys(orphans + [ask_key("t.md", "E")])) == sorted(orphans), lost_answers([c], dict.fromkeys(orphans))
    # the name an answer is filed under is on disk in ANSWERS.tsv: it must not change (spaces in the bullet do not count)
    assert ask_key("t.md", "B waits") == ask_key("t.md", " B   waits ") == "t:d7e8ed16", ask_key("t.md", "B waits")
    assert build([c], {}) == build([c], {}, {}) and "Max answered" not in build([c], {})[1]   # no answers: nothing new
    c["sections"]["done"] = [c["sections"]["left undone"].pop(0)]                             # the work got done
    assert lost_answers([c], said) == ["alpha.md:ffffffff", "gone.md:00000000", "zeta.md:00000000"]     # a bullet in Done still matches
    assert "a session can do it now (1)" in build([c], {}, said)[1]
    assert origin_only("they stay uncommitted") and not origin_only("Nothing unpushed.") and not origin_only("merge #5")
    assert origin_only("say push", True) and not origin_only("say push") and not origin_only("commit on your PC", True)
    # two shapes two blind readers called origin-only and the words above missed (second read, 2026-12-18)
    assert origin_only("preset.txt still modified in the `acu` worktree") and origin_only("Decide what to do with the saved patch.")
    assert not origin_only("the worktree on your PC") and not origin_only("apply the patch from #12")
    assert not origin_only("tell the session; that session is finished; a new one must continue the stash")
    # the word lists, one row for each of their words: (bullet, its session reports unpushed work, the words origin_only hands back)
    for text, unpushed, held in (
            ("Stashed changes wait for a decision.", False, "stash"), ("Two files stay uncommitted.", False, "uncommitted"),
            ("The fix is not committed yet.", False, "not committed"), ("An untracked notes file is left.", False, "untracked"),
            ("The branch is not pushed.", False, "not pushed"), ("One unpushed branch is left.", False, "unpushed"),
            ("Nothing unpushed is left.", False, ""), ("There is no unpushed work.", False, ""),
            ("Say yes and it will commit it.", False, "commit it"), ("It will commit items one by one.", False, ""),
            ("The file is on the cloud machine.", False, "cloud machine"), ("See /home/user/notes.txt first.", False, "/home/user/"),
            ("The build is in its container.", False, "in its container"), ("The build is in the container.", False, "in the container"),
            ("The build is in that container.", False, "in that container"), ("The build is in this container.", False, "in this container"),
            ("The build is in a container.", False, ""), ("The session is blocked until then.", False, "session is blocked"),
            ("Answer so the session can go on.", False, "so the session can"), ("Allow the force-push of the branch.", False, "force-push"),
            ("Pick what to do with the worktree.", False, "worktree"), ("Two worktrees are left.", False, ""),
            ("Decide about the saved patch.", False, "saved patch"),
            # HELD_IF: these count only when the session's record says unpushed work
            ("Say go and it will commit.", True, "commit"), ("Say go and it will commit.", False, ""),
            ("It will commit items one by one.", True, "commit"), ("Say go to push the branch.", True, "push"),
            ("Say go to push the branch.", False, ""), ("Say go and it will proceed.", True, "proceed"),
            ("Say go and it will proceed.", False, ""), ("Approve the plan first.", True, "approve"),
            ("Approve the plan first.", False, ""), ("Answer the permission prompt.", True, "permission prompt"),
            ("Answer the permission prompt.", False, ""), ("The commits are pushed already.", True, ""),
            ("Its approval is pending.", True, ""), ("The plan is approved and the run proceeds.", True, ""),
            # MAX_PC: the bullet names Max's own computer, so no session's machine holds it
            ("Drop the stash on your PC.", True, ""), ("Drop the stash on your pc.", False, ""), ("The stash is in C:\\brain.", True, ""),
            ("The stash is in C:/brain.", True, ""), ("Run the stash step in PowerShell.", True, ""),
            ("The stash holds the NPC notes.", False, "stash"), ("The stash has doc:/notes in it.", False, "stash"),
            # FREED: the bullet itself says another session can take it
            ("The stash is left; a new one must take it.", True, ""), ("The stash is left; a new session can take it.", True, ""),
            ("The stash is left; a new one should take it.", True, ""), ("The stash is left; that session is finished.", True, ""),
            ("The stash is something any session can pop.", True, ""), ("The stash is left. Any session can pop it.", True, ""),
            ("The stash is left; a new one will take it.", False, "stash")):
        assert origin_only(text, unpushed) == held, (text, unpushed, origin_only(text, unpushed))

    def answered(bullet, answer):
        """The line UNDONE.md holds, under "Max answered", for one [max] bullet that Max answered `answer`."""
        card = {**parse(sample), "file": "t.md"}
        card["sections"]["left undone"] = ["[max] " + bullet]
        lines = group_of(build([card], {}, {ask_key("t.md", bullet): {**row, "answer": answer}})[1], "Max answered").splitlines()
        return next(ln for ln in lines if ln.startswith(f"- {bullet} [Max answered `{answer}` on 2026-12-10 in session s9"))

    # an act that cannot be taken back is re-confirmed, whether the answer names it or only the bullet does (a plain `yes`)
    confirm = ": re-confirm with Max before the act] ("
    assert confirm in answered("Delete the old logs of item F?", "yes") and confirm not in answered("Keep the old logs of item F?", "yes")
    for act in ("discard both", "delete it", "removing is fine", "Drop it", "wipe it", "erase it", "purge it", "overwrite it", "FORCE it"):
        assert confirm in answered("Pick what happens to item F.", act), act                 # the answer names the act
        assert confirm in answered(f"Item F: {act}?", "yes"), act                             # only the bullet does
    for plain in ("yes", "keep both", "enforce the rule", "the backdrop stays"):
        assert confirm not in answered("Pick what happens to item F.", plain), plain
    # the same bullet: held when its session's record says unpushed work, any session's when the record says no or is not there
    c2 = {**parse(sample), "file": "t.md"}
    c2["sections"]["left undone"] = ["[max] say push"]
    yes = {ask_key("t.md", "say push"): {**row, "answer": "yes"}}
    und = build([c2], {}, yes, {"session_x": ["session_x", "", "", "true"]})[1]
    assert "- say push [Max answered `yes` on 2026-12-10 in session s9; only the asking session can act: " in group_of(und, "Waits on Max"), und
    for meta in ({"session_x": ["session_x", "", "", "false"]}, {"session_y": ["session_y", "", "", "true"]}, None):
        und = build([c2], {}, yes, meta)[1]
        assert "- say push [Max answered `yes` on 2026-12-10 in session s9] (" in group_of(und, "Max answered"), (meta, und)
    # ANSWERS.tsv as a file: a row that cannot be read is shown, not dropped; `undo` takes the row before it back
    with tempfile.TemporaryDirectory() as tmp:
        key, tail = ask_key("t.md", "B waits"), "Max\t2026-12-10T08:00:00Z\ttyped:s9"
        Path(tmp, "ANSWERS.tsv").write_text(
            f"# key\tanswer\tby\tat\tvia\n\n{key}\tyes\t{tail}\task-0a0a0a\n{key}\tno\tMax\t2026-12-10T08:00:00Z\n"
            f"{key} later Max 2026-12-10 typed\ngone.md:00000000\tyes\t{tail}\n", encoding="utf-8")
        latest, unread = answer_rows(Path(tmp))
        assert latest[key] == {"answer": "yes", "by": "Max", "at": "2026-12-10T08:00:00Z", "via": "typed:s9", "menu": "ask-0a0a0a"}
        assert unread == [f"{key}\tno\tMax\t2026-12-10T08:00:00Z", f"{key} later Max 2026-12-10 typed"], unread
        und = build([c], {}, answers(Path(tmp)), None, unread)[1]
        assert "cannot be read (2)" in und and f"- `{key} no Max 2026-12-10T08:00:00Z`" in und and "match no bullet now (1)" in und, und
        assert "cannot be read" not in build([c], {}, said)[1]
        assert "- `" + "x" * 160 + "`\n" in build([c], {}, {}, None, ["x" * 200])[1]        # a long row is shown cut at 160 letters
        with Path(tmp, "ANSWERS.tsv").open("a", encoding="utf-8") as f:
            f.write(f"{key}\tundo\tMax\t2026-12-10T09:00:00Z\ttyped:s9\task-0a0a0a\n")
        assert key not in answers(Path(tmp)) and answer_rows(Path(tmp))[0][key]["answer"] == "undo"
        assert "gone.md:00000000" in answers(Path(tmp))
        # two rows for one key: the later `at` wins wherever the row sits in the file; the same `at`: the later line
        Path(tmp, "ANSWERS.tsv").write_text(
            "k1\tnew\tMax\t2026-12-10T09:00:00Z\ttyped:s9\nk1\told\tMax\t2026-12-10T08:00:00Z\ttyped:s9\n"
            "k2\tfirst\tMax\t2026-12-10T08:00:00Z\ttyped:s9\nk2\tsecond\tMax\t2026-12-10T08:00:00Z\ttyped:s9\n", encoding="utf-8")
        assert {k: a["answer"] for k, a in answer_rows(Path(tmp))[0].items()} == {"k1": "new", "k2": "second"}
        # the later moment wins however its time is written; words that are no time lose to any time; a row ends only at a new line
        Path(tmp, "ANSWERS.tsv").write_text(
            "k1\ttyped\tMax\t2026-12-10T10:02:00.900Z\ttyped:s9\nk1\tpressed\tMax\t2026-12-10T10:02:00Z\tdeck:A5\tdeck\n"
            "k2\tfirst\tMax\t2026-12-10T12:00:00+02:00\ttyped:s9\nk2\thalf an hour on\tMax\t2026-12-10T10:30:00Z\ttyped:s9\n"
            "k3\tdated\tMax\t2026-12-10T08:00:00Z\ttyped:s9\nk3\tundated\tMax\tsoon\ttyped:s9\n"
            "k4\tyes\x0cno\u2028k9\tMax\t2026-12-10T08:00:00Z\tdeck:A5\tdeck\n", encoding="utf-8")
        latest, unread = answer_rows(Path(tmp))
        assert {k: a["answer"] for k, a in latest.items()} == {
            "k1": "typed", "k2": "half an hour on", "k3": "dated", "k4": "yes\x0cno\u2028k9"} and not unread, (latest, unread)
        assert at_moment("2026-12-10T10:02:00") == at_moment("2026-12-10T10:02:00.000Z") == at_moment("2026-12-10T11:02:00+01:00")
        assert at_moment("deck:A5") < at_moment("2026-12-10T08:00:00Z") < at_moment("2026-12-10T08:00:00.001Z")
    with tempfile.TemporaryDirectory() as tmp:     # SESSION-META.tsv -> AT-RISK.md: the sessions that report unpushed work, last day first
        here = Path(tmp)
        assert session_meta(here) is None and at_risk([], here) is None                       # no record file: no page
        rows = [("s1", "r", "b1", "true", "m1", "o", "sum one", "n", "last one"), ("s2", "", "", "true", "", "", "", "", "last two"),
                ("s3", "r", "b3", "false", "m3", "o", "sum three", "n", "x"), ("s4", "r", "b4", "true", "m4", "o", "y" * 200, "n", "x"),
                ("s5", "r", "b5", "true", "m5")]                                              # under 9 fields: not a session's row
        (here / "SESSION-META.tsv").write_text("# id\trepos\n" + "".join("\t".join(r) + "\n" for r in rows), encoding="utf-8")
        assert sorted(session_meta(here)) == ["s1", "s2", "s3", "s4"] and session_meta(here)["s1"] == list(rows[0])
        page = at_risk([{"id": "s1", "title": "One", "file": "c1.md", "dates": "2026-12-01 to 2026-12-09"},
                        {"id": "s4", "title": "Fo|ur", "file": "c4.md", "dates": "2026-12-05 to 2026-12-06"}], here)
        assert page.startswith("# Sessions that report work left") and "\n3 sessions have `unpushed_work: true`" in page, page
        assert page.endswith("| One | b1 | m1 | sum one | [card](cards/c1.md) |\n"               # its summary, else its last act
                             "| Fo/ur | b4 | m4 | " + "y" * 160 + " | [card](cards/c4.md) |\n"
                             "| ? | - | - | last two |  |\n"), page                             # no card: still listed
    with tempfile.TemporaryDirectory() as tmp:     # cards in name order on every system, Windows' case-blind path order too
        for name in ("2026-12-04_yoBsCps3.md", "2026-12-04_Zc6rYxBr.md", "2026-12-04_WDowgfhs.md"):
            (Path(tmp) / name).write_text("# t\n", encoding="utf-8")
        was = PurePath.__lt__, PurePath.__gt__
        PurePath.__lt__ = lambda a, b: [p.lower() for p in a.parts] < [p.lower() for p in b.parts]
        PurePath.__gt__ = lambda a, b: [p.lower() for p in a.parts] > [p.lower() for p in b.parts]
        try:
            got = [c["file"] for c in load(Path(tmp))]
        finally:
            PurePath.__lt__, PurePath.__gt__ = was
        assert got == ["2026-12-04_yoBsCps3.md", "2026-12-04_Zc6rYxBr.md", "2026-12-04_WDowgfhs.md"], got
    selftest_lessons()
    selftest_switches()
    print("collect selftest ok")


def selftest_switches():
    """main() on a made-up vault in a temp folder: what each switch prints and which files it writes."""
    import contextlib
    import io
    import os

    def run(*argv):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            main(list(argv), here)
        return out.getvalue(), sorted(f.name for f in here.iterdir())

    was = os.environ.get("GHM_ASK_STUB")
    os.environ["GHM_ASK_STUB"] = "rule: stop hooks fire too often"            # --lessons must not call a model from a selftest
    try:
        with tempfile.TemporaryDirectory() as tmp:
            here = Path(tmp)
            (here / "cards").mkdir()
            for name, sid in (("2026-12-02_bbbb.md", "session_b"), ("2026-12-01_aaaa.md", "session_a"), ("2026-11-30_none.md", "")):
                (here / "cards" / name).write_text(
                    f"# {name[11:15]}\n" + (f"- id: {sid}\n" if sid else "") + f"- dates: {name[:10]} to {name[:10]} | status: DONE\n\n"
                    f"## Left undone\n- [max] decide {name[11:15]}\n\n## Lessons\n- The stop hook fired.\n", encoding="utf-8")
            (here / "cards" / "README.md").write_text("# the home's rule\n- id: session_readme\n", encoding="utf-8")
            (here / "ANSWERS.tsv").write_text("# key\tanswer\nno tabs in this row\n", encoding="utf-8")
            out, files = run("--ids")                               # newest card first, no card without an id, nothing written
            assert out == "session_b\nsession_a\n" and files == ["ANSWERS.tsv", "cards"], (out, files)
            out, files = run("--lessons")                           # writes LESSONS.md only, prints its top part
            assert files == ["ANSWERS.tsv", "LESSONS.md", "cards"], files
            assert out.startswith("# Lessons that repeat") and out.endswith("## Proposals for Max (0)\n\n- none\n"), out
            assert "### stop hooks fire too often [rule] (3 sessions" in (here / "LESSONS.md").read_text(encoding="utf-8")
            out, files = run()                                      # the two pages; no session record, so no AT-RISK.md
            assert out == "3 cards -> INDEX.md, UNDONE.md; 1 rows in ANSWERS.tsv cannot be read (listed at the end of UNDONE.md)\n", out
            assert files == ["ANSWERS.tsv", "INDEX.md", "LESSONS.md", "UNDONE.md", "cards"], files
            und = (here / "UNDONE.md").read_text(encoding="utf-8")
            assert "## Waits on Max (3)" in und and "cannot be read (1)" in und and "- `no tabs in this row`" in und, und
            assert "3 cards, newest first." in (here / "INDEX.md").read_text(encoding="utf-8")
            (here / "ANSWERS.tsv").unlink()
            (here / "SESSION-META.tsv").write_text("session_a\tr\tb\ttrue\tm\to\tsum\tn\tlast\n", encoding="utf-8")
            out, files = run()
            assert out == "3 cards -> INDEX.md, UNDONE.md, AT-RISK.md\n" and "AT-RISK.md" in files, (out, files)
            assert "| aaaa | b | m | sum | [card](cards/2026-12-01_aaaa.md) |" in (here / "AT-RISK.md").read_text(encoding="utf-8")
    finally:
        os.environ.pop("GHM_ASK_STUB", None) if was is None else os.environ.__setitem__("GHM_ASK_STUB", was)


def selftest_lessons():
    """Made-up cards: 5 sessions meet a stop hook, 3 a merge conflict, 1 a lone lesson; the model is stubbed."""
    import os
    lines = ["The stop hook fired on uncommitted changes.", "Stop hooks flagged a claim not run.",
             "A stop hook fired while the commit ran.", "The Stop hook asked for a history rewrite.",
             "Stop hook noise: one junk log line.", "Merge conflicts in usage.txt: keep both rows.",
             "A merge conflict came back as master moved.", "Merge conflict again after the rebase.", "Lone lesson here."]
    cards = [{"id": f"s{i}", "file": f"c{i}.md", "sections": {"lessons": [b, "none seen"]}} for i, b in enumerate(lines)]
    assert words("Stop hooks fired, the class") == {"stop", "hook", "fired", "class"}
    assert words("a fix on CI ran") == {"fix", "ran"}                    # three letters are a word, two are not
    got = group_lessons(cards)
    assert [(g[0], len(g[1])) for g in got] == [(("hook", "stop"), 5), (("conflict", "merge"), 3)], got
    first_line, first_card = got[0][2][0]
    assert [len(g[2]) for g in got] == [5, 3] and first_line == lines[0] and first_card == cards[0], got      # a group holds its own lines
    # cards with no id count by file name; two pairs seen in as many sessions come out in a-z order, not in card order
    loose = [{"id": "", "file": f"n{i}.md", "sections": {"lessons": ["zeta yoke", "alpha beta"]}} for i in range(3)]
    assert [(g[0], sorted(g[1])) for g in group_lessons(loose)] == [
        (("alpha", "beta"), ["n0.md", "n1.md", "n2.md"]), (("yoke", "zeta"), ["n0.md", "n1.md", "n2.md"])], group_lessons(loose)
    was = os.environ.get("GHM_ASK_STUB")
    try:
        os.environ["GHM_ASK_STUB"] = "fix: the stop hook fires when nothing is wrong\nextra line"
        page = lessons_page(cards)
        assert "## Proposals for Max (1)" in page and "- Propose a fix ticket: the stop hook fires when nothing is wrong (5 sessions" in page, page
        assert "## All groups (2)" in page and "Lone lesson" not in page and "extra line" not in page, page
        assert "\n9 Lessons lines on 9 cards; 2 groups of 3+ sessions sharing two words.\n" in page, page[:400]
        assert "- The stop hook fired on uncommitted changes. ([card](cards/c0.md))\n" in page, page       # each line, with its card
        assert "- Merge conflict again after the rebase. ([card](cards/c7.md))\n" in page, page
        # a proposal counts sessions, not lines: 5 lines from 3 sessions are a group, not a proposal
        few = [{"id": f"t{i}", "file": f"t{i}.md", "sections": {"lessons": ["The stop hook fired."] * n}} for i, n in enumerate((3, 1, 1))]
        page = lessons_page(few)
        assert "## Proposals for Max (0)\n\n- none\n" in page and "## All groups (1)" in page and page.count("- The stop hook fired. (") == 5, page
        os.environ["GHM_ASK_STUB"] = ""
        assert name_group(("hook", "stop"), got[0][2]) == ("?", "shared words: hook + stop")
        os.environ["GHM_ASK_STUB"] = "Stop hook noise"                  # no kind given: kept as the name, kind unknown
        assert name_group(("hook", "stop"), got[0][2]) == ("?", "Stop hook noise")
    finally:
        os.environ.pop("GHM_ASK_STUB", None) if was is None else os.environ.__setitem__("GHM_ASK_STUB", was)


def words(text):
    """A lesson's content words: lower case, no stop words, a plural's s dropped (hooks -> hook)."""
    out = set()
    for w in re.findall(r"[a-z][a-z0-9_]+", text.lower()):
        if len(w) < 3 or w in STOP:
            continue
        out.add(w[:-1] if len(w) > 4 and w.endswith("s") and not w.endswith("ss") else w)
    return out


def group_lessons(cards, least=GROUP_MIN):
    """Lessons lines -> groups, biggest first: [(shared word pair, {session ids}, [(line, card)])].
    Greedy: the word pair found in the most sessions' lessons makes a group of every lesson holding both words;
    those leave the pool; repeat until no pair is in `least` sessions. Ties: the pair's words in a-z order."""
    pool = [(b, c, words(b)) for c in cards for b in c["sections"].get("lessons", []) if not is_none(b)]
    groups = []
    while True:
        seen = defaultdict(set)
        for b, c, ws in pool:
            for pair in itertools.combinations(sorted(ws), 2):
                seen[pair].add(c["id"] or c.get("file", ""))
        if not seen:
            break
        pair, ids = min(seen.items(), key=lambda kv: (-len(kv[1]), kv[0]))
        if len(ids) < least:
            break
        groups.append((pair, ids, [(b, c) for b, c, ws in pool if set(pair) <= ws]))
        pool = [x for x in pool if not set(pair) <= x[2]]
    return groups


NAME_SYSTEM = ("You name a group of lessons that past Claude sessions wrote down. Reply with ONE line only: "
               "`rule: <name>` if sessions should act differently, or `fix: <name>` if code or a setting should change. "
               "The name: at most 12 plain words saying what keeps happening.")


def name_group(pair, lines):
    """One hookkit.ask call -> (kind, name). No model: ("?", "shared words: a + b")."""
    got = ask("Lessons:\n" + "\n".join("- " + b[:300] for b, _ in lines[:20]), NAME_SYSTEM)
    line = (got or "").strip().splitlines()[0].strip(" `*-") if (got or "").strip() else ""
    m = re.match(r"(rule|fix)\s*:\s*(.+)", line, re.I)
    if m:
        return m.group(1).lower(), m.group(2).strip()
    return ("?", line) if line else ("?", "shared words: " + " + ".join(pair))


def lessons_page(cards, propose=PROPOSE):
    """LESSONS.md text: every group with its name and lines; groups in `propose`+ sessions listed first as proposals."""
    groups = [(pair, ids, lines, *name_group(pair, lines)) for pair, ids, lines in group_lessons(cards)]
    total = sum(1 for c in cards for b in c["sections"].get("lessons", []) if not is_none(b))
    top = [g for g in groups if len(g[1]) >= propose]
    out = ["# Lessons that repeat across sessions (generated by collect.py --lessons, do not hand-edit)", "",
           f"{total} Lessons lines on {len(cards)} cards; {len(groups)} groups of {GROUP_MIN}+ sessions sharing two words.",
           "Grouped by code (shared word pairs); each group named in one line by hookkit.ask (haiku).",
           f"Proposals are groups seen in {propose}+ sessions. Nothing here is applied: Max decides; a rule goes to",
           "CONSTITUTION.md or a CLAUDE.md, a fix becomes a wayfinder ticket.", "",
           f"## Proposals for Max ({len(top)})", ""]
    for pair, ids, lines, kind, name in top:
        what = {"rule": "a rule", "fix": "a fix ticket"}.get(kind, "a rule or a fix ticket")
        out.append(f"- Propose {what}: {cell(name)} ({len(ids)} sessions; words: {' + '.join(pair)})")
    out += [""] if top else ["- none", ""]
    out += [f"## All groups ({len(groups)})", ""]
    for pair, ids, lines, kind, name in groups:
        out += [f"### {cell(name)} [{kind}] ({len(ids)} sessions; words: {' + '.join(pair)})", ""]
        out += [f"- {b} ([card](cards/{c['file']}))" for b, c in lines] + [""]
    return "\n".join(out)


def main(argv, here=HERE):
    """here: the vault folder (the selftest gives a made-up one)."""
    if "--selftest" in argv:
        return selftest()
    cards = load(here / "cards")
    if "--lessons" in argv:
        page = lessons_page(cards)
        (here / "LESSONS.md").write_text(page, encoding="utf-8")
        print(page.split("## All groups")[0].rstrip())
        return
    if "--ids" in argv:
        print("\n".join(c["id"] for c in cards if c["id"]))
        return
    unread = answer_rows(here)[1]
    idx, und = build(cards, pr_states(here), answers(here), session_meta(here), unread)
    (here / "INDEX.md").write_text(idx, encoding="utf-8")
    (here / "UNDONE.md").write_text(und, encoding="utf-8")
    risk = at_risk(cards, here)
    if risk:
        (here / "AT-RISK.md").write_text(risk, encoding="utf-8")
    print(f"{len(cards)} cards -> INDEX.md, UNDONE.md" + (", AT-RISK.md" if risk else "")
          + (f"; {len(unread)} rows in ANSWERS.tsv cannot be read (listed at the end of UNDONE.md)" if unread else ""))


if __name__ == "__main__":
    main(sys.argv[1:])
