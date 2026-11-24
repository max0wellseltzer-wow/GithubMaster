"""Every share and ratio stated from the two passes, computed here and nowhere else."""
import json
from pathlib import Path

here = Path(__file__).parent
a, b = json.loads((here / "all.json").read_text(encoding="utf-8")), json.loads((here / "pass2.json").read_text(encoding="utf-8"))
u, pct = a["usage_total"], lambda part, whole: f"{100 * part / whole:.1f}%"  # noqa: E731
tokens = u["input"] + u["cache_write"] + u["cache_read"] + u["output"]
print("CHECK requests", a["requests"], b["totals"]["requests"], "| cache_read", u["cache_read"], b["totals"]["cache_read"],
      "| tool calls", a["tool_calls"], b["totals"]["tool_calls"])
print("CHECK read.once repeats", a["saved"].get("reads.once | replay"), "second pass:",
      b["reads"].get("... and 400 bytes or more (what read.once acts on)"), b["reads"].get("bytes of those"))
print("tokens of all four kinds", f"{tokens:,}")
for kind in ("cache_read", "cache_write", "output", "input"):
    print(f"  {kind:12} {u[kind]:>16,}  {pct(u[kind], tokens)}")
sub = {k: v for k, v in a["usage"].items() if k.startswith("subagent")}
for field in ("requests", "cache_read", "cache_write", "output"):
    part = sum(v[field] for v in sub.values())
    print(f"subagents' share of {field}: {part:,} of {u[field]:,} = {pct(part, u[field])}")
subreq = sum(v["requests"] for v in sub.values())
for name, v in sorted(sub.items(), key=lambda kv: -kv[1]["requests"]):
    print(f"  {name:32} {v['requests']:>7,} requests  {pct(v['requests'], subreq)} of subagent requests")
cold = a["cold_requests_after_first"]
print("cold requests after the first:", cold["n"], f"rewrote {cold['cache_write_tokens']:,} =", pct(cold["cache_write_tokens"], u["cache_write"]), "of all cache writes")
for k, v in b["cold"].items():
    print("   ", k, f"{v:,}")
n, size, turns = a["results_in_all"]
print(f"tool results: {n:,} results, {size:,} bytes, {turns:,} byte-turns")
for tool, (tn, tb, tt) in a["results_in"].items():
    print(f"  {tool:12} {tn:>7,} results {tb:>12,} bytes {pct(tb, size):>6} of bytes  {pct(tt, turns):>6} of byte-turns")
for k, (sn, sb, st) in a["saved"].items():
    base = a["results_in"]["PowerShell" if "PowerShell" in k else "Read" if "reads" in k else "Bash"]
    print(f"saved {k:32} {sn:>6,} results {sb:>11,} bytes ({pct(sb, base[1])} of that tool's bytes) {st:>14,} byte-turns ({pct(st, turns)} of all)")
print("reads:", json.dumps(b["reads"], indent=1))
for where, v in b["start_load"].items():
    print(f"start load, {where}: {v['files']:,} files, {v['requests']:,} requests; first prompt x requests = {v['start prompt x requests']:,} "
          f"of {v['prompt tokens, all requests']:,} prompt tokens = {pct(v['start prompt x requests'], v['prompt tokens, all requests'])}; "
          f"mean prompt per request {v['prompt tokens, all requests'] // v['requests']:,}")
print("denied tools called, by project folder:")
for project, calls in b["denied_by_project"].items():
    print("  ", project[:70], calls)
print("denied calls in all:", sum(a["denied_tools_called"].values()), "of", a["tool_calls"])
