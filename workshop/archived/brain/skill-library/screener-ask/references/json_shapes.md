# JSON shapes (`--json`), as of 2026-10-11

## python -m screener.layouts ... --json
    {
      "universe": 12747,                       # symbols seen
      "fresh_since": "2026-10-04" | null,
      "conditions_written": 10, "conditions_evaluated": 10,    # each distinct condition is decided once
      "layouts": [{"name": "A", "where": "<text>", "hits": 1128, "undecided": 444,
                   "undecided_why": {"no data": 0, "stale": 58, "no value": 386},
                   "symbols": ["WMT", ...],                      # the shown hits, most liquid first
                   "top": [{"symbol": "WMT", "close": 111.0, "dv20": 2.4e9, "sector": "...", "industry": "...",
                            "mcap": 8.77e11, "is_etf": 0.0}],
                   "sectors": [{"sector": "Finance", "hits": 38, "share": 0.7, "universe_share": 0.26, "lift": 2.7}]}],
      "shared_conditions": ["<conditions written in every layout>"],
      "rankings": [{"question": "volume gain", "by": "mean market.\"Volume Ratio\"", "metric": "<the --ask text, parseable>",
                    "definition": "<plain words>", "universe_baseline": 0.89,
                    "label": "SELECTION among N layouts: ...",
                    "order": [{"name": "D", "hits": 208, "measured": 208, "value": 2.45, "lift": 1.56}]}],   # best first, NaN last
      "profile": {"<layout or 'set: average of layouts' / 'set: union of hits' / 'universe'>": {"<metric>": 1.23}},
      "centroid": ["IN   rsi.\"RSI\" < 32 within 2: required by 5 of 5 (thresholds ...)", "OUT ..."],
      "source": {"note": "...", "served": "market: 12747 from the table, 0 from the tails | ..."},
      "seconds": 14.4,
      "doubt": {"rankings": {"<question>": {"verdict": "TRUSTED" | "FRAGILE: ...", "tails": {...}, "order_confidence": [...],
                                           "coverage": [...], "circular": [...]}},
                "seam": {"A": {"2026-10-09": 1128}}, "clock": {"seconds": 27.0, "waiting_on_source": 25.6, "share_waiting": 0.95},
                "oracle": {"checked": 150, "agree": 150, "disagree": [], "stale": [], "unchecked": ["<layouts reading facts>"]}}
                                                   # "oracle" is present only when --csv-dir is given
    }
NaN is `null`. A refusal is NOT JSON: it is one line on stderr, `REFUSED: <reason>`, exit code 2.

## python -m screener.explain ... --json
    {"universe": 12685, "plots_read": 81, "source": "...", "served": "...",
     "explain": {"target": "the 50 highest ...", "size": 50, "tried": 599, "p": 0.02, "verdict": "STRUCTURE | UNDERPOWERED | NOT EXPLAINED ...",
                 "left_out": ["<plots that define the set>"], "random_sets_best_f1_95pct": 0.048,
                 "found": [{"text": "<a layout-language condition>", "size": 147, "hits": 16, "precision": 0.109,
                            "recall": 0.32, "lift": 26.2, "f1": 0.162}], "label": "SELECTION: ..."},
     "atlas": [{"in": ["A", "B"], "not_in": ["C"], "stocks": 28, "mean_volume_ratio": 2.04}], "seconds": 25.9}

## python -m screener.replay ... --json
    {"dates": "2024-08-07 .. 2026-10-09", "n_dates": 446, "symbols": 12066, "horizon": 5, "perms": 249, "label": "EXPLORATORY ...",
     "rows": [{"layout": "D", "outcome": "volume gain" | "return", "events": 143598, "symbols": 11189, "mean": 0.1185,
               "lift": 0.324, "p": 0.004, "p_bonferroni": 0.04}]}      # volume gain is log2 (+1 = doubled); return is % after 0.10% cost

## living_prompts/tools/nightly_seal.py run
    {"<folder>": {"seal": "SEALED: seal_<date>.json ... | EXISTS | SKIPPED: ...", "score": ["<note per seal>"],
                  "track": {"snapshot_mean": {"seals": 3, "mean_concordance": 0.83, "share_above_chance": 0.67,
                                             "verdict": "UNDERPOWERED"}}}}

## Statuses you will meet
REFUSED (exit 2) | TRUSTED | FRAGILE: <reasons> | UNDERPOWERED | NOT EXPLAINED | STRUCTURE | NOT YET | WAIT | SEALED | EXISTS |
HIT | FLAGGED (live: a gapped, partial or candle/trade-mixed window) | NOTHING COMPARED (live verify).
