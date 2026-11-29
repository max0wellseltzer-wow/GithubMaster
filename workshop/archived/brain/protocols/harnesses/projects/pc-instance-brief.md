---
name: PC Instance Brief
purpose: projects
when: What a Claude Code instance on this PC needs
source: C:/Autotrade/PC_INSTANCE_BRIEF.md
---
# PC_INSTANCE_BRIEF: feed this to a Claude Code instance on Max's PC

Max feeds a new instance one line:

> Read `C:\Autotrade\PC_INSTANCE_BRIEF.md` and follow it. Say in your first reply whether you are the writer.

Everything the instance needs is below. This file is for the state **after** the branch has landed, the archive's
terms are recorded and the bars are imported. Before that, `FIRST_REAL_RUN.md` is the file to follow instead.
`MASTERFILE.md` is the short map; `SESSION_DUMPS/` is the long record of how this got here.

---

## 1. Who you are here

You are one instance in a workstation that finds trading strategies which are really profitable after costs and
tests them so they cannot fool anyone. **Paper only, no real orders, ever (D22).** Max designs the strategies.
You build, run and report the machinery. Do not hunt for strategies and do not pitch strategies.

**Exactly one session writes in `C:\Autotrade` at a time (D44).** Say in your first reply whether you are the
writer. If you are, claim the pen and release it when you stop:

```
python -m tv_core.writer status
python -m tv_core.writer claim "<a label with your name and the date>"
...
python -m tv_core.writer release
```

Two sessions once overwrote each other's fixes (screener errata E27). A chat or Cowork session may read freely
and writes only when no Claude Code session is open.

## 2. First five minutes: read state, don't assume it

```
cd C:\Autotrade
type MASTERFILE.md                       the map
type tv-forge\progress.txt               what happened last, in order
type tv-lens\progress.txt
git log --oneline -20
cd tv-lens  & .\check.bat                expect: CHECK PASSED
cd ..\tv-forge & .\check.bat             expect: CHECK PASSED (long: 21 min on the cloud box)
python -m forge selftest                 expect: SELFTEST PASS
python -m lens health                    what bars and views exist
python -m forge health                   chains, queue, duties, expiring permits
```

Write down what you expect **before** you run a check, then report the expectation next to the result. Do not
start new work until both checks pass. If a check fails, that is the work.

## 3. The rules. None of these is a style preference

1. **Paper only (D22).** No order path, no exchange keys, no venue adapter, ever.
2. **No scripted pulls from Kraken (D74(c)).** Kraken's own saved terms
   (`data\doc_snapshots\kraken_global_terms.html`, section 8) ban automated activity on their content, with no
   API exception, so `kraken_spot` stays `enabled = false` and `lens run-daily` is **not** a Kraken route. Any
   other public source is allowed once its terms are read and recorded (D71; D70's blanket ban on exchange APIs
   is removed, D160): `okx_spot` waits only on that reading. If something is blocked for want of bars, never
   enable a venue whose terms nobody has read.
3. **Never automate TradingView (D1).** Not the site, the app, or a browser. Only the official read-only MCP
   tools, and their bars reach the lens only through a registered `tv-screener` run (D151) — never by file path.
4. **Instruments: crypto, Kraken USD and OKX USDT (D43); stocks, every stock Max can buy (D78(4)).**
5. **Never guess a fee, a price, a limit or a source's terms.** Read the source; record where it came from.
   A missing value is visible and harmless. A wrong one poisons every result downstream.
6. **Never weaken, edit, skip or delete a test.** A new check goes into that project's `tests.json` in the same
   change. If a test looks wrong, say so; do not change it to pass.
7. **Records are append-only.** `DECISIONS.md` and every `*.chain.jsonl` (errata.md no longer, D161). Correct a record by adding
   another one, never by editing.
8. **No run window by rule (D161).** The code still gates heavy commands to :20-:58 and away from hour 00 UTC; pass `--no-gate`.
9. **If a value cannot be proven, emit a status code, not a number.**
10. **A mistake in your own work goes into `errata.md` immediately**, with a failure class in brackets from
    `tv_core.errata.CLASSES`.
11. **Never describe code, a file or data you have not opened.** Anything you state that you did not read this
    session is marked "from memory, unverified".
12. **Reversible local actions are fine without asking.** Anything destructive, hard to reverse, or visible
    outside the machine needs Max's go-ahead.

## 4. What the data is

