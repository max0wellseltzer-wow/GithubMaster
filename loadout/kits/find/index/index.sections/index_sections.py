"""index.sections: Pages the best-matching section of memory into a prompt, from an index of headings built by code.

    UserPromptSubmit hook:  python -S -B .claude/hooks/index_sections.py --hook     one section, or silence
    python .claude/hooks/index_sections.py --where <word>    one "file: heading > heading" line per place holding the word
    python index_sections.py --check [repo]     rebuilds the index from a temp copy; exit 1 if it lost a note or a link
    python index_sections.py --selftest

Why: card 025, bred from child indram (no triggers written by hand): which memory a prompt needs is decided by the
words in it, not by a list somebody keeps. The index is built by code on every prompt from the memory a checkout
carries (CLAUDE.md, MEMORY.md, memory/, .claude/memory/, docs/: at most 80 files of 200 KB): a section is a heading
and what follows it, its id is "<file>#<heading>", its rare words are what recall.pack's ranking weighs. The best
section is added to the prompt as "[sections] <id>" and its text, cut to 1,500 tokens (recall.pack's select). Silent
when the best section shares fewer than two words with the prompt (an off-topic prompt pages nothing), and when the
same section was paged on the previous prompt. State: .git/ghm-sections.json (last id). Card 015 (cache.tail) is the
planned place such text is handed to; until it is built the hook adds it itself. Cost every session: one hook run a
prompt, at most one section, at most 1,500 tokens. Measured: not measured (the floor, the right section for 16 of
20 frozen prompts, is not run). Standard library and recall.pack's pack.py (copied beside it).
Carries the heading-path answer (--where) from index.inverted (folded 2026-12-18): scans the same files once on demand,
no saved tables; a "#" line inside a code fence counts as a heading. Cost every session: unchanged.
Carries a ranked-section search (BM25 over sections, --rank <words>) from index.bm25 (folded 2026-12-18): on demand
only, scores the same sections the hook pages, best first, no saved tables; the hook itself is unchanged.
Carries the stemmer from index.stem (folded 2026-12-18): the ranked mode cuts endings off the query and the section
words alike (running -> run, stopped -> stop, studies -> study), so a word matches its other forms.
Carries the temp-copy index check (--check) from recall.testcopy (folded 2026-12-18); install.py already copies
pack.py, so the installed copy runs it with nothing else added. Cost: none unless run.
"""

from __future__ import annotations

import math
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOADOUT = next((p for p in HERE.parents if p.name == "loadout"), None)
if LOADOUT:
    sys.path.append(str(LOADOUT))
    import settings_merge
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1] + (
    [str(settings_merge.find_piece("recall.pack"))] if LOADOUT else [])
import hookkit as kit  # noqa: E402
import pack  # noqa: E402

FILES = ["CLAUDE.md", ".claude/CLAUDE.md", "MEMORY.md"]
TREES = ["memory", ".claude/memory", "docs"]
STATE = "ghm-sections.json"


def sources(top: Path) -> list:
    found = [top / f for f in FILES if (top / f).is_file()]
    for tree in TREES:
        found += sorted((top / tree).rglob("*.md"))[:60] if (top / tree).is_dir() else []
    return found[:80]


def sections(top: Path) -> dict:
    """{id: text} for every heading's section in the memory files."""
    out = {}
    for path in sources(top):
        try:
            body = path.read_text(encoding="utf-8", errors="replace")[:200_000]
        except OSError:
            continue
        rel, head, lines = path.relative_to(top).as_posix(), "(top)", []
        for line in body.splitlines() + ["# "]:
            if re.match(r"#{1,4} \S|# $", line):
                if "".join(lines).strip():
                    out[f"{rel}#{head}"] = f"{head}\n" + "\n".join(lines).strip()
                head, lines = line.lstrip("#").strip(), []
            else:
                lines.append(line)
    return out


