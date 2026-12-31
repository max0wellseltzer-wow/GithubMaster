"""Measure how much of each session's start was read from cache, and so which runs paid to write their start.

    python <GithubMaster>/loadout/kits/limit/cache/cache.probe/install.py <repo>
    python install.py --selftest

Installs budget.bill (the transcript reader) and copies cache_probe.py to <repo>/.claude/hooks/.
`python .claude/hooks/cache_probe.py <transcripts or folders>` prints request 1 of every transcript, oldest first:
what it read from cache and what it wrote; `--rows <usage.txt>` does the same for the bench's rows, by arm, and
checks each row's counts against its transcript. Why: the start (tools, system prompt, what hooks load) is re-sent
by every session, and a run whose start nobody cached in the last hour pays it at the write price (2x input for a
1-hour write, against 0.1x for a read; Anthropic, "Prompt caching"). Ticket 17 found an arm made to look dearer
by about $0.10 because its start was cold; this says which runs were cold.
Cost every session: nothing at start, no hook wired; it runs only when asked.
Quality floor (the card's): its numbers equal the row's own counts. On 3 real bench rows (`benchGHM.exam_ask`,
haiku, 2026-11-24) read, written and fresh input were equal, 3 of 3. Output is left out: the bench's stream-json
transcripts carry each message's output count at its start (4, 29 and 7 tokens where the rows say 486, 658 and 535),
so budget.bill run on a bench transcript under-counts output too.
Kill test: none, it is a measure.
Seen on real data, 2026-11-24, this machine (29 starts in its transcripts, 47.0% of their tokens read): the six
builder helpers of one lead, started within four seconds of each other, read 0 of their start and wrote 381,245
tokens between them (63,455 to 63,626 each); whether because none could read what another was still writing or
because each helper's start differs was not isolated. The lead read 58.0% of its own. Six one-turn headless
sessions, each in a new folder, read 84.3% each (29,225 tokens), so the folder does not split the cache. A bench
arm's first run in a new folder read 0.0% of 43,035 tokens and its next two 93.2%: the cold first run ticket 17 found. Not measured: what starting helpers a few seconds apart would save.
Request 1 is now budget.bill's own first request (bill.read gained "sides", a helper transcript's requests in
order, for a helper's own start); on this machine's 58 transcripts the old reader and this one agree exactly
(1,129,515 of 2,375,439 tokens read, 47.5%). A missing path is refused, a file named twice counts once, a damaged
usage line is no row (selftest). Safe to run again.
"""

import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

BILL = settings_merge.find_piece("budget.bill") / "install.py"


def install(repo: Path) -> Path:
    repo = Path(repo).resolve()
    settings_merge.piece(BILL).install(repo)
    dest = repo / ".claude" / "hooks" / "cache_probe.py"
    shutil.copyfile(HERE / "cache_probe.py", dest)
    settings_merge.place(settings_merge.LOADOUT / "kits", Path(repo), "hookkit.py")
    return dest


