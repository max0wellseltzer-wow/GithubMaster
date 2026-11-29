"""Tests for handoff.py: python -I -B brain/test_handoff.py (no pytest needed; exits 1 on a failure).
Fixtures are written to a temp folder; the real brain is only read, in the smoke test at the end."""
import io
import os
import shutil
import subprocess
import sys
import tempfile
from contextlib import redirect_stdout
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import handoff as H  # noqa: E402

FAILS = []


def check(label, ok):
    print(("ok   " if ok else "FAIL ") + label)
    if not ok:
        FAILS.append(label)


OLD = """# Handoff: the first baton (session aaaa1111)
Status: OPEN

## Max's asks this session
1. do the thing

## Exact next step
1. Run the split test again on the real fixture.
2. Then post the numbers.

## Only Max can do
- **Empty the Recycle Bin** (339 MB from three duplicate folders).
- Decide #66 (soup fossil) and the 26 unmerged branches (issues #74, #75).
- **Buy**: OVH VPS-3 $12.32 and Alpaca Algo Trader Plus $99 (accepted); then Hetzner Storage Box 1 TB EUR 3.20, and
  EODHD US options $29.99 when options research starts.

## Current state
- A correction worth keeping: `MetaTrader5` is declared only as an optional extra in `tv-harvest/pyproject.toml`
  and is **not installed** in the new Python.
"""

NEW = """# Handoff: the second baton (session bbbb2222)
Status: OPEN

Continued the `2026-11-04_aaaa1111.md` handoff. Its steps are closed.

## Exact next step
1. Land the guard fix first.

## Only Max can do
- Three duplicate folders were sent to the Recycle Bin (339 MB recovered) and can be emptied.
- **Empty the Recycle Bin**; decide **#66** and the 27 unmerged branches (issues #74, #75), now 28 with the hybrids
  branch and the soup fossil still open.
- **Check NFA BASIC** for AMP Global Clearing before any real money.
- **Buy:** Hetzner Storage Box 1 TB EUR 3.20/month (disk is the real limit now).

## Current state
Python was rebuilt.

**Lessons worth keeping:**
- **Never tell Max to pick between two same-named entries by a detail the UI may not show.** Name the uninstall by a
  command that prints what it will act on first.
- An all-users install writes PATH to **HKLM**, not HKCU.

**What happened, recorded because the lesson is reusable.** The machine had no Python for forty minutes.

## Method note worth keeping
Two web-search summaries inverted their paper's finding. Download the PDF and run pdftotext.
"""

LONE = """# Handoff: a baton with no next step heading (session cccc3333)
Status: OPEN

## THE ONE OPEN FORK
Pick (a) or (b). Next session: pick (a) or (b), say which and why in the PR.

## Only Max can do
- Claim the $100 API credits (claude.ai -> Settings -> Billing -> API credits; expires each cycle, no rollover).
- Three items need a CPA: wash sales across accounts and IRAs; whether to elect 475(f); whether the index options count.
"""

NOSTATUS = """# Not a baton at all (session dddd4444)

## Exact next step
1. anything
"""

DONE = """# Handoff: finished long ago (session eeee5555)
Status: CLOSED

## Exact next step
None. Closed.
"""


def fixture():
    d = Path(tempfile.mkdtemp(prefix="handoff_test_"))
    (d / "archive").mkdir()
    (d / "2026-11-04_aaaa1111.md").write_text(OLD, encoding="utf-8")
    (d / "2026-11-05_bbbb2222.md").write_text(NEW, encoding="utf-8")
    (d / "2026-11-05_cccc3333_fork.md").write_text(LONE, encoding="utf-8")
    (d / "2026-11-05_0900_dddd4444.md").write_text(NOSTATUS, encoding="utf-8")
    (d / "archive" / "2026-10-28_0005_eeee5555.md").write_text(DONE, encoding="utf-8")
    return d


