"""open - is the lean session also the cheap safe default when there is no failing test? One headless session per
question, at the multi-repo root, read-only.

    python -I -B open.py --root /home/user --reps 3 --out rows.jsonl [--model haiku] [--arms default,tools,lean]
    python -I -B open.py --table rows.jsonl
    python -I -B open.py --selftest

Arms (every arm: no edits, no subagents, no web; read-only Bash allowed as in lace-2 v2):
- default: a normal session.
- tools:   only Read, Bash, Grep and Glob (`--tools`). Settings, CLAUDE.md files and MCP still load.
- lean:    tools, plus --strict-mcp-config --disable-slash-commands --setting-sources "" (as in lace-3/4/6). This
           also drops the CLAUDE.md files, which are a repo's own map, so open finding may pay for it.

Questions: lace-2's 4 lookups and 2 open lists, plus 6 new ones of both kinds, answers checked by hand on
2026-12-06. Each is graded by code: at least NEED of its patterns must match. The arm order rotates per question and rep.
Each run is priced from its own transcript with lace-0's roundtrips.py (usageGHM weights). Only this process's own child
is ever stopped (subprocess timeout).
"""
from __future__ import annotations

import json
import re
import statistics
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "2026-12-04_lace-0-self-autopsy"))
sys.path.insert(0, str(HERE.parent / "2026-12-04_lace-2-map-ab"))
import roundtrips  # noqa: E402
from ab import EXPLORE, QUESTIONS, READ_BASH, transcript  # noqa: E402

NEW = [
    ("next-refresh", "lookup", "In GithubMaster's bench, which script decides which benchmark refresh to run next? "
                               "Answer in one line with the path.", [r"nextGHM\.py"], 1),
    ("brain-core", "lookup", "In the brain repo, which script prints the core memory when a session starts? Answer in one "
                             "line with the path.", [r"session_start\.py"], 1),
    ("assay-rejected", "lookup", "In the assay repo, which Python file holds the list of ideas already rejected on "
                                 "evidence (REJECTED)? Answer in one line with the path.", [r"native\.py"], 1),
    ("roundtrip-price", "lookup", "Which Python file in GithubMaster's research folder prices each model round trip "
                                  "from a Claude Code transcript? Answer in one line with the path.", [r"roundtrips\.py"], 1),
    ("clinic-list", "open", "GithubMaster has a set of check tools named after medical specialists (a doctor and "
                            "others). List their file names, one per line.",
     [r"doctorGHM", r"coronerGHM", r"physiotherapistGHM", r"acupuncturistGHM", r"allergistGHM", r"pharmacistGHM",
      r"somnologistGHM", r"pulmonologistGHM", r"optometristGHM"], 5),
    ("coroner-what", "open", "In GithubMaster, what does coronerGHM.py report, and when does it run? Answer in two "
                             "sentences.", [r"(last|previous|prior|earlier) session", r"(start|SessionStart)"], 2),
]
ASKED = ([(q, "lookup", p, pats, len(pats)) for q, p, pats in QUESTIONS]
         + [(q, "open", p, pats, need) for q, p, pats, need in EXPLORE] + NEW)
ARMS = ("default", "tools", "lean")
TOOLS = ["--tools", "Read,Bash,Grep,Glob"]
DENY = "Edit,Write,NotebookEdit,Agent,Task,WebFetch,WebSearch"   # lace-8 narrows it per arm
SWITCHES = ["--strict-mcp-config", "--disable-slash-commands", "--setting-sources", ""]


def flags(arm: str) -> list[str]:
    return {"default": [], "tools": TOOLS, "lean": TOOLS + SWITCHES}[arm]


def graded(answer: str, pats: list[str], need: int) -> tuple[int, bool]:
    hits = sum(bool(re.search(p, answer, re.I | re.M)) for p in pats)
    return hits, hits >= need


def one(arm: str, qid: str, kind: str, prompt: str, pats: list[str], need: int, root: Path, model: str) -> dict:
    cmd = ["claude", "-p", prompt, "--output-format", "json", "--model", model,
           *(["--disallowedTools", DENY] if DENY else []),
           "--allowedTools", READ_BASH, *flags(arm)]
    row = {"arm": arm, "q": qid, "kind": kind, "model": model}
    try:
        done = subprocess.run(cmd, cwd=str(root), capture_output=True, text=True, timeout=420, stdin=subprocess.DEVNULL)
        res = json.loads(done.stdout.strip().splitlines()[-1]) if done.stdout.strip() else {}
    except subprocess.TimeoutExpired:
        return {**row, "error": "timeout 420 s"}
    except (ValueError, IndexError) as e:
        return {**row, "error": f"no json: {e}"}
    answer = str(res.get("result", ""))
    hits, right = graded(answer, pats, need)
    u = res.get("usage") or {}
    row.update(answer=answer[:600], hits=hits, right=right, usd=res.get("total_cost_usd"), turns=res.get("num_turns"),
               session=res.get("session_id"),
               tokens=sum(int(u.get(k) or 0) for k in ("input_tokens", "cache_creation_input_tokens",
                                                       "cache_read_input_tokens", "output_tokens")))
    t = transcript(root, str(res.get("session_id")))
    tax = roundtrips.tax_row(t, 5.0) if t else None
    if tax:
        row.update(priced=tax["priced"], calls=tax["calls"], find=tax["find"], tax=round(tax["tax"], 3))
    return row


