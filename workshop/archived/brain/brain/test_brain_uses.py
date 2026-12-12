"""Tests for the brain-uses fixes of 2026-11-07: python -I -B brain/test_brain_uses.py (no pytest needed; exit 1 on a failure).

ask.py reads Max's rulings (_me/DECISIONS.md), the pulse says CONTEXT STALE when CONTEXT.md is a day behind the work on HEAD,
and doubt's antibody names rulings DECISIONS.md does not have (findings 2, 4 and 5 of ideas/2026-11-06_brain-uses-results.md).
Fixtures are written to a temp folder; the real brain is only read, in the smoke tests at the end. Planted bugs these tests
must catch: python tools/plant.py brain/plants_brain_uses.json -- python -I -B brain/test_brain_uses.py (16 of 16)."""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import ask as A  # noqa: E402
import doubt as D  # noqa: E402
import pulse_brief as PB  # noqa: E402

FAILS = []


def check(label, ok):
    print(("ok   " if ok else "FAIL ") + label)
    if not ok:
        FAILS.append(label)


def git(cwd, *args, when=None):
    env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t")
    if when:
        env.update(GIT_AUTHOR_DATE=when, GIT_COMMITTER_DATE=when)
    return subprocess.run(["git", "-C", str(cwd), *args], capture_output=True, text=True, env=env, check=True).stdout.strip()


def brain_in_repo(where, context, commits):
    """A repo whose brain/CONTEXT.md is `context`, with commits [(subject, ISO time)] made in that order."""
    root = where / "repo"
    (root / "brain").mkdir(parents=True)
    git(root, "init", "-q")
    git(root, "config", "commit.gpgsign", "false")
    (root / "brain" / "CONTEXT.md").write_text(context, encoding="utf-8")
    for i, (subject, when, *path) in enumerate(commits):
        f = root / (path[0] if path else f"f{i}.txt")              # the nightly's commits touch only record files
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text((f.read_text(encoding="utf-8") if f.exists() else "") + subject + "\n", encoding="utf-8")
        git(root, "add", "-A")
        git(root, "commit", "-q", "-m", subject, when=when)
    return root / "brain"


NIGHTLY = [("Records backup 2026-11-07T09:24Z: 21 append-only chains verified and committed by name (tools/backup_records.py)",
            "2026-11-07T09:24:00Z", "shared/registry.chain.jsonl"),
           ("Versions registry 2026-11-08T02:00Z (tools/versions.py nightly)", "2026-11-08T02:00:00Z", "VERSIONS.json"),
           ("anchor 84908745ce61 (GitHub witness, tv_core.anchor witness)", "2026-11-08T02:05:00Z", "shared/anchors.chain.jsonl")]


def test_context():
    with tempfile.TemporaryDirectory() as t:
        b = brain_in_repo(Path(t) / "a", "Now.\n- 2026-11-02: old news.\n- not dated\n", [("work", "2026-11-06T12:00:00Z")])
        line = PB.context_line(b)
        check("CONTEXT STALE names the newest line, the work on HEAD and how far behind",
              line is not None and line.startswith("CONTEXT    STALE: its newest line is 2026-11-02, HEAD has work from 2026-11-06 (4 d behind)"))
        b = brain_in_repo(Path(t) / "a1", "- 2026-11-05: yesterday\n", [("work", "2026-11-06T12:00:00Z")])
        check("one day behind is already stale", (PB.context_line(b) or "").startswith(
            "CONTEXT    STALE: its newest line is 2026-11-05, HEAD has work from 2026-11-06 (1 d behind)"))
        b = brain_in_repo(Path(t) / "b", "- 2026-11-06: today's line\n- 2026-10-01: an older line added below it\n",
                          [("work", "2026-11-06T23:00:00Z")])
        check("a CONTEXT.md whose newest line is the day of the newest work is current (the newest line, not the last)",
              PB.context_line(b) is None)
        b = brain_in_repo(Path(t) / "c", "- 2026-11-06: today's line\n", [("work", "2026-11-06T12:00:00Z"), *NIGHTLY])
        check("the nightly's own record commits are not news", PB.context_line(b) is None)
        b = brain_in_repo(Path(t) / "d", "- 2026-11-06: x\n", [("work", "2026-11-06T12:00:00Z"), *NIGHTLY,
                                                               ("a session's work", "2026-11-09T10:00:00Z")])
        check("a session's commit after the nightly's is news again", (PB.context_line(b) or "").endswith(
            "HEAD has work from 2026-11-09 (3 d behind); add what is true now to brain/CONTEXT.md"))
        b = brain_in_repo(Path(t) / "e", "- 2026-11-06: x\n", [("work", "2026-11-06T12:00:00Z"),
                          ("Nightly records, reworded", "2026-11-09T02:00:00Z", "shared/registry.chain.jsonl"),
                          ("fix (tools/versions.py nightly)", "2026-11-10T10:00:00Z", "tools/versions.py")])
        check("judged by what a commit changed, not its message: a reworded record commit is not news, and code work is "
              "news whatever its message says", (PB.context_line(b) or "").endswith("HEAD has work from 2026-11-10 (4 d behind); "
                                                                                       "add what is true now to brain/CONTEXT.md"))
        loose = Path(t) / "loose" / "brain"
        loose.mkdir(parents=True)
        (loose / "CONTEXT.md").write_text("- 2020-01-01: a copy outside any repo\n", encoding="utf-8")
        check("a brain copy outside a repo cannot say, so it says nothing", PB.context_line(loose) is None)
        (loose / "CONTEXT.md").write_text("no dated line here\n- 2026-02-30: not a date\n", encoding="utf-8")
        check("a CONTEXT.md without a dated line is named", PB.context_line(loose) == (
            "CONTEXT    NO DATED LINE: brain/CONTEXT.md lines start '- YYYY-MM-DD'"))
        (loose / "CONTEXT.md").unlink()
        check("a missing CONTEXT.md is named", (PB.context_line(loose) or "").startswith("CONTEXT    MISSING"))