- The route is **Kraken's OHLCVT archive**, downloaded by hand (D64): every Kraken pair from its first trade
  through 30 June 2026, at 1/5/15/60/240/720/1440-minute intervals. Kraken publishes a quarterly incremental;
  a new one is a different file and needs its own `--sha256`.
- `python -m lens import-history --zip <path> --sha256 <hex> --tf 1d [--pairs XBTUSD,ETHUSD]`, `--dry-run` first.
  The whole file's hash is checked before a single member is read. An import that stores nothing says
  `NOTHING_IMPORTED` and exits 1; a second import of the same bars stores 0 and that is correct.
- An archive-derived instrument (D152) carries `model.SYMINFO_ABSENT`: `tick_size` and `min_amount` are unknown,
  so features needing exchange metadata withhold (`tick_bp` -> `NO_DATA`) instead of computing on a default.
- **There is no OKX history source at all.** Not in the archive, not legally by API. Do not improvise one.
- `python -m lens import-tv` imports TradingView bars **only** from registered `tv-screener` runs of kind
  `tv_mcp_file_import`, found through the registry.

## 5. The work that is actually available: the lab loop

This is the loop that produces answers today, and it runs entirely off imported bars.

```
python -m forge lab --list                          the 21-strategy starter library and each hypothesis
copy tv-forge\library\example_plan.toml my_plan.toml
```

In `my_plan.toml`, fill:

```
cost_per_side = 0.008
cost_source = "Kraken fee schedule, Tier 1 taker 0.80%, read by Max 2026-10-10"
as_of = "<the newest closed daily bar the lens holds, ISO with a zone>"
```

`split`, `alpha`, `max_p`, `top_k` and `rank_by` are set **before** any result exists and are part of what gets
sealed. Changing any line makes it a new plan with a new sha256, sealed and counted on its own; a plan runs once.

```
python -m forge lab my_plan.toml                    the profit table (add --no-gate to skip the code's :20-:58 wait)
python -m forge lab my_plan.toml --json             every number
python -m forge lab my_plan.toml --confirm --by Max one FIXED spec on the untouched holdout
python -m forge request <that spec>                 a person types this at a terminal
python -m forge run                                 the holdout look
python -m forge kill-log                            which strategies died and why
```

**The family ceiling, before you write a plan.** The exact rotation null cannot give a p below about `1/m` for
`m` search bars, so Holm can pass a family of `k` runs only while `k ≤ α·m`. At α = 0.05 and a 0.6 search share:
about 430 search bars carry fewer than ~21 runs; the archive's ~2,800 daily BTC bars carry about 139. A plan
with more runs than its data can resolve comes back `UNRESOLVABLE` — and an older study here ran 126 strategies
on about 720 bars, which could not have found a survivor whatever the strategies were. Count the runs first.

**What each refusal means** (every one of these is the machinery working):

| message | meaning | what to do |
|---|---|---|
| `SOURCE_GATED` | the source's terms are not recorded in `sources.toml` | Max records them; never set `enabled` yourself |
| `REFUSED_COST_UNSET` | no fee named | fill `cost_per_side` and `cost_source` |
| `UNRESOLVABLE` | more runs than the bars can resolve | fewer strategies, or more history |
| `NOTHING_IMPORTED` | an import stored no bars | check the `--tf` exists in that zip, and the pairs |
| `LOOKED` / watermark | that instrument's holdout has already been spent | another instrument, or wait for ~60 new bars |
| `WAIT ... :00-:19` or hour 00 | the code's run window (no longer a rule, D161) | rerun with `--no-gate` |
| too few bars | not enough for a search plus a 60-bar holdout | import more history |

**Report a lab table as it is.** No survivor is a result, not a failure: the first real run produced no Holm
survivor and nothing beat buy-and-hold (`reports\Real Kraken lab 2026-10-10.md`). Saying that cheaply, before
money or forward-test time is spent, is the entire point of the thing.

## 6. The lawful data route, and the one thing still unproven about it

Max's standing rule (D165, 2026-10-15): **the recurring data route is lawful or there is no route.** Kraken is never
pulled by script (D74(c)). The route is:

