"""Find text that still states a ruling DECISIONS.md has since superseded, lifted, amended, narrowed or replaced.

DECISIONS.md is append-only: a changed decision gets a new row that names the old one. Nothing walks the other way and
asks which notes, skills, plan cards and rule files still state the old row. This does, read-only.
  1. edges: every row whose words supersede, replace, amend, narrow, widen, lift, retire, override or rescind another
     row, and every status cell saying SUPERSEDED or NARROWED by Dn. A match with "only", "status" or a possessive
     ("D169's") is PARTIAL: part of the old row still stands.
  2. old literals: quoted phrases and numbers that the old row holds and the new row drops (or that the new row quotes
     as the old rule).
  3. hits: (a) a file that cites a fully superseded id and never names its superseder; (b) a line that carries an old
     literal beside one of the old row's rare words. Dated dumps and archives are skipped, and the skip list is printed.
Version 3. The first blind sample (20 rows, 4 FINDING) killed version 1 under its own rule; the second (20 rows, 10 FINDING) passed
version 2 and named four more noise patterns, built in here: decision-ledger mirrors are skipped like DECISIONS.md itself; a hit under a
SUPERSEDED or history banner is history; a literal that would match several old rulings is generic and dropped; a partial ruling must
share a distinctive word (not source, data, rule, plan, book, price) with the citing line; plans other than the active plan are history.
Version 1's reader's patterns, still in:
  - a hit is LIVE only in a file a session reads today (a skill, a harness, a rule file, a brain note, a plan card) or in a file
    dated after the ruling; dated dumps and files older than the ruling are HISTORY, counted but not listed as findings;
  - a superseded row whose status was OPEN was a question that got answered, not a rule that turned; those are counted apart;
  - a citation counts only if its line also asserts a rule (never, only, must, no, stays...) and names the old ruling's topic;
  - "replaced by Dn" is read only in a row's status cell, where it speaks about that row;
  - an old-literal hit names the line that holds the literal.
Writes brain/library/stale-law/{REPORT.md,edges.tsv,hits.jsonl,latest_stale.tsv,sample.jsonl}. The sample is for a reader who did not
write this script: FINDING, NOISE or NOT-HERE per row. Kill: fewer than 5 FINDING in 20 live rows means the detector is noise.
Run: python -I -B brain/stale_law.py [--sample 20] [--seed 1] [--root DIR] [--out DIR] [--selftest]
Standard library only. Works on Windows and Linux.
"""
import argparse
import collections as C
import json
import random
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROW = re.compile(r"^\| (D\d+) \|(.*)$")
DID = re.compile(r"\bD(\d{1,3})\b")
DATE = re.compile(r"(?<!\d)(20\d\d-\d\d-\d\d)(?!\d)")  # not \b: an underscore after the date is a word character
VERB = r"supersed\w*|replac\w*|amend\w*|narrow\w*|widen\w*|lift\w*|retir\w*|overrid\w*|rescind\w*|revok\w*|withdraw\w*"
IDS = r"D\d+(?:'s)?(?:\s*(?:,|and|/|to)\s*(?:D\d+)(?:'s)?)*"
FWD = re.compile(rf"\b(?P<verb>{VERB})\b(?P<mid>[^.|;]{{0,60}}?)(?P<ids>{IDS})", re.IGNORECASE)
BWD = re.compile(rf"(?P<ids>{IDS})(?P<mid>[^.|;]{{0,80}}?)\b(?:(?:is|are|was|were|be|been|now|stays?|remains?|gets?|got|officially)\s+(?P<verb>lifted|retired|superseded|replaced|gone|withdrawn|moot|rescinded|revoked|narrowed|amended|overridden)|(?P<verb2>no longer (?:applies|lists|holds|bars|governs|binds|in force)|replacement))\b", re.IGNORECASE)
MODAL = re.compile(r"\b(may|might|could|should|can|would|will|to)\s+(be\s+)?$", re.IGNORECASE)
SCOPE = re.compile(r"^\s*(to|for|in|on|when|where|within|under|about|as to|regarding)\b", re.IGNORECASE)
PART = re.compile(r"\b(line|row|text|sentence|wording|status|clause|cap|budget|figure|number|start line|word|words|answer|date)\b", re.IGNORECASE)
BY = re.compile(r"\b(?P<verb>superseded|narrowed|amended|replaced|lifted|retired|overridden|widened)\s+by\s+(?P<ids>D\d+)", re.IGNORECASE)
NEG = re.compile(r"\b(not|never|without|nor|no)\s+\w*\s*$", re.IGNORECASE)
PARTIAL_WORDS = re.compile(r"\b(only|status|part(?:ly|ial)?|clause|words?|one line|the rule|its)\b|'s\b", re.IGNORECASE)
PARTIAL_VERBS = re.compile(r"^(amend|narrow|widen)", re.IGNORECASE)
QUOTE = re.compile(r"[“\"]([^”\"\n]{12,200})[”\"]")
OLDCUE = re.compile(r"\b(rule|old|was|were|lifted|remov\w*|gone|no longer|before|used to|previous\w*|former\w*|replac\w*|retir\w*|dropped|stale)\b", re.IGNORECASE)
NUM = re.compile(r"\$\s?\d[\d,]*(?:\.\d+)?|\b\d[\d,]*(?:\.\d+)?\s?%|\b\d{2,}(?:,\d{3})*(?:\.\d+)?\b")
WORD = re.compile(r"[a-z][a-z_]{4,}")
STOP = set(["about", "after", "again", "their", "there", "these", "those", "which", "while", "would", "could", "should", "other", "every", "never", "always", "under", "between", "before", "where", "because", "through", "during", "without", "within", "across", "still", "being", "those", "every", "since", "where", "verbatim", "effect", "effects", "session", "sessions", "decided", "fixed", "sealed", "open", "proposed", "adopted", "max's", "claude", "words"])
SKIP_DIRS = {".git", "node_modules", "__pycache__", "_archive", "archive", "skills-archive", "SESSION_DUMPS", "desktop_only_plans",
             "SLOPplans", "rescued", "Claude outputs", "console_agent_notes", "texts", "prompts_zip", "receipts", "data", "_sleep"}