def t_parse(notes):
    by = {n["name"]: n for n in notes}
    old, new, lone, nost = (by["2026-11-04_aaaa1111.md"], by["2026-11-05_bbbb2222.md"],
                            by["2026-11-05_cccc3333_fork.md"], by["2026-11-05_0900_dddd4444.md"])
    check("status read", old["status"] == "OPEN" and nost["status"] == ""
          and by["2026-10-28_0005_eeee5555.md"]["status"] == "CLOSED")
    check("date and session from the name", old["date"] == "2026-11-04" and old["session"] == "aaaa1111"
          and nost["hhmm"] == "0900")
    check("next step is the first line under the heading", old["next"].startswith("Run the split test again")
          and old["next_count"] == 2)
    check("no heading -> no next (brief says so)", not lone["has_next"] and lone["next"] == "")
    check("wrapped Only-Max bullet is joined", len(old["max"]) == 3 and old["max"][2].endswith("research starts."))
    check("continues from prose", new["continues"] == ["2026-11-04_aaaa1111.md"])
    check("lessons: inline sentence", any("MetaTrader5" in t for _, t in old["lessons"]))
    check("lessons: bold lead with bullets", sum("HKLM" in t or "same-named" in t for _, t in new["lessons"]) == 2)
    check("lessons: heading block", any("pdftotext" in t for _, t in new["lessons"]))
    check("lessons: a bold lead that says 'lesson'", any("forty minutes" in t for _, t in new["lessons"]))
    lines = NEW.splitlines()
    want = {lines.index("- **Never tell Max to pick between two same-named entries by a detail the UI may not show.** "
                        "Name the uninstall by a") + 1,
            lines.index("- An all-users install writes PATH to **HKLM**, not HKCU.") + 1,
            lines.index("Two web-search summaries inverted their paper's finding. Download the PDF and run pdftotext.") + 1}
    check("lessons: line numbers are the real lines, wrapped bullets included", want <= {ln for ln, _ in new["lessons"]})
    check("newest first: time in the name, then name", [n["name"] for n in notes] == [
        "2026-11-05_0900_dddd4444.md", "2026-11-05_cccc3333_fork.md", "2026-11-05_bbbb2222.md",
        "2026-11-04_aaaa1111.md", "2026-10-28_0005_eeee5555.md"])


def t_cluster():
    items = [{"text": t} for t in (
        "Empty the Recycle Bin (339 MB from three duplicate folders).",
        "Three duplicate folders were sent to the Recycle Bin (339 MB recovered) and can be emptied.",
        "Empty the Recycle Bin",
        "Check NFA BASIC for AMP Global Clearing before any real money.",
        "Check NFA BASIC for AMP Global Clearing before any real money. Unchanged.")]
    groups = H.cluster(items)
    check("three Recycle Bin wordings are one item, NFA is another", len(groups) == 2 and len(groups[0]["members"]) == 3)
    parts = H.split_items("**Empty the Recycle Bin**; decide **#66** and the 27 unmerged branches (issues #74, #75). "
                          "Unchanged.")
    check("a bullet with ';' splits into items", len(parts) == 2 and parts[0].startswith("**Empty"))
    check("a short ';' part is not an item", H.split_items("a; b; c") == ["a; b; c"])
    parts = H.split_items("**Buy**: OVH VPS-3 $12.32 and Alpaca Algo Trader Plus $99 (accepted); then Hetzner Storage Box "
                          "1 TB EUR 3.20, and EODHD US options $29.99 when options research starts.")
    check("', and' splits too, and the lead before the colon is carried", parts == [
        "**Buy**: OVH VPS-3 $12.32 and Alpaca Algo Trader Plus $99 (accepted)",
        "Buy: Hetzner Storage Box 1 TB EUR 3.20",
        "Buy: EODHD US options $29.99 when options research starts."])
    parts = H.split_items("Claim the $100 API credits (claude.ai -> Settings -> Billing -> API credits; expires each cycle, "
                          "no rollover).")
    check("no split inside parentheses", len(parts) == 1)
    parts = H.split_items("Three items need a CPA: wash sales across accounts and IRAs; whether to elect 475(f); whether "
                          "the index options count.")
    check("a longer lead is carried as context", parts[1] == "Three items need a CPA: whether to elect 475(f)")
    parts = H.split_items("Databento's own blog says historical data needs no licence, and its ICE post says termination "
                          "ends access to live data.")
    check("', and' inside a sentence does not split", len(parts) == 1)
    parts = H.split_items("Three new decisions from the research, each now with a number attached (details in the brief): "
                          "what happens at alpha-death; the three empty chains; and moving chain blobs out of the leaves.")
    check("a long lead is shortened to six words",
          parts[1] == "Three new decisions from the research...: the three empty chains")
    keyed = H.split_keyed("Buy: OVH VPS-3 $12.32 (accepted); then Hetzner Storage Box 1 TB EUR 3.20")
    check("split_keyed keeps the bare fragment for clustering", keyed[1] == ("Buy: Hetzner Storage Box 1 TB EUR 3.20",
                                                                              "Hetzner Storage Box 1 TB EUR 3.20"))


