"""verify_graft.py: STANDALONE re-derivation of each finding of the Deck x GHM cross-pollination, one at a time.

    python -B verify_graft.py        PASS/FAIL per finding; exit 1 on any FAIL. Deck checks need DECK_SRC or ../deck

Shaped after Max's verify_crosspollination_experiment.py: every claim in README.md is re-derived here from the files,
never read back from the report.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
GHM = HERE.parents[2]
DECK = Path(os.environ.get("DECK_SRC") or GHM.parent / "deck")
if not (DECK / "deck" / "__main__.py").is_file():   # a worktree of GHM sits deeper: try beside the main checkout
    DECK = next((p / "deck" for p in GHM.parents if (p / "deck" / "deck" / "__main__.py").is_file()), DECK)
fails = 0


def tf(label, cond, d=""):
    global fails
    fails += 0 if cond else 1
    print(f"[{'PASS' if cond else 'FAIL'}] {label}  {d}")


def run(*cmd, env=None):
    p = subprocess.run([sys.executable, "-B", *cmd], cwd=GHM, capture_output=True, text=True, timeout=600,
                       env={**os.environ, **(env or {})})
    return p.returncode, p.stdout + p.stderr


print("=" * 70 + "\nSTANDALONE VERIFICATION -- Deck x GHM cross-pollination\n" + "=" * 70)
rows = [json.loads(x) for x in (HERE / "LEDGER.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
tf("ledger holds 100 skills, numbered 1..100", [r["n"] for r in rows] == list(range(1, 101)))
tf("45 librarian picks, 55 random draws", sum(r["draw"] == "random" for r in rows) == 55)
lib = Path(os.environ.get("BRAIN_SRC") or next((p / "brain" for p in GHM.parents if (p / "brain" / "skill-library").is_dir()),
                                               GHM.parent / "brain")) / "skill-library"
if lib.is_dir():
    missing = [r["skill"] for r in rows if not (lib / r["skill"] / "SKILL.md").is_file()]
    tf("every skill is in brain's skill-library", not missing, f"(missing: {missing[:5]})")
else:
    print("[SKIP] brain's skill-library not beside GHM (BRAIN_SRC)")
if (DECK / "deck").is_dir():
    gone = sorted({r["deck"] for r in rows if r["deck"] and not (DECK / "deck" / r["deck"]).is_file()})
    tf("every Deck file a graft names exists", not gone, f"(missing: {gone})")
else:
    print("[SKIP] Deck not found (DECK_SRC)")

print("\n-- Hub 1: deck/tri.py, the A/A floor GHM's bench lacked --")
bench = [p for p in (GHM / "workshop" / "bench").glob("*.py") if p.name != "triGHM.py"]
tf("no other bench script computes an A/A floor", not [p.name for p in bench if "A/A" in p.read_text(encoding="utf-8")])
code, out = run("workshop/bench/triGHM.py", "--selftest")
tf("triGHM selftest", code == 0 and "ok" in out, out.strip()[-60:])
if (DECK / "deck").is_dir():
    code, out = run("workshop/bench/triGHM.py", "--treat", "x-apex", "--treat", "solo-recall",
                    env={"DECK_SRC": str(DECK)})
    has = lambda arm, metric, verdict: any(l.split()[:3] == [arm, metric, verdict] for l in out.splitlines())  # noqa: E731
    tf("x-apex beats bare on cost, turns and right, three ways", all(has("x-apex", m, "BETTER") for m in
                                                                      ("cost_list_usd", "turns", "right")))
    tf("solo-recall is WORSE than bare on right, three ways", has("solo-recall", "right", "WORSE"))

print("\n-- Hub 2: deck/handoff/fence.py, Chesterton's fence --")
code, out = run("-S", "loadout/guards/guard/guard.fence/guard_fence.py", "--selftest")
tf("guard.fence selftest", code == 0 and "guard.fence OK" in out, out.strip()[-60:])

print("\n-- Hub 3: deck/lace/laws.py, the CLAUDE.md finish rule held by code --")
code, out = run("-S", "loadout/checks/claims/claims.laws/claims_laws.py", "--selftest")
tf("claims.laws selftest", code == 0 and "claims.laws OK" in out, out.strip()[-60:])
code, out = run("-S", "loadout/checks/claims/claims.laws/claims_laws.py", "--list", ".")
tf("GHM's own 'Done when' rule is read", "`python -B workshop/bench/verifyGHM.py` must print `VERIFY OK`" in out,
   out.strip()[-80:])

print("\n-- The map regenerates to the committed page --")
before = (HERE / "MAP.md").read_text(encoding="utf-8")
code, out = run(str(HERE / "graft_map.py"))
tf("graft_map.py rewrites MAP.md unchanged", code == 0 and (HERE / "MAP.md").read_text(encoding="utf-8") == before)
tf("top unbuilt hub is deck/commands/sham.py", out.split("\n")[0].endswith("deck/commands/sham.py"), out.split("\n")[0])

print("=" * 70 + ("\nALL PASSED" if fails == 0 else f"\n{fails} FAILED") + "\n" + "=" * 70)
sys.exit(1 if fails else 0)
