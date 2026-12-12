"""Validate a handoff/info pack (markdown) against the handoff-pack skill's seven parts before it is posted.

Checks: all seven parts are present as headings and in order (where things are; what you cannot see; what the
system does; rules; jobs; how to hand back; inspirations); the "where" part gives the pack's location as a full
path AND a link (the skill: "on main" alone means nothing); the rules part has at most ten items, each on one line;
the jobs part has 5-10 jobs, each with a unique id (C1, C2...) and a checkable definition of done; jobs marked
taken/done are counted so a stale pack is visible; and nothing secret-shaped is in the file. Heading matching is by
keywords, so wording can vary. It does not judge whether the jobs are good - only that the reader's questions are
answered.

Usage:
    from pack_check import check_pack
    problems, info = check_pack(markdown_text)     # problems == [] means the pack is complete
    python pack_check.py path/to/CLOUD_CLAUDE_PACK.md
    python pack_check.py --selftest
"""
import re
import sys

PARTS = [
    ("where things are", r"\bwhere\b"),
    ("what you cannot see", r"cannot see|can'?t see|not in git|invisible|what you lack"),
    ("what the system does", r"what (the system|it|this) does|30 seconds|overview|in brief"),
    ("rules", r"\brules?\b"),
    ("jobs", r"\bjobs?\b|\btasks?\b"),
    ("how to hand back", r"hand(ing)?[ -]?(it |work )?back|handback|report(ing)? back"),
    ("inspirations", r"inspiration|spirit|principles"),
]
_HEAD = re.compile(r"^\s*(#{1,6})\s+(.*)$")
_ITEM = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+(.*)$")
_JOB_ID = re.compile(r"^\s*(?:[-*+]\s+|\d+[.)]\s+|#{2,6}\s+)?\**\s*([A-Z]{1,2}\d{1,3})\b")
_DONE = re.compile(r"\bdone\b|\bDoD\b|definition of done|finished when|complete when", re.I)
_SECRET = re.compile(r"(?i)(api[_-]?key|secret|token|password)\s*[:=]\s*[\"']?[A-Za-z0-9_\-./+]{12,}|\bgh[pousr]_[A-Za-z0-9]{30,}|\bsk-[A-Za-z0-9]{20,}")


def _sections(text):
    """[(heading_text, level, [lines])] for every heading."""
    secs, cur = [], None
    for line in text.splitlines():
        m = _HEAD.match(line)
        if m:
            cur = (m.group(2).strip(), len(m.group(1)), [])
            secs.append(cur)
        elif cur is not None:
            cur[2].append(line)
    return secs


def _part_body(secs, idx):
    """Lines under a part heading, including deeper sub-headings until a heading of the same or higher level."""
    title, level, lines = secs[idx]
    out = list(lines)
    for t, lv, ls in secs[idx + 1:]:
        if lv <= level:
            break
        out.append("#" * lv + " " + t)
        out.extend(ls)
    return out


def check_pack(text):
    problems, info = [], {}
    secs = _sections(text)
    found = {}
    for name, pat in PARTS:
        for i, (title, _lv, _ls) in enumerate(secs):
            if re.search(pat, title, re.I) and i not in found.values():
                found[name] = i
                break
        else:
            problems.append("missing part: %s" % name)
    order = [found[n] for n, _ in PARTS if n in found]
    if order != sorted(order):
        problems.append("parts out of order (expected: %s)" % " / ".join(n for n, _ in PARTS))

    if "where things are" in found:
        body = "\n".join(_part_body(secs, found["where things are"]))
        if not re.search(r"https?://\S+", body):
            problems.append("where: no link to the pack/repo")
        if not re.search(r"(?<![\w/])([A-Za-z]:[\\/]|/(home|Users|mnt|c)/|~/)\S+", body):
            problems.append("where: no full path for where the pack lives")

    if "rules" in found:
        lines = _part_body(secs, found["rules"])
        items = [l for l in lines if _ITEM.match(l)]
        info["rules"] = len(items)
        if len(items) > 10:
            problems.append("rules: %d items, at most ten" % len(items))
        cont = [i for i, l in enumerate(lines) if _ITEM.match(l) and i + 1 < len(lines)
                and lines[i + 1].strip() and not _ITEM.match(lines[i + 1]) and not _HEAD.match(lines[i + 1])]
        if cont:
            problems.append("rules: %d rule(s) run past one line" % len(cont))

    if "jobs" in found:
        lines = _part_body(secs, found["jobs"])
        blocks, cur = [], None
        for l in lines:
            m = _JOB_ID.match(l)
            if m and (_ITEM.match(l) or l.lstrip().startswith("#") or l.lstrip().startswith("**")):
                cur = [m.group(1), [l]]
                blocks.append(cur)
            elif cur is not None:
                cur[1].append(l)
        ids = [b[0] for b in blocks]
        info["jobs"] = ids
        if not 5 <= len(ids) <= 10:
            problems.append("jobs: %d jobs with ids, want 5-10" % len(ids))
        dup = sorted({i for i in ids if ids.count(i) > 1})
        if dup:
            problems.append("jobs: duplicate ids %s" % ", ".join(dup))
        for jid, blines in blocks:
            if not _DONE.search("\n".join(blines)):
                problems.append("jobs: %s has no definition of done" % jid)
        info["taken_or_done"] = [jid for jid, bl in blocks if re.search(r"\b(TAKEN|CLAIMED|DONE)\b", bl[0])]

    if _SECRET.search(text):
        problems.append("secret-shaped string in the pack - secretscan before posting")
    return problems, info


