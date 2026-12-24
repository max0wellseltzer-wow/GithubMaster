"""Where did a past session see that line? A trigram index over kept transcripts, found exactly (ticket 19, card 39).

    python <GithubMaster>/loadout/kits/find/index/index.sessions/install.py <repo>
    python install.py --selftest

Copies sessions.py (and trigram_index.py, whose trigram it reuses) to <repo>/.claude/hooks/ and adds the index file
.claude/sessions.sqlite to .gitignore. Only adds; safe to run again. Its docstring says how it works and what it
prints. A session names a line it saw 30 turns ago and gets back the turn it entered, not a re-read of the file.
`find` works without an index too: it reads this project's transcripts that are in none.
Cost every session: nothing at start, no hook; it runs when a rule or a person names it.
Quality floor (the card's): 20 lines seen 30 turns before the end of a transcript, each found at its own turn,
20 of 20. Kill test: under 20 of 20. A transcript with fewer than 20 usable lines is never a pass.
Seen on real data, 2026-11-28: see ticket 33. The selftest runs the floor on the largest transcript under
~/.claude/projects when one is there, and says so when none is.
Not measured: any token saving. Whether a session reaches for it instead of re-reading is the card's second kill
test and needs a paid session pair (see ticket 33).
"""

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

TOOL = ".claude/hooks/sessions.py"


def install(repo: Path) -> Path:
    repo = settings_merge.repo_folder(repo).resolve()
    dest = repo / TOOL
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "sessions.py", dest)
    shutil.copyfile(settings_merge.find_piece("index.trigram") / "trigram_index.py", dest.parent / "trigram_index.py")
    settings_merge.ignore(repo, [".claude/sessions.sqlite"], "index.sessions: the index is rebuilt, never committed")
    return dest


def talk(turns: int) -> list:
    """A made-up transcript: `turns` assistant messages, each preceded by a prompt and followed by a tool result."""
    out = []
    for n in range(1, turns + 1):
        out.append({"type": "user", "message": {"content": f"prompt {n}: please look at module{n:02}.py"}})
        out.append({"type": "assistant", "message": {"content": [
            {"type": "text", "text": f"reading module{n:02}.py now"},
            {"type": "tool_use", "name": "Read", "input": {"file_path": f"/w/module{n:02}.py"}}]}})
        out.append({"type": "user", "message": {"content": [{"type": "tool_result", "content": [
            {"type": "text", "text": f"def handler_{n:02}():\n    return 'unique-marker-{n:02}-zebra'\nSHARED = 1\nnote A of turn {n:02} mentions anchor{n:02} and other words\nnote B of turn {n:02} also talks about anchor{n:02} plainly"}]}]}})
    return out


