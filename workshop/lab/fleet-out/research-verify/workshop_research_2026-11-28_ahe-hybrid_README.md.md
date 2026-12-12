The note's claims about its own files check out. The claims about AHE itself (the brain folder, the MIT licence, the arXiv number, the description of what AHE does) and the branch claim could not be checked, because the sources the note names for them aren't in this checkout.

**Sources I could not reach:**
- `brain/harnesses/agentic-harness-engineering/` does not exist here. I tried `README.md`, `LICENSE`, `LICENSE.md`, `evolve_prompt.md` and `evolve.py` in it, and all came back "File does not exist".
- `brain/harnesses/README.md` and `brain/README.md` also do not exist.
- I cannot fetch arXiv from here.
- I cannot run `git`, so I could not list branches.

## Claims

| # | Claim (README line) | Source named | Verdict | Evidence |
|---|---|---|---|---|
| 1 | Max asked to pick one of the harnesses, understand it fully, and cross it with GithubMaster (:3-4) | none (Max's request) | NOT CHECKED | No record of the request is cited. |
| 2 | Seven self-improving harnesses are saved in brain at `brain/harnesses/` (:3) | `brain/harnesses/` | NOT CHECKED (source unreachable) | `brain/harnesses/README.md` and `brain/README.md` do not exist. I can't list folders, so I couldn't count the harnesses. |
| 3 | AHE is at `brain/harnesses/agentic-harness-engineering` (:5) | that path | NOT CHECKED (source unreachable) | None of the 5 files I tried in that folder exist. |
| 4 | AHE is MIT-licensed (:5) | the AHE folder | NOT CHECKED (source unreachable) | `LICENSE` and `LICENSE.md` do not exist there. |
| 5 | AHE is arXiv 2604.25850 (:5) | arXiv | NOT CHECKED (source unreachable) | No web access. |
| 6 | AHE does to a coding agent's harness what GithubMaster's bench does to its pieces (:5-6) | AHE source | NOT CHECKED (source unreachable) | Only the note's own restatement exists, at `MAP.md:3`: "hold the model fixed and evolve the harness around it". |
| 7 | AHE adds a step GithubMaster lacked: every piece edit becomes a prediction the next run can prove wrong (:6-7) | AHE source, and the built tool | Partly checked | AHE's side: NOT CHECKED (source unreachable). GithubMaster's side is SUPPORTED by `evolveGHM.py:1`: "every edit to a piece is a bet written down before the bench runs, and the next bench run settles it." "Lacked" is the note's own judgement. `MAP.md:38` lists only prose and workspace-level equivalents before this tool. |
| 8 | Built on branch `claude/zen-turing-4eunjn`, off `main` (:9) | none | NOT CHECKED | `.git/HEAD:1` reads `ref: refs/heads/claude/amazing-thompson-2v328g`, so this checkout is on a different branch. `.git/refs/heads/claude/zen-turing-4eunjn` does not exist as a loose ref. I did not check `packed-refs`. Neither result shows whether the claim is true or false. |
| 9 | `MAP.md` holds every AHE idea, the GithubMaster idea it meets, and whether it was built, already here, or left for Max (:13) | `MAP.md` | SUPPORTED (format only) | `MAP.md:7-9`: "**built** = in `evolveGHM.py` now. **here** = GithubMaster already had it… **open** = mapped, not built; … it waits for Max". The tables at :15-82 have these columns. Whether the list really covers *every* AHE idea can't be checked without the AHE source. |
| 10 | `workshop/bench/evolveGHM.py` is the built part, with commands diff, bet, settle and show (:14) | `evolveGHM.py` | SUPPORTED | `evolveGHM.py:4-10` lists `diff`, `bet`, `settle` and `show`. Each is handled in `main` at :357, :360, :371 and :374. |
| 11 | `workshop/bench/changes.txt` records every bet and settlement, append-only (:15) | `changes.txt`, `evolveGHM.py` | SUPPORTED | `changes.txt:1`: "Every bet on a piece and its settlement, one JSON row each, appended by workshop/bench/evolveGHM.py. Never edited by hand." The code only ever opens the file to append: `evolveGHM.py:172` uses `path.open("a", ...)`. The file currently holds only that header line, so no bets have been recorded yet. |

A few smaller details are NOT CHECKED: the README's "Max asked", "understand it fully" and "until Max says otherwise" all depend on records that aren't cited.

To check claims 2–6, someone needs a checkout that includes the `brain/` folder, plus web access for the arXiv number.
