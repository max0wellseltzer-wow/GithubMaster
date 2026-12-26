"""Did this session pass its spending limit? A Stop hook that says so once, to the owner, and names the handbrief.

    Stop and UserPromptSubmit hook:  python -S -B .claude/hooks/budget_cap.py      (the hook's JSON on stdin)
    python budget_cap.py <transcript.jsonl>                   the spend it would compare, and where it came from

The limit is the dollars the owner starts a message with (`cap: 5`, this session's own; `cap: 0` lifts it), or else
GHM_CAP_USD in the settings' env. The spend is the larger of two numbers that each fall short of it: the transcript's
requests, the session's and its helpers' (the `subagents/` folder beside it), priced by bill.py (budget.bill) at the
list prices in prices.json, or at GHM_CAP_USD_IN and GHM_CAP_USD_OUT dollars per million tokens when both are given;
and Claude Code's own total in the transcript (the last `cost-state` event's totalCostUSD, which counts a
compaction's call too but is written as a run ends). With neither it is silent. Past the limit it prints one
systemMessage (shown to the owner, not put in the model's context) and writes the session's id to budget-cap.said in
the git folder (.claude/ where there is none), so it never says it twice.
It never blocks a reply and never stops a run: it exits 0 whatever goes wrong. Standard library only.
"""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "budget.bill")]      # installed: beside it. In GithubMaster: its piece
try:
    import bill  # noqa: E402
except ImportError:   # bill.py gone: price nothing, and the hook still exits 0 (Claude Code's own total still counts)
    bill = None

SAID = Path(".claude") / "budget-cap.said"


def said_file(top: Path) -> Path:
    """The file that remembers who was told and whose cap is what: in the git folder, where it is never untracked work
    (a worktree's `.git` is a file that names its own), or in .claude/ without git."""
    git = Path(top) / ".git"
    try:
        found = re.match(r"gitdir:\s*(.+)", git.read_text(encoding="utf-8")) if git.is_file() else None
    except OSError:
        found = None
    git = Path(top) / found[1].strip() if found else git
    return git / SAID.name if git.is_dir() else Path(top) / SAID


def number(text: str | None) -> float:
    try:
        value = float(text or 0)
    except ValueError:
        return 0.0
    return value if value > 0 else 0.0               # nan is not over 0, so it is no limit


def dollars(value: float) -> str:
    """$15.92, $0.61, $0.000001: cents from a dollar up, else the digits a small number needs (never 1e-06)."""
    return f"${value:,.2f}" if value >= 0.995 else "$" + f"{value:.6f}".rstrip("0").rstrip(".")


def own_total(transcript: Path) -> float | None:
    """Claude Code's own running cost of the session (the last cost-state event), or None when it wrote none."""
    found = None
    for line in transcript.read_text(encoding="utf-8", errors="replace").splitlines():
        if '"cost-state"' in line:
            try:
                found = float(json.loads(line)["totalCostUSD"])
            except (ValueError, KeyError, TypeError):
                continue
    return found


def at_table(got: dict) -> tuple[float, int]:
    """(dollars at prices.json's list prices, tokens of models it has no row for)."""
    priced = bill.priced(got, json.loads((bill.HERE / "prices.json").read_text(encoding="utf-8")))
    return priced["usd"], sum(priced["unpriced"].values())


def at_given(got: dict, usd_in: float, usd_out: float) -> float:
    """Dollars at the owner's own two prices. What a cache read costs beside new input is the model's own share in
    prices.json (0.05 on Opus 5.6, 0.1 on others and on a model with no row): one share for all counted some twice."""
    table, units = json.loads((bill.HERE / "prices.json").read_text(encoding="utf-8")), 0.0
    for one in got["requests"] + got["unseen_requests"]:
        rate = bill.price_of(table, one["model"]) or {"in": 1.0, "read": bill.UNITS["read"]}
        units += (one["input"] + one["cache_read"] * rate["read"] / rate["in"] + one["cache_write_5m"] * bill.UNITS["write_5m"]
                  + one["cache_write_1h"] * bill.UNITS["write_1h"]) * usd_in + one["output"] * usd_out
    return units / 1e6


