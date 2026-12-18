"""Store a text once by content: cuts chosen by the content, each chunk kept once under its hash, a text as a list.

    python <GithubMaster>/loadout/kits/find/index/index.chunk/install.py <repo>
    python install.py --selftest

Copies chunk_store.py to <repo>/.claude/hooks/ (its docstring is how it works) and adds its store,
.claude/chunks.sqlite, to .gitignore. `chunk_store.py put <file>` stores a text and prints its id and the bytes it
newly cost; `get <id>` gives the text back exactly. Why: a second version of a text, or a tool output that repeats
most of an earlier one, should cost only what differs; it is the store card 63 (`trim.chunk`) and card 39
(`index.sessions`) are to point into. Ticket 19's experiment 19 set the form: fixed blocks reused nothing after an
insert, content-defined cuts reused about 42%.
Cost every session: nothing. No hook, nothing read at start; it runs when a piece or a person runs it.
Quality floor (card 38): a one-line edit re-stores under 10% of a file. Kill test: it re-stores more.
Seen on real data, 2026-11-24: every text file git tracks in /home/user/brain and in this repo (8,209 files), one
random line edited in each, the new chunks and the new list counted. The kill test fires over all files: median
15.1% re-stored, 3,191 of 8,209 under 10%. The floor holds on longer texts only: 100 to 199 lines median 8.3%
(747 of 1,173 under 10%), 200 to 499 lines 5.3% (1,619 of 1,731), 500 lines or more 4.1% (309 of 312); under 50
lines median 48.1% (172 of 3,840), because a short text is a few chunks and its list of hashes. Cutting finer
(about one line in two) helped short texts and lost on long ones (500+ lines: 8.9%), the list growing; one in
eight lost on all sizes. After experiment 19's edit (3 lines inserted near the top, 2 changed in the middle) the
median file of 20 lines or more reused 80.8% of its bytes (the builder skipped shorter files; the checker's re-run
gives 81.4% for them, and 67.4% over all 8,250 files, short ones included). The selftest holds the floor on this repo's own files of 200 lines or more.
In a git repo it also runs from a subfolder and from outside (one store, at the top, never in git status), and a
missing file or a broken store must exit 2 without a traceback. Safe to run again.
"""

import shutil
import statistics
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path[:0] = [str(G), str(HERE)]
import chunk_store  # noqa: E402
import settings_merge  # noqa: E402


def install(repo: Path) -> Path:
    repo = settings_merge.repo_folder(repo).resolve()
    dest = repo / ".claude" / "hooks" / "chunk_store.py"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes((HERE / "chunk_store.py").read_bytes())
    settings_merge.ignore(repo, [chunk_store.STORE], "index.chunk: the chunk store, rebuilt by use, never committed")
    return dest


def anchored(repo: Path, tool: Path) -> list:
    """In a git repo: run from a subfolder and from outside, one store at the top, never shown by git; clean refusals."""
    bad, run = [], lambda where, *args: subprocess.run([sys.executable, "-S", "-B", str(tool), *args], cwd=where, capture_output=True, text=True)  # noqa: E731
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    (repo / "sub").mkdir()
    (repo / "sub" / "f.txt").write_bytes(b"one\ntwo\nthree\n")
    outside = Path(tempfile.mkdtemp())
    ran = run(repo / "sub", "put", "f.txt")
    away = run(outside, "put", str(repo / "sub" / "f.txt"))
    status = subprocess.run(["git", "-C", str(repo), "status", "--porcelain", "--untracked-files=all"], capture_output=True, text=True).stdout
    bad += [f"run from a subfolder or from outside, the store was not the one at the top: {status!r}"] * (
        ran.returncode != 0 or away.returncode != 0 or (repo / "sub" / ".claude").exists() or (outside / ".claude").exists() or "chunks.sqlite" in status)
    bad += ["a short text that cost more than its bytes was not said so"] * ("short" not in ran.stderr)
    ran = run(repo / "sub", "put", "missing.txt")
    bad += [f"a missing file did not exit 2 cleanly: {ran.returncode} {ran.stderr[-200:]}"] * (ran.returncode != 2 or "Traceback" in ran.stderr)
    (outside / "bad.sqlite").write_bytes(b"not a database" * 100)
    ran = run(repo, "put", "sub/f.txt", "--store", str(outside / "bad.sqlite"))
    bad += [f"a store that is not one did not exit 2 cleanly: {ran.returncode} {ran.stderr[-200:]}"] * (ran.returncode != 2 or "Traceback" in ran.stderr)
    loose = outside / "chunk_store.py"
    loose.write_bytes(tool.read_bytes())
    (repo / ".claude" / "chunks.sqlite").unlink()
    ran = subprocess.run([sys.executable, "-S", "-B", str(loose), "put", "f.txt"], cwd=repo / "sub", capture_output=True, text=True)
    bad += ["not installed and run from a subfolder, the store was not put at git's top folder"] * (
        ran.returncode != 0 or not (repo / ".claude" / "chunks.sqlite").exists() or (repo / "sub" / ".claude").exists())
    shutil.rmtree(outside, ignore_errors=True)
    return bad