def t_views(d, notes):
    brief = "\n".join(H.view_brief(notes))
    check("brief hides the continued note", "  2026-11-04_aaaa1111.md  " not in brief)
    check("brief shows the head with its next step", "Land the guard fix first" in brief)
    check("brief names the missing heading", "no Exact next step heading" in brief)
    check("brief flags a missing Status line", "no Status line" in brief)
    check("brief does not show the closed note", "eeee5555" not in brief)
    total = sum(n["size"] for n in notes if H.is_open(n))
    check("brief is smaller than the open notes (the real-brain ratio is measured below)", len(brief.encode()) < total)
    full = "\n".join(H.view_brief(notes, show_all=True))
    check("--all shows the continued note too", "2026-11-04_aaaa1111.md  " in full)
    mx = "\n".join(H.view_max(notes))
    check("max lists each item once with a count", "Empty the Recycle Bin  [x3, 2 notes" in mx)
    check("max keeps the unrepeated item", "API credits" in mx)
    check("max labels a group with its shortest wording and shows the newest when it adds words",
          "- Decide #66 (soup fossil) and the 26 unmerged branches (issues #74, #75).  [x2" in mx
          and "latest: decide #66 and the 27 unmerged branches" in mx)
    check("max does not hide an ask inside a merged bullet", "Buy: OVH VPS-3 $12.32 and Alpaca Algo Trader Plus $99" in mx
          and "Buy: EODHD US options" in mx and "Buy: Hetzner Storage Box 1 TB EUR 3.20  [x2" in mx)
    check("max marks an ask that only a continued note carries",
          "Alpaca Algo Trader Plus $99 (accepted)  [2026-11-04]  (only in a note a later note continued)" in mx
          and "Hetzner Storage Box 1 TB EUR 3.20  [x2, 2 notes, 2026-11-04 to 2026-11-05]\n" in mx)
    check("max header counts bullets and asks apart", "from 9 bullets (14 asks after splitting) in 4 open notes" in mx)
    check("the two CPA sub-asks stay apart although both carry the lead",
          "Three items need a CPA: whether to elect 475(f)  [2026-11-05]" in mx
          and "Three items need a CPA: whether the index options count.  [2026-11-05]" in mx)
    les = "\n".join(H.view_lessons(notes))
    check("lessons view lists the lessons with sources", les.count(":") >= 5 and "pdftotext" in les and "HKLM" in les)
    chain_out, heads, hidden = H.view_chain(notes)
    check("chain: 3 heads, 1 continued", len(heads) == 3 and hidden == 1
          and "<- 2026-11-04_aaaa1111.md" in "\n".join(chain_out))
    out, failed = H.view_lint(notes, [n for n in notes if H.is_open(n)])
    text = "\n".join(out)
    check("lint fails the no-Status and no-next-step notes only", failed == 2 and "lists it as open for ever" in text
          and "shows the title instead" in text)
    check("lint passes the shaped notes", "LINT 2 of 4 keep the baton shape" in text)


