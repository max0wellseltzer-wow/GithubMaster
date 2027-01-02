# CONTRACT: the Deck commands every session is told about

Nine repos' `CLAUDE.md` files carry a Deck block (optional since Max, 2026-12-17, deck PR 127; before that "every
session works through it", 2026-12-07), and cloud sessions get no Deck hooks, so those few commands are the whole of
Deck a cloud session sees. When one of them is renamed, retired or changes its first line, every repo's sessions break
at once. This page pins them.
It was taken from GithubMaster, whose `CONTRACT.md` and `surfaceGHM.py` pin the outside of `ghm` the same way, and
whose constitution checks that each promise names the code that holds it.

Proof: `tests/test_contract.py` in CI, and `deck contract` on any machine (its Deck checkout may lag the repo; it also
says whether the repos next to Deck carry one version of the Deck block). Both use `deck/fix/contract.py`, which runs every row below, in order, in one throwaway `DECK_HOME` with the live link
off, against a small fixture folder (`{dir}`, holding `mod.py` with `def alpha` and `def beta`), and checks:

1. each case exits 0 and its output matches the row's pattern (a Python regular expression, searched);
2. each holder file exists and defines the name;
3. every `deck ...` command written in the Deck block of a `CLAUDE.md` (Deck's own, and each sibling repo's that is
   checked out next to Deck) is a row here, matched by its first word, or first two for `x` and `lace`.

Inside may be rewritten freely; while this holds, nothing a session types from its `CLAUDE.md` broke.
Changing a row on purpose: change the code, change the row, run the test.

| Sessions type | Case | Output holds | Held by |
|---|---|---|---|
| `deck note KEY TEXT` | `note contract-key the contract holds` | `note contract-key saved` | `deck/commands/note.py` `run` |
| `deck recall WORDS` | `recall contract holds` | `note contract-key: the contract holds` | `deck/commands/recall.py` `run` |
| `deck log TEXT` | `log contract row ran` | `^logged` | `deck/commands/log.py` `run` |
| `deck handoff "Done: ... Left: ... Watch: ..."` | `handoff Done: contract Left: nothing Watch: rows` | `handoff saved` | `deck/commands/handoff.py` `run` |
| `deck brief` | `brief` | `^DECK rev \d+ \| focus: ` | `deck/commands/brief.py` `run` |
| `deck x find WORDS [--in DIR]` | `x find alpha --in {dir}` | `mod\.py:1: def alpha` | `deck/remember/blocks.py` `find` |
| `deck x outline FILE` | `x outline {dir}/mod.py` | `L5 def beta` | `deck/remember/blocks.py` `outline` |
| `deck x show FILE NAME` | `x show {dir}/mod.py beta` | `return alpha\(\)` | `deck/remember/blocks.py` `show` |
| `deck x map DIR` | `x map {dir}` | `mod\.py\s+6 lines` | `deck/remember/blocks.py` `map_` |
| `deck lace uptake --days N` | `lace uptake --days 1` | `^uptake, last 1 days: ` | `deck/lace/uptake.py` `cli` |
| `deck lace census` | `lace census` | `^census: ` | `deck/lace/census.py` `cli` |
