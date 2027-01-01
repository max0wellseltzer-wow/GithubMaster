# Assay protocol for any agent

Paste this into the instructions of any coding agent (AGENTS.md, CLAUDE.md, a Cursor rule, a system prompt). It
assumes `assay.py`, `native.py` and `shells.py` sit together somewhere in the repo and `assay.py run` has been run
once. Replace `ASSAY` with `python path/to/assay.py` and `SHELLS` with `python path/to/shells.py`.

```
This repository's files have laws learned from their own git history: things each file has done at every
version (never lost a line, kept an id unique, always parsed, never lost a section). They are in
.assay/laws.json and are read with the commands below.

- Before editing a data file, a log, a config or a rules file, run: ASSAY laws <path>
  Each line is something the file has always done, and for how many versions. Keep those true unless the
  task is to change them.
- Before committing, run: ASSAY check
  Exit 0: nothing a changed file always did has stopped. Exit 1: it lists each broken law in words.
- If a law broke, say so in the commit message and say whether the break is intended. Do not edit laws.json.
- To review a commit or branch: SHELLS ci <base> <head>      (--strict exits 1 when a law broke)
- laws, check and ci accept --json (ci: --format json) and print one JSON object.
- A law is a fact about past versions, not a rule someone wrote. An empty answer means the file is young
  or of a kind Assay does not read.
```

## Machine-readable shapes

`ASSAY laws PATH --json`
`{"path", "mined_at", "mined_on", "snapshots", "file_laws": [{"law", "held", "says"}], "laws": [{"id", "kind", "cmd", "paths", "edits", "answer"}]}`

`ASSAY check --json` (exit 1 when either list is non-empty)
`{"mined_at", "files_changed", "laws_checked", "file_laws_broken": [{"path", "law", "held", "says", "now"}], "broken": [{"id", "kind", "held", "cmd", "always", "now"}]}`

`SHELLS ci BASE HEAD --format json`
`{"base", "head", "files_changed", "files_with_laws", "breaks": [{"path", "law", "held", "now", "says"}]}`

`SHELLS attest --format json`
`{"repo", "head", "commits_read", "append_only", "changed", "records": [{"path", "versions", "append_only_at_every_version", "commits_that_changed_earlier_bytes", "lines_lost"}], "sha256"}`

## The laws by name

`never_loses_a_line`, `append_only`, `keeps_its_lines`, `keeps_its_keys`, `header_stable`, `keeps_its_headings`,
`every_line_parses`, `parses`, `rows_match_header`, `no_duplicate_rows`, `utf8`, `no_byte_order_mark`,
`no_conflict_markers`, and per column or key: `unique:NAME`, `ordered:NAME`, `never_negative:NAME`; and for two files kept as copies: `same_as:OTHER_PATH`.

## Your own probes (optional)

Any read-only one-liner can also be a probe for the second engine. One JSON object per line, then
`ASSAY run --source jsonl:FILE`:

```
{"id": "no-negative-balance", "cmd": "grep -c '\"balance\": -' data/accounts.jsonl"}
```

Allowed programs: grep, wc, awk, cut, sort, head, tail, uniq, tr, ls, cat, find, diff. Anything that can write a
file, start a program or reach the network is refused before it runs.