SKIP_PREFIX = ("ALL_PLANS_", "maestro_harvest", "MAX_")
RULECUE = re.compile(r"\b(never|no|not|only|must|always|stays?|ever|bann?ed|forbidden|allowed|refus\w*|bars?|blocks?|prohibit\w*|may not|cannot|can't|don't|do not|paper[- ]only|read[- ]only)\b", re.IGNORECASE)
DUMPNAME = re.compile(r"(SESSION_LEDGER|LEDGER|PACKET|BRIEF|LOG|TRANSCRIPT|DUMP|HARVEST|COLLECTED|INTERVIEWS|WORKLIST|OPEN_WORK|OPEN_TASKS|YOUR_|PROMPTS|SESSIONS_|INSPIRATION|HANDOFF_|REVIEW_|READ_ALL|SHARED_SESSION|THREAD_|SIX_MODULES|ANGLES|CROSS_POLLINATION|BUILD_LOG|DECISION_BRIEF|DECISIONS_NEEDED|ERRATA_CLASS|FUTURE_NEEDS|GITHUB_PREP|PLAN_STATUS|PLANS_v2|PROPOSALS|SPEC_PROPOSALS|VALIDATION|WHAT_MAX|WIRING|MISSED_WAYS|HYBRID_|LIVE_AND_SPEED|CONFIG_TESTS|CODE_REVIEW|FIX_LIST|NEW_MODULES|OUTCOME_MARKETS|SCREENER_SCOREBOARD|TV_FORGE_DESIGN|TV_LENS_DESIGN|DESIGN_HINTS|IDEA_LEDGER|AI_)", re.IGNORECASE)


def reach_of(rel):
    """who reads this file today"""
    parts = rel.split("/")
    name = parts[-1]
    if rel.startswith("skill-library/") and name == "SKILL.md":
        return "skill"
    if rel.startswith("harnesses/"):
        return "harness"
    if rel.startswith("brain/"):
        return "brain-note"
    if rel.startswith("plans/"):
        return "plan" if name in ("PLANactive.md", "PLAN.md", "PLANS_IN_USE.md") else "plan-other"  # PLANS_IN_USE.md: the older plans are history
    if re.search(r"(^|/)(CLAUDE|AGENTS|MASTERFILE|START_HERE|INDEX|README|ARCHITECTURE|CONTRACTS|THE_INVARIANTS|COMMANDS|ROADMAP|HOW_AUTOTRADE_WORKS|HOW_TO_USE|LIVE_PATHS|LIVE_DATA_STATUS|PLANS_IN_USE|GRAVEYARD|TYPES_OF_CODE|llms)[^/]*\.md$", rel):
        return "rule-file"
    if len(parts) == 1 and (DATE.search(name) or DUMPNAME.search(name)):
        return "dated-dump"
    if rel.startswith(("living_prompts/", "protocols/", "tools/", "factory/", "fleet/", ".claude/")):
        return "harness"
    return "root-doc"


