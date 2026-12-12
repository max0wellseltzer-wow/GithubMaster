# Research applied, 2026-11-02

Max: "research info for the brain and info to be applied to the brain", then "You choose the mix". Mix: code quality 40%, trading-code correctness 25%, brain memory 20%, soup evolution 15%. Reports: `code-quality.md`, `trading-code.md`, `brain-memory.md`, `soup-evolution.md`. Their numbers mostly come from abstracts and search excerpts. Check a paper before a decision rests on it.

## Checked by the session that ran them
| Claim | Result |
|---|---|
| Duplicates are 68% of soup deaths | Confirmed: 324 of 478 in the ledger, all labelled by the old automated judges |
| AGENTS.md-style files mostly do not raise success and cost over 20% more (arXiv 2602.11988) | Confirmed in the abstract. It adds that instructions are followed and overviews did not help |
| Simple baselines match code evolution; search space matters most (arXiv 2602.16805) | Confirmed in the abstract. The 4 of 9 and 6 of 10 counts were not checked |
| Storing every run did worse than no memory, selective adding about +10 points (arXiv 2505.16067) | Not confirmed. The abstract supports error propagation and regulating memory quality, and gives neither figure |
| Two PBO implementations disagree (`trading-code.md` section 7) | True when `_cscv_pbo` is called directly, 0.086 at most in 6 seeds here. Not a live bug: `autopsy` only calls it when rows divide by the partitions. Otherwise it returns PBO as None, and that family gets no overfit flag and shows n/a |

## Run here on this project's data
- **Finder score against duplicates.** 150 duplicate deaths against 150 kept skills: AUC 0.78. Above score 48.4 it flags 42% of duplicates and 3% of kept. The labels are the old automated judges' and the index has grown since. Use: mark the candidate for the living judge. It never kills, because Max ruled judges cannot be automated.
- **Future-note test.** The last 60 notes against zlib dictionaries, median share of raw size: none 0.521, other-project text 0.487, the brain's past 0.427, the same past with words shuffled 0.443. Word shuffling loses little, so this is mostly vocabulary and not understanding. Parked as a health score, with no significance test run. It did find the least predicted notes, which may be worth a look: card-hunt-lessons, context-rent, applied, cost-truth.

## Applied
- Soup writers now see the nearest existing skills for each object and must do a different job (`living.py`).
- Candidates close to an existing skill are marked for the judge (`living.py`).
- `brain/hotspots.py`: commits times errata mentions per source file, the map for aiming checks and the soup.
- Soup objects now come from the top of that map.
- `topics.txt` gains the catalog's empty subjects.

## Waiting on Max (rule or cost)
1. Ablation replay: real tasks with the full brain, a pruned brain, a minimal brain and none. Everything else rests on whether the folder helps. Costs model runs.
2. Supersession ledger: valid-from and superseded-by on notes. A new writing rule.
3. Provenance tags and a canary test on auto-loaded files. A new writing rule.
4. Trim overview text from auto-loaded CLAUDE.md files, given 2602.11988. Those are rule files.
5. Code actions: changed-line mutation runs, Hypothesis properties on errata-bearing functions, typed record boundaries, two-thread append tests.
6. Trading checks: simulator against live executor differential, data-fault matrix on `tv_core/prices.py`, frozen vectors for duplicated statistics.
7. Draft D203 in `brain/ideas/2026-11-01_primordial-soup/feed_packs/2026-11-02_cloud/`, unfiled.

## Not adopted
- An automatic similarity gate that kills candidates: conflicts with Max's living-judge ruling.
- CrossHair, complexity gates and coverage targets: weak or no evidence per `code-quality.md`.
- Wholesale reorganizing of the brain: repeated rewriting erodes detail per `brain-memory.md` (abstract level). Additions and measured moves only.