def where(top: Path, word: str) -> list:
    """One "file: h1 > h2" per distinct place holding the word (a word on a heading line belongs to that heading)."""
    out, word = [], word.lower()
    for path in sources(top):
        try:
            body = path.read_text(encoding="utf-8", errors="replace")[:200_000]
        except OSError:
            continue
        rel, stack = path.relative_to(top).as_posix(), []
        for line in body.splitlines():
            m = re.match(r"(#{1,4}) (\S.*)", line)
            if m:
                stack = stack[:len(m.group(1)) - 1] + [m.group(2).strip()]
            if word in line.lower():
                row = f"{rel}: {' > '.join(stack) or '(top)'}"
                if row not in out:
                    out.append(row)
    return out


ENDINGS = (("ies", "y"), ("ied", "y"), ("ness", ""), ("ment", ""), ("ing", ""), ("ers", ""), ("ly", ""), ("ed", ""),
           ("es", ""), ("s", ""))


def stem(word: str) -> str:
    """The word without its ending, lower case; a doubled last letter goes too (running -> run), but not ll/ss/zz."""
    low = word.lower()
    for tail, swap in ENDINGS:
        if low.endswith(tail) and len(low) - len(tail) >= 3 and not low.endswith("ss"):
            base = low[:-len(tail)]
            if tail in ("ing", "ed", "ers", "es") and not swap and len(base) >= 4 and base[-1] == base[-2] \
                    and base[-1] not in "aeioulsz":
                base = base[:-1]
            return base + swap
    return low


def ranked(top: Path, query: str, n: int = 5) -> list:
    """[(section id, BM25 score)] best first, over the memory sections; query and text words are stemmed."""
    docs = {k: [stem(w) for w in re.findall(r"[A-Za-z0-9_]+", v)] for k, v in sections(top).items()}
    terms = {stem(w) for w in re.findall(r"[A-Za-z0-9_]+", query)}
    if not docs or not terms:
        return []
    avg = sum(len(d) for d in docs.values()) / len(docs) or 1.0
    scored = []
    for key, words in docs.items():
        score = 0.0
        for term in terms:
            tf = words.count(term)
            if not tf:
                continue
            df = sum(1 for d in docs.values() if term in d)
            score += math.log((len(docs) - df + 0.5) / (df + 0.5) + 1) * tf * 2.2 / (tf + 1.2 * (0.25 + 0.75 * len(words) / avg))
        if score > 0:
            scored.append((key, round(score, 4)))
    scored.sort(key=lambda row: (-row[1], row[0]))
    return scored[:n]


def reply(ev: dict) -> dict | None:
    want = kit.prompt(ev)
    if ev.get("hook_event_name") != "UserPromptSubmit" or len(want.split()) < 3:
        return None
    top, found = kit.root(ev), None
    index = sections(top)
    texts = list(index.values())
    for text in pack.rank(want, texts)[:1]:
        found = next(k for k, v in index.items() if v == text)
    if not found or len(pack.words(want) & pack.words(index[found])) < 2:
        return None
    if kit.load(top, STATE).get("last") == found:
        return None
    kit.save(top, STATE, {"last": found})
    return kit.context("UserPromptSubmit", f"[sections] {found}\n" + pack.select([index[found]], 1500)[0])


LINK = re.compile(r"\]\(|\[\[")


def check_faults(live: dict, copy: dict) -> list:
    """What an index built from a copy lost against the live one: fewer distinct notes, or fewer link marks."""
    stat = lambda ix: (len({k.split("#", 1)[0] for k in ix}), sum(len(LINK.findall(t)) for t in ix.values()))  # noqa: E731
    (n_live, l_live), (n_copy, l_copy) = stat(live), stat(copy)
    return ([f"notes: {n_copy} in the temp copy, {n_live} live"] * (n_copy < n_live)
            + [f"links: {l_copy} in the temp copy, {l_live} live"] * (l_copy < l_live))


def rebuilt(top: Path) -> dict:
    """The index built from a temp copy of the sources under top; top itself is only read."""
    import shutil
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        for src in sources(top):
            dest = Path(tmp) / src.relative_to(top)
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dest)
        return sections(Path(tmp))