def norm(s):
    s = s.lower().replace("’", "'").replace("“", '"').replace("”", '"')
    s = re.sub(r"[^a-z0-9$%.'\s_-]", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def read(p):
    try:
        return p.read_text(encoding="utf8", errors="replace")
    except OSError:
        return ""


def rows_of(text):
    out = []
    for line in text.splitlines():
        m = ROW.match(line)
        if m:
            out.append((m.group(1), line))
    return out


def status_of(line):
    cells = [c.strip() for c in line.strip().strip("|").split("|")]
    return cells[-1] if cells else ""


def title_of(line):
    cells = [c.strip() for c in line.strip().strip("|").split("|")]
    body = cells[1] if len(cells) > 1 else ""
    m = re.search(r"\*\*(.+?)\*\*", body)
    t = m.group(1) if m else body
    return re.sub(r"\s+", " ", t)[:110]


def edges_of(rows):
    """-> list of dict(new, old, verb, partial, how, excerpt)"""
    text = {i: l for i, l in rows}
    order = {i: n for n, (i, _) in enumerate(rows)}
    edges, seen = [], set()

    def add(new, old, verb, partial, how, excerpt):
        if new == old or old not in text or new not in text:
            return
        key = (new, old)
        if key in seen:
            return
        seen.add(key)
        edges.append(dict(new=new, old=old, verb=verb.lower(), partial=bool(partial), how=how, excerpt=re.sub(r"\s+", " ", excerpt)[:160]))

    for i, l in rows:
        for m in FWD.finditer(l):
            if NEG.search(l[max(0, m.start() - 24):m.start()]) or re.search(r"\bby\b", m.group("mid")):
                continue  # negated, or passive ("replaced by D71"): the BY pattern reads the passive form
            span = l[m.start():m.end() + 30]
            partial = (bool(PARTIAL_VERBS.match(m.group("verb"))) or bool(PARTIAL_WORDS.search(m.group("mid") + " " + m.group("ids") + l[m.end():m.end() + 30]))
                       or bool(re.match(r"\s*(\([a-z0-9]\)|Q\d+\b)", l[m.end():m.end() + 8])))  # "D69 Q23", "D74(c)": one part of a compound row
            for old in re.findall(r"D\d+", m.group("ids")):
                if order.get(old, 10 ** 6) > order[i]:
                    continue  # an older row naming a newer one: handled by the "by" pattern
                add(i, old, m.group("verb"), partial, "verb", span)
        for m in BWD.finditer(l):
            verb = m.group("verb") or m.group("verb2")
            mid = m.group("mid")
            if NEG.search(l[max(0, m.start() - 24):m.start()]) or "stand" in mid.lower() or MODAL.search(mid):
                continue
            after = l[m.end():m.end() + 40]
            partial = (bool(PARTIAL_WORDS.search(m.group("ids") + mid)) or bool(PARTIAL_VERBS.match(verb)) or bool(PART.search(mid)) or bool(SCOPE.match(after))
                       or bool(re.match(r"\s*(\([a-z0-9]\)|Q\d+\b)", mid)))
            for old in re.findall(r"D\d+", m.group("ids")):
                if order.get(old, 10 ** 6) > order[i]:
                    continue
                add(i, old, verb, partial, "state", l[m.start():m.end() + (24 if SCOPE.match(after) else 0)])
        for m in BY.finditer(status_of(l)):  # "replaced by Dn" speaks about this row only in its status cell
            add(m.group("ids"), i, m.group("verb"), bool(PARTIAL_VERBS.match(m.group("verb"))), "by", m.group(0))
    return edges


def literals_of(old_line, new_line, partial=False):
    """phrases and numbers that state the old rule. Full supersession: quoted spans of the old row, and its numbers that the
    new row drops. Any edge: quoted spans of the new row with an old-rule cue beside them (not Max's verbatim words).
    A partial edge changes one clause, so the old row's own quotes and numbers are not harvested for it."""
    lits = []
    if not partial:
        for m in QUOTE.finditer(old_line):
            before = old_line[max(0, m.start() - 40):m.start()]
            if re.search(r"verbatim|Max:|Max \(|his (own )?words|he (said|wrote|typed)", before, re.IGNORECASE) or len(m.group(1).split()) < 4:
                continue
            lits.append(("phrase", norm(m.group(1))))
    for m in QUOTE.finditer(new_line):
        before, after = new_line[max(0, m.start() - 70):m.start()], new_line[m.end():m.end() + 40]
        if re.search(r"verbatim|Max:|Max \(|his (own )?words|he (said|wrote|typed)", before[-40:], re.IGNORECASE):
            continue
        if OLDCUE.search(before) or OLDCUE.search(after):
            lits.append(("phrase", norm(m.group(1))))
    if not partial:
        new_bare = {norm(y).replace("$", "").replace("%", "").replace(",", "").strip() for y in NUM.findall(new_line)}
        for m in NUM.finditer(old_line):
            x = m.group(0)
            pre = old_line[m.start() - 1:m.start()]
            post = old_line[m.end():m.end() + 1]
            if pre in "-/:" and pre or post in "-/:" and post:
                continue  # dates, times, ranges
            n = norm(x)
            bare = n.replace("$", "").replace("%", "").replace(",", "").strip()
            try:
                small = float(bare) < 100
            except ValueError:
                small = True
            if re.fullmatch(r"(19|20)\d\d", bare) or (small and "$" not in n and "%" not in n):
                continue
            if bare not in new_bare:
                lits.append(("number", n))
    out, seen = [], set()
    for kind, v in lits:
        if v and v not in seen and not DID.fullmatch(v.upper()):
            seen.add(v)
            out.append((kind, v))
    return out


GENERIC = {"source", "sourc", "data", "rules", "rule", "plans", "plan", "book", "price", "prices", "terms", "effect", "files", "file",
           "sessio", "change", "chang", "record", "result", "number", "value", "limit", "limits", "exchan", "market", "trading", "tradin",
           "public", "allow", "allowe", "state", "status", "first", "still", "which", "while", "write", "writte", "paper", "money", "order", "orders"}


def stems6(t, distinctive=False):
    """6-letter stems of the words of 5 letters or more that are not stop words; distinctive also drops the project's everyday words"""
    out = {w[:6] for w in re.findall(r"[a-z][a-z_]{4,}", norm(t)) if w not in STOP}
    return {x for x in out if x not in GENERIC} if distinctive else out


def overlaps(a, b):
    return any(x == y or x.startswith(y) or y.startswith(x) for x in a for y in b)


def rare_words(line, df, nfiles):
    """the old row's 8 rarest words by document frequency; at least 4 even in a tiny corpus"""
    ws = [w for w in WORD.findall(norm(line)) if w not in STOP]
    ws = sorted(set(ws), key=lambda w: (df.get(w, 0), w))
    rare = [w for w in ws if df.get(w, 0) < max(3, nfiles // 40)][:8]
    return rare if len(rare) >= 4 else ws[:4]


def corpus_files(root):
    globs = ["brain/**/*.md", "brain/**/*.txt", "*.md", "plans/*.md", "harnesses/**/*.md", ".claude/agents/*.md",
             "living_prompts/**/*.md", "skill-library/*/SKILL.md", "tools/**/*.md", "protocols/*.md", "factory/**/*.md", "fleet/**/*.md"]
    seen = set()
    for g in globs:
        for p in root.glob(g):
            if not p.is_file() or p in seen:
                continue
            rel = p.relative_to(root)
            parts = rel.parts
            if any(d in SKIP_DIRS for d in parts[:-1]) or parts[-1].startswith(SKIP_PREFIX) or any(x.startswith(SKIP_PREFIX) for x in parts[:-1]):
                continue
            if rel.as_posix() in ("DECISIONS.md", "brain/_me/DECISIONS.md", "brain/library/stale-law/REPORT.md"):
                continue
            seen.add(p)
            yield rel.as_posix(), p


def file_date(root, rel, cache):
    if rel in cache:
        return cache[rel]
    m = DATE.search(rel)
    d = m.group(1) if m else ""
    if not d:
        try:
            r = subprocess.run(["git", "log", "--diff-filter=A", "--format=%ad", "--date=short", "--", rel], cwd=root, capture_output=True, text=True, timeout=20)
            d = r.stdout.strip().splitlines()[-1] if r.stdout.strip() else ""
        except (OSError, subprocess.SubprocessError, IndexError):
            d = ""
    cache[rel] = d
    return d


def scan(root, out, sample_n=20, seed=1, quiet=False):
    t0 = time.time()
    dec = read(root / "DECISIONS.md")
    rows = rows_of(dec)
    text = dict(rows)
    edges = edges_of(rows)
    files = list(corpus_files(root))
    texts = {rel: read(p) for rel, p in files}
    ntexts = {rel: norm(t) for rel, t in texts.items()}
    df = C.Counter()
    for t in ntexts.values():
        df.update(set(WORD.findall(t)))
    was_open = {i for i, l in rows if re.match(r"^OPEN\b", status_of(l))}  # a question that got answered is not a rule that turned
    sup = {}  # old id -> its superseding edges (rules only, not answered questions)
    for e in edges:
        e["old_was_open"] = e["old"] in was_open
        # the topic a citing line must share: the whole old row when all of it turned; the new row's title and quotes when one part did
        e["topic"] = stems6(text[e["old"]]) if not e["partial"] else stems6(title_of(text[e["new"]]) + " " + " ".join(QUOTE.findall(text[e["new"]])), distinctive=True)
        if not e["old_was_open"]:
            sup.setdefault(e["old"], []).append(e)
    lits = {}
    for e in edges:
        for kind, v in literals_of(text[e["old"]], text[e["new"]], e["partial"]):
            lits.setdefault((e["old"], e["new"]), []).append((kind, v))
    rare = {old: rare_words(text[old], df, len(files)) for old in {e["old"] for e in edges}}
    hits = []
    rdate = {i: (DATE.search(l).group(1) if DATE.search(l) else "") for i, l in rows}
    dcache = {}
    # a literal that states several old rulings states none in particular
    lit_owners = C.defaultdict(set)
    for (old, new), ls in lits.items():
        for kind, v in ls:
            lit_owners[v].add(old)
    lits = {k: [(kind, v) for kind, v in ls if len(lit_owners[v]) == 1] for k, ls in lits.items()}
    BANNER = re.compile(r"\b(SUPERSEDED|superseded|history|HISTORY|ARCHIVED|archived|obsolete|OBSOLETE|retired|RETIRED)\b")

    def under_banner(lines, k):
        """a heading or banner line above (within 40 lines) that calls what follows superseded or history"""
        for j in range(max(0, k - 40), k):
            x = lines[j]
            if (x.startswith("#") or x.startswith("**") or x.startswith("> ")) and BANNER.search(x):
                return True
        return False

    for rel, t in texts.items():
        lines = t.splitlines()
        if sum(1 for x in lines if ROW.match(x)) >= 5:
            continue  # a mirror of the decisions ledger (harnesses/projects/decisions.md and the like) is history by nature
        ids_in_file = set("D" + x for x in DID.findall(t))
        if len(ids_in_file) < 2 and not re.search(r"DECISIONS|\bruling|\bdecision|Autotrade|\bMax\b|\btv-[a-z]+", t):
            ids_in_file = set()  # one lone id in a file that never names the project: "D1" is as likely a database name as a ruling
        # (a) cites a superseded id, asserts a rule on that line about the part that changed, and never names the superseder
        for old, es in sup.items():
            if old in ids_in_file and not any(e["new"] in ids_in_file for e in es):
                for k, line in enumerate(lines, 1):
                    if re.search(rf"\b{old}\b", line):
                        ctx = " ".join(lines[max(0, k - 2):k + 1])
                        if re.search(r"supersed|replaced by|lifted|retired|no longer|\bold\b|stale|amended by|narrowed by|rescinded", ctx, re.IGNORECASE):
                            continue  # this mention knows it is old
                        if not RULECUE.search(ctx) or under_banner(lines, k - 1):
                            continue  # a bare id (a pointer, not a rule), or text a banner above already calls history
                        cst = stems6(ctx)
                        hit_edges = [e for e in sorted(es, key=lambda e: (e["partial"], -int(e["new"][1:]))) if overlaps(cst, e["topic"])]
                        if not hit_edges:
                            continue  # a rule about another part of a compound row, or another subject
                        e = hit_edges[0]
                        hits.append(dict(type="cites-superseded", file=rel, line=k, old=old, new=e["new"], partial=e["partial"], excerpt=line.strip()[:200], ruling_date=rdate.get(e["new"], "")))
                        break
        # (b) an old literal beside one of the old row's rare words
        nlines = [norm(x) for x in lines]
        for (old, new), ls in lits.items():
            words = rare.get(old, [])
            for kind, v in ls:
                needles = [v]
                ws = v.split()
                if len(ws) >= 10:
                    needles = [" ".join(ws[:8]), " ".join(ws[-8:])]
                if not any(nd in ntexts[rel] for nd in needles):
                    continue
                for k in range(len(nlines)):
                    window = " ".join(nlines[k:k + 3])
                    if any(nd in window for nd in needles):
                        near = " ".join(nlines[max(0, k - 2):k + 3])
                        if kind == "number" and not any(w in near for w in words):
                            continue
                        if new in " ".join(lines[max(0, k - 3):k + 4]) or re.search(r"supersed|replaced|lifted|retired|no longer|\bold\b|stale|amended", near):
                            continue
                        head = " ".join(needles[0].split()[:3])
                        at = next((j for j in range(k, min(k + 3, len(nlines))) if head in nlines[j]), k)  # the line that holds the literal
                        if under_banner(lines, at):
                            break
                        hits.append(dict(type="old-literal", file=rel, line=at + 1, old=old, new=new, literal=v, excerpt=lines[at].strip()[:200], ruling_date=rdate.get(new, "")))
                        break
    # dedupe (file, line, old, new)
    uniq, seen = [], set()
    for h in hits:
        key = (h["file"], h["line"], h["old"], h["new"], h["type"])
        if key not in seen:
            seen.add(key)
            uniq.append(h)
    hits = uniq
    for h in hits:
        h["file_date"] = file_date(root, h["file"], dcache)
        h["written_after"] = bool(h["file_date"] and h["ruling_date"] and h["file_date"] > h["ruling_date"])
        h["reach"] = reach_of(h["file"])
        h["live"] = h["reach"] in ("skill", "harness", "rule-file", "brain-note", "plan") or (h["written_after"] and h["reach"] != "plan-other")
    hits.sort(key=lambda h: (not h["live"], not h["written_after"], h["type"], int(h["old"][1:]), h["file"], h["line"]))
    live = [h for h in hits if h["live"]]
    out.mkdir(parents=True, exist_ok=True)
    (out / "edges.tsv").write_text("new\told\tverb\tpartial\thow\texcerpt\n" + "".join(f"{e['new']}\t{e['old']}\t{e['verb']}\t{int(e['partial'])}\t{e['how']}\t{e['excerpt']}\n" for e in edges), encoding="utf8", newline="\n")
    (out / "hits.jsonl").write_text("".join(json.dumps(h, ensure_ascii=False) + "\n" for h in hits), encoding="utf8", newline="\n")
    # the live hits in the six-column shape brain/_doubt/latest.tsv uses (PR 94's doubt.py: id, verdict, kind, file:line, claim, truth),
    # so a pulse line that reads doubts can read these too
    (out / "latest_stale.tsv").write_text("id\tverdict\tkind\tfile:line\tclaim\ttruth\n" + "".join(
        f"stale-{i + 1}\tSTALE-LAW\t{h['type']}\t{h['file']}:{h['line']}\t{h['excerpt'][:160]}\t{h['old']} superseded by {h['new']}: {title_of(text[h['new']])[:120]}\n".replace("\r", " ")
        for i, h in enumerate(live)), encoding="utf8", newline="\n")
    rnd = random.Random(seed)
    sample = rnd.sample(live, min(sample_n, len(live)))
    (out / "sample.jsonl").write_text("".join(json.dumps(dict(n=i + 1, **h, verdict=""), ensure_ascii=False) + "\n" for i, h in enumerate(sample)), encoding="utf8", newline="\n")
    by_type = C.Counter(h["type"] for h in live)
    by_old = C.Counter(h["old"] for h in live)
    by_reach = C.Counter(h["reach"] for h in live)
    by_file = C.Counter(h["file"] for h in live)
    after = sum(h["written_after"] for h in live)
    answered = sum(1 for e in edges if e.get("old_was_open"))
    md = [f"# Stale law: text that still states a superseded ruling ({time.strftime('%Y-%m-%d')}, generated by brain/stale_law.py; do not edit)", "",
          f"{len(rows)} rulings read from DECISIONS.md; {len(edges)} supersession edges found ({sum(1 for e in edges if not e['partial'])} full, {sum(1 for e in edges if e['partial'])} partial, "
          f"{answered} of them answer a row that was OPEN and are not counted as rule changes); {len(files)} files scanned ({sum(len(t) for t in texts.values()) // 1000} k characters) in {time.time() - t0:.0f} s. "
          f"{len(live)} live hits in {len(by_file)} files: {by_type.get('cites-superseded', 0)} cite a superseded rule, assert a rule on that line and name its topic, and never name the superseder; {by_type.get('old-literal', 0)} carry a literal of the old rule. "
          f"{after} of the live hits sit in files dated after the ruling (born stale). By reach: {dict(by_reach)}. "
          f"{len(hits) - len(live)} more hits are history (dated dumps and files older than the ruling, kept in hits.jsonl with live=false). Skipped folders: {', '.join(sorted(SKIP_DIRS))}; skipped name prefixes: {', '.join(SKIP_PREFIX)}.", "",
          "A hit is a lead, not a verdict: a note may quote the old rule as history, a skill may test the old value on purpose, a plan card may be older than the ruling and still open. "
          "The sample below is for a reader who did not write this script to mark FINDING (the text misleads a reader today), NOISE (quoted as history, a test fixture, or a false match) or NOT-HERE (cannot judge without the PC). "
          "**Kill rule:** fewer than 5 FINDING in 20 sampled live rows means the detector is noise and its report is not to be read by sessions. "
          "Version 1 (no live/history split, no rule cue, open rows counted) drew 4 FINDING of 20 and was killed; version 2 drew 10 of 20; this is version 3 (`precision.py` has the record).", "",
          "## Edges (which ruling changes which)", "", "| new | old | how it says so | partial | excerpt |", "|---|---|---|---|---|"]
    for e in edges:
        md.append(f"| {e['new']} | {e['old']} | {e['verb']} ({e['how']}) | {'yes' if e['partial'] else 'no'} | {e['excerpt'].replace('|', '/')} |")
    md += ["", "## Old rulings most often still stated (live hits)", "", "| old ruling | hits | superseded by | title |", "|---|---|---|---|"]
    for old, n in by_old.most_common(15):
        news = sorted({h["new"] for h in live if h["old"] == old})
        md.append(f"| {old} | {n} | {' '.join(news)} | {title_of(text[old]).replace('|', '/')} |")
    md += ["", "## Files with the most live hits (one file, many stale rules)", "", "| file | hits | reach | old rulings |", "|---|---|---|---|"]
    for f, n in by_file.most_common(20):
        md.append(f"| `{f}` | {n} | {reach_of(f)} | {' '.join(sorted({h['old'] for h in live if h['file'] == f}, key=lambda x: int(x[1:])))} |")
    md += ["", f"## Live hits ({len(live)}; born-stale first)", "", "| file:line | reach | type | old -> new | ruling date | file date | excerpt |", "|---|---|---|---|---|---|---|"]
    for h in live[:400]:
        md.append(f"| `{h['file']}:{h['line']}` | {h['reach']} | {h['type']}{' (' + h['literal'][:40] + ')' if h.get('literal') else ''} | {h['old']} -> {h['new']} | {h['ruling_date'] or '.'} | {h['file_date'] or '.'}{' AFTER' if h['written_after'] else ''} | {h['excerpt'][:140].replace('|', '/')} |")
    if len(live) > 400:
        md.append(f"| ... | {len(live) - 400} more in hits.jsonl | | | | | |")
    md += ["", f"## Sample for a reader who did not write this ({len(sample)} rows, seed {seed})", "", "| n | file:line | type | old -> new | excerpt | verdict |", "|---|---|---|---|---|---|"]
    for i, h in enumerate(sample, 1):
        md.append(f"| {i} | `{h['file']}:{h['line']}` | {h['type']} | {h['old']} -> {h['new']} | {h['excerpt'][:140].replace('|', '/')} | |")
    md += ["", "## What this does not do", "It does not edit anything, does not judge whether the old rule was better, and cannot see files that are only on the PC. "
           "A ruling that changed without naming the row it changes leaves no edge here; the decisions map in brain/structures (PR 83) counts citations and is the complement."]
    (out / "REPORT.md").write_text("\n".join(md) + "\n", encoding="utf8", newline="\n")
    if not quiet:
        print(f"{len(rows)} rulings; {len(edges)} edges ({sum(1 for e in edges if not e['partial'])} full, {answered} answer an OPEN row); {len(files)} files; "
              f"{len(live)} live hits in {len(by_file)} files ({by_type.get('cites-superseded', 0)} cite-superseded, {by_type.get('old-literal', 0)} old-literal), {len(hits) - len(live)} history; "
              f"{after} born stale; reach {dict(by_reach)}; {time.time() - t0:.0f} s")
        for old, n in by_old.most_common(8):
            print(f"  {old} x{n}: {title_of(text[old])[:80]}")
    return edges, hits


def selftest():
    tmp = Path(tempfile.mkdtemp(prefix="stale_law_"))
    (tmp / "brain" / "ideas").mkdir(parents=True)
    (tmp / "DECISIONS.md").write_text("\n".join([
        "| id | decision | why | status |", "|---|---|---|---|",
        '| D1 | Max order is $50 per order; the rule "never remove or edit an existing test" holds | why | FIXED |',
        '| D2 | **Supersedes D1 (2026-11-01).** Max order is $600 per order; the old rule "never remove or edit an existing test" is gone | why | FIXED |',
        "| D3 | **Amends only D2's status.** | why | FIXED |",
        "| D4 | A row that says nothing about others | why | FIXED |",
    ]) + "\n", encoding="utf8")
    (tmp / "brain/ideas/2026-11-02_a.md").write_text("Under ruling D1 the largest order is $50 per order, never more.\n", encoding="utf8")
    (tmp / "brain/ideas/2026-10-20_b.md").write_text("D1 and D2 both talk about the order cap.\n", encoding="utf8")
    (tmp / "brain/ideas/2026-10-21_c.md").write_text("Sessions must never remove or edit an existing test.\n", encoding="utf8")
    (tmp / "brain/ideas/2026-10-22_d.md").write_text("D1 was superseded by D2; the old $50 figure is history.\n", encoding="utf8")
    edges, hits = scan(tmp, tmp / "out", sample_n=5, quiet=True)
    es = {(e["new"], e["old"], e["partial"]) for e in edges}
    assert ("D2", "D1", False) in es, es
    assert ("D3", "D2", True) in es, es
    assert len(edges) == 2, edges
    kinds = C.Counter((h["file"].split("/")[-1], h["type"]) for h in hits)
    assert kinds[("2026-11-02_a.md", "cites-superseded")] == 1, kinds
    assert kinds[("2026-11-02_a.md", "old-literal")] == 1, kinds
    assert kinds[("2026-10-21_c.md", "old-literal")] == 1, kinds
    assert not any(h["file"].endswith("_b.md") or h["file"].endswith("_d.md") for h in hits), kinds
    a = next(h for h in hits if h["file"].endswith("_a.md") and h["type"] == "cites-superseded")
    assert a["written_after"] is True and a["ruling_date"] == "2026-11-01", a
    assert (tmp / "out/REPORT.md").exists() and (tmp / "out/sample.jsonl").exists()
    print("SELFTEST OK:", len(edges), "edges,", len(hits), "hits in the fixture")


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=str(Path(__file__).resolve().parents[1]))
    ap.add_argument("--out", default="")
    ap.add_argument("--sample", type=int, default=20)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        selftest()
        return 0
    root = Path(a.root)
    out = Path(a.out) if a.out else root / "brain/library/stale-law"
    scan(root, out, a.sample, a.seed)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
