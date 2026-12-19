The note names no outside sources, so there was nothing to fetch. It is an index page. It makes claims about where the research came from and which files exist, and none of them points to a URL or citation. Below, each claim is checked against the repository instead.

## Claims in the note

| # | Claim (README line) | Source named | Verdict | Evidence |
|---|---|---|---|---|
| 1 | "Three read-only research agents, one cloud session" (README.md:3) | none | NOT CHECKED | Nothing I read records the agents or the session. The three report files do exist (rows 4–6). |
| 2 | Each file is "one agent's report, shortened, with its sources" (README.md:3) | none | PARTLY SUPPORTED | Reports 1–3 name sources, e.g. "docs at code.claude.com/docs/en/, read 2026-11-18" (1_claude-code-knobs.md:1) and "arXiv 2510.11967" (2_free-software.md:12). File 4 is not an agent's report. It is a table of findings and what was built from each (4_what-was-built-from-it.md:3). |
| 3 | The legend: `[V]` checked against a primary page, `[S]` snippet or secondary source, `[M]` from memory, UNVERIFIED (README.md:4-5) | none | SUPPORTED (the tags are used) | For example "**RAPTOR** [M]" (2_free-software.md:6), "**LazyGraphRAG** [S]" (2_free-software.md:8), "**A-MEM** [V]" (2_free-software.md:11). Whether the tags were applied correctly is NOT CHECKED. |
| 4 | `1_claude-code-knobs.md` covers every Claude Code setting, variable and hook that changes token use (README.md:9) | none | File exists, topic matches. "Every" is NOT CHECKED | "# Claude Code: what changes token use" (1_claude-code-knobs.md:1). I read only lines 1–15. |
| 5 | `2_free-software.md` covers free tools and published techniques, and what each measured (README.md:10) | none | File exists, topic matches | "# Free software and published techniques (2026-11-18)" (2_free-software.md:1). I read only lines 1–15. |
| 6 | `3_herdr-and-graphify.md` covers what herdr-core and graphify offer that we do not use yet (README.md:11) | none | File exists, topic matches | "# herdr-core and graphify: what is there to build on" (3_herdr-and-graphify.md:1) and "### Unused so far, and cheap" (3_herdr-and-graphify.md:15). I read only lines 1–15. |
| 7 | `4_what-was-built-from-it.md` says which finding became which piece, which were left, and why (README.md:12) | none | SUPPORTED | The table header "finding \| source \| became" (4_what-was-built-from-it.md:3) and "## Left, and why" (4_what-was-built-from-it.md:19). |
| 8 | `haiku-runs/` contains `run.py`, the script that made the runs (README.md:13) | none | SUPPORTED | The file exists. It runs `claude -p ... --model haiku` (haiku-runs/run.py:13) and writes `results.json` (haiku-runs/run.py:40). |
| 9 | `haiku-runs/` holds "the raw records of the 30 real haiku sessions" (README.md:13) | none | NOT SUPPORTED as far as I could check | `run.py` writes its records to `haiku-runs/results.json` (run.py:40), and reading that path returned "File does not exist". The number 30 fits the script: 3 tasks × 2 arms × reps (run.py:4-8, 37), so 30 sessions means `argv[1]=5`. I can't list folders, so the records may sit in some other file. |
| 10 | These runs are "behind the README's 'Measured with a model' table" (README.md:13) | none (which README is not said) | NOT CHECKED | I read the root README.md (all 382 lines) and it has no table by that name. I did not find which README holds it. |

## Notes on the research files
- The research files report sites they couldn't reach that day: "blog.jetbrains.com and aider.chat were blocked in that session" (2_free-software.md:3) and "herdr.dev was not reachable from that session" (3_herdr-and-graphify.md:3).
- I fetched none of the outside sources the research files cite (code.claude.com, arXiv, GitHub repos). They are not claims of this note, and I have no web access. NOT CHECKED.