def _good_pack():
    jobs = "\n".join("- **C%d** job %d: why it matters. Done when: test_c%d fails on the old bug and passes." % (i, i, i)
                     for i in range(1, 7))
    return """# Pack
## 1. Where things are
Repo: https://github.com/example/repo (main). This pack: C:\\Work\\PACK_2026-10-11.md
## 2. What you cannot see
data/ is not in git. Ask with NEEDS: pc and the exact URL.
## 3. What the system does in 30 seconds
Screens stocks; honest state: no edge found yet.
## 4. Rules
- No secrets in files.
- Never weaken a test.
- No network in tests.
## 5. Jobs
%s
## 6. How to hand back
Branch claude/<job>-<date>; post files, tests, planted bugs caught, what you could NOT run.
## 7. Inspirations
- Measure first (the 3.6 s batch probe).
""" % jobs


def _selftest():
    ok = True

    def check(cond, desc):
        nonlocal ok
        print(("PASS " if cond else "FAIL ") + desc)
        ok = ok and bool(cond)

    good = _good_pack()
    p, info = check_pack(good)
    check(p == [] and info["jobs"] == ["C1", "C2", "C3", "C4", "C5", "C6"] and info["rules"] == 3,
          "a complete seven-part pack passes (6 jobs, 3 rules)")

    no_hand = re.sub(r"## 6\. How to hand back\n.*\n", "", good)
    check("missing part: how to hand back" in check_pack(no_hand)[0], "a pack missing 'how to hand back' is REFUSED")

    swapped = good.replace("## 4. Rules", "## 4. TMP").replace("## 5. Jobs", "## 4. Rules").replace("## 4. TMP", "## 5. Jobs")
    check(any("out of order" in x for x in check_pack(swapped)[0]), "parts in the wrong order are caught")

    nolink = good.replace("https://github.com/example/repo", "the repo").replace("C:\\Work\\PACK_2026-10-11.md", "on main")
    pr = check_pack(nolink)[0]
    check("where: no link to the pack/repo" in pr and "where: no full path for where the pack lives" in pr,
          "'on main' with no path and no link is caught")

    nodone = good.replace("Done when: test_c3 fails on the old bug and passes.", "Nice to have.")
    check(check_pack(nodone)[0] == ["jobs: C3 has no definition of done"], "a job without a definition of done is named")

    many_rules = good.replace("- No network in tests.", "\n".join("- rule %d" % i for i in range(12)))
    check(any(x.startswith("rules: 14 items") for x in check_pack(many_rules)[0]), "more than ten rules is caught")

    few = re.sub(r"- \*\*C[3-6]\*\*.*\n", "", good)
    check(any("2 jobs" in x for x in check_pack(few)[0]), "fewer than five jobs is caught")

    leaky = good + "\napi_key = " + "Zx9" * 6 + "\n"
    check(any("secret" in x for x in check_pack(leaky)[0]), "a planted key-shaped string is caught")

    taken = good.replace("- **C2** job 2", "- **C2** (TAKEN by cloud-a) job 2")
    check(check_pack(taken)[1]["taken_or_done"] == ["C2"], "taken jobs are listed so a stale pack is visible")
    return ok


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    with open(argv[0], encoding="utf-8", errors="replace") as f:
        problems, info = check_pack(f.read())
    for p in problems:
        print("PROBLEM " + p)
    print("jobs: %s | taken/done: %s | rules: %s" % (", ".join(info.get("jobs", [])) or "-",
                                                      ", ".join(info.get("taken_or_done", [])) or "-", info.get("rules", "-")))
    print("PACK OK" if not problems else "%d problem(s)" % len(problems))
    return 0 if not problems else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