def selftest() -> int:
    import subprocess
    import tempfile
    bad, repo = [], Path(tempfile.mkdtemp())
    tool = install(repo)
    bad += ["bill.py is not beside it"] * (not (repo / ".claude" / "hooks" / "bill.py").is_file())
    planted = settings_merge.piece(BILL).planted(plain=True)          # budget.bill's planted session: request 1 reads nothing
    logs = repo / "logs" / "a" / "subagents"          # a helper whose path sorts before the session but starts after it
    logs.mkdir(parents=True)
    (repo / "logs" / "s.jsonl").write_text("\n".join(map(json.dumps, planted)) + "\n", encoding="utf-8")
    warm = {**planted[3], "isSidechain": True, "timestamp": "2026-11-24T10:00:00Z"}   # 10,000 read, 500 written, 10 fresh; later
    (logs / "a.jsonl").write_text("not json\n" + json.dumps(warm) + "\n", encoding="utf-8")

    def run(*args: str) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, "-S", "-B", str(tool), *args], capture_output=True, text=True)

    lines = run(str(repo / "logs")).stdout.splitlines()
    bad += [f"request 1 of the session is not first, at 0.0%: {lines[:1]}"] * (not lines or "  0.0% read" not in lines[0])
    bad += [f"the helper's own start is not 95.1%: {lines[1:2]}"] * (len(lines) < 2 or " 95.1% read" not in lines[1])
    bad += [f"the total is wrong: {lines[-1:]}"] * (lines[-1:] != ["2 starts: 10,000 of 20,520 tokens read from cache (48.7%)"])
    sized = run("--by-folder", str(repo / "logs")).stdout.splitlines()     # the helper under subagents/ left out
    bad += [f"--by-folder gave {sized}"] * (sized != ["logs: 1 sessions, start median 10,010 tokens (min 10,010, max 10,010), 0.0% read from cache"])
    twice = run(str(repo / "logs"), str(logs / "a.jsonl")).stdout.splitlines()
    bad += [f"a file named twice was counted twice: {twice[-1:]}"] * (twice[-1:] != lines[-1:])
    side = repo / "side.jsonl"                        # a helper's request inline, before the session's own request 1
    side.write_text("\n".join(map(json.dumps, [{**planted[3], "isSidechain": True, "message": {**planted[3]["message"], "id": "x"}},
                                               *planted])) + "\n", encoding="utf-8")
    sys.path.insert(0, str(repo / ".claude" / "hooks"))
    import bill
    import cache_probe
    bad += ["request 1 is not the bill's first request"] * (cache_probe.opening(side)[1] != bill.read(side)["turns"][0])
    sid = "Scratchpad directory: /tmp/x/{}/scratchpad"         # 2026-11-25: a per-session line in the env block
    a = {"tools": [{"name": "Bash"}], "system": [{"text": "You are Claude."}, {"text": "env " + sid.format("aaa") + " rest"}],
         "messages": [{"role": "user", "content": "hi"}]}
    b = json.loads(json.dumps(a).replace("aaa", "bbb"))
    out = cache_probe.drift(a, b)
    bad += [f"drift did not name the session line: {out[:1]}"] * (not out[0].startswith("first difference: system[1] at character 33"))
    bad += ["drift found a difference in equal requests"] * (cache_probe.drift(a, a) != ["the two requests are the same in every cached part"])
    for args in (["/no/such.jsonl"], ["--rows", "/no/such.txt"]):
        gone = run(*args)
        bad += [f"a missing path gave {gone.returncode} and {gone.stderr[-80:]!r}"] * (
            gone.returncode != 1 or "Traceback" in gone.stderr or "not found" not in gone.stderr)
    row = {"arm": "p", "q": "x", "transcript": str(repo / "logs" / "s.jsonl"), "cache_read": 83500, "cache_write": 105500, "in": 70}
    usage = repo / "usage.txt"
    usage.write_text(json.dumps(row) + "\n\n[1]\n{cut" + "\n" + json.dumps({"arm": "p", "q": "gone", "transcript": "/no/such.jsonl"})
                     + "\n", encoding="utf-8")            # a blank line, a non-object and a damaged one are no rows
    done = run("--rows", str(usage))
    bad += [f"a row equal to its transcript did not pass: {done.stdout!r}"] * (done.returncode != 0 or "equals the row's" not in done.stdout)
    bad += ["the share by arm is missing"] * ("arm p: 1 rows, request 1 read 0.0%" not in done.stdout)
    (repo / "log.d").mkdir()                                # the bench's log since 2026-12-18: a folder, one file a row
    (repo / "log.d" / "1.txt").write_text(json.dumps(row) + "\n", encoding="utf-8")
    bad += [f"the log as a folder was not read by {name}" for name in ("log.txt", "log.d") if "equals the row's" not in run("--rows", str(repo / name)).stdout]
    usage.write_text(json.dumps({**row, "cache_write": 105400}) + "\n", encoding="utf-8")
    done = run("--rows", str(usage))
    bad += [f"a row 100 tokens off its transcript passed: {done.stdout!r}"] * (done.returncode != 1 or "'cache_write': (105500, 105400)" not in done.stdout)
    probe = settings_merge.piece(tool)
    bad += ["a request with nothing in it was not read as empty"] * (probe.flat({"tools": None, "system": None, "messages": None}) != []
                                                                       or probe.flat({"messages": [{"role": "user", "content": None}]}) != [])
    for item in bad:
        print("  " + item)
    print("CACHE PROBE FAILED" if bad else "CACHE PROBE OK (request 1 of a session and of a helper; a row checked against its transcript)")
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
    print("cache.probe installed")
