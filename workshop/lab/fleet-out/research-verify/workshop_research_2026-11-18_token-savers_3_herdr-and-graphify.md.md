I couldn't check any of the sources, so every claim below is **NOT CHECKED**. I only have a file reader: I can't fetch URLs, and I can't list directories to look for local copies (`Read` on the folder returned `EISDIR`). That means I have no quotes from any source. What I can show is which source each claim names, if any.

## Claims and their named sources

| # | Claim (note line) | Named source | Verdict |
|---|---|---|---|
| 1 | herdr.dev was not reachable; all herdr info comes from its GitHub repo (:3) | none (about the session itself) | NOT CHECKED |
| 2 | Repo github.com/herdrdev/herdr-core, Apache-2.0, version 0.1.21 (2026-11-12) (:6) | the repo URL | NOT CHECKED (source unreachable) |
| 3 | `ogulcancelik/herdr` is a different product (:6) | none | NOT CHECKED |
| 4 | Template path, the header keys (`command`, `description`, `ready`, `submit`, `stop`, `paste_gap_ms`), and the body is the agent's opening text (:7) | docs/templates.md | NOT CHECKED (source unreachable) |
| 5 | `hc run` flag list (:8) | docs/commands.md | NOT CHECKED (source unreachable) |
| 6 | A child terminal ends with its parent unless `--outlive-parent` is set (:9) | none | NOT CHECKED |
| 7 | Status is only what the program reports (idle/working/done/blocked/error); core never reads the screen (:10) | none | NOT CHECKED |
| 8 | `hc events` filters, one JSON line per event (:11) | schema/README.md | NOT CHECKED (source unreachable) |
| 9 | Config is at `%APPDATA%\herdr-core\config.toml` (:12) | none | NOT CHECKED |
| 10 | `hc wait --children`, `hc events --children-of`, `hc read --lines`, `hc file read --offset --limit`, `hc ls --label`, `--no-notify`, `--rm` (:16-18) | none | NOT CHECKED |
| 11 | Windows: x86_64 only; templates and quoted commands need `sh` on PATH (:21) | none | NOT CHECKED |
| 12 | Closing a terminal ends everything it started (:22) | none | NOT CHECKED |
| 13 | With no status report in 30 s, a template's first message may not be sent (:23) | none | NOT CHECKED |
| 14 | Repo github.com/Graphify-Labs/graphify, Apache-2.0 / MIT; PyPI `graphifyy` 0.9.112 (:26) | the repo URL and PyPI | NOT CHECKED (source unreachable) |
| 15 | graph.json top-level, node and link fields, and the three confidence values (:27-29) | none | NOT CHECKED |
| 16 | Communities use Leiden, or Louvain without the extra; one flat level, no hierarchy (:30) | none | NOT CHECKED |
| 17 | CLI subcommands; `query` defaults are budget 2000 and depth 2 (:31) | none | NOT CHECKED |
| 18 | There are 11 MCP tools, listed with their parameters (:32) | none | NOT CHECKED |
| 19 | "80% fewer" is the cloud product's figure (:33) | none | NOT CHECKED |
| 20 | Packing a whole repo is "roughly 20x the tokens"; no method is given (:33) | BENCHMARKS.md | NOT CHECKED (source unreachable) |
| 21 | Open issue 4563: the hook's `python3` probe starts the Microsoft Store redirector (:40) | graphify issue #4563 | NOT CHECKED (source unreachable) |
| 22 | Open issue 5145: C++ reconciliation fails when cache and source are on different drives (:41) | graphify issue #5145 | NOT CHECKED (source unreachable) |
| 23 | On the `brain` repo (6,464 files): 90 s, a 53 MB graph.json, a 1.1 MB GRAPH_REPORT.md, 5,780 communities, mostly named after hubs (:44-45) | none (says it was seen in that session) | NOT CHECKED |
| 24 | `graphify query "lint_note" --budget 2000` printed 21,136 bytes (:46) | none (says it was seen in that session) | NOT CHECKED |

## What the note itself shows
- Only 7 of the 24 claims name a source: #2, #4, #5, #8, #14 and #20 name a document or URL, and #21/#22 name issue numbers. All the others (#3, #6, #7, #9–#13, #15–#19) give no source.
- Line 13 says `keys.json`, the mod and panel system, and the document verbs are "Not confirmed".
- Claims #23 and #24 say they come from the note-taker's own run, not from any source. Checking them would mean re-running graphify on `brain`, which I can't do.
- There's a possible conflict between #17 and #24. If the query budget is in tokens, 2000 tokens is very roughly 8 KB of text, yet the query printed 21,136 bytes, about 2.6 times that. I didn't check how graphify counts its budget.

To get real verdicts, an agent with web access would need to fetch the herdr-core docs (templates.md, commands.md, schema/README.md), graphify's BENCHMARKS.md, and issues #4563 and #5145.
