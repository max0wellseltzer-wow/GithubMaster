# Context rent and work return (2026-11-02, 65db4f3a). Dated lessons, not rules. Rerun: `python tools/context_rent.py --last 140 --min-replies 50`
Measured on 30 main sessions, 10,450 replies, 97 compactions. Subagents not counted. Rent = characters x later replies in the same context window: a share of what is re-read, not of the bill.
- What sits in context longest: tool call inputs 40.1% (Write 18.3, Bash 9.7, Edit 3.8, PowerShell 3.0, Agent 2.5), Bash results 24.9, hook and user text 9.0, Read results 8.0, my visible text 3.7.
- Trap: thinking signatures are 22.4 M characters of encrypted base64 against 0.52 M of visible thinking. Counting them showed thinking at 35.8% of rent on a smaller sample. The tool now leaves them out; their true token rent is not known from transcripts.
- Same-slice re-reads of an unedited file: 0.28 M of 4.56 M Read characters, 53 results. Small: a re-read guard is not worth building.
- Work return by context size, price in input-token units per reply: 50-100k 20.6, 100-180k 20.1, over 180k 40.1. File changes per reply are about flat (0.37, 0.35, 0.33), so a file change costs about twice as much over 180k (55.7k, 57.8k, 120.9k).
- Commits do not agree: 2,181k, 764k and 951k per commit, because commits cluster late. Bands are not randomized: big jobs reach big contexts. Treat 2x as an upper bound on the penalty, not a result.
- Over 180k holds 67% of replies and 80% of price (279.6 M of 350 M). Errors per reply fall with size (10.2%, 8.7%, 5.2%), so long sessions do not look sloppier, only dearer.
- Hooks: largest over 7 days is AFTER COMPACTION at 32,493 tokens, so hooks are not a lever.
- Earlier study cost $177 against $6-11 measured savings (946c83a1, unaudited). Largest untapped lead remains row 21, agent_summary, modelled $280-347 in 14 days and unproven on this PC.
- skill-maestro on 7 context and compute asks: 26 runs of debt, mode often off target (memory-notes for a context question). Useful picks: hook-cost-ledger, quiet-window, cost-myth-test.
- Write bodies are real work, not waste: tools/write_overlap.py, 136 transcripts, 1,767 Writes, 6.51 M characters: 60 rewrites of a known path at 1k+, 0.30 M, and 8 of them keep 70%+ of lines, 0.05 M. Main sessions only; the older "a third of Write text rewrites a path" counted more than this and is not reproduced here.