def run_hook(brain, home, rows):
    """pulse_brief.py run the way the SessionStart hook runs it, from a copy inside a fake brain."""
    (brain / "_doubt").mkdir(exist_ok=True)
    (brain / "_doubt" / "checks.tsv").write_text("# header\n" + "".join("\t".join(r) + "\n" for r in rows), encoding="utf-8")
    env = dict(os.environ, USERPROFILE=str(home), HANDOFF_STATE_DIR=str(home / "state"))
    env.pop("HANDOFF_DIR", None)
    r = subprocess.run([sys.executable, "-I", "-B", str(brain / "pulse_brief.py")], capture_output=True, text=True,
                       encoding="utf-8", env=env, check=False)
    return r.returncode, r.stdout


def test_pulse_speaks_of_new_unknown_rulings():
    with tempfile.TemporaryDirectory() as t:
        brain, home = Path(t) / "brain", Path(t) / "home"
        (brain / "ideas").mkdir(parents=True)
        (brain / "_me").mkdir()
        (home / ".claude").mkdir(parents=True)
        for p in (home / ".claude" / "CLAUDE.md", brain / "_me" / "global-CLAUDE.md"):
            p.write_text("the charter\n", encoding="utf-8")
        (brain / "CONTEXT.md").write_text("- 2026-11-07: x\n", encoding="utf-8")
        shutil.copy(HERE / "pulse_brief.py", brain / "pulse_brief.py")
        old = ["2026-11-05 14:48", "171", "100", "90", "8", "0", "2", "0", "CHECK-a.md", "0", "0", "0"]
        code, out = run_hook(brain, home, [old])
        check("a row written before the antibody (12 columns) still reads, and says nothing", code == 0 and out == "")
        code, out = run_hook(brain, home, [old, old[:8] + ["CHECK-b.md", "0", "0", "0", "D70 D207 D999", "D207 D999"]])
        check("a ruling newly cited with no row speaks at session start",
              code == 0 and out.strip() == "DOUBT      newly cited with no row in DECISIONS.md: D207 D999; brain/_doubt/CHECK-b.md")
        code, out = run_hook(brain, home, [old[:8] + ["CHECK-c.md", "0", "0", "0", "D70 D207 D999", "-"]])
        check("rulings already seen at the last check stay in _doubt/, not at session start", code == 0 and out == "")


def test_ask_and_the_antibody_read_the_same_notes():
    check("ask.py reads _me/DECISIONS.md and nothing else of _me/", A.KEEP == {"_me/DECISIONS.md"} and "_me" in A.SKIP)
    check("the antibody reads exactly what ask.py can answer from", set(D.ASK_SKIP) == A.SKIP and set(D.ASK_KEEP) == A.KEEP)
    for name, want in (("ask.py", "selftest ok"), ("doubt.py", "PASS doubt selftest: 0 failure(s)")):
        r = subprocess.run([sys.executable, "-I", "-B", str(HERE / name), "--selftest"], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", check=False)
        last = (r.stdout.strip().splitlines() or [""])[-1]
        check(f"{name} --selftest passes", r.returncode == 0 and last == want)


def test_ask_reads_a_ruling_in_windows():
    """load() reads a DECISIONS.md row in word windows: two words 60 apart in one ruling are not one passage."""
    root, cache = A.ROOT, A.CACHE
    with tempfile.TemporaryDirectory() as t:
        brain = Path(t)
        (brain / "_me").mkdir()
        (brain / "_me" / "DECISIONS.md").write_text(
            "# Decisions\n| D123 | alpha " + " ".join(f"filler{n}" for n in range(60)) + " omega |\n", encoding="utf-8")
        (brain / "note.md").write_text("a note about zebras\n", encoding="utf-8")
        A.ROOT, A.CACHE = brain, brain / "cache.json"
        try:
            ps = A.load(True)
        finally:
            A.ROOT, A.CACHE = root, cache
        hit = A.search("D123 omega", ps)
        check("a ruling's number and a word from deep inside it are found together (each window carries the number)",
              bool(hit) and hit[0][1]["f"] == "_me/DECISIONS.md" and hit[0][0] == 1.0)
        check("words far apart in one long ruling are not one passage", A.search("alpha omega zeta", ps) == [])
        check("the other notes are still read", bool(A.search("zebras", ps)))


def test_on_the_real_brain():
    hits = A.search("D173", A.load())
    check("asked for D173, ask.py answers from Max's rulings first", bool(hits) and hits[0][1]["f"] == "_me/DECISIONS.md")
    ctx = D.Ctx(HERE.parent)
    known = D.decisions(ctx)
    found = D.unknown_rulings(ctx, known)
    check("the antibody runs on the real brain and names only numbers with no row",
          known is None or (found is not None and all(str(k) not in known for k in found)))
    line = PB.context_line(HERE)
    check("the pulse's context line on the real brain is a status or nothing", line is None or line.startswith("CONTEXT    "))


if __name__ == "__main__":
    test_context()
    test_pulse_speaks_of_new_unknown_rulings()
    test_ask_and_the_antibody_read_the_same_notes()
    test_ask_reads_a_ruling_in_windows()
    test_on_the_real_brain()
    print(f"{'FAIL' if FAILS else 'PASS'} test_brain_uses: {len(FAILS)} failure(s)")
    sys.exit(1 if FAILS else 0)
