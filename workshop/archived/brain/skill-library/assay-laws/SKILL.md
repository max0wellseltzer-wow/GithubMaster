---
name: assay-laws
description: Ask the repo's own history what has always been true of a file before you change it, and whether your change broke it. Use this whenever you are about to edit a record, chain, rules file, config or plan, before a commit, when reviewing a commit or pull request, when Max asks what changed or what broke, or when a record must be shown to be append-only. brain/assay reads every version of every file from git and learns each file's own laws.
---

# assay-laws

The tools are in `brain/assay/` (standard library, no model). The report is `brain/assay/ASSAY.md`; the proof is
`brain/assay/EVIDENCE.md`.

1. **Before editing a file**, read its laws: `python -I -B brain/assay/assay.py laws shared/bus.chain.jsonl`. Each line is
   something the file has done at every version (never lost a line, kept a key unique, always parsed, never lost a
   section) and for how many versions.
2. **Before committing**, check: `python -I -B brain/assay/assay.py check`. Exit 0 means nothing a changed file always
   did has stopped. Exit 1 lists each broken law in words, with what the file does now.
3. **A broken law is a question.** Either the change is a mistake, or it changes the rule on purpose. Say which in the
   commit message. Never edit `laws.json` to make `check` pass; the next `run` re-mines it from history.
4. **Reviewing a commit, branch or pull request**: `python -I -B brain/assay/shells.py ci BASE HEAD` learns the laws as
   of BASE alone and says what HEAD breaks (`--strict` exits 1; `--format sarif|junit|github|json` for machines).
5. **Is this record append-only?** `python -I -B brain/assay/shells.py attest` lists every record file, its versions,
   yes or NO, and each commit that changed earlier bytes.
6. **A data file's contract**: `python -I -B brain/assay/shells.py contract PATH` writes the columns, types and key the
   file has in fact kept, in the shape `skill-library/data-intake` enforces.
7. **Re-mine** after a day of commits: `python -I -B brain/assay/assay.py run` (a rerun only executes what changed).

Report only what the tool printed. A law is a fact about past versions, not proof the law matters, and Assay cannot
tell a decision from a loss: it says what changed and since which commit, and a person answers. An empty `laws`
answer means the file is young or of a kind Assay does not read, not that it has no rules.

Tests: `python -I -B brain/assay/test_assay.py` (prints `ASSAY TESTS PASS`); `python -I -B brain/assay/plants.py`
plants bugs and each must turn a selftest red.

Born from: the Primordial Soup (`brain/ideas/2026-11-01_primordial-soup/`), 2026-11-13, at Max's word: "make the most
useful tool out of primordial soup". No skill is its parent; its sources are the structures run ledger
(`brain/structures/runs.py`), the soup's `exapt.py` and `EMERGENT_2026-11-05.md`. The soup's judge was a model; this
one's judge is the repo's history.

Status: on this repo it found the 2026-11-03 emptying of `CLAUDE.md` unprompted and measured 58.5 hours until the
file was long again; of three public repos read, it found in two of them three data mistakes their maintainers later reverted
(`brain/assay/EVIDENCE.md`). Not yet shown to change a decision of Max's.
