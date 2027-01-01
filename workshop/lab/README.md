# lab: test anything

The bench (`workshop/bench/`) proves GithubMaster's own pieces. The lab tests anything: a repo, a folder, a
GithubMaster stack on any repo, a Claude Code workspace, and whatever subject a new plug-in adds. Each line of a
trial file is done to a throwaway copy, and the lab writes a generated report next to the trial file
(`<name>.md`, never edited by hand).

```
python workshop/lab/labGHM.py workshop/lab/trials/stacks.txt      # or: ghm run lab <trials.txt>
python workshop/lab/labGHM.py --list                              # the plug-ins installed
python workshop/lab/labGHM.py --print <trials.txt>                # the report on screen, no file written
```

The run exits 0 when every line held, 1 when any line is open, and 2 when a trial file is not there. That makes
it usable as a gate in CI or in a hook.

## A trial line

```
subject | probe | want | note
stack:lean on https://github.com/pallets/markupsafe@3.0.2 | run: python {ghm}/loadout/doctorGHM.py . | exit 0; has ALIVE: 0 faults | lean holds on an outside repo
```

- **subject**: what is tested. Lines with the same subject share one copy, in file order, so a line can build
  on the one before it. If a subject can't be made, every line using it fails with the same reason, and the
  subject is not tried again.
- **probe**: what is done to it.
- **want**: judges separated by `;`. Every one of them must hold. `times N` runs the probe N times, and the
  line holds only if every want held on every run; the report says `held k of N`. That is how a flaky test shows.
- **note**: why the line exists.

A `|` inside a field is written `\|`, and a `;` inside a want is written `\;`.

Some lines can't be judged; each one is reported as an open line, and the lines after it still run. They are:

- a line with fewer than three fields
- a line with no want (it would prove nothing)
- `times` with nothing to judge
- an unknown or path-like plug-in name
- a bad regex or a limit that isn't a number
- a subject that can't be made

## Plug-ins

Each kind is one file. A new kind is one new file, with no change to the runner. Run `--list` to see them.