def t_new_and_status(d):
    old_dir, H.HANDOFFS = H.HANDOFFS, d
    try:
        p = H.new_note("a fresh baton", session="ffff6666", slug="fresh", folder=d)
        notes = H.notes(d)
        n = next(x for x in notes if x["path"] == p)
        rows = H.lint_note(n, notes)
        check("new note keeps the shape", not any(level == "FAIL" for level, _ in rows) and n["status"] == "OPEN")
        check("new note's name carries date, time and session", p.name.endswith("_ffff6666_fresh.md"))
        try:
            H.new_note("again", session="ffff6666", slug="fresh", folder=d)
            check("new refuses to overwrite", False)
        except FileExistsError:
            check("new refuses to overwrite", True)
        q = H.new_note("odd slug", session="ffff6667", slug="a/b c", folder=d)
        check("new sanitises the slug", q.name.endswith("_ffff6667_a-b-c.md"))
        try:
            H.new_note("no folder", session="ffff6668", folder=d / "missing")
            check("new refuses a missing folder", False)
        except FileNotFoundError:
            check("new refuses a missing folder", True)
        line = H.set_status(p, "RESUMED", by="gggg7777")
        notes = H.notes(d)
        brief = "\n".join(H.view_brief(notes))
        check("resume flips the Status line and the brief drops the note", line.startswith("Status: RESUMED by gggg7777")
              and "ffff6666" not in brief)
        nost = d / "2026-11-05_0900_dddd4444.md"
        H.set_status(nost, "CLOSED", by="x")
        check("close adds a Status line to a note that had none", H.load(nost)["status"] == "CLOSED"
              and H.load(nost)["lines"][1].startswith("Status: CLOSED"))
        crlf = d / "2026-11-05_1000_hhhh8888.md"
        crlf.write_bytes("\ufeff# Handoff: crlf (session hhhh8888)\r\nStatus: OPEN\r\n\r\n## Exact next step\r\n1. x\r\n"
                         .encode("utf-8"))
        H.set_status(crlf, "CLOSED", by="x")
        raw = crlf.read_bytes()
        check("resume keeps CRLF and the byte-order mark, so the change is one line",
              raw.startswith(b"\xef\xbb\xbf# Handoff") and b"\r\nStatus: CLOSED by x on " in raw
              and raw.count(b"\n") == raw.count(b"\r\n"))
    finally:
        H.HANDOFFS = old_dir


def t_norm_path():
    np = H.norm_path
    check("repo path kept", np("tv-exec/exec/orders.py") == "tv-exec/exec/orders.py")
    check("PC prefix stripped", np(r"C:\Autotrade\plans\PLANactive.md") == "plans/PLANactive.md")
    check("line suffix stripped", np("desk/engine.py:96") == "desk/engine.py")
    check("outside the repo refused", np(r"C:\Users\Max\Private\x.md") == "" and np("~/.claude/CLAUDE.md") == "")
    check("commands and flags refused", np("python -m factory seal") == "" and np("--broker mt5") == "")
    check("bare ids refused", np("D207") == "" and np("GT134") == "")
    check("a URL without a scheme is not a path", np("platform.claude.com/settings/billing") == "")


def t_check(d):
    if shutil.which("git") is None:
        print("skip check: no git")
        return
    repo = Path(tempfile.mkdtemp(prefix="handoff_repo_"))
    stamp = "2026-11-05T12:00:00+0000"   # fixed, so the fixture commit's sha is the same on every run
    env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t",
               GIT_AUTHOR_DATE=stamp, GIT_COMMITTER_DATE=stamp)

    def run(*a):
        return subprocess.run(["git", *a], cwd=repo, capture_output=True, text=True, env=env, check=True).stdout.strip()
    try:
        run("init", "-q")
        (repo / "plans").mkdir()
        (repo / "plans" / "PLANactive.md").write_text("plan\n", encoding="utf-8")
        (repo / ".gitmodules").write_text('[submodule "tv-tests"]\n\tpath = tv-tests\n\turl = x\n', encoding="utf-8")
        run("add", "plans/PLANactive.md", ".gitmodules")
        run("commit", "-q", "-m", "one")
        sha = run("rev-parse", "--short=8", "HEAD")
        (repo / "brain" / "handoffs").mkdir(parents=True)
        note = repo / "brain" / "handoffs" / "2026-11-05_abcd1234.md"
        note.write_text(f"""# Handoff: receipts (session abcd1234)
Status: OPEN

Landed `{sha}`; the ghost 0123abcd never existed. Account 1609367 is not a commit. Session abcd1234 is not one either.
The leftover file `335cd2e.rbf` is not a commit. Submodules: `d3c375b` (tv-tests), pushed.
Files: `plans/PLANactive.md` exists, `plans/missing_file.md` does not. tv-exec 130/130 pass. See #41 and #77.
Nothing unpushed.

## Exact next step
1. x

## Only Max can do
- y
""", encoding="utf-8")
        old_root, H.ROOT = H.ROOT, repo
        try:
            notes = H.notes(repo / "brain" / "handoffs")
            r = H.receipts(notes[0], notes)
            check("shas: the real one, the ghost, the account number, the submodule one; not the session id or a file name",
                  r["shas"] == [sha, "0123abcd", "1609367", "d3c375b"] and r["weak"] == {"1609367"})
            check("paths: both named", r["paths"] == ["plans/PLANactive.md", "plans/missing_file.md"])
            check("run claims and refs found", r["runs"] == ["130/130 pass"] and r["refs"] == [41, 77] and r["pushed"])
            out, checked, unconfirmed = H.view_check(notes, notes)
            text = "\n".join(out)
            check("check: the real commit is found, the ghost is not, the submodule one is named as such, the account "
                  "number is ignored", "1 found in git, 1 not in this clone, 1 named beside a submodule (checked in that "
                  "repo, not here), 1 digit-only or letter-only run(s) unknown to git ignored: 0123abcd" in text)
            check("check: 1 path exists, 1 missing",
                  "1 exist, 0 under submodules not checked out here, 0 ignored by git (never in the repo), 1 not found here"
                  in text)
            check("check: pushed claim re-tested now", "origin/main is not known here" in text)
            check("check: totals", checked == 5 and unconfirmed == 2
                  and "5 checked now (2 hold, 2 not confirmed here)" in text)
            real_git = H.git
            H.git = lambda *a, **k: ""
            try:
                text = "\n".join(H.view_check(notes, notes)[0])
            finally:
                H.git = real_git
            check("check without git says so instead of calling every commit missing",
                  "4 named, not checked: git is not available here" in text)
        finally:
            H.ROOT = old_root
    finally:
        shutil.rmtree(repo, ignore_errors=True)