def selftest() -> int:
    top = kit.sandbox()
    (top / "docs").mkdir()
    (top / "CLAUDE.md").write_text("# Rules\nAlways run the linter before committing code.\n\n## Deploys\n"
                                   "Deploys go through the staging cluster, then production, by the release script.\n", encoding="utf-8")
    (top / "docs" / "notes.md").write_text("# Database\nThe database migration tool is alembic; run migrations "
                                           "with alembic upgrade head.\n", encoding="utf-8")
    ev = lambda text, name="UserPromptSubmit": {"hook_event_name": name, "cwd": str(top), "prompt": text}  # noqa: E731
    got = reply(ev("how do I run the database migration with alembic please"))
    said = got["hookSpecificOutput"]["additionalContext"] if got else ""
    bad = ["wrong section paged"] * (not said.startswith("[sections] docs/notes.md#Database"))
    bad += ["paged the same section twice running"] * (reply(ev("how do I run the database migration with alembic please")) is not None)
    bad += ["paged for an off-topic prompt"] * (reply(ev("what is the weather like in Lisbon today")) is not None)
    bad += ["paged for a short prompt"] * (reply(ev("deploys")) is not None)
    deploy = reply(ev("tell me how deploys reach production through staging"))
    bad += ["deploys section not found"] * (not deploy or "#Deploys" not in deploy["hookSpecificOutput"]["additionalContext"])
    bad += ["spoke on another event"] * (reply(ev("how do deploys reach production", "SessionStart")) is not None)
    bad += ["--where gave the wrong heading path"] * (where(top, "staging") != ["CLAUDE.md: Rules > Deploys"])
    bad += ["--where on a miss printed"] * bool(where(top, "refund"))
    bad += ["--where on a heading word was wrong"] * (where(top, "database") != ["docs/notes.md: Database"])
    (top / "docs" / "ops.md").write_text("# Retries\nThe retry budget caps retry attempts; retry budget is three.\n\n"
                                         "# Runner\nThe runner is stopped nightly and it was running late.\n", encoding="utf-8")
    hit = ranked(top, "retry budget", 3)
    bad += [f"ranked mode put the wrong section first: {hit}"] * (not hit or hit[0][0] != "docs/ops.md#Retries")
    bad += ["ranked mode returned a section with no query word"] * any(i == "docs/notes.md#Database" for i, _ in hit)
    bad += ["ranked mode on a miss returned rows"] * bool(ranked(top, "refund zebra", 3))
    bad += ["terms were not stemmed: running did not reach run/runner text"] * (
        not ranked(top, "run stopped", 3) or ranked(top, "run stopped", 3)[0][0] != "docs/ops.md#Runner")
    bad += ["stem of running was not run"] * (stem("running") != "run" or stem("calling") != "call")
    (top / "docs" / "links.md").write_text("# Links\nsee [x](x.md) and [[y]]\n", encoding="utf-8")
    live = sections(top)
    bad += [f"--check: a faithful copy lost something: {check_faults(live, rebuilt(top))}"] * bool(check_faults(live, rebuilt(top)))
    bad += ["--check: a copy that lost a note passed"] * (not check_faults(live, {k: v for k, v in live.items() if "links.md" not in k}))
    bad += ["--check: a copy that lost a link passed"] * (not check_faults(live, {k: v.replace("](", "(") for k, v in live.items()}))
    return kit.report("INDEX SECTIONS", bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--where"] and len(sys.argv) > 2:
        print("\n".join(where(kit.root({}), sys.argv[2])))
        sys.exit(0)
    if sys.argv[1:2] == ["--rank"] and len(sys.argv) > 2:
        print("\n".join(f"{k}\t{v}" for k, v in ranked(kit.root({}), " ".join(sys.argv[2:]))))
        sys.exit(0)
    if sys.argv[1:2] == ["--check"]:
        top = Path(sys.argv[2] if len(sys.argv) > 2 else ".").resolve()
        problems = check_faults(sections(top), rebuilt(top))
        print("index.sections --check: " + ("; ".join(problems) if problems else "the temp copy lost nothing"))
        sys.exit(1 if problems else 0)
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
