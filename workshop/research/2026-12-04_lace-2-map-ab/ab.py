"""ab - does a card at session start cut discovery cost at a multi-repo root? One headless session per question.

    python -I -B ab.py --cards <dir> --root /home/user --reps 3 --out rows.jsonl [--model haiku]
    python -I -B ab.py --table rows.jsonl

Arms: bare (no hook, as a multi-repo cloud session starts today), fractal (<dir>/card_fractal.txt: every repo's fractal
root card, the lace as it is) and map (<dir>/card_map.txt: mapcard.py's plain map). A card is given to one run only,
by `claude -p --settings` with a SessionStart hook that prints it: nothing is installed. Each question is graded by
code (every pattern must match the answer). The arm order rotates per question and rep, so no arm always runs first.
Each run is priced from its own transcript with roundtrips.py (same weights as usageGHM) and gets its discovery tax.
Only this process's own child is ever stopped (subprocess timeout): nothing is killed by name.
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
import roundtrips  # noqa: E402

QUESTIONS = [
    ("cache-weight", "In the GithubMaster repo, which Python file prices a cache read for the 5.5 models, and at what "
                     "weight relative to fresh input? Answer in one line: the file path and the number.",
     [r"usageGHM", r"0?\.05\b"]),
    ("assay-check", "What exact command must print ASSAY TESTS PASS before work in the assay repo is finished? "
                    "Answer in one line with the command only.", [r"test_assay\.py"]),
    ("brace-count", "How many .brace files are in the brain repo's fractal-memory/braces folder? Answer with the number "
                    "and nothing else.", [r"^\D*\b6\b"]),
    ("gate-file", "In GithubMaster, which file lists the commands its pre-commit gate must pass? Answer in one line "
                  "with the path.", [r"config/checks\.txt"]),
]
# Version 2: open questions about what exists. Right = at least NEED of the patterns appear (any of several real files).
EXPLORE = [
    ("what-prices-tokens", "Which files in these repos already measure or price the tokens a Claude Code session "
                           "spends? List the file paths you found, one per line.",
     [r"usageGHM\.py", r"bill\.py", r"budget_meter\.py", r"roundtrips\.py", r"fresh_start\.py", r"usage_window\.py"], 3),
    ("what-maps-start", "What already exists in these repos to give a session a short map or card of a repo when it "
                        "starts? List the file paths you found, one per line.",
     [r"graph_map\.py", r"firstlook_repo\.py", r"session_start\.py"], 2),   # no name a card prints (fair)
]
READ_BASH = ",".join(f"Bash({v}:*)" for v in ("find", "grep", "ls", "cat", "head", "tail", "wc", "git ls-files",
                                               "git log", "rg", "tree", "sed -n"))
ARMS = ("bare", "fractal", "map")


def settings_for(arm: str, cards: Path) -> list[str]:
    if arm == "bare":
        return []
    hook = {"hooks": {"SessionStart": [{"hooks": [{"type": "command", "command": f"cat {cards / f'card_{arm}.txt'}",
                                                     "timeout": 30}]}]}}
    return ["--settings", json.dumps(hook)]


def transcript(root: Path, session: str) -> Path | None:
    folder = Path.home() / ".claude" / "projects" / re.sub(r"[^A-Za-z0-9]", "-", str(root))
    f = folder / f"{session}.jsonl"
    return f if f.is_file() else None


def one(arm: str, qid: str, prompt: str, pats: list[str], root: Path, cards: Path, model: str,
        need: int | None = None, readbash: bool = False) -> dict:
    cmd = ["claude", "-p", prompt, "--output-format", "json", "--model", model,
           "--disallowedTools", "Edit,Write,NotebookEdit,Agent,Task,WebFetch,WebSearch", *settings_for(arm, cards)]
    cmd += ["--allowedTools", READ_BASH] if readbash else []
    row = {"arm": arm, "q": qid, "model": model}
    try:
        done = subprocess.run(cmd, cwd=str(root), capture_output=True, text=True, timeout=420, stdin=subprocess.DEVNULL)
        res = json.loads(done.stdout.strip().splitlines()[-1]) if done.stdout.strip() else {}
    except subprocess.TimeoutExpired:
        return {**row, "error": "timeout 420 s"}
    except (ValueError, IndexError) as e:
        return {**row, "error": f"no json: {e}"}
    answer = str(res.get("result", ""))
    hits = sum(bool(re.search(p, answer, re.I | re.M)) for p in pats)
    row.update(answer=answer[:600], hits=hits, right=hits >= (need or len(pats)),
               usd=res.get("total_cost_usd"), turns=res.get("num_turns"), session=res.get("session_id"))
    t = transcript(root, str(res.get("session_id")))
    tax = roundtrips.tax_row(t, 5.0) if t else None
    if tax:
        row.update(priced=tax["priced"], calls=tax["calls"], find=tax["find"], tax=round(tax["tax"], 3))
    return row


def table(rows: list[dict]) -> str:
    out = ["| arm | runs | right | median priced | median calls | median find calls | median tax | mean $ | $ per right |",
           "|---|---|---|---|---|---|---|---|---|"]
    for arm in ARMS:
        rs = [r for r in rows if r["arm"] == arm and "error" not in r]
        if not rs:
            continue
        right = sum(bool(r.get("right")) for r in rs)
        med = lambda k: statistics.median([r[k] for r in rs if r.get(k) is not None] or [0])  # noqa: E731
        usd = sum(r.get("usd") or 0 for r in rs)
        out.append(f"| {arm} | {len(rs)} | {right}/{len(rs)} | {med('priced'):,.0f} | {med('calls'):.0f} | "
                   f"{med('find'):.0f} | {100 * med('tax'):.0f}% | {usd / len(rs):.4f} | "
                   f"{(usd / right) if right else float('nan'):.4f} |")
    errs = [r for r in rows if "error" in r]
    if errs:
        out.append(f"\n{len(errs)} runs failed: " + "; ".join(f"{r['arm']}/{r['q']}: {r['error']}" for r in errs))
    return "\n".join(out)


def main(argv: list[str]) -> int:
    opt = lambda k, d=None: argv[argv.index(k) + 1] if k in argv else d  # noqa: E731
    if "--table" in argv:
        rows = [json.loads(l) for l in Path(opt("--table")).read_text(encoding="utf-8").splitlines() if l.strip()]
        print(table(rows))
        return 0
    if "--cards" not in argv or "--out" not in argv:
        print(__doc__)
        return 2
    cards, root, out = Path(opt("--cards")), Path(opt("--root", "/home/user")), Path(opt("--out"))
    reps, model = int(opt("--reps", "3")), opt("--model", "haiku")
    v2 = "--v2" in argv                      # read-only Bash allowed, and the open questions added
    asked = [(q, p, pats, None) for q, p, pats in QUESTIONS] + (EXPLORE if v2 else [])
    k = 0
    for rep in range(reps):
        for qi, (qid, prompt, pats, need) in enumerate(asked):
            order = ARMS[k % 3:] + ARMS[:k % 3]
            k += 1
            for arm in order:
                row = one(arm, qid, prompt, pats, root, cards, model, need, v2)
                row["v"] = 2 if v2 else 1
                row["rep"] = rep
                with out.open("a", encoding="utf-8") as f:
                    f.write(json.dumps(row) + "\n")
                print(json.dumps({x: row.get(x) for x in ("rep", "q", "arm", "right", "priced", "calls", "usd", "error")}),
                      flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
