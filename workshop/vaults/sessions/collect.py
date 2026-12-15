"""Build INDEX.md and UNDONE.md from the session cards in cards/.

Run from the GithubMaster folder:  python -B workshop/vaults/sessions/collect.py
--ids  prints the session ids already carded (the weekly sweep skips them).
--lessons  groups the cards' Lessons lines by shared words, names each group with hookkit.ask (one line, haiku),
  writes LESSONS.md: groups seen in 5+ sessions become proposals for Max (a rule or a fix ticket), never applied.
--selftest  checks the parser on a made-up card.
"""
import itertools
import re
import sys
import tempfile
from collections import defaultdict
from pathlib import Path, PurePath

HERE = Path(__file__).resolve().parent
CARDS = HERE / "cards"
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


def pr_states():
    """PR-STATE.tsv -> {("GithubMaster"|"brain", number): state}."""
    f = HERE / "PR-STATE.tsv"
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


def at_risk(cards):
    """SESSION-META.tsv rows with unpushed_work=true -> AT-RISK.md text (None if no meta file)."""
    f = HERE / "SESSION-META.tsv"
    if not f.exists():
        return None
    by_id = {c["id"]: c for c in cards}
    rows = []
    for line in f.read_text(encoding="utf-8").splitlines():
        p = line.split("\t")
        if line.startswith("#") or len(p) < 9 or p[3] != "true":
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


def build(cards, states=None):
    states = states or {}
    idx = ["# Session cards: index (generated by collect.py, do not hand-edit)", "",
           f"{len(cards)} cards, newest first. One card = one past Claude session.", "",
           "| Started | Status | Repo | Title | Card |", "|---|---|---|---|---|"]
    for c in cards:
        start = c["dates"].split(" to ")[0]
        idx.append(f"| {start} | {cell(c['status'])} | {cell(c['repo'])} | {cell(c['title'])} | [card](cards/{c['file']}) |")

    groups = {"max": [], "claude": [], "other": [], "done?": []}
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
            groups[key].append(f"- {text}{tag} ([{c['title']}](cards/{c['file']}), {c['dates'].split(' to ')[0]})")
    und = ["# Undone work from past sessions (generated by collect.py, do not hand-edit)", "",
           "Every 'Left undone' bullet from every card, newest session first.",
           "Done one? Edit its card: move the bullet to Done. Then rerun collect.py.",
           "[now: #N state] = that PR's state in PR-STATE.tsv. Items whose every PR is merged/closed sit in the last group.", ""]
    for key, head in (("max", "Waits on Max"), ("claude", "A session could do it"), ("other", "Not sorted"),
                      ("done?", "Probably done: every PR it names is merged or closed (check, then move to Done)")):
        und += [f"## {head} ({len(groups[key])})", ""] + (groups[key] or ["- none"]) + [""]
    return "\n".join(idx) + "\n", "\n".join(und)


def selftest():
    sample = ("# T\n- id: session_x\n- dates: 2026-12-01 to 2026-12-02 | status: BLOCKED | kind: k\n"
              "- repo: GithubMaster\n\n## Left undone\n- [max] click merge\n- [claude] fix y\n- none seen\n")
    c = parse(sample)
    assert c["id"] == "session_x" and c["status"] == "BLOCKED", c
    assert c["sections"]["left undone"][0] == "[max] click merge"
    c["file"] = "t.md"
    _, und = build([c])
    assert "Waits on Max (1)" in und and "A session could do it (1)" in und and "Not sorted (0)" in und, und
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
    print("collect selftest ok")


def selftest_lessons():
    """Made-up cards: 5 sessions meet a stop hook, 3 a merge conflict, 1 a lone lesson; the model is stubbed."""
    import os
    lines = ["The stop hook fired on uncommitted changes.", "Stop hooks flagged a claim not run.",
             "A stop hook fired while the commit ran.", "The Stop hook asked for a history rewrite.",
             "Stop hook noise: one junk log line.", "Merge conflicts in usage.txt: keep both rows.",
             "A merge conflict came back as master moved.", "Merge conflict again after the rebase.", "Lone lesson here."]
    cards = [{"id": f"s{i}", "file": f"c{i}.md", "sections": {"lessons": [b, "none seen"]}} for i, b in enumerate(lines)]
    assert words("Stop hooks fired, the class") == {"stop", "hook", "fired", "class"}
    got = group_lessons(cards)
    assert [(g[0], len(g[1])) for g in got] == [(("hook", "stop"), 5), (("conflict", "merge"), 3)], got
    was = os.environ.get("GHM_ASK_STUB")
    try:
        os.environ["GHM_ASK_STUB"] = "fix: the stop hook fires when nothing is wrong\nextra line"
        page = lessons_page(cards)
        assert "## Proposals for Max (1)" in page and "- Propose a fix ticket: the stop hook fires when nothing is wrong (5 sessions" in page, page
        assert "## All groups (2)" in page and "Lone lesson" not in page and "extra line" not in page, page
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


def main(argv):
    if "--selftest" in argv:
        return selftest()
    cards = load()
    if "--lessons" in argv:
        page = lessons_page(cards)
        (HERE / "LESSONS.md").write_text(page, encoding="utf-8")
        print(page.split("## All groups")[0].rstrip())
        return
    if "--ids" in argv:
        print("\n".join(c["id"] for c in cards if c["id"]))
        return
    idx, und = build(cards, pr_states())
    (HERE / "INDEX.md").write_text(idx, encoding="utf-8")
    (HERE / "UNDONE.md").write_text(und, encoding="utf-8")
    risk = at_risk(cards)
    if risk:
        (HERE / "AT-RISK.md").write_text(risk, encoding="utf-8")
    print(f"{len(cards)} cards -> INDEX.md, UNDONE.md" + (", AT-RISK.md" if risk else ""))


if __name__ == "__main__":
    main(sys.argv[1:])
