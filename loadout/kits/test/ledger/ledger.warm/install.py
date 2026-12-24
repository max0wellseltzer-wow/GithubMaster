"""Did every arm start equally warm? Flags a bench row whose first request paid a cold prompt cache.

    python <GithubMaster>/loadout/kits/test/ledger/ledger.warm/install.py <repo>
    python install.py --selftest

Installs ledger.record and cache.probe (with budget.bill; it reads with them) and copies warm.py to <repo>/.claude/hooks/.
`python .claude/hooks/warm.py <usage.txt>` reads request 1 of every row from the transcript the row names
(budget.bill's reader), groups rows into rounds by ledger.record's task key, and marks COLD an arm that read
nothing from the cache while it wrote, with the most that start overstated it in input-price units. Why: arms
are compared on dollars, and an arm that happens to run first, or with a start of its own, pays the cache write
the others read (ticket 17: race-denytools, 0 read and 18,587 written, overstated by about $0.10).
Cost every session: nothing at start, no hook wired; it runs only when asked.
Quality floor (the card's): flags the known cold row. Kill test: it flags nothing on the known cold row.
Not met here, said plainly: the known row (2026-11-24T07:26:37 race-denytools) names a transcript under the
cloud machine's /tmp that no longer exists, as do all 46 transcripts named in usage.txt; warm.py reports
those rows "not measured" and never "warm" (the selftest holds that). Seen on real data instead, 2026-11-24,
three real haiku sessions through the bench's own exam_ask in an empty folder, one after another: the first
read 0 and wrote 43,035 at request 1 and is flagged COLD (at most 81,766 input units); the next two read
40,110 and are warm. The first cost $0.00988 by its own row, the second $0.00229 for the same answer.
Also seen: a `permissions.deny` of NotebookEdit given by --settings did not change the cached start (that arm
read the same 40,110), so it is not a tool list of its own. On ticket 17's stated numbers the bound is
18,587 x 1.9 = 35,315 input units. The bench does not record request 1 in its row (a change to exam_ask, not
made here: outside this piece), so a row is judged only while its transcript is on the machine.
Request 1 comes from cache.probe's reader (one reader for both pieces). A usage row with no 't', or a line cut
short, is skipped by ledger.record's usage_rows, not a KeyError (selftest).
Measured: not measured on the bench (it changes no session). Safe to run again.
"""

import json
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

NEEDS = (HERE.parent / "ledger.record" / "install.py", settings_merge.find_piece("cache.probe") / "install.py")   # it brings budget.bill
KNOWN = "2026-11-24T07:26:37 race-denytools"      # ticket 17's cold row


def install(repo: Path) -> Path:
    repo = settings_merge.repo_folder(Path(repo).resolve())
    for other in NEEDS:
        settings_merge.piece(other).install(repo)
    dest = repo / ".claude" / "hooks" / "warm.py"
    shutil.copyfile(HERE / "warm.py", dest)
    return dest


def selftest() -> int:
    import tempfile
    bad, repo = [], Path(tempfile.mkdtemp())
    tool = install(repo)
    install(repo)

    def request(n: int, read: int, wrote: int) -> str:     # one stream-json event, as `claude -p` writes it
        return json.dumps({"type": "assistant", "message": {"id": f"m{n}", "usage": {
            "cache_read_input_tokens": read, "cache_creation_input_tokens": wrote, "input_tokens": 2, "output_tokens": 9}}})

    talk = {"cold": [request(1, 0, 1000), request(2, 1000, 50)], "warm": [request(1, 900, 100), request(2, 1000, 50)]}
    rows = []
    for arm, events in talk.items():
        (repo / f"{arm}.jsonl").write_text("\n".join(events), encoding="utf-8")
        rows.append({"t": "2026-01-01T00:00:0" + str(len(rows)), "arm": arm, "model": "m", "sheet": "s.toml abc", "q": "q",
                     "verdict": "RIGHT", "cost_list_usd": 0.1, "transcript": str(repo / f"{arm}.jsonl")})
    rows.append({**rows[1], "t": "2026-01-01T00:00:09", "arm": "gone", "transcript": str(repo / "gone.jsonl")})
    timeless = {k: v for k, v in rows[0].items() if k != "t"}         # a row with no 't' and a cut line: no rows
    (repo / "usage.txt").write_text("".join(json.dumps(r) + "\n" for r in [*rows, timeless]) + '{"t": "cut', encoding="utf-8")
    done = subprocess.run([sys.executable, "-S", "-B", str(tool), "usage.txt", "--usd-in", "3"], cwd=repo,
                          capture_output=True, text=True)
    bad += ["the cold arm was not flagged, with 1,900 units and $0.006"] * (
        "cold: request 1 read 0, wrote 1,000; COLD, overstated by at most 1,900 input units ($0.006)" not in done.stdout)
    bad += ["the warm arm was not called warm"] * ("warm: request 1 read 900, wrote 100; warm" not in done.stdout)
    bad += ["a missing transcript was not counted as not measured"] * ("1 of 3 rows not measured" not in done.stdout)
    bad += [f"a cold arm did not exit 1: {done.stderr[-120:]!r}"] * (done.returncode != 1 or "Traceback" in done.stderr)
    bad += ["a row with no time was counted"] * (done.stdout.count("cold: request 1") != 1)
    bad += ["the round's header [sheet@code:question@machine|model] is missing"] * ("[s.toml@abc:q@" not in done.stdout.splitlines()[0] or "|m]" not in done.stdout.splitlines()[0])
    bad += ["dollars were shown without --usd-in"] * (subprocess.run([sys.executable, "-S", "-B", str(tool), "usage.txt"], cwd=repo, capture_output=True,
                                                                         text=True).stdout.count("$") != 0)
    (repo / "zero.jsonl").write_text(request(1, 0, 0) + "\n", encoding="utf-8")
    (repo / "usage2.txt").write_text(json.dumps({**rows[0], "arm": "zero", "transcript": str(repo / "zero.jsonl")}) + "\n", encoding="utf-8")
    zero = subprocess.run([sys.executable, "-S", "-B", str(tool), "usage2.txt"], cwd=repo, capture_output=True, text=True)
    bad += [f"a request that read and wrote nothing was called cold: {zero.stdout!r}"] * (zero.returncode != 0 or "zero: request 1 read 0, wrote 0; warm" not in zero.stdout
                                                                                       or "0 arm(s) paid a cold start" not in zero.stdout)
    absent = subprocess.run([sys.executable, "-S", "-B", str(tool), "nope.txt"], cwd=repo, capture_output=True, text=True)
    bad += [f"a usage file that is not there: exit {absent.returncode}"] * (absent.returncode != 1 or "REFUSED: no usage file at nope.txt" not in absent.stderr + absent.stdout)
    real = G.parent / "workshop" / "bench" / "usage.d" / "00000000_legacy.txt"     # the bench log's rows before the split
    if real.is_file():                  # in GithubMaster: the known cold row is never passed as warm
        said = subprocess.run([sys.executable, "-S", "-B", str(tool), str(real)], capture_output=True, text=True).stdout
        bad += [f"the known cold row {KNOWN} was passed as warm"] * any(
            line.strip().startswith(KNOWN) and line.endswith("; warm") for line in said.splitlines())
    for item in bad:
        print("  " + item)
    print("LEDGER WARM FAILED" if bad else "LEDGER WARM OK (a cold start flagged with its bound, a warm one passed, a lost transcript not measured)")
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
    print("ledger.warm installed")
