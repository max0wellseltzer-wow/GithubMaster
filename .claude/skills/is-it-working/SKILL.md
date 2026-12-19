---
name: is-it-working
description: Prove whether GithubMaster, the project it serves, or ANY thing is working, against a definition of "working" the owner gives and confirms BEFORE any check runs. Use when asked "is X working", "does it work", "check everything works", before cleaning out "junk", or before calling a fix done.
---

# is-it-working: definition first, then proof

The order is the rule. `working.py run` refuses (exit 2) until a definition is confirmed, and again whenever the
definition was edited after confirming. Nobody fits "working" to the result afterwards.

## The flow (do every step, in order)

1. **Name the thing.** One line: what is checked (a repo, a feature, a piece, a preset, a service).
2. **Find or start its definition.**
   - Saved ones: `workshop/bench/working/*.toml` (GithubMaster's own: `githubmaster.toml`).
   - None yet: `python -B .claude/skills/is-it-working/working.py new workshop/bench/working/<name>.toml --name <name> --target "<thing>"`
3. **Get the definition of working from the owner. Mandatory. Do not guess it.**
   - Ask with AskUserQuestion: "What must be true for <thing> to count as working?" Offer 2-4 concrete options
     drawn from what the thing is for, plus their own words.
   - Turn each answer into a claim: `says` (in their words), `run` (a command that could FAIL), `pass`
     (`exit N` / `prints: X` / `not prints: X`), `must` (true decides the verdict, false only reports).
   - Pick commands from the bench where they fit (menu below). A claim with no command that can fail is not a claim.
4. **Lint:** `python -B .claude/skills/is-it-working/working.py lint <file>`: must print `TESTABLE`.
5. **Show the owner the claims and get a yes.** Then lock it, with their words:
   `python -B .claude/skills/is-it-working/working.py confirm <file> --by "Max" --words "<what they said>"`
6. **Run:** `python -B .claude/skills/is-it-working/working.py run <file>` → `WORKING` (exit 0) or
   `NOT WORKING: <claims>` (exit 1). Each run appends a receipt to `<file>.receipts.jsonl`.
7. **Report** in plain words: the verdict, each failing claim with its last lines, and what would fix it.
   NOT WORKING is a finding, not a failure of the flow. Never edit the definition to turn it green.
8. **Save:** commit the `.toml`, its `.confirmed.json` and its receipts, so the next session reruns the same proof.

## Bench menu (GithubMaster's proofs, ready to be claims)

| Proves | Command | Pass rule |
|---|---|---|
| gate + checkup + surface + speed | `python -B workshop/bench/verifyGHM.py` | `exit 0 and prints: VERIFY OK` |
| repo parts and whole | `python -B workshop/bench/checkupGHM.py` | `prints: checks, 0 faults` |
| every piece's own selftest | `python -B workshop/bench/benchGHM.py --selftests` | `exit 0` |
| `ghm` keeps its promises | `python -B workshop/bench/surfaceGHM.py` | `prints: SURFACE HOLDS` |
| which pieces save / cost / hurt | `python -B workshop/bench/creditGHM.py` | report only (`must = false`, `exit 0`) |
| a preset beats bare | `python -B workshop/bench/benchGHM.py --odds` | report only |
| a piece's hooks fire in a real session | `python -B workshop/bench/trialGHM.py --probe --model haiku` | costs tokens: ask first |

For anything outside GithubMaster: its own tests, a build, a `curl` of its health page, a script that checks
an output file. Anything that exits non-zero or prints a known word when it is broken.

## Never
- Run claims before step 5.
- Use a claim nobody can fail (`echo ok`, `true`).
- Spend tokens (live sessions, `--exam`, `--incidents`) without asking the owner first.
