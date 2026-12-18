"""Count how much of what tools give a session it was already given: a Bloom filter of the lines, no copy kept.

    python <GithubMaster>/loadout/kits/find/index/index.bloom/install.py <repo>
    python install.py --selftest

Copies seen_bloom.py to <repo>/.claude/hooks/ (its docstring is how it works) and adds it as a PostToolUse hook on
every tool, and on SessionStart (compact, clear) and PreCompact, which empty the filters because those take the lines
out of the context. `python .claude/hooks/seen_bloom.py report` prints, per session and helper, the lines and bytes
tools gave it and the share it had been given before. It never changes what a session reads: it answers card 40's
question ("has this exact content been in the context already?") as a count, so a piece that would act on repeats
(card 63, `trim.chunk`) can be judged by how much there is to save first.
Cost every session: nothing at start; one hook process after every tool call, about 38 ms (measured: 92 real calls
of this session replayed through the hook), no output and no tokens. State in the system temp folder: 8,666 bytes
for this session's 92 calls; about 52 KB at most for a context of 28,672 distinct lines.
Quality floor (card 40): the false "seen" rate, measured, under 1%. Kill test: over 1%. Ticket 19's experiment 06
measured theory to hold (0.339% at 12 bits a line); the filters are sized for 0.5% in all.
Seen on real data, 2026-11-24: every text file of /home/user/brain read in order as tool outputs, 28 contexts of
28,672 distinct lines each, every answer checked against an exact set: 2,391 false "seen" of 805,918 new lines,
0.297% (0.390% while the third filter fills, the worst stretch), and no line seen before was ever missed. This
session's own transcript (92 tool results, 2,240 lines): 15.2% of lines and 15.3% of bytes had been given before,
0 false "seen" of 1,900 new lines (too few to measure a rate). The selftest replays this repo's files the same way.
Safe to run again.
"""

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path[:0] = [str(G), str(HERE)]
import seen_bloom  # noqa: E402
import settings_merge  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/seen_bloom.py"'


def install(repo: Path) -> Path:
    repo = settings_merge.repo_folder(repo).resolve()
    dest = repo / ".claude" / "hooks" / "seen_bloom.py"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes((HERE / "seen_bloom.py").read_bytes())
    hook = [{"type": "command", "command": HOOK}]
    settings_merge.merge(repo, {"PostToolUse": [{"matcher": "*", "hooks": hook}],
                                "SessionStart": [{"matcher": "compact|clear", "hooks": hook}], "PreCompact": [{"hooks": hook}]})
    return dest


def selftest() -> int:
    bad, repo, home = [], Path(tempfile.mkdtemp()), Path(tempfile.mkdtemp())
    tool = install(repo)
    install(repo)
    hooks = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))["hooks"]
    bad += ["a hook is missing or written twice"] * (sorted(len(groups) for groups in hooks.values()) != [1, 1, 1])
    filters, exact, false_seen, missed, new = [], set(), 0, 0, 0
    # workshop/archived is left out (7.4k old files, 58% of the bytes): reading it made this selftest take 328 s on
    # Max's Windows PC and the commit gate pass its hour (2026-12-12); the live files are lines enough to measure on.
    # The walk never goes into an archived folder (a glob of all, then a filter, still listed its 7.8k files)
    files = []
    for top in sorted(G.parent.glob("[lw]*")):
        for folder, dirs, names in os.walk(top):
            dirs[:] = [d for d in dirs if d != "archived"]
            files += [Path(folder, n) for n in names if os.path.splitext(n)[1] in (".py", ".md", ".txt", ".json", ".toml")]
    for path in sorted(files):
        for line in seen_bloom.lines_of({"file": {"content": path.read_text(encoding="utf-8", errors="replace")}}):
            truth, said = line in exact, seen_bloom.seen(filters, line)
            exact.add(line)
            new += not truth
            false_seen += said and not truth
            missed += truth and not said
    bad += [f"only {new} distinct lines in this repo to measure on"] * (new < seen_bloom.FIRST * 2)
    bad += [f"false seen {false_seen} of {new} new lines, over 1%"] * (false_seen > new / 100)
    bad += [f"{missed} lines given before were not seen"] * missed
    event = lambda text, agent="": {"hook_event_name": "PostToolUse", "session_id": "s1", "agent_id": agent, "tool_response": {"stdout": text}}  # noqa: E731
    seen_bloom.record(event("first line of output\nsecond line of output"), home)
    kept = seen_bloom.record(event("second line of output\nshort\nthird line of output"), home)
    bad += [f"counts were {kept['lines']} lines, {kept['seen']} seen, not 4 and 1"] * ((kept["lines"], kept["seen"]) != (4, 1))
    bad += [f"bytes were {kept['bytes']}, {kept['seen_bytes']} seen, not 82 and 21"] * ((kept["bytes"], kept["seen_bytes"]) != (82, 21))
    edge = seen_bloom.record(event("8 chars!\n7 chars", "edge"), home)
    bad += [f"a line of LINE characters was not counted, or a shorter one was"] * (edge["lines"] != 1)
    bad += ["a helper was counted in the lead's filters"] * (seen_bloom.record(event("first line of output", "helper"), home)["seen"] != 0)
    seen_bloom.record({"hook_event_name": "SessionStart", "session_id": "s1", "source": "compact"}, home)
    kept = seen_bloom.record(event("first line of output"), home)
    bad += ["after a compaction a line was still taken as in the context, or the counts were lost"] * ((kept["seen"], kept["lines"]) != (1, 5))
    ran = subprocess.run([sys.executable, "-S", "-B", str(tool)], input="not json", capture_output=True, text=True)
    bad += ["the hook failed or printed on bad input"] * (ran.returncode != 0 or ran.stdout != "")
    bad += ["the report does not list the three contexts"] * (len(seen_bloom.report(home)) != 3)
    told = lambda text: json.dumps({**event(text), "session_id": "par"}).encode()  # noqa: E731
    env = {**os.environ, "TMPDIR": str(home), "TEMP": str(home), "TMP": str(home)}
    hook = lambda: subprocess.Popen([sys.executable, "-S", "-B", str(tool)], stdin=subprocess.PIPE, env=env)  # noqa: E731
    hook().communicate(told("\n".join(f"distinct line {i}" for i in range(60000))))
    runs = [hook() for _ in range(12)]                          # parallel tool calls: their hooks overlap
    for i, run in enumerate(runs):
        run.stdin.write(told(f"parallel call number {i}"))
        run.stdin.close()
    [run.wait() for run in runs]
    par = seen_bloom.load(home / "ghm-seen-bloom" / "par-lead")
    bad += [f"parallel hooks lost counts: {par['calls']} calls, {par['lines']} lines, not 13 and 60012"] * ((par["calls"], par["lines"]) != (13, 60012))
    for item in bad:
        print("  " + item)
    print("INDEX BLOOM FAILED" if bad else f"INDEX BLOOM OK (this repo's files: {false_seen} false seen of {new:,} new lines, "
          f"{false_seen / new:.3%}; none missed)")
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
    print("index.bloom installed")