def selftest() -> int:
    bad, repo = [], Path(tempfile.mkdtemp())
    tool = install(repo)
    install(repo)
    bad += ["the store is not ignored exactly once"] * ((repo / ".gitignore").read_text(encoding="utf-8").count(chunk_store.STORE) != 1)
    probe = chunk_store.open_store(repo / "probe.sqlite")
    steady = b"".join(f"line {i}\n".encode() for i in range(chunk_store.MOST * 3 + 1))
    sizes = [len(c.splitlines()) for c in chunk_store.chunks(steady)]
    bad += [f"a chunk held more than {chunk_store.MOST} lines: {max(sizes)}"] * (max(sizes) > chunk_store.MOST)
    bad += ["the chunk key is not 8 bytes"] * (len(chunk_store.key(b"x")) != 8)
    ident, _, _ = chunk_store.put(probe, steady)
    bad += ["a text did not come back exactly"] * (chunk_store.get(probe, ident) != steady)
    try:
        chunk_store.get(probe, "00" * 8)
        bad.append("an id never stored was given back")
    except KeyError as stop:
        bad += ["the unknown id was not named in the error"] * ("0000" not in str(stop))
    probe.execute("DELETE FROM chunk WHERE hash = (SELECT hash FROM chunk LIMIT 1)")
    try:
        chunk_store.get(probe, ident)
        bad.append("a text with a chunk gone was given back")
    except KeyError as stop:
        bad += ["the missing chunk was not said"] * ("missing" not in str(stop))
    probe.close()
    # workshop/archived left out: 5k old notes, most of this selftest's 320 s on Max's Windows PC (2026-12-12)
    texts = [p.read_bytes() for p in sorted(G.rglob("*.py")) + sorted(G.parent.glob("workshop/**/*.md"))
             if "archived" not in p.relative_to(G.parent).parts]
    texts = [t for t in texts if len(t.splitlines()) >= 200]
    edited, inserted = [], []
    for text in texts:     # a store in memory: the floor counts bytes, and a file per text cost a sync and an unlink each
        db = chunk_store.open_store(Path(":memory:"))
        lines = text.splitlines(keepends=True)
        middle = len(lines) // 2
        one = b"".join(lines[:middle] + [lines[middle].rstrip(b"\r\n") + b" edited\n"] + lines[middle + 1:])
        more = b"".join(lines[:3] + [b"inserted one\n", b"inserted two\n", b"inserted three\n"] + lines[3:])
        first = chunk_store.put(db, text)
        bad += ["the same text stored twice cost bytes the second time"] * (chunk_store.put(db, text)[2] != 0)
        ident, _, fresh = chunk_store.put(db, one)
        edited.append(fresh / len(one))
        inserted.append(chunk_store.put(db, more)[2] / len(more))
        bad += ["a text did not come back exactly"] * (chunk_store.get(db, ident) != one or chunk_store.get(db, first[0]) != text)
        db.close()
    bad += [f"only {len(texts)} files of 200 lines or more here to test on"] * (len(texts) < 10)
    bad += [f"a one-line edit re-stored a median {statistics.median(edited or [1]):.1%} of a file"] * (statistics.median(edited or [1]) >= 0.10)
    bad += [f"three inserted lines re-stored a median {statistics.median(inserted or [1]):.1%}: the cuts shifted"] * (statistics.median(inserted or [1]) >= 0.10)
    (repo / "a.txt").write_bytes(texts[0] if texts else b"x\n")
    ran = subprocess.run([sys.executable, "-S", "-B", str(tool), "put", "a.txt"], cwd=repo, capture_output=True, text=True)
    back = subprocess.run([sys.executable, "-S", "-B", str(tool), "get", ran.stdout.split(" ")[0]], cwd=repo, capture_output=True)
    bad += ["the installed tool did not put and get a file back exactly"] * (back.returncode != 0 or back.stdout != (repo / "a.txt").read_bytes())
    bad += ["an unknown id did not fail"] * (subprocess.run([sys.executable, "-S", "-B", str(tool), "get", "00"], cwd=repo, capture_output=True).returncode == 0)
    bad += anchored(repo, tool)
    shutil.rmtree(repo, ignore_errors=True)
    for item in bad:
        print("  " + item)
    print("INDEX CHUNK FAILED" if bad else f"INDEX CHUNK OK ({len(texts)} files of this repo: a one-line edit re-stored a median "
          f"{statistics.median(edited):.1%}, three inserted lines {statistics.median(inserted):.1%}; every text back exactly)")
    return 1 if bad else 0


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("repo", nargs="?", type=Path)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(selftest())
    if a.repo is None:
        ap.error("a repo is required (or --selftest)")
    install(a.repo)
    print("index.chunk installed")
