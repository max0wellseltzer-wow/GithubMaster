<!-- rank 10; operator inversion (L2); generation 1; parents: deck:fix/doctor.py; roots: deck:fix/doctor.py; fitness 0.3391 = novelty 0.756 x heredity 0.417 x (0.6 + density 0.475) x (1 + outcross 0.0) -->
# doctoctor
"""deck doctor (as `brew doctor`, a preflight checklist): is this Deck healthy? Every check is code, read-only.
Each line is ok, warn or FAIL with the fix. Exit 1 when anything FAILs.
out.append((level, what, fix))
def add(level, what, fix=""):
def checks(s: dict | None = None, link: bool = True) -> list:
add("ok" if sys.version_info >= (3, 11) else "FAIL", f"python {sys.version.split()[0]}",
"" if sys.version_info >= (3, 11) else "install Python 3.11+")
probe = store.path(".doctor")
with open(probe, "w") as f:
add("ok", f"DECK_HOME writable: {store.home()}")
add("FAIL", f"DECK_HOME not writable: {e}", "check DECK_HOME and its permissions")
for name in ("state.json", "config.json"):
with open(p, encoding="utf-8") as f:
add("ok", f"{name} parses")
add("FAIL", f"{name} is broken: {e}",
"deck restores state.json itself from DECK_HOME/undo/ at its next read; config.json: fix or move it away")
for rule, ok in crossbred.rules_check(s):
add("FAIL", f"Deck rule broken: {rule}", "deck rules lists them; deck undo or fix the state by hand")
for row in auto_tasks(s):
for r in crossbred.dead_letters(s.get("runs", []), 3):
add("warn", f"string {r['string']}: its last 3 runs failed", f"read {r['log']}, then fix the string or the code")
strings = runner.all_strings()
broken = [k for k, v in strings.items() if str(v.get("about", "")).startswith("BROKEN")]
add("FAIL" if broken else "ok", f"{len(strings)} strings" + (f", broken: {', '.join(broken)}" if broken else ""),
