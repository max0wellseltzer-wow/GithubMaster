"""Derived figures for the ticket, from lab.json, lab2.json and lab3.json. Nothing here is typed in by hand."""
import json
from pathlib import Path

here = Path(__file__).parent
a = json.loads((here / "lab.json").read_text(encoding="utf-8"))
b = json.loads((here / "lab2.json").read_text(encoding="utf-8"))
c = json.loads((here / "lab3.json").read_text(encoding="utf-8"))
kind = a["E1 share by kind"]
for name in ("cache read", "cache write", "output"):
    print(name, "share of units:", round(sum(v for k, v in kind.items() if name in k), 1))
print("subagent share of units:", round(sum(v for k, v in kind.items() if k.startswith("subagent")), 1))
usd = a["E1 list price usd (models with a listed price)"]
print("list usd, opus-5-5 and sonnet-5-5 only:", sum(usd.values()), usd)
gaps = c["idle returns by gap: n, units lost, % of that period's units"]
for when in ("last 14 days", "before"):
    rows = [v for k, v in gaps.items() if k.startswith(when)]
    print(when, "idle returns:", sum(r[0] for r in rows), "units lost", sum(r[1] for r in rows),
          "share of the period %", round(100 * sum(r[1] for r in rows) / c["units by period"][when], 1))
total, prompts = b["A total units, prompt tokens"]
ride = b["E riders, certified kinds: n, tokens, token-turns, % of all prompt tokens"]
skill_bt = a["E5 what rides in context, top by byte-turns (n, bytes, byte-turns, %)"]["att:skill_listing"][2]
print("skill listing, fitted rate: % of prompt tokens", ride["att:skill_listing"][3],
      "| at this session's rate (9,664 tokens for 34,303 bytes):", round(100 * skill_bt * 9664 / 34303 / prompts, 1))
f = b["F as installed: units saved, units if every cut were read back with one more request, break-even read-back rate %"]
real = a["E6 real cuts: n, bytes saved, whole output read back later"]
rate = real[2] / real[0]
print("trim.pointer: saved", f[0], "read-back seen", real[2], "of", real[0], "=", round(100 * rate, 1), "%; net units at that rate",
      round(f[0] - rate * f[1]), "=", round(100 * (f[0] - rate * f[1]) / total, 2), "% of all units; break-even", f[2], "%")
sim = b["C simulated (cuts, input-side units as they were, as simulated, saving as % of all units)"]
print("simulated saving, % of all units:", {k: v[3] for k, v in sim.items()})
print("cuts simulated:", {k: v[0] for k, v in sim.items()})
m = b["B cache misses: n, tokens written again, units lost, % of all units"]
print("idle main:", m["main | idle past the cache lifetime"], "| model changed:", m["main | model changed"])
s = b["B subagents on a 1-hour cache instead: extra units on every write, units of idle misses it could save, net"]
print("subagent 1h cache: extra", s[0], "could save", s[1], "net loss", s[2], "=", round(100 * s[2] / total, 1), "% of all units")
g = b["G subagents by type and model: units in the last 14 days, units before"]
recent = b["G all units: last 14 days, before"][0]
print("subagent units last 14 days, top:", {k: [v[0], round(100 * v[0] / recent, 1)] for k, v in g.items() if v[0]})
fit = a["E4 fit, all models"]
print("fit n", fit["n"], "dropped", fit["dropped"], "r2", fit["r2"], "bytes/token", fit["bytes per token, tool results"],
      "constant", round(fit["tokens per unit"]["per request (constant)"]), "thinking", fit["tokens per unit"]["thinking tokens"])
print("growth:", b["D growth of a prompt between requests, share by source (fitted)"])
r = a["E7 reads"]
print("reads:", r["reads"], "whole", r["whole file (no offset, no limit)"], round(100 * r["whole file (no offset, no limit)"] / r["reads"], 1),
      "% | bytes above 20000:", r["bytes above 20000 per read"], round(100 * r["bytes above 20000 per read"] / r["bytes"], 1), "% in", r["reads above 20000"], "reads")
t = b["F trim.pointer on Bash (limit, head, tail): cuts, tokens, units saved, % of all units"]
print("trim sweep % of all units:", {k: v[3] for k, v in t.items()})
