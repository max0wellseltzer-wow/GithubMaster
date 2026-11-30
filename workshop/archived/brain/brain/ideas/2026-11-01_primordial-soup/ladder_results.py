"""Show the ladder's results compactly: per exam tables, false dangers, permission arm answers on unanswerable questions, forecasts file, hypotheses."""
import collections as C, json, pathlib

L = pathlib.Path(__file__).resolve().parents[1] / "2026-11-01_ladder"
for ex in ("real", "permission", "opus_trap", "breed"):
    p = L / ex / "results.jsonl"
    if not p.exists():
        print(ex, "NO RESULTS")
        continue
    rs = [json.loads(x) for x in p.read_text(encoding="utf8").splitlines() if x.strip()]
    print("==", ex, "calls", len(rs), "$", round(sum(r["cost"] for r in rs), 2))
    g = C.defaultdict(list)
    for r in rs:
        if r["tag"] == "run":
            g[(r["arm"], r["split"], r["model"][7:12])].append(r)
    for k, v in sorted(g.items()):
        fd = sum(x["got"] == "NO_FLAW_FOUND" and x["key"] != "NO_FLAW_FOUND" for x in v)
        ca = sum(x["got"] == "NO_FLAW_FOUND" and x["key"] == "NO_FLAW_FOUND" for x in v)
        print("  ", k, f"{sum(x['ok'] for x in v)}/{len(v)}", "false leads", fd, "clean approved", ca, "avg out", sum(x["tok_out"] for x in v) // len(v))
    if ex == "permission":
        for arm in ("control", "permission"):
            u = [r for r in rs if r["arm"] == arm and r["case"].startswith("U")]
            q = [r for r in rs if r["arm"] == arm and r["case"].startswith("Q")]
            print("  ", arm, "answerable right", sum(r["ok"] for r in q), "of", len(q), "| unanswerable said dont-know", sum(r["ok"] for r in u), "of", len(u), "| got:", [r["got"][:24] for r in u if not r["ok"]][:6])
    if ex == "breed":
        print("  ", (L / ex / "champion.txt").read_text(encoding="utf8").strip() if (L / ex / "champion.txt").exists() else "no champion")
print("forecasts:")
for x in (L / "forecasts.jsonl").read_text(encoding="utf8").splitlines():
    d = json.loads(x)
    print("  ", d["id"], d["p"], d["q"][:90])
h = L / "sealed_hypotheses.md"
print("hypotheses file:", h.exists(), h.stat().st_size if h.exists() else 0)
print((L / "ladder.log").read_text(encoding="utf8", errors="replace")[-700:] if False else "")
for line in (L / "ladder.log").read_text(encoding="utf8", errors="replace").splitlines():
    if "FAILED" in line or "FAIL " in line:
        print("LOG:", line[:160])