def table(rows: list[dict]) -> str:
    out = ["| kind | arm | runs | right | median calls | median tokens | mean $ | $ per right |",
           "|---|---|---|---|---|---|---|---|"]
    for kind in ("lookup", "open", "all"):
        for arm in ARMS:
            rs = [r for r in rows if r["arm"] == arm and "error" not in r and kind in ("all", r.get("kind"))]
            if not rs:
                continue
            right = sum(bool(r.get("right")) for r in rs)
            usd = sum(r.get("usd") or 0 for r in rs)
            med = lambda k: statistics.median([r[k] for r in rs if r.get(k) is not None] or [0])  # noqa: E731
            out.append(f"| {kind} | {arm} | {len(rs)} | {right}/{len(rs)} | {med('turns'):.0f} | {med('tokens'):,.0f} | "
                       f"{usd / len(rs):.4f} | {(usd / right) if right else float('nan'):.4f} |")
    out += ["", "| question | " + " | ".join(f"{a} right" for a in ARMS) + " | " + " | ".join(f"{a} mean $" for a in ARMS) + " |",
            "|---" * (1 + 2 * len(ARMS)) + "|"]
    for q in dict.fromkeys(r["q"] for r in rows):
        cells, money = [], []
        for arm in ARMS:
            rs = [r for r in rows if r["q"] == q and r["arm"] == arm and "error" not in r]
            cells.append(f"{sum(bool(r.get('right')) for r in rs)}/{len(rs)}" if rs else "-")
            money.append(f"{sum(r.get('usd') or 0 for r in rs) / len(rs):.4f}" if rs else "-")
        out.append(f"| {q} | " + " | ".join(cells) + " | " + " | ".join(money) + " |")
    errs = [r for r in rows if "error" in r]
    if errs:
        out.append(f"\n{len(errs)} runs failed: " + "; ".join(f"{r['arm']}/{r['q']}: {r['error']}" for r in errs))
    return "\n".join(out)


def selftest() -> int:
    bad = []
    bad += ["count"] if len(ASKED) != 12 or len({q for q, *_ in ASKED}) != 12 else []
    bad += ["kinds"] if sorted({k for _, k, *_ in ASKED}) != ["lookup", "open"] else []
    bad += ["need"] if any(not 1 <= need <= len(pats) for *_, pats, need in ASKED) else []
    bad += ["flags"] if flags("lean")[-4:] != SWITCHES or flags("default") or "--tools" not in flags("tools") else []
    bad += ["grade+"] if graded("see workshop/bench/nextGHM.py", [r"nextGHM\.py"], 1) != (1, True) else []
    bad += ["grade-"] if graded("doctorGHM.py\ncoronerGHM.py", NEW[4][3], 5)[1] else []
    print("open selftest:", "PASS" if not bad else f"FAIL {bad}")
    return 1 if bad else 0


def main(argv: list[str]) -> int:
    opt = lambda k, d=None: argv[argv.index(k) + 1] if k in argv else d  # noqa: E731
    if "--selftest" in argv:
        return selftest()
    if "--table" in argv:
        print(table([json.loads(l) for l in Path(opt("--table")).read_text(encoding="utf-8").splitlines() if l.strip()]))
        return 0
    if "--out" not in argv:
        print(__doc__)
        return 2
    root, out = Path(opt("--root", "/home/user")), Path(opt("--out"))
    reps, model = int(opt("--reps", "3")), opt("--model", "haiku")
    arms = tuple(opt("--arms", ",".join(ARMS)).split(","))
    k = 0
    for rep in range(reps):
        for qid, kind, prompt, pats, need in ASKED:
            for arm in arms[k % len(arms):] + arms[:k % len(arms)]:
                row = {**one(arm, qid, kind, prompt, pats, need, root, model), "rep": rep}
                with out.open("a", encoding="utf-8") as f:
                    f.write(json.dumps(row) + "\n")
                print(json.dumps({x: row.get(x) for x in ("rep", "q", "arm", "right", "turns", "usd", "error")}), flush=True)
            k += 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
