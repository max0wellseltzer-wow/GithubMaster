---
name: foreign-advice-triage
description: Sort another AI's pasted advice (a Gemini or ChatGPT toolkit, a "pip install these", a table of free data sources, a repo template) into ALREADY HAVE / BLOCKED / MIXED / UNREGISTERED / NOT_INSTALLED / NEW, citing for each item the record that says so - the source registry's verdict and terms line (tv-harvest sources.toml), the DECISIONS rows that name it, the installed packages and the code that reads it - and never plan prose or memory. Use this whenever Max pastes another AI's recommendations, a list of tools, libraries, data sources or setup steps and asks to install, use, sign up for, implement or "add all of this to the plan", and before writing any plan row that says a source is usable or a library is needed.
---

# foreign-advice-triage

Earned on 2026-10-21 (session max-10). Max pasted Gemini's free-data toolkit and asked to add it all to PLAN.md. The
first write-up (root 219fcbb) said Binance.US was "as carded", Yahoo could be a witness and Bybit's terms were "to
confirm". All three were already FORBIDDEN in tv-harvest's `sources.toml`. It also proposed a FRED card that was
already built. The correction took a second commit (be8e723). Both mistakes came from reading the plan's prose
instead of the records that bind. This skill reads only those records.

## Steps
1. Save the paste to a file (scratchpad). Run:
   ```
   python ~/.claude/skills/foreign-advice-triage/triage.py PASTE.md --root C:\Autotrade
   ```
2. Read the table top-down. Each row has a bucket:

   | bucket | meaning | what you do |
   | --- | --- | --- |
   | BLOCKED | a registry verdict FORBIDDEN with no allow ruling; the `why:` is the recorded terms line | say no, and cite it; Max may overrule with a ruling |
   | MIXED | several entries match and disagree ("Binance": binance_com FORBIDDEN, Binance Vision allowed) | name which part is usable |
   | NEW | no record knows it | terms-reader first, then api-probe, then a reader |
   | UNREGISTERED | code reads it but no terms verdict is recorded | add a `sources.toml` entry before trusting it |
   | NOT_INSTALLED | a package nothing has installed | install where it will not disturb the project interpreter (a separate venv) |
   | KNOWN_OFF | registered but disabled; the registry outranks code (Kraken: code exists, D74(c) bans it) | leave it off |
   | HAVE | enabled, installed, or the named file exists | point to it; build nothing |

3. Write the plan section FROM the table: one row per item with its bucket and evidence. "prose only" next to an
   item means only PLAN.md mentions it. That is not a ruling.
4. Things only Max can do (sign-ups, keys, rulings on UNCLEAR terms) go in a decision-menu at the end.

## What it reads
- `--registry` (default `tv-harvest/sources.toml`): id, access, verdict, max_ruling, enabled, terms_summary. The most
  specific match wins: "Binance.US" matches binance_us only, and the brand word "binance" is used only when the full
  name matches nothing.
- `--decisions` (default `DECISIONS.md`): `| Dnnn |` rows naming the item.
- pip metadata of the interpreter that runs the tool. Run it with the project's python.
- `git grep` over every git repo directly under `--root` (*.py, *.toml, *.bat, *.sh). Copies under `.claude/` are
  skipped.
- Code blocks are not recommendations. Only `pip install` and requirements lines are read inside them. A directory
  tree becomes one "project layout" row. Tables may be `|`-separated or tab-separated (chat pages paste tabs). A
  header row picks the Source/Provider column.

## Limits
- Item extraction is heuristic: a stray bold phrase can become a row (on the real paste: "Sentiment"). Skim the
  NEW and UNREGISTERED rows.
- A name the registry spells differently (e.g. "Twelve Data" against `twelvedata`) still matches, because names
  are squashed to letters and digits. A rename it has never seen will read as NEW. Add an `--extra` alias.
- `--json` gives the rows for other tools.

## Evidence
- `python triage.py --selftest`: 16 PASS (temp registry, DECISIONS, PLAN and a git repo). 9 planted bugs, 9 caught
  after three survivors became tests (an allow ruling overriding FORBIDDEN, a blank line ending a table, `.claude/`
  copies not counting as code).
- On the real 2026-10-21 Gemini paste: BLOCKED 10 (AllTick, Binance, Binance.US, Bybit, Coinbase x3, FMP, FXCM,
  Yahoo, each with its recorded terms line), MIXED OKX, KNOWN_OFF Kraken and NewsAPI, HAVE Alpaca, Alpha Vantage,
  FRED. It also found two real gaps: OANDA and Frankfurter are read by code and allowed by D169, but neither has a
  `sources.toml` entry (UNREGISTERED).

Pairs with terms-reader (NEW items), api-probe (before building on one), decision-menu (Max's part) and
card-truth-check (a card's cited code).
