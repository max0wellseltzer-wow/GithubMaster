"""A trigram index of the workspace: "which files hold this word" answered as a few path lines from one SQLite file,
instead of a Grep over the tree whose matching lines all enter the context.

    python <GithubMaster>/loadout/kits/find/index/index.trigram/install.py <repo>
    python install.py --selftest

Copies trigram_index.py to .claude/hooks/ (its docstring is how it works) and adds graphify-out/ to .gitignore, where
the index is written and never committed. Only adds; safe to run again. Refuses, before writing, a folder that is
not a git repository: the index is of the files git tracks.

Cost every session: nothing. No hook, no bytes read at start; a session uses it only when a rule, a skill or a
person names it. The index is built on demand (build) and does not follow edits.

Quality floor: on "name the files that hold this word", against grep -il over the tracked text files under the size
cap, as of the last build: every file grep names is named while 10 or fewer hold the word (recall 100%, nothing
lost), and no file is named that does not hold it now (each candidate is opened and checked). The selftest holds
both on its fixture, a decoy that holds a word's trigrams apart included. Not measured on the bench: no token
saving is claimed.
"""

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(next(p for p in HERE.parents if p.name == "loadout")), str(HERE)]
import settings_merge  # noqa: E402
import trigram_index  # noqa: E402

TOOL = ".claude/hooks/trigram_index.py"


def install(repo: Path) -> None:
    repo = Path(repo).resolve()
    if not (repo / ".git").exists():
        raise SystemExit(f"index.trigram: {repo} is not a git repository; nothing installed")
    (repo / TOOL).parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "trigram_index.py", repo / TOOL)
    settings_merge.ignore(repo, ["graphify-out/"], "index.trigram: the index is rebuilt, never committed")


