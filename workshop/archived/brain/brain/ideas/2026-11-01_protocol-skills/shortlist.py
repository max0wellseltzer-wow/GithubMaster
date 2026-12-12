"""Build one parents file per family: library skills matched by the finder to many queries, each listed in just one family.
Excludes skills made in this session, so parents are real older skills. Prints counts."""
import importlib.util as u, json, pathlib, re

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
s = u.spec_from_file_location("find", ROOT / ".claude/skills/librarian/find.py")
F = u.module_from_spec(s)
s.loader.exec_module(F)
docs = F.load_index()
new = set(re.findall(r"^=== (\S+)", (pathlib.Path.home() / "AppData/Local/Temp/claude/C--Autotrade/4723a0fd-f957-4f63-a621-f05bdf4fe9a1/scratchpad/batch.txt").read_text(encoding="utf8"), re.M))
new |= {"protocol-kit", "prompt-exam", "prompt-cold-read", "finder-exam", "brain-ask"}
docs = [d for d in docs if d["name"] not in new]
FAM = {
 "trading": ["backtest overfitting search tries", "market data defects hygiene", "forward test paper trading", "edge exposure fee cost slippage", "pre-register holdout seal", "strategy hypothesis test falsify", "order execution limits risk", "statistics p-value bootstrap", "volatility regime trend momentum", "portfolio position sizing", "TradingView pine screener", "time series changepoint"],
 "prompts": ["prompt writing improve", "skill creation description", "subagent delegation brief", "agent context loading token", "evaluation test prompt model", "read Max's prompt intent", "session drift goal focus", "hook settings guard", "effort thinking reasoning model routing", "multi-instance coordination fleet", "reading dial literal", "evolution mutation breed variants"],
 "memory": ["memory notes consolidate forget", "handoff restart session", "plan closure open tasks", "decision log rulings", "knowledge base index search", "documentation map stale", "mailbox coordination post", "archive lineage history", "transcript mining audit", "concept map organize", "receipts ledger chain evidence", "summary compress"],
 "math": ["mathematics proof theorem", "physics model equation", "numerical computation precision", "sequence series asymptotic", "symmetry invariant transform", "analogy cross-domain metaphor", "scientist thinks expert researcher", "paper literature citation search", "conjecture counterexample", "boundary failure phase transition", "dimension unit scaling", "experiment design measurement"],
 "code": ["code review bug defect", "test mutation coverage", "refactor simplify remove", "debug root cause failure", "benchmark speed performance", "verify claim audit numbers", "honest report overclaim", "red team attack adversary", "security secrets", "windows shell tooling", "research reading deep web", "calibration forecast judgment bias"],
}
seen, out = set(), {}
for fam, qs in FAM.items():
    got = []
    per = 95 // len(qs) * 2
    for q in qs:
        n = 0
        for _, d in F.rank(q, docs):
            if d["name"] not in seen:
                seen.add(d["name"])
                got.append(d)
                n += 1
                if n >= per:
                    break
    out[fam] = got
    (HERE / "shortlists").mkdir(exist_ok=True)
    (HERE / "shortlists" / f"{fam}.txt").write_text("\n".join(f"{d['name']}: {d['desc'][:170]}" for d in got) + "\n", encoding="utf8", newline="\n")
    print(fam, len(got))
print("distinct candidates", len(seen))