| folder | a file has | there now |
|---|---|---|
| `subjects/` | `make(spec, into) -> Path` | `repo` (any path or git URL, `@tag`, `@branch` or `@commit`; a plain folder is copied and made a git repo; cloned with no remote, so nothing can push; the original is never touched), `stack` (`stack:<name> on <repo spec>`: any repo with a GithubMaster stack applied by `applyGHM`), `claude` (a fresh workspace, bare or with a stack), `bench` (`bench:project alone`: the workspace the bench's own incidents replay builds) |
| `probes/` | `run(subject, text) -> dict` | `run` (shell command; sees exit, out, ms, bytes and files changed; `{ghm}` is GithubMaster's folder; `LAB_TIMEOUT` seconds, default 600), `claude` (one tool call by a real session through `benchGHM.replay`; spends tokens), `docs` (every command a committed .md names, checked by `docs.commands`; `docs: <git glob> [!<glob> to leave out]`), `failing` (a shell command run while a program it calls fails: `failing: git:fetch ; python tool.py` puts a stand-in for `git` first on PATH that fails `fetch` and hands every other call to the real git; sees what `run` sees and whether the failure was reached, want `is reached`; not on Windows), `task` (work done by a real session through `benchGHM.exam_ask`; sees cost, tokens, turns; spends tokens) |
| `judges/` | `judge(seen, arg) -> (ok, said)` | `exit N` / `exit not N`, `has <regex>`, `lacks <regex>`, `under <key> <limit>`, `changed none` / `changed <glob>`, `is <word>` |

## Trials here

| file | tests | needs |
|---|---|---|
| `trials/githubmaster.txt` | GithubMaster as a plain repo on a clean clone: checkup with hooks off and on, the card index from nothing, no model id in commit messages, the flaky `watch.rhythm` selftest run 20 times; eight planted failures (the `failing` probe, not on Windows): ship.py sync and push, preflight.py, already.py, pushcheckGHM.py, mergeGHM.py, cloud-setup.sh and install.sh must each say so when a git, gh, curl or uv call under them fails | graphify on PATH |
| `trials/markupsafe.txt` | a public repo unrelated to GithubMaster: its tests, its one promise, a clean tree after | github.com, pytest |
| `trials/stacks.txt` | every stack in `loadout/stacks/`, applied to that outside repo, then checked by GithubMaster's doctor | github.com |

`test_lab.py` covers every scenario above, each plug-in both ways, with no network and no tokens. Its
docstring lists them.

## The fleet

`fleetGHM.py` runs many small read-only agent jobs over this repo (skill audits, security review, missing tests,
dead code and more), then a panel of three judges over every answer. It runs only on a Console API key in
`CONSOLE_API_KEY` and stops at a dollar cap. Answers land in `workshop/lab/fleet-out/`; nothing in the repo is
edited. `test_fleet.py` covers the key, the cap, resuming and the report with a stand-in `claude`.

```
python workshop/lab/fleetGHM.py --list     # the jobs and their item counts; spends nothing
python workshop/lab/fleetGHM.py --go       # every job until the cap (default $115)
```

## The evolver

`evolverGHM.py` is the agent that evolves the context layers. Each cycle has six steps:

1. Code gathers GHM's own evidence: the retire report, the shelf, the parent's pieces and past verdicts.
2. A read-only Agent SDK session proposes one change to a parent preset: add, delete, swap, shift (load order) or mutate.
3. Code builds the change as a bench arm or a draft preset (`presets/experiments/drafts/evo-*.json`).
4. `seriesGHM --cap` tests the candidate against its parent. One that looks better sits a second, fresh round (`--confirm`, 5 runs an arm).
5. Code, never the agent, judges it in `workshop/lab/evolver-out/ledger.jsonl`. KEEP needs both rounds: as often right and at least 5% cheaper, or right more often at under 10% more cost. The other verdicts are NOT CONFIRMED, DROP and NOT ENOUGH.
6. A KEEP becomes a draft preset and the parent of the next cycle, so wins add up. A losing draft is deleted; its pieces stay in the ledger.

It bills only the Platform key, through `seriesGHM.paid_env`: never the plan, and never from a cloud session. `--cap` is
the total of all launches on this PC, at most $120: every session takes its share from one book
(`~/.githubmaster/evolver-money.jsonl`) before it starts and is held to it by `--max-budget-usd`. Set the same limit on
the key at platform.claude.com too: a second PC keeps a book of its own. `test_evolver.py` covers the money path with a
stand-in `claude`. It commits nothing. A KEEP is a draft to confirm on sonnet before anything moves to `presets/use/`.

```
python -B workshop/lab/evolverGHM.py --cap 120     # cycles until the cap (parent keel, headroom, haiku screening)
python -B workshop/lab/evolverGHM.py --show        # the ledger; spends nothing
```

## Found by the lab so far

- `fractal.py build` crashed with a traceback on a fresh clone, because `graphify-out/graph.json` is not
  committed. It now names `graphify update . --force` as the step to run first.
- The doctor called `fractal_helper.py` and `fractal_vault.py` "installed and nothing runs it". That made the
  `full`, `knowing`, `max` and `swarm` stacks NOT ALIVE on any repo, but both files are by-hand tools by their
  own docstrings. They are now on the doctor's by-hand list.

## The bench's incidents, run by the lab

`workshop/bench/incidents.txt` is read as a trial file as it is: no second copy. Each line
`want | where | tool | typed | what happened` becomes `bench:project alone` (or `repo:<where>`) `| claude: <tool> <typed> | is <want> |`
what happened. The report is `incidents-lab.md`, so it never overwrites `INCIDENTS.md` (the same file on Windows).
Each line is a real session: it spends tokens.

    ghm run lab workshop/bench/incidents.txt

## GithubMaster's tools on any repo, and stack against stack

- `trials/tools-on-any-repo.txt`: `docs:`, `mutate.flip` and `first_bad` (bisect.gallop) run on pallets/markupsafe. A
  line plants a breaking commit, and first_bad must name it. No tokens.
- `trials/contest.txt`: each stack gets the same task on the same repo, done by a real session (`task:`). Then a
  hidden test is run on what the session left. The test is in `hidden/`, outside every copy, so no session could
  read it. The report shows each stack's cost next to its pass or fail. This spends tokens: one session per stack.

## gentle: 16 models of one bet

`gentle/` holds 16 small working models of one bet: that thinking more gently and slowly, with the same budget
spent more gradually, might use less. Nine run offline in seconds; seven turn real dials on real sessions (effort,
a pause hook, a read cap, words, effort and stacks on two harder jobs, and a hook that rewrites the settings) and
spend tokens only when asked. `python -B workshop/lab/gentle/gentleGHM.py` prints the table; `gentle/README.md`
says how to play with it and what each bet came to; `trials/gentle.txt` keeps it true.