def selftest() -> int:
    bad, repo = [], Path(tempfile.mkdtemp())
    tool = install(repo)
    install(repo)
    bad += [".claude/sessions.sqlite is not ignored exactly once"] * ((repo / ".gitignore").read_text(encoding="utf-8").count(".claude/sessions.sqlite\n") != 1)
    events = talk(40)
    events[2]["message"]["content"][0]["content"][0]["text"] += "\nquokka kazephyr"          # the decoy: a word's trigrams, apart
    events[5]["message"]["content"][0]["content"][0]["text"] += "\nquokkazephyr in turn 2"
    (repo / "t1.jsonl").write_text("\n".join(json.dumps(e) for e in events) + '\n{"type": "assist', encoding="utf-8")   # a cut last line
    cli = lambda *args: subprocess.run([sys.executable, "-S", "-B", str(tool), *args], cwd=repo, capture_output=True, encoding="utf-8")  # noqa: E731
    below = Path(tempfile.mkdtemp()).resolve() / "loadout" / "proj"        # a checkout a person keeps below a folder named loadout
    below.mkdir(parents=True)
    under = subprocess.run([sys.executable, "-S", "-B", str(install(below)), "find", "x", "--db", "none.sqlite"], cwd=below, capture_output=True, encoding="utf-8")
    bad += [f"installed below a folder named loadout, the tool ended {under.returncode}: {under.stderr[-160:]!r}"] * (under.returncode != 2 or "Traceback" in under.stderr)
    built = cli("build", "t1.jsonl")
    bad += ["build failed: " + built.stderr.strip()] * (built.returncode != 0)
    bad += [f"build counted the lines wrong: {built.stdout.strip()!r}"] * ("322 lines seen, " not in built.stdout)
    bad += ["SHARED, seen 40 times, was not kept once"] * ("x40: SHARED = 1" not in cli("find", "SHARED").stdout)
    got = cli("find", "unique-marker-17-zebra")
    bad += [f"a line of turn 17 was not named at turn 17: {got.stdout!r}"] * (not got.stdout.startswith("t1 turn 17 result x1: return 'unique-marker-17-zebra'") or got.returncode != 0)
    bad += ["the first prompt was not named at turn 0"] * ("t1 turn 0 prompt" not in cli("find", "prompt 1:").stdout)
    ran = cli("find", "quokkazephyr")
    bad += [f"the decoy or no line was printed: {ran.stdout!r}"] * (ran.stdout.count("\n") != 1 or "turn 2 " not in ran.stdout)
    bad += ["an absent string did not exit 1 with nothing"] * ((cli("find", "xylophagous9").returncode, cli("find", "xylophagous9").stdout) != (1, ""))
    bad += ["a missing index did not exit 2"] * (cli("find", "x", "--db", "none.sqlite").returncode != 2)
    both = cli("find", "return", "zebra", "-n", "3").stdout.splitlines()
    bad += ["-n 3 did not print the 3 earliest turns"] * (len(both) != 3 or "turn 1 " not in both[0])
    floor = cli("check", "t1.jsonl", "--gap", "30")
    bad += [f"the floor on the made-up talk was not 20 of 20: {floor.stdout!r}"] * ("20 of 20" not in floor.stdout or floor.returncode != 0)
    short = cli("check", "t1.jsonl", "--gap", "39")
    bad += ["a gap with under 20 usable lines passed"] * (short.returncode == 0)
    bad += ["find without -n did not stop at 10 lines"] * (len(cli("find", "zebra").stdout.splitlines()) != 10)
    deep = cli("build", "t1.jsonl", "--db", "new/deeper/s.sqlite")
    bad += ["build into a folder that does not exist yet failed"] * (deep.returncode != 0 or not (repo / "new/deeper/s.sqlite").is_file())
    home = subprocess.run([sys.executable, "-S", "-B", str(HERE / "sessions.py"), "find", "x", "--db", str(repo / "none.sqlite")],
                          capture_output=True, encoding="utf-8")       # run where it lives: trigram_index from index.trigram
    bad += [f"sessions.py run in GithubMaster did not start: {home.stderr[-120:]!r}"] * (home.returncode != 2)
    edges = [("w" * 36 + " ") * 4 + "x" * 12,          # 160 characters, the longest a floor line may be
             "alphabetic words in lines",                # 25 characters and four words: the least
             "cat sat mat hat bat rat fox",              # only three-letter words: they are the query
             ] + [f"ordinary candidate line number {n:02} for the floor" for n in range(17)]
    turns = [{"type": "assistant", "message": {"content": [{"type": "text", "text": text}]}} for text in edges]
    turns.append({"type": "assistant", "message": {"content": [{"type": "text", "text": "the last turn of this talk"}]}})
    (repo / "t2.jsonl").write_text("\n".join(json.dumps(e) for e in turns), encoding="utf-8")
    rim = cli("check", "t2.jsonl", "--gap", "1")      # the 20th line sits exactly --gap turns before the last
    bad += [f"lines at the floor's edges (160 and 25 characters, 4 words, 3-letter words, the gap) were not all asked and found: {rim.stdout.strip()!r}"] * (
        len(edges[0]) != 160 or len(edges[1]) != 25 or "20 of 20" not in rim.stdout or rim.returncode != 0)
    decoys = [("v" * 36 + " ") * 4 + "y" * 13,         # 161 characters: one too long
              "four short words here ok",               # 24 characters: one too short
              "threewordsonly lineofdecoys justthree"]  # 25 characters or more but three words
    turns = [{"type": "assistant", "message": {"content": [{"type": "text", "text": text}]}}
             for text in decoys + edges[3:] + ["the last turn of this talk"]]
    (repo / "t3.jsonl").write_text("\n".join(json.dumps(e) for e in turns), encoding="utf-8")
    out = cli("check", "t3.jsonl", "--gap", "1")      # 17 lines qualify; a decoy let in makes it 18
    bad += [f"a line just outside the floor (161 or 24 characters, 3 words) was asked: {out.stdout.strip()!r}"] * (
        [len(d) for d in decoys[:2]] != [161, 24] or len(decoys[2].split()) != 3 or len(decoys[2]) < 25
        or "17 of 17 lines" not in out.stdout or out.returncode != 1)
    import os
    (repo / "t4.jsonl").write_text(json.dumps({"type": "user", "message": {"content": "key AKIAIOSFODNN7EXAMPLE kept here"}}) + "\nnot json {\n[1]\n", encoding="utf-8")
    old = os.umask(0o022)
    try:
        cli("build", "t4.jsonl", "--db", "k/sessions.sqlite")
    finally:
        os.umask(old)
    mode = (repo / "k" / "sessions.sqlite").stat().st_mode & 0o077 if (repo / "k" / "sessions.sqlite").is_file() else 0
    bad += ["the index of transcript lines is readable by other users"] * (mode != 0 and os.name == "posix")
    fresh, person = Path(tempfile.mkdtemp()).resolve(), Path(tempfile.mkdtemp())      # a project with past sessions and no index
    past = person / ".claude" / "projects" / __import__("re").sub(r"[^A-Za-z0-9]", "-", str(fresh))
    past.mkdir(parents=True)
    tool2 = install(fresh)
    says = lambda sid, text: (past / f"{sid}.jsonl").write_text("".join(json.dumps(e) + "\n" for e in (  # noqa: E731
        {"type": "user", "message": {"content": "look at the exporter"}}, {"type": "assistant", "message": {"content": [{"type": "text", "text": text}]}})), encoding="utf-8")
    says("aaaaaaaa-1", "the exporter drops umlauts in latin-1"), says("bbbbbbbb-2", "the exporter drops umlauts, asked again")
    ask = lambda *words: subprocess.run([sys.executable, "-S", "-B", str(tool2), "find", *words], cwd=fresh, capture_output=True, encoding="utf-8",  # noqa: E731
                                        env={**{k: v for k, v in os.environ.items() if k not in ("CLAUDE_PROJECT_DIR", "CLAUDE_CONFIG_DIR")}, "HOME": str(person),
                                             "USERPROFILE": str(person), "CLAUDE_CODE_SESSION_ID": "bbbbbbbb-2"})
    got = ask("exporter", "umlauts")
    bad += [f"with no index, a past session's line was not found, or the running session's was: {got.stdout!r} {got.stderr!r}"] * (
        "aaaaaaaa turn 1 answer x1: the exporter drops umlauts in latin-1" not in got.stdout or "asked again" in got.stdout)
    bad += ["find wrote something"] * (fresh / ".claude" / "sessions.sqlite").exists()
    bad += [f"the words of the question itself were searched for: {ask('what', 'did', 'the', 'last', 'session', 'say', 'umlauts').stdout!r}"] * (
        "in latin-1" not in ask("what", "did", "the", "last", "session", "say", "umlauts").stdout)
    subprocess.run([sys.executable, "-S", "-B", str(tool2), "build", str(past / "aaaaaaaa-1.jsonl")], cwd=fresh, capture_output=True)
    says("cccccccc-3", "the importer keeps umlauts")
    os.utime(past / "cccccccc-3.jsonl", (__import__("time").time() + 5,) * 2)
    both = ask("umlauts").stdout
    bad += [f"a session newer than the index was not looked at: {both!r}"] * ("importer keeps" not in both or both.count("in latin-1") != 1)
    bad += ["a line with a key was not found (index too strict)"] * ("AKIAIOSFODNN7EXAMPLE" not in cli("find", "AKIAIOSFODNN7EXAMPLE", "--db", "k/sessions.sqlite").stdout)
    real = sorted(Path.home().glob(".claude/projects/*/*.jsonl"), key=lambda p: p.stat().st_size)
    note = "no real transcript on this machine"
    if real:
        ran = cli("check", str(real[-1]))
        note = "real transcript: " + ran.stdout.strip()
        asked = ran.stdout.split(" lines seen")[0].split(" of ")[-1]
        if ran.returncode != 0 and asked.isdigit() and int(asked) < 20:     # a young machine: too short to grade
            note = f"real transcript too short to grade ({asked} usable lines, 20 needed)"
        else:
            bad += [f"the floor failed on a real transcript: {ran.stdout.strip()!r} {ran.stderr[-100:]!r}"] * (ran.returncode != 0)
    bad += settings_merge.unmade_repo(Path(__file__))    # no repo, a flag or no folder: refused, nothing written
    for item in bad:
        print("  " + item)
    print("INDEX SESSIONS FAILED" if bad else f"INDEX SESSIONS OK (made-up talk of 40 turns, decoy dropped, 20 of 20; {note})")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    if len(sys.argv) > 2:
        raise SystemExit(__doc__)
    print(install(settings_merge.repo_arg(sys.argv[1:], __doc__)))
