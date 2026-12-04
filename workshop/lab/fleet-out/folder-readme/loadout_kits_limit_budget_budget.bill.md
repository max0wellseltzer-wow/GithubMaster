No README exists in `loadout/kits/limit/budget/budget.bill/`. Reading `README.md` there fails with "File does not exist", so below is a full README rather than a diff. I could not list the folder, so it only covers the three files I opened: `install.py`, `bill.py` and `prices.json`. **Any other files in the folder: NOT CHECKED.**

```markdown
# budget.bill

Works out what a finished Claude Code session cost, from its transcript. No model is called.
It reports:
- tokens by kind: read from cache, written to cache for 1 hour or 5 minutes, fresh input, output
- the request where the context grew most
- the requests where the cache broke
- how many bytes each hook put into the session
- dollars per model, from `prices.json`

It runs only when you ask. It wires no hook and costs nothing at session start (install.py:18).

A kit in the `limit` group (`loadout/kits/limit/`). It is the first piece of the `meters` stack.

## Files

| File | What it is for |
|---|---|
| `install.py` | Copies `bill.py` and `prices.json` into `<repo>/.claude/hooks/`. `--selftest` checks the reader against a planted session. Other pieces' selftests use its `planted()` session. |
| `bill.py` | The reader. It turns one or more transcripts (session or `stream-json`) into one bill. Standard library only. |
| `prices.json` | Anthropic's list prices in US dollars per million tokens, one row per model, with the cache-write multipliers, the source and the date read (2026-11-24). The prices are not fitted to bench rows. |

## Run it

    python <GithubMaster>/loadout/kits/limit/budget/budget.bill/install.py <repo>   # install; safe to run again
    python <GithubMaster>/loadout/kits/limit/budget/budget.bill/install.py --selftest

    python .claude/hooks/bill.py <transcript.jsonl> [more.jsonl ...] [--turns] [--usd-in X --usd-out Y] [--prices <file>]

- `--turns` adds one line per request.
- `--usd-in` and `--usd-out`, given together, price every request at one flat rate. Without them, each model is priced at its own row of `prices.json`.
- A request that appears in more than one of the transcripts you pass is counted once.
- Helper transcripts in the `subagents/` folder next to a transcript are included.
- A `/compact`'s own model call shows up in no request line. The reader works it out from the session's running total, unless that total was written before the last request; then the total is not used and the report says "running total not used".

Exit codes:
- `0`: everything was priced.
- `1`: some model had no row (unknown model, or fast mode); the total is marked INCOMPLETE.
- `2`: a transcript or the prices file is missing.

## What depends on it

- `loadout/stacks/meters.txt`: lists `kits/limit/budget/budget.bill`.
- `budget.cap`: its installer installs budget.bill first, and its hook reads the spend through `bill.py`.
- `cache.probe`: installs budget.bill, and its selftest reuses `planted(plain=True)`.
- If you change `planted()` or `bill.read()`, run those pieces' selftests too.
- Other stacks, presets and pieces that may name budget.bill (for example `budget.meter`): NOT CHECKED.
```

**Sources for each claim:**
- **Purpose, cost and install:** `install.py:1-24` and `install.py:53-55`.
- **Usage and flags:** `bill.py:4`, `bill.py:13-22` and `bill.py:283-306`.
- **Exit codes:** `bill.py:294-306`.
- **Shared requests counted once:** `bill.py:18`.
- **Helpers in `subagents/`:** `bill.py:164`.
- **The `/compact` call and the stale running total:** `bill.py:170-175` and `bill.py:256-258`.
- **Price table:** `prices.json:2-6`.
- **Not fitted:** `install.py:21-23`.
- **Selftest flag:** `install.py:237-240`.
- **First in `meters`:** `loadout/stacks/meters.txt:9`.
- **`budget.cap`:** `budget.cap/install.py:6`, `:51` and `:58`.
- **`cache.probe`:** `cache.probe/install.py:6`, `:41`, `:46` and `:58`.
- **`planted(plain=True)` exists for those two selftests:** `install.py:64-65`.

**Two outdated notes elsewhere** (not in this folder):
- `loadout/stacks/meters.txt:2-3` says the bill "prints no dollars unless prices are given". `bill.py` now prices from `prices.json` by default (`bill.py:290`, `:296-302`).
- `cache.probe/install.py:15-17` says budget.bill under-counts output on bench (stream-json) transcripts. `install.py:26-29` says that was fixed on 2026-11-24.
