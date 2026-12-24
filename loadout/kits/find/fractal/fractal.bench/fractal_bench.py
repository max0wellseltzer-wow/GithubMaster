"""fractal_bench.py: fractal.py find against grep -rn, on ten fixed questions about this repo.

    python -I -B loadout/kits/find/fractal/fractal.bench/fractal_bench.py              one row per question, then totals
    python -I -B loadout/kits/find/fractal/fractal.bench/fractal_bench.py --selftest   exit 0 means it works

Each question has the words a session would type and an answer file (a repo path). Both methods get the same words:

    find: python fractal.py find "<words>" <repo>          fractal.py's default budget (1500 bytes)
    grep: grep -rn -i -F -I --exclude-dir=.git --exclude-dir=graphify-out --exclude=fractal_bench.py
          -e <word> ... .                                  one grep, words OR-ed

Measured per question and method: output bytes (UTF-8) and recall, both 0 or 1:
    path  the answer file's repo path appears in the output
    name  the answer file's name alone appears in the output (a looser reading)

The key (this file) is excluded from grep: its words and answer paths would match the grep of its own question.
KEY STATUS: the ten questions and answer files were drafted by the builder, not by a human. Until a human checks the
key, the rows are a measurement of this key, not a result. Changing a key row changes the numbers.

Needs fractal.base's cards: `graphify update . --force` (graph.json), then `fractal.py build`. Standard library only.
No model call. It changes nothing in the repo; it writes nothing.
"""

import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = next(p for p in HERE.parents if p.name == "loadout").parent   # the repo this piece sits in
FRACTAL = HERE.parent / "fractal.base" / "fractal.py"
CARDS = REPO / "graphify-out" / "fractal-cards.db"
KEY_STATUS = "DRAFT key (builder-written, not yet checked by a human)"

# (id, question, words for both methods, answer file)
QUESTIONS = [
    ("q01", "Where are the fractal cards built from the code graph?",
     "fractal cards build graph", "loadout/kits/find/fractal/fractal.base/fractal.py"),
    ("q02", "Which script is the commit gate?",
     "commit gate", "loadout/checks/gate/gate.base/check_gate.py"),
    ("q03", "Which module adds to a repo's shared files without removing anything?",
     "settings merge", "loadout/settings_merge.py"),
    ("q04", "Which SessionStart hook rebuilds the code graph when it is behind?",
     "graph rebuilt behind", "loadout/kits/find/graphify/graphify.base/graph_fresh.py"),
    ("q05", "Which tool makes the scaffold for a new piece?",
     "scaffold piece", "workshop/build/makeGHM.py"),
    ("q06", "Which script rebuilds the piece map PIECES.md?",
     "PIECES map", "workshop/bench/benchGHM.py"),
    ("q07", "Which script runs the checkup of the pieces?",
     "checkup", "workshop/bench/checkupGHM.py"),
    ("q08", "Which piece refuses searches into node_modules?",
     "node_modules deny", "loadout/kits/limit/deny/deny.junk/install.py"),
    ("q09", "Which script says whether an open PR can merge now?",
     "merge queue PR ready", ".claude/skills/merge-queue/queue_status.py"),
    ("q10", "Which script prints the catalog of everything there is?",
     "catalog everything", "workshop/build/lookGHM.py"),
]


def recalled(output: str, answer: str) -> tuple[int, int]:
    """(path, name): 1 when the answer's repo path, or only its file name, appears in the output."""
    return int(answer in output), int(Path(answer).name in output)


def run_find(words: str) -> tuple[int, bytes]:
    p = subprocess.run([sys.executable, "-B", str(FRACTAL), "find", words, str(REPO)],
                       capture_output=True, timeout=300)
    return p.returncode, p.stdout


def run_grep(root: Path, words: str) -> tuple[int, bytes]:
    # the key (this file) is left out: it holds every question's words and answer path, so it would answer itself
    cmd = ["grep", "-rn", "-i", "-I", "-F", "--exclude-dir=.git", "--exclude-dir=graphify-out", "--exclude-dir=scratch",
           "--exclude=fractal_bench.py"]
    for word in words.split():
        cmd += ["-e", word]
    p = subprocess.run(cmd + ["."], cwd=root, capture_output=True, timeout=300)
    return p.returncode, p.stdout            # grep: 0 = matched, 1 = nothing matched, 2 = error


def measure_all(grep: bool = True) -> list[dict]:
    """Every question through find and (grep=True) grep. The selftest passes grep=False: ten whole-repo greps were 81%
    of its time and swelled 9x beside the gate's 859 selftests (2026-12-18, 55 s v 6 s alone); grep is proven there
    on a fixture and once on the repo, and the bench itself still greps every question."""
    if not CARDS.is_file():
        raise SystemExit(f"fractal.bench: no {CARDS.relative_to(REPO)}: run `graphify update . --force`, "
                         f"then `python -B {FRACTAL.relative_to(REPO)} build`")
    rows = []
    for qid, question, words, answer in QUESTIONS:
        frc, fout = run_find(words)
        grc, gout = run_grep(REPO, words) if grep else (0, b"")
        if frc != 0:
            raise SystemExit(f"fractal.bench: find failed on {qid} (exit {frc})")
        if grc not in (0, 1):
            raise SystemExit(f"fractal.bench: grep failed on {qid} (exit {grc})")
        ftext, gtext = fout.decode("utf-8", "replace"), gout.decode("utf-8", "replace")
        fpath, fname = recalled(ftext, answer)
        gpath, gname = recalled(gtext, answer)
        rows.append({"id": qid, "question": question, "answer": answer,
                     "find_bytes": len(fout), "find_path": fpath, "find_name": fname,
                     "grep_bytes": len(gout), "grep_path": gpath, "grep_name": gname})
    return rows


