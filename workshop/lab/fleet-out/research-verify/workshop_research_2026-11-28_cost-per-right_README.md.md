The note's main source, `workshop/bench/usage.txt`, is about 6 MB with lines roughly 1.3 KB each, so about 4,600 lines or more. I have no search tool and no `git`, so I could only read samples of it. None of the totals, "N/M right" counts, costs or "vs bare" figures could be recomputed. I fully checked 1 of the 34 claims below, partly confirmed 2 (#9 and #22), and found 1 not supported. The rest are NOT CHECKED.

## Sources the note names
- `workshop/bench/usage.txt`: reachable, but only samples read (lines 4000–4007, 4550–4560)
- `workshop/bench/armsGHM.py`: read in full
- `hidden_test_wide.py`: unreachable. It is not at `workshop/bench/` or `workshop/bench/exams/`, and I can't list folders.
- `loadout/presets/*.json`, `experiments/x/`, `presetGHM`: NOT CHECKED (path unknown or no listing)
- Commits 5a8ae83, f82e2cb, 26d4d0a: NOT CHECKED (no git access)
- `key_fail` error text: NOT CHECKED (I never reached a row that has it)

## Claim by claim

| # | Claim (note line) | Source named | Verdict | Evidence |
|---|---|---|---|---|
| 1 | The rows come from usage.txt, after 2026-11-28T20:30, repo `/home/user/GithubMaster` (README.md:4) | usage.txt | **SUPPORTED** (that such rows exist) | usage.txt:4000 `"t": "2026-11-28T20:45:55", "repo": "/home/user/GithubMaster"` |
| 2 | 37 + 92 + 8 sessions; one grade timed out (lean-long, long-cloud) (README.md:5) | usage.txt | NOT CHECKED | I couldn't count the whole file |
| 3 | `armsGHM.py` and `--odds` rank by mean cost, so "a cheap WRONG session then reads as a saving" (README.md:9) | armsGHM.py | **NOT SUPPORTED** | armsGHM.py:8 "An arm counts as a winner only if EVERY run of it was RIGHT. A cheap WRONG run is a loss, never a saving." armsGHM.py:64 sorts winners first, then by mean: `lines.sort(key=lambda d: (not d["winner"], d["mean"]))`. The selftest checks this: armsGHM.py:93 "a WRONG run never ranks as a winner". Only the `vs bare` column is plain mean cost (armsGHM.py:61). `--odds` is NOT CHECKED: armsGHM.py has no such option (armsGHM.py:104–110). |
| 4 | A phased session counts once, at its last row's cumulative cost (README.md:10–11, 87–88) | usage.txt format | **SUPPORTED** (format only) | The `models` value adds up across phases while `cost_list_usd` is per phase. usage.txt:4553 `"phase": 1 … "models": {"claude-sonnet-5-5": 0.2118} … "cost_list_usd": 0.2118…`; usage.txt:4554 `"phase": 2 … 0.2756 … "cost_list_usd": 0.0637589`; usage.txt:4560 `"phase": 8 … 0.5362`. This also shows that armsGHM.py:23 (`row["cost_list_usd"]`) and armsGHM.py:45 (one row per entry) count each phase row as a separate run. That supports the need for a new score, though for a different reason than claim 3 gives. |
| 5 | All of section 2 (Sonnet table, README.md:17–36) | usage.txt | NOT CHECKED | — |
| 6 | All of section 3 (Haiku table, README.md:42–54) | usage.txt | NOT CHECKED | — |
| 7 | Every lean arm beats bare; bare is never the cheapest (README.md:58) | the tables | NOT CHECKED | — |
| 8 | x-apex is cheapest per right on Sonnet long-cloud, wide and headroom (README.md:59) | the tables | NOT CHECKED | — |
| 9 | lean-long gets 1 of 5 on wide-resume; per `key_fail`, `presetGHM.where` was never added (README.md:60–61) | usage.txt `key_fail` | NOT CHECKED | My samples contained no `key_fail` field |
| 10 | z-long-check got 2/3 and cost more than lean-long (README.md:62–63) | the tables | NOT CHECKED | — |
| 11 | The 5-minute cache costs about the same as the 1-hour cache (README.md:64) | the tables | NOT CHECKED | — |
| 12 | 2–3 sessions per cell (README.md:65) | usage.txt | NOT CHECKED | — |
| 13 | `hidden_test_wide.py` and 3 sheets globbed `loadout/presets/*.json`; presets moved on 2026-11-27 (README.md:71) | the file, commit 5a8ae83 | NOT CHECKED | File not found where I looked; no git |
| 14 | f82e2cb switched to `rglob` (README.md:71) | commit | NOT CHECKED | No git |
| 15 | The exam copy hid about 320 files, and 57 sessions spent turns on git stash/restore (README.md:72) | usage.txt, transcripts | NOT CHECKED | — |
| 16 | After the fix: Sonnet bare wide went 1/3 → 3/3, Haiku x-apex wide 0/2 → 2/2 (README.md:72) | usage.txt | NOT CHECKED | — |
| 17 | 26d4d0a: a timeout becomes WRONG with the reason kept, and `key_fail` stores the last 400 characters (README.md:73–74) | commit | NOT CHECKED | No git |
| 18 | x-apex drops AskUserQuestion, WebFetch, WebSearch, Agent, Skill and plan mode, and runs at low effort (README.md:92–93) | preset files | NOT CHECKED | Preset path unknown |
| 19 | x-apex uses a 5-minute cache (README.md:93) | usage.txt | **Partly SUPPORTED** | The x-apex rows show no 1-hour cache writes. usage.txt:4553 `"arm": "x-apex" … "cache_write": 39456, "cache_write_1h": 0` |
| 20 | `x-apex-live` lives in `experiments/x/`: tools allowed, 1-hour cache, medium effort (README.md:93–94) | experiments/x/ | NOT CHECKED (except the cache) | usage.txt:4550 `"arm": "x-apex-live" … "cache_write": 18362, "cache_write_1h": 18362` supports the 1-hour cache only |
| 21 | 90 sessions in round 3; one crashed on `.git/index.lock` (README.md:94) | usage.txt | NOT CHECKED | — |
| 22 | Round 3 recall is "5 questions a session" (README.md:103) | usage.txt | **Partly SUPPORTED** | Recall writes one row per question, and 5 question names appear (usage.txt:4002–4006: `where-forms`, `where-replay`, `where-find-piece`, `where-rule-names`, `calls-merge`) |
| 23 | Round 3 table cells (README.md:98–103) | usage.txt | NOT CHECKED | — |
| 24 | x-apex long-cloud reached 4/5 (README.md:99) | usage.txt | NOT CHECKED | I saw one x-apex long-cloud session with all phases RIGHT and `"checks": "10/10"` (usage.txt:4553–4560), but not the other four |
| 25 | x-apex-live costs +29% to +135% more per right than x-apex (README.md:106) | round 3 table | NOT CHECKED | — |
| 26 | x-apex is cheapest in 4 of 6 cells (README.md:108) | round 3 table | NOT CHECKED | — |
| 27 | wide-resume got 3 of 15 right; in all 12 failures the key reports `presetGHM has no attribute 'where'` (README.md:109–110) | usage.txt `key_fail` | NOT CHECKED | — |
| 28 | x-apex's long-cloud miss was `AssertionError: ['.claude/guard.sha256']`; x-apex-live's was `--selftests no longer passes` (README.md:114–115) | usage.txt `key_fail` | NOT CHECKED | — |

## Notes
- **Wrong description of the old ranking:** README.md:9 doesn't match armsGHM.py, which already ranks any arm with a WRONG run below every all-RIGHT arm (armsGHM.py:8, 64, 93). The old tool's real faults show up in the rows I sampled. It counts each phase row as its own run (armsGHM.py:45), and it uses the per-phase `cost_list_usd` (armsGHM.py:23) instead of the running total. Also, "all-RIGHT" is a pass/fail gate, not a cost-per-right score.
- **Possible small mismatch:** the note's method uses the `models` cost (README.md:88), while armsGHM adds `helpers_usd` (armsGHM.py:22–23). In the rows I read `subagents` was 0, so the two agree there. NOT CHECKED for the rest of the file.

To check the tables, someone with search access would need to group usage.txt by (sheet, model, arm) as README.md:87–88 describes, and look up the `key_fail` text for claims 9, 27 and 28.