def t_measure(d, notes):
    out = H.view_measure(notes)
    check("measure prints the six rooms", len(out) == 7 and all(w in "\n".join(out) for w in
          ("technical", "contextual", "concrete", "constitutional", "universal", "conceptual")))


LAUNCHER = """# Handoff: the launcher (session abcd0001)
Status: OPEN

Continues `brain/handoffs/2026-11-05_cccc3333_fork.md`. Its fork is closed.

## Exact next step
1. Launch the wave.
"""

EVOLVED = """# Handoff: what the wave taught us
Status: OPEN. Supersedes the state sections of `2026-11-06_abcd0001.md` (same session, three hours earlier).

# PART ONE - the state, measured
Twenty agents ran.
"""

TITLE_CLOSED = """# Handoff: the wrapper hole is closed
Status: OPEN

## What landed
- the guard fix
"""


def t_pulse_and_links():
    """2026-11-07: three continuation forms went unlinked, the hook dropped a title ending in 'closed', a slug-only
    name lost its date, and the session-start hook printed its own handoff list instead of handoff.py's."""
    d = fixture()
    try:
        (d / "2026-11-06_abcd0001.md").write_text(LAUNCHER, encoding="utf-8")
        (d / "2026-11-06_wave_evolved.md").write_text(EVOLVED, encoding="utf-8")
        (d / "2026-11-06_titled_closed.md").write_text(TITLE_CLOSED, encoding="utf-8")
        allnotes = H.notes(d)
        by = {n["name"]: n for n in allnotes}
        check("'Continues `brain/handoffs/X.md`' links the note", by["2026-11-06_abcd0001.md"]["continues"]
              == ["2026-11-05_cccc3333_fork.md"])
        check("'Supersedes ... `X.md`' links the note", by["2026-11-06_wave_evolved.md"]["continues"]
              == ["2026-11-06_abcd0001.md"])
        check("a slug-only name still carries its date", by["2026-11-06_wave_evolved.md"]["date"] == "2026-11-06")
        check("first heading kept for the eye", by["2026-11-06_wave_evolved.md"]["first_h"] == "PART ONE - the state, measured")
        today = __import__("time").mktime(__import__("time").strptime("2026-11-08", "%Y-%m-%d"))
        check("age in whole days from the name", H.age_days(by["2026-11-06_abcd0001.md"], today) == 2)
        pulse = "\n".join(H.view_pulse(allnotes, gone=set()))
        check("pulse names the head that supersedes, not the notes it continues",
              "2026-11-06_wave_evolved.md" in pulse and "2026-11-06_abcd0001.md" not in pulse
              and "cccc3333_fork.md" not in pulse)
        check("pulse keeps a note whose title ends in 'closed'", "2026-11-06_titled_closed.md" in pulse)
        check("pulse gives a start point when there is no next step", "start at 'PART ONE - the state, measured'" in pulse)
        check("pulse counts Max's items and broken heads", "only Max:" in pulse and "break the baton shape" in pulse)
        gone = H.view_pulse(allnotes, gone={"2026-11-06_titled_closed.md"})
        check("pulse drops a note a prompt already named", "titled_closed" not in "\n".join(gone))
        brief = "\n".join(H.view_brief(allnotes))
        check("brief shows the start point beside the lint pointer", "; start at 'PART ONE" in brief)
        check("lint still fails a note with no next step (the fallback is display only)",
              any(lv == "FAIL" for lv, _ in H.lint_note(by["2026-11-06_wave_evolved.md"], allnotes)))
        check("pulse is empty when nothing is open", H.view_pulse([n for n in allnotes if n["archived"]], gone=set()) == [])
    finally:
        shutil.rmtree(d, ignore_errors=True)


