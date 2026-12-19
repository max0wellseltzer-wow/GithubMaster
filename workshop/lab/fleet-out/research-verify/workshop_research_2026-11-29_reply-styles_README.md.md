Most of the note's setup claims check out against the repo. The results table does not: its named source, `workshop/bench/usage.txt`, has no rows dated 2026-11-29. The row files the note points to as backup are gzip archives I could not open, so none of the table's figures could be checked. One claim is contradicted: the steps sheet says only two of its three prompts are answered with steps, not all three.

I could only read files. I could not run git, search inside files, list folders or open `.gz` files.

## Section 1–2: setup and method

| # | Claim (README line) | Source named | Verdict | Source text |
|---|---|---|---|---|
| 1 | The repo runs with caveman off everywhere (README.md:5) | commits b59a023c, 5b3b7d3b | **Commits NOT CHECKED** (no git). Caveman-off part **SUPPORTED** by the current settings file | `.claude/settings.json:397` `"caveman@caveman": false`; `:403` `"caveman@githubmaster": false`. But `:386` still sets `"CAVEMAN_DEFAULT_MODE": "ultracave"`, and `settings.json` sets no `outputStyle`, so "Concise" is not confirmed there. `settings.local.json` NOT CHECKED |
| 2 | Max's two quoted questions (README.md:9-10) | none (chat) | NOT CHECKED (no source) | — |
| 3 | The tool is `chain_exam.py`, with model sonnet (README.md:16) | chain_exam.py | **SUPPORTED** | `chain_exam.py:59` `ap.add_argument("--model", default="sonnet")` |
| 4 | 6 sessions per arm (README.md:16) | chain_exam.py | NOT SUPPORTED by the script itself. The run log that would show 6 is missing (see #13) | `chain_exam.py:58` `ap.add_argument("--runs", type=int, default=3)`. The default is 3, so 6 would need `--runs 6`, which nothing I read records |
| 5 | A session has 11 turns: 8 from the first two sheets plus 3 from the steps sheet (README.md:17-18) | the three sheets | **SUPPORTED** | `reader-exam-steps.toml:1-2` "three replies … beside reader-exam.toml's and reader-exam-2.toml's eight". `chain_exam.py:63` "(2026-11-29: add reader-exam-steps.toml)". `chain_exam.py:46` writes `"q": f"chain{len(turns)}"`. I did not open `reader-exam.toml` or `reader-exam-2.toml` to count the 8 |
| 6 | All 11 are Max's own prompts (README.md:17) | sheets | **Partly SUPPORTED** (steps sheet only) | `reader-exam-steps.toml:2` "Each prompt is Max's, word for word". The other two sheets: NOT CHECKED |
| 7 | All 3 steps-sheet prompts have the numbered steps as their right answer (README.md:18) | reader-exam-steps.toml | **NOT SUPPORTED** | `reader-exam-steps.toml:3` "The MUST of the first two is the steps themselves". The third prompt, `moved`, has must = "Max is right: the folders were moved into group folders, not renamed…" (`:50`), which is not steps. This also casts doubt on "steps … 18 per arm" (README.md:20) |
| 8 | Each reply is marked `must`, `p1`, `p2`, `plain` (README.md:19) | chain_exam.py | **SUPPORTED** | `chain_exam.py:44` `for m in ("must", "p1", "p2", "plain")` |
| 9 | Cost is the list price of the whole session (README.md:21) | chain_exam.py | **SUPPORTED** | `chain_exam.py:42-43` sums `"cost_list_usd"` over all turns |
| 10 | The exam hands each reply its facts (README.md:23) | chain_exam.py | **SUPPORTED** | `chain_exam.py:33` `f"Context (what this session already did and read):\n{q['context']}…"` |
| 11 | The exam has no tools (README.md:23) | — | NOT CHECKED | `rx.turn` lives in `reader_exam.py`, which I did not read |
| 12 | The script's docstring has the command (README.md:65) | chain_exam.py | **SUPPORTED** | `chain_exam.py:3` `python chain_exam.py --arms <dir with one repo per arm> --only … [--runs N] [--model M]` |
| 13 | The result rows are in `usage.txt` with q `chain11` and repos `arms-style2/3/4` (README.md:25) | workshop/bench/usage.txt | **NOT SUPPORTED** in the parts I read | The file has 7,521 rows in time order (line 1 is 2026-11-22, line 7420 is 2026-11-28). The last row, line 7521, is `"t": "2026-11-28T03:37:51"`, `"q": "long-cloud"`. No 2026-11-29 rows are at the end, where new rows get added. I could not search the middle of the 6 MB file, so a row placed out of order there is NOT CHECKED |

## Section 3: results table

| # | Claim | Source | Verdict |
|---|---|---|---|
| 14 | Every cost, must and steps figure in rows 1–11 (README.md:31-41) | usage.txt and `runs/*.jsonl.gz` | **NOT CHECKED.** The rows are not in `usage.txt` (#13), and I cannot open `.gz` files |
| 15 | style-max is the output style "Max" (README.md:33) | `loadout/kits/shrink/caveman/caveman.style` | The path exists but is a folder, so I could not read it. The copy in `styles/style-max.md:2` has `name: Max` and `:3` "Replaces Concise" (**SUPPORTED** by that copy) |
| 16 | cave-ghm is a plugin at `apps/caveman-plugin` (README.md:34) | apps/caveman-plugin | The path exists as a folder. What it contains is NOT CHECKED |
| 17 | cave-a is the Concise text plus compression rules (README.md:36) | styles/cave-a.md | **SUPPORTED**: `cave-a.md:8` "# Concise Style Active", `:18` "# Compression" |
| 18 | cave-b is cave-a plus "Payload only … cut again" (README.md:37) | styles/cave-b.md | **SUPPORTED**: `cave-b.md:19` "Payload only. Write the reply, then cut again: any sentence that can lose a word loses it." |
| 19 | cave-c is an answer line, then at most 3 lines (README.md:38) | styles/cave-c.md | **SUPPORTED**: `cave-c.md:19` "Line 1: the direct answer…"; `:20` "Then at most three short lines that the answer needs" |
| 20 | cave-d is a 120-word budget with steps exempt (README.md:39) | styles/cave-d.md | **SUPPORTED**: `cave-d.md:19` "Most replies: under 120 words."; `:20` "Exempt from the budget: numbered steps the user must follow" |
| 21 | cave-e is ultracave's rules ported into an output style (README.md:40) | styles/cave-e.md | Partly. The file is a rule list (`cave-e.md:18-26`). Whether those rules came from ultracave is NOT CHECKED, because I did not read the caveman plugin source |
| 22 | cave-f is good/bad example replies (README.md:41) | styles/cave-f.md | **SUPPORTED**: `cave-f.md:18` "# Examples", `:20` "Bad: …", `:21` "Good: …" |
| 23 | Round 3 ran about an hour after round 2 (README.md:43) | — | NOT CHECKED (no rows) |

## Section 4: conclusions

Items 1–4 (README.md:47-52) are drawn from the table. Since the table could not be checked (#14), all four are **NOT CHECKED**. The rule quoted in item 1, "slower is allowed, more usage is not", names no source: NOT CHECKED.

## Section 5: files

- `styles/*.md`: all seven exist (cave-a through cave-f and style-max). **SUPPORTED.**
- `runs/style-chain*.jsonl.gz`: NOT CHECKED (gzip archives).
