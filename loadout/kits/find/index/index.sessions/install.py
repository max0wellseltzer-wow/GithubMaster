"""Where did a past session see that line? A trigram index over kept transcripts, found exactly (ticket 19, card 39).

    python <GithubMaster>/loadout/kits/find/index/index.sessions/install.py <repo>
    python install.py --selftest

Copies sessions.py (and trigram_index.py, whose trigram it reuses) to <repo>/.claude/hooks/ and adds the index file
.claude/sessions.sqlite to .gitignore. Only adds; safe to run again. Its docstring says how it works and what it
prints. A session names a line it saw 30 turns ago and gets back the turn it entered, not a re-read of the file.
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
    repo = Path(repo).resolve()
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
    for item in bad:
        print("  " + item)
    print("INDEX SESSIONS FAILED" if bad else f"INDEX SESSIONS OK (made-up talk of 40 turns, decoy dropped, 20 of 20; {note})")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    print(install(Path(sys.argv[1])))
