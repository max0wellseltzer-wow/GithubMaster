"""Did this session pass its spending limit? A Stop hook that says so once, to the owner, and names the handbrief.

    Stop hook:  python -S -B .claude/hooks/budget_cap.py      (the hook's JSON on stdin)
    python budget_cap.py <transcript.jsonl>                   the spend it would compare, and where it came from

The limit is GHM_CAP_USD in the settings' env, in dollars. The spend is the larger of two numbers that each fall
short of it: the transcript's requests, the session's and its helpers' (the `subagents/` folder beside it), priced
by bill.py (budget.bill) at GHM_CAP_USD_IN and GHM_CAP_USD_OUT dollars per million tokens; and Claude Code's own
total in the transcript (the last `cost-state` event's totalCostUSD, which counts a compaction's call too but is
written as a run ends). With neither it is silent. Past the limit it prints one systemMessage (shown to the owner,
not put in the model's context) and writes the session's id to .claude/budget-cap.said, so it never says it twice.
It never blocks a reply and never stops a run: it exits 0 whatever goes wrong. Standard library only.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "budget.bill")]      # installed: beside it. In GithubMaster: its piece
try:
    import bill  # noqa: E402
except ImportError:   # bill.py gone: price nothing, and the hook still exits 0 (Claude Code's own total still counts)
    bill = None

SAID = Path(".claude") / "budget-cap.said"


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


def spent(transcript: Path, usd_in: float = 0.0, usd_out: float = 0.0) -> tuple[float | None, str]:
    """(dollars spent so far, where the number came from); None when it cannot be known. Both sources fall short:
    the requests (with a /compact's own call once bill.py finds it in the running total, which lags) and Claude
    Code's cost-state, written as a run
    ends, after the Stop hook, so it leaves out the run in progress. The larger of the two is taken."""
    own, found = own_total(transcript), []
    if own is not None:
        found.append((own, "Claude Code's own total as of the last run that ended"))
    if usd_in and usd_out and bill:
        got = bill.read(transcript)  # its requests, its helpers (subagents/ beside it, once) and a /compact's call
        total = {kind: sum(turn[kind] for turn in [*got["turns"], got["helpers"], got.get("unseen") or {}] if turn)
                 for kind in bill.KINDS}
        found.append(((bill.units(total) * usd_in + total["output"] * usd_out) / 1e6, "its requests at the prices given"))
    return max(found) if found else (None, "the transcript holds no cost-state and no prices are given")


def reply(told: dict, env: dict) -> str | None:
    """The one line to show, or None: under the limit, already said, no limit, or no spend known."""
    limit, path = number(env.get("GHM_CAP_USD")), Path(str(told.get("transcript_path") or ""))
    if not limit or not path.is_file():
        return None
    said = Path(env.get("CLAUDE_PROJECT_DIR") or told.get("cwd") or ".") / SAID
    session = str(told.get("session_id") or path.stem)
    if said.is_file() and session in said.read_text(encoding="utf-8").split():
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