def report(rows: list[dict]) -> None:
    print(f"fractal.bench  key: {KEY_STATUS}  repo: {REPO.name}  budget: fractal default 1500")
    print(f"{'id':<5}{'find B':>9}{'path':>6}{'name':>6}   {'grep B':>10}{'path':>6}{'name':>6}   question")
    for r in rows:
        print(f"{r['id']:<5}{r['find_bytes']:>9}{r['find_path']:>6}{r['find_name']:>6}   "
              f"{r['grep_bytes']:>10}{r['grep_path']:>6}{r['grep_name']:>6}   {r['question']}")
    fb, gb = sum(r["find_bytes"] for r in rows), sum(r["grep_bytes"] for r in rows)
    fp, fn = sum(r["find_path"] for r in rows), sum(r["find_name"] for r in rows)
    gp, gn = sum(r["grep_path"] for r in rows), sum(r["grep_name"] for r in rows)
    print(f"total {fb:>9}{fp:>6}{fn:>6}   {gb:>10}{gp:>6}{gn:>6}   "
          f"(recall counts out of {len(rows)}; find bytes / grep bytes = {fb / gb:.4f})" if gb else
          f"total {fb} find bytes, {gb} grep bytes")


def taken_away(answer: str) -> bool:
    """The answer is not on disk because a copy took its folder away, not because the question went stale. Two
    ways: git still holds the file but it is deleted from the working tree; or it lies in a .claude/ folder
    (.claude/skills/) that is gone whole, as in the bench's exam arms, which delete .claude/ and commit the preset
    over it. q09's answer was "missing" in every arm and sent every sure-quality turn back 8 times (2026-12-11).
    A file gone from a folder that is still there is a stale question."""
    parts = Path(answer).parts
    if len(parts) > 2 and parts[0] == ".claude" and not (REPO / parts[0] / parts[1]).is_dir():
        return True
    done = subprocess.run(["git", "-C", str(REPO), "ls-files", "--deleted", "--", answer],
                          capture_output=True, text=True, timeout=60)
    return done.returncode == 0 and bool(done.stdout.strip())


def selftest() -> int:
    bad = []
    if len(QUESTIONS) != 10:
        bad.append(f"expected 10 questions, found {len(QUESTIONS)}")
    ids = [q[0] for q in QUESTIONS]
    if len(set(ids)) != len(ids):
        bad.append("duplicate question ids")
    for qid, _question, words, answer in QUESTIONS:
        if not words.strip():
            bad.append(f"{qid}: no words")
        if not (REPO / answer).is_file() and not taken_away(answer):
            bad.append(f"{qid}: answer file missing in the repo: {answer}")
    # the matcher: 1 only when the path (or the name) is really in the output
    if recalled("x ./a/b/c.py y", "a/b/c.py") != (1, 1):
        bad.append("recalled() missed a path that is in the output")
    if recalled("x ./a/b/d.py", "a/b/c.py") != (0, 0):
        bad.append("recalled() reported a path that is not in the output")
    if recalled("x ./a/b/c.py", "z/c.py") != (0, 1):
        bad.append("recalled() did not separate path from name")
    # the grep runner, on a fixture folder: a word that is there is found, one that is not gives nothing
    fixture = Path(tempfile.mkdtemp())
    (fixture / "sub").mkdir()
    (fixture / "sub" / "hello.txt").write_text("the widget lives here\n", encoding="utf-8")
    rc, out = run_grep(fixture, "widget")
    if rc != 0 or recalled(out.decode(), "sub/hello.txt") != (1, 1):
        bad.append("run_grep did not find a word in a fixture file")
    rc, out = run_grep(fixture, "absentword")
    if rc != 1 or out:
        bad.append("run_grep printed output for a word that is not there")
    rc, out = run_grep(REPO, QUESTIONS[0][2])
    if b"fractal.bench/fractal_bench.py:" in out:              # lines of the key itself, not of its siblings
        bad.append("grep found the key itself (fractal_bench.py): its own answers would count as recall")
    # the live run: needs the cards, which a selftest cannot build (a clean checkout has none): say so, do not fail
    if not CARDS.is_file():
        print(f"  skipped the live run: no {CARDS.relative_to(REPO)} here (build the cards, then run the bench itself)")
    else:
        for row in measure_all(grep=False):
            if row["find_bytes"] == 0:
                bad.append(f"{row['id']}: find printed nothing")
        if not out:
            bad.append(f"{QUESTIONS[0][0]}: grep printed nothing on the repo")
    for item in bad:
        print("  " + item)
    print("fractal.bench FAILED" if bad else "fractal.bench OK")
    return 1 if bad else 0


def main(argv: list[str]) -> int:
    if argv[:1] == ["--selftest"]:
        return selftest()
    report(measure_all())
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