def selftest() -> int:
    bad, repo, bare = [], Path(tempfile.mkdtemp()), Path(tempfile.mkdtemp())
    try:
        install(bare)
        bad.append("a folder that is not a git repository was accepted")
    except SystemExit:
        bad += ["a refused install wrote something"] * any(bare.iterdir())
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    subprocess.run(["git", "-C", str(repo), "config", "core.autocrlf", "false"], check=True)  # 2026-12-04: not the machine's line-ending config
    subprocess.run(["git", "-C", str(repo), "config", "core.safecrlf", "false"], check=True)
    for n in range(30):
        (repo / f"file{n:02}.txt").write_text(f"common words in every file, number {n}\n" + "shared kestrel\n" * (n < 3), encoding="utf-8")
    (repo / "file17.txt").write_text("common words and one quokkazephyr\n", encoding="utf-8")
    (repo / "file05.txt").write_text("the decoy: quokka kazephyr\n", encoding="utf-8")       # every trigram of the word, not the word
    (repo / "blob.bin").write_bytes(b"\0binarytokenzz")                                   # the planted bad cases: none may be named
    (repo / "huge.txt").write_text("hugetokenqq " + "x" * trigram_index.CAP, encoding="utf-8")
    # a path no cp1252 console can print; named in bytes: where the file-system encoding is ASCII (LC_ALL=C) a str path cannot be made (2026-12-04)
    Path(os.fsdecode(os.fsencode(repo) + os.sep.encode() + "жар.txt".encode("utf-8"))).write_bytes(b"needleword\n")
    (bare / "outside.txt").write_text("outsidetokenvv\n", encoding="utf-8")
    try:
        (repo / "link.txt").symlink_to(bare / "outside.txt")                              # tracked, but its text is not the repo's
    except OSError:                                                                       # Windows without the right to link
        pass
    subprocess.run(["git", "-C", str(repo), "add", "."], check=True)
    (repo / "untracked.txt").write_text("untrackedtokenjj\n", encoding="utf-8")
    install(repo)
    install(repo)
    bad += ["graphify-out/ is not ignored exactly once"] * ((repo / ".gitignore").read_text(encoding="utf-8").count("graphify-out/\n") != 1)
    cli = lambda *args, **more: subprocess.run([sys.executable, "-S", "-B", str(repo / TOOL), *args], capture_output=True, encoding="utf-8", **more)  # noqa: E731
    ran = cli("build", str(repo))
    bad += ["the installed tool did not build: " + ran.stderr.strip()] * (ran.returncode != 0)
    said = lambda ran: (ran.returncode, ran.stdout)  # noqa: E731
    bad += ["the command did not print the one path and exit 0"] * (said(cli("find", "--repo", str(repo), "quokkazephyr")) != (0, "file17.txt\n"))
    bad += ["an absent string did not print nothing and exit 1"] * (said(cli("find", "--repo", str(repo), "xylophagous9")) != (1, ""))
    ran = cli("find", "--repo", str(repo), "needleword", env=dict(os.environ, PYTHONIOENCODING="cp1252"))
    bad += ["a path outside the console's code page was not printed"] * (said(ran) != (0, "жар.txt\n"))
    bad += ["a query with no run of three characters was not refused with exit 2"] * (cli("find", "--repo", str(repo), "ab cd").returncode != 2)
    bad += ["a folder with no index did not exit 2"] * (cli("find", "--repo", str(bare), "kestrel").returncode != 2)
    ask = lambda *words: trigram_index.find(repo, list(words))  # noqa: E731
    bad += ["the one file holding a string was not the one named"] * (ask("quokkazephyr") != ["file17.txt"])
    bad += ["the file holding both words was not first"] * (ask("quokkazephyr", "words")[:2] != ["file17.txt", "file00.txt"])
    bad += ["an absent string named a file"] * bool(ask("xylophagous9"))
    bad += ["a file holding the word was lost"] * (set(ask("kestrel")) != {"file00.txt", "file01.txt", "file02.txt"})
    for word in ("binarytokenzz", "hugetokenqq", "untrackedtokenjj", "outsidetokenvv"):
        bad += [f"{word}: a binary, oversized, untracked or linked file was indexed"] * bool(ask(word))
    (repo / "file07.txt").write_text("edited to hold marmaladefjord\n", encoding="utf-8")
    bad += ["the index followed an edit without a build"] * bool(ask("marmaladefjord"))
    count, out = trigram_index.build(repo)
    bad += ["a rebuild did not pick up the edit"] * (ask("marmaladefjord") != ["file07.txt"])
    bad += [f"{count} files indexed, 31 expected"] * (count != 31)
    (repo / "sub").mkdir()
    (repo / "sub" / "a.txt").write_text("shardedtokenww\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(repo), "add", "sub"], check=True)
    (repo / "file07.txt").write_text("edited again to hold pickledmarten\n", encoding="utf-8")
    trigram_index.update(repo, ["sub"])
    bad += ["update sub did not index the new file in sub"] * (ask("shardedtokenww") != ["sub/a.txt"])
    bad += ["update sub also rebuilt another folder"] * bool(ask("pickledmarten"))
    trigram_index.update(repo, ["root"])
    bad += ["update root did not pick up the root edit"] * (ask("pickledmarten") != ["file07.txt"])
    bad += ["update root lost the sub file"] * (ask("shardedtokenww") != ["sub/a.txt"])
    (repo / "sub" / "a.txt").unlink()
    trigram_index.update(repo, ["sub"])
    bad += ["update sub kept a deleted file"] * bool(ask("shardedtokenww"))
    for item in bad:
        print("  " + item)
    print("INDEX TRIGRAM FAILED" if bad else f"INDEX TRIGRAM OK ({count} files, {out.stat().st_size} bytes)")
    return 1 if bad else 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("repo", nargs="?", type=Path)
    parser.add_argument("--selftest", action="store_true")
    args = parser.parse_args()
    if args.selftest:
        sys.exit(selftest())
    if not args.repo:
        parser.error("a repo is needed")
    install(args.repo)
    print("index.trigram installed")