```
1. a session with the official TradingView MCP server saves one read-only `mcp-tv-get-ohlcv` result
2. tv-screener validates that saved file and REGISTERS what it wrote   (run kind tv_mcp_file_import)
       python -m screener.tv_import <file> ...                          (in C:\Autotrade\tv-screener)
3. python -m lens import-tv            imports from REGISTERED runs only, never by file path (D1, D151)
4. python -m lens compose-view         the view the forge reads, computed from the bars now in the store:
                                       no fetch, no network. Status never OK; details name the newest bar's age
5. python -m forge do daily-tv         import -> compose -> forward-tick, resolve, book, questions-issue
                                       STAGED: copy library\agendas\daily-tv.toml into forge\agendas\
                                       first, and ask Max - shipping it changes a set three tests pin
```

Deep history comes from the Kraken archive (section 4), and it must come first on a fresh install: the TV import
maps a ticker only to an instrument the lens already knows, and the archive is what derives those instruments.

**Why every forge step in `daily-tv` needs `bars-fresh:1d:36h`.** `compose-view` can always make a *young view* out
of *old bars*, so the view's age cannot stand for data freshness. `bars-fresh` asks how old the newest stored BAR
is. If it WAITs, the forward test, the book and the slates do not run — that is correct, not a bug: no new data
arrived. Do not "fix" a WAIT by loosening the need, by composing another view, or by enabling a venue.

**What is not proven yet** (`tv-lens/UNVERIFIED.md`, 2026-10-15): no registered `tv_mcp_file_import` run has ever
existed, so (a) which ticker spelling TradingView serves for a Kraken market is unseen — a ticker that matches no
known instrument stays `UNMAPPED_SYMBOL` — and (b) how many bars one daily save carries, and whether the tool's
history depth and call limits support a daily habit, are unchecked. **The first real import on this PC is the
check**: save one result, register it, then `python -m lens import-tv --dry-run` must show READY rows for a known
instrument, and `compose-view` must then store a view whose `newest_bar_age_h` is under 36. Record what you find in
`UNVERIFIED.md` either way.

`daily.toml` (the old venue-fetch agenda) is kept and refuses with `SOURCE_GATED`. That refusal is the closed route
working. The scheduled task still registers `forge do hourly daily`; switching it to `daily-tv` is Max's call and
needs its own decision row, so ask before changing it.

## 7. Things only a person may do

- `forge request`, `forge grant`, `forge promote`, `forge retire`, `forge declare-watermark`,
  `forge holdouts record-cutoff`, `forge blind seal` / `unmask`, `forge drill gauge-register`. These refuse a
  non-interactive shell on purpose: a person types them.
- **A candidate is never promoted by its author.** `forge promote CID --by <someone else> --evidence campaigns:N`.
- Recording a source's terms and setting `enabled = true` in `sources.toml` is Max's act, not yours.
- Putting the fee in `forge.toml [book]` needs a decision first: `tv-forge\tests\test_cli.py:36` asserts the
  shipped book cost is empty, so filling it makes `check.bat` fail. The fee belongs in lab plans and campaign
  specs until that decision exists.

## 8. Before you stop

1. Append what happened to `tv-forge\progress.txt` and/or `tv-lens\progress.txt`, in order.
2. Any mistake of your own -> `errata.md`, with its class.
3. Any new assumption -> `UNVERIFIED.md`. An entry older than 14 days, or one a reported result depends on, is
   resolved or the result is labelled provisional.
4. A new check -> that project's `tests.json`, in the same change.
5. A design change -> a new row in `DECISIONS.md` (next free number is in `MASTERFILE.md` section 5). Append;
   never edit an existing row.
6. Both checks pass, then release the pen.
7. Hand back, in plain words: what you ran, what it printed, what is now true that was not true before, and the
   one thing you would do next. No claim without the command that produced it.

## 9. Where the truth lives

| question | file |
|---|---|
| the map | `MASTERFILE.md` |
| the long record of how this got here | `SESSION_DUMPS\` (start at its README) |
| the first run on this PC | `FIRST_REAL_RUN.md` |
| what was decided | `DECISIONS.md` (append-only; newest row on a topic wins) |
| what happened, in order | `tv-forge\progress.txt`, `tv-lens\progress.txt` |
| mistakes and their fixes | `tv-forge\errata.md`, `tv-lens\errata.md` |
| unproven assumptions | `UNVERIFIED.md` in each project |
| every check | `tv-forge\tests.json`, `tv-lens\tests.json` |
| every command and law, machine-readable | `WORKSTATION.json` (`python -m forge manifest`) |
| the only real-data results | `reports\Real Kraken lab 2026-10-10.md` |

Ask Max only what you cannot find out yourself from a file or a live check.