def spent(transcript: Path, usd_in: float = 0.0, usd_out: float = 0.0) -> tuple[float | None, str]:
    """(dollars spent so far, where the number came from); None when it cannot be known. Both sources fall short:
    the requests (with a /compact's own call once bill.py finds it in the running total, which lags) and Claude
    Code's cost-state, written as a run
    ends, after the Stop hook, so it leaves out the run in progress. The larger of the two is taken."""
    own, found = own_total(transcript), []
    if own is not None:
        found.append((own, "Claude Code's own total as of the last run that ended"))
    if bill:
        got = bill.read(transcript)  # its requests, its helpers (subagents/ beside it, once) and a /compact's call
        if usd_in and usd_out:
            found.append((at_given(got, usd_in, usd_out), "its requests at the prices given"))
        else:
            usd, left = at_table(got)
            if usd:
                found.append((usd, "its requests at list prices" + (f", without {left:,} tokens of a model with no price" if left else "")))
    return max(found) if found else (None, "the transcript holds no cost-state and no request with a known price")


def reply(told: dict, env: dict) -> str | None:
    """The one line to show, or None: under the limit, already said, no limit, or no spend known. At a prompt: only
    the answer to the owner's own `cap: <dollars>`, which is kept for this session and starts the count of telling anew."""
    path = Path(str(told.get("transcript_path") or ""))
    said = said_file(Path(env.get("CLAUDE_PROJECT_DIR") or told.get("cwd") or "."))
    session = str(told.get("session_id") or path.stem)
    words = said.read_text(encoding="utf-8").split() if said.is_file() else []
    if told.get("hook_event_name") == "UserPromptSubmit":
        asked = re.match(r"\s*cap:\s*\$?(\d+(?:\.\d+)?)(?![\w%])", str(told.get("prompt") or ""), re.I)
        if not asked:
            return None
        said.parent.mkdir(parents=True, exist_ok=True)
        said.write_text("\n".join([w for w in words if w != session and not w.startswith(f"cap:{session}=")]
                                  + [f"cap:{session}={asked[1]}"]) + "\n", encoding="utf-8")
        return (f"budget.cap: you are told once when this session has spent {dollars(float(asked[1]))}." if float(asked[1])
                else "budget.cap: no limit for this session.")
    own = [w.split("=", 1)[1] for w in words if w.startswith(f"cap:{session}=")]
    limit = number(own[-1] if own else env.get("GHM_CAP_USD"))
    if not limit or not path.is_file() or session in words:
        return None
    cost, source = spent(path, number(env.get("GHM_CAP_USD_IN")), number(env.get("GHM_CAP_USD_OUT")))
    if cost is None or cost <= limit:
        return None
    said.parent.mkdir(parents=True, exist_ok=True)
    with said.open("a", encoding="utf-8") as kept:
        kept.write(session + "\n")
    brief = ("the handbrief is written at every reply's end (packet.handbrief): /clear now and the next session starts "
             "from it" if env.get("GHM_PACKET") == "brief" else
             "install packet.handbrief, so a /clear starts the next session from a handbrief")
    return f"budget.cap: this session has spent {dollars(cost)} ({source}), past its limit of {dollars(limit)}. To go on, {brief}."


if __name__ == "__main__":
    if sys.argv[1:2] in (["-h"], ["--help"]):
        print(__doc__)
        sys.exit(0)
    if sys.argv[1:]:
        print(spent(Path(sys.argv[1]), number(os.environ.get("GHM_CAP_USD_IN")), number(os.environ.get("GHM_CAP_USD_OUT"))))
        sys.exit(0)
    try:
        line = reply(json.loads(sys.stdin.buffer.read().decode("utf-8", "replace") or "{}"), dict(os.environ))
        if line:
            print(json.dumps({"systemMessage": line}))
    except Exception:          # a cap that breaks a reply is worse than no cap
        pass
    sys.exit(0)