def t_promoted():
    old = dict(H._PROMOTED), H.BRAIN
    t = Path(tempfile.mkdtemp(prefix="handoff_promo_"))
    try:
        (t / "savings").mkdir()
        (t / "reflexes.tsv").write_text("# header\nr-x\tbash\tfoo\twarn\tbrain/handoffs/2026-11-04_aaaa1111.md:21\t2026-11-05\n",
                                        encoding="utf-8")
        (t / "savings" / "s.md").write_text("from brain/handoffs/2026-11-05_bbbb2222.md:30\n", encoding="utf-8")
        H.BRAIN = t
        H._PROMOTED.clear()
        check("a reflex row citing note:line promotes the lesson", H.promoted({"name": "2026-11-04_aaaa1111.md"}, 21) == "reflex r-x")
        check("a savings file citing note:line promotes it", H.promoted({"name": "2026-11-05_bbbb2222.md"}, 30) == "savings/s.md")
        check("an uncited lesson is not promoted", H.promoted({"name": "2026-11-05_bbbb2222.md"}, 31) == "")
    finally:
        H.BRAIN = old[1]
        H._PROMOTED.clear()
        H._PROMOTED.update(old[0])
        shutil.rmtree(t, ignore_errors=True)


def t_push_state():
    state = H.push_state()
    check("new states the push state instead of a blank", state.startswith(("pushed:", "NOT PUSHED", "push state unknown")))


def t_real_brain():
    if not (HERE / "handoffs").is_dir():
        print("skip smoke: no brain/handoffs here")
        return
    views = (("brief", "HANDOFFS"), ("max", "ONLY MAX"), ("lessons", "LESSONS"), ("chain", "CHAIN"), ("measure", "MEASURE"),
             ("pulse", "HANDOFFS"))
    for cmd, head in views:
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = H.main([cmd])
        check(f"real brain: {cmd} runs and starts with {head}", code == 0 and buf.getvalue().startswith(head))
        if cmd == "brief":
            real = H.notes()
            open_bytes = sum(n["size"] for n in real if H.is_open(n))
            check("real brain: the brief is at least 5x smaller than the open notes",
                  open_bytes >= 5 * len(buf.getvalue().encode()))
    buf = io.StringIO()
    with redirect_stdout(buf):
        H.main(["lint", "--all"])
    check("real brain: lint --all runs", "keep the baton shape" in buf.getvalue())
    buf = io.StringIO()
    with redirect_stdout(buf):
        code = H.main(["check", r"brain\handoffs\2026-11-05_ceedfaaa.md"])
    check("real brain: a note given as a Windows path is found", code == 0 and buf.getvalue().startswith("CHECK brain/"))


def main():
    d = fixture()
    try:
        notes = H.notes(d)
        t_parse(notes)
        t_cluster()
        t_views(d, notes)
        t_norm_path()
        t_check(d)
        t_measure(d, notes)
        t_new_and_status(d)
        t_pulse_and_links()
        t_promoted()
        t_push_state()
        t_real_brain()
    finally:
        shutil.rmtree(d, ignore_errors=True)
    print(f"\n{'PASS' if not FAILS else 'FAIL'}: {len(FAILS)} failed")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
