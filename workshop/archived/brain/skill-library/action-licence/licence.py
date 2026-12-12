"""licence - may I do this action now? One answer from three skills: approval-ledger, intent-sorter, consent-scope.

Before an action that needs Max's say-so (install a hook, delete branches, edit a rule, push to main), this:
  1. finds his answers in the transcripts whose reply or question shares the action's key words (approval-ledger)
  2. reads the newest one's reply: an order, a question, an approval with a limit, a condition (intent-sorter)
  3. if targets are given, checks his words scope exactly those targets (consent-scope)
and prints one verdict with the evidence:

  LICENSED       his newest matching answer is a plain yes / order and (with targets) the scope matches
  LIMITED        a yes with a limit or condition, or the scope is off (OVER/UNDER/NONE): act only on what he named
  REFUSED        his newest matching answer is a no
  NOT-A-YES      his newest matching reply is a question: answer it, do not act
  NOT ON RECORD  no answer of his matches: ask him (decision-menu)
Exit 0 only for LICENSED.

    python licence.py "install rule-edit-gate hook" [--targets a b c] [--days 14] [--session ID]
    python licence.py --selftest
Stdlib only; runs the three sibling scripts read-only. Peer sessions' messages are never his approval.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
LEDGER, INTENT, CONSENT = (HERE / "approval-ledger" / "ledger.py", HERE / "intent-sorter" / "intent.py",
                           HERE / "consent-scope" / "consent.py")
STOP = set("the and for with that this then them from into onto your mine will shall should could would "
           "please just also all any some now its was are can you not but yes".split())


def keywords(action: str) -> list:
    return [w for w in re.findall(r"[\w./:-]{3,}", action.lower()) if w not in STOP]


def run(script: Path, *args) -> tuple:
    p = subprocess.run([sys.executable, "-I", str(script), *args], capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    return p.returncode, p.stdout


def intent_label(text: str) -> str:
    """intent.py prints a '---' line, then '  LABEL   text' per sentence; the first label is the reply's lead."""
    out = run(INTENT, text)[1]
    return next((l.split()[0] for l in out.splitlines() if l.strip() and not l.startswith("---")), "")


def matching(rows: list, keys: list) -> list:
    """Rows sharing at least half the key words; most key words first, then newest."""
    need = max(1, (len(keys) + 1) // 2)
    score = lambda r: sum(bool(re.search(rf"\b{re.escape(k)}\b", (r["to"] + " " + r["reply"]).lower())) for k in keys)
    return sorted((r for r in rows if score(r) >= need), key=lambda r: (score(r), r["when"]), reverse=True)


def verdict(row, intent_label: str, consent_word) -> str:
    if row is None:
        return "NOT ON RECORD"
    if row["kind"] == "NO":
        return "REFUSED"
    if intent_label == "QUESTION":
        return "NOT-A-YES"
    if row["kind"] == "PARTIAL" or intent_label in ("APPROVAL-LIMIT", "CONDITIONAL") \
            or consent_word in ("OVER", "UNDER", "NONE"):
        return "LIMITED"
    return "LICENSED"


def _selftest() -> bool:
    ok = {}
    y = {"when": "2026-10-27T01:00", "kind": "YES", "reply": "yes install it", "to": "Install rule-edit-gate as a hook?"}
    ok["keywords drop stop words"] = keywords("install the rule-edit-gate hook") == ["install", "rule-edit-gate", "hook"]
    ok["matching needs half the key words"] = matching([y], ["install", "hook", "zzz"]) == [y] and \
        matching([y], ["zzz", "qqq", "hook"]) == []
    ok["newest match first"] = matching([y, dict(y, when="2026-10-28T00:00", kind="NO")], ["hook"])[0]["kind"] == "NO"
    ok["more key words beats newer"] = matching([y, dict(y, when="2026-10-28T00:00", reply="ok", to="a hook")],
                                                ["install", "hook"])[0] is y
    ok["plain yes + order -> LICENSED"] = verdict(y, "APPROVAL", None) == "LICENSED"
    ok["consent OVER -> LIMITED"] = verdict(y, "APPROVAL", "OVER") == "LIMITED"
    ok["yes but -> LIMITED"] = verdict(dict(y, kind="PARTIAL"), "APPROVAL-LIMIT", None) == "LIMITED"
    ok["no -> REFUSED"] = verdict(dict(y, kind="NO"), "ORDER", None) == "REFUSED"
    ok["question -> NOT-A-YES"] = verdict(y, "QUESTION", None) == "NOT-A-YES"
    ok["nothing -> NOT ON RECORD"] = verdict(None, "", None) == "NOT ON RECORD"
    ok["sibling scripts present"] = all(p.is_file() for p in (LEDGER, INTENT, CONSENT))
    ok["intent-sorter reachable"] = intent_label("yes push it, but is the check green?") == "QUESTION" \
        and intent_label("yes push it") == "APPROVAL"
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv: list) -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if "--selftest" in argv:
        return 0 if _selftest() else 1
    if not argv or argv[0].startswith("-"):
        print(__doc__)
        return 2
    action = argv[0]
    opt = lambda k, d="": argv[argv.index(k) + 1] if k in argv and argv.index(k) + 1 < len(argv) else d
    targets = [a for a in argv[argv.index("--targets") + 1:] if not a.startswith("--")] if "--targets" in argv else []
    keys = keywords(action)
    with tempfile.TemporaryDirectory() as td:
        out = Path(td) / "rows.jsonl"
        args = ["--days", opt("--days", "14"), "--out", str(out)] + (["--session", opt("--session")] if opt("--session") else [])
        run(LEDGER, *args)
        rows = [json.loads(l) for l in out.read_text(encoding="utf-8").splitlines() if l.strip()] if out.exists() else []
    hits = matching(rows, keys)
    row = hits[0] if hits else None
    label = intent_label(row["reply"]) if row else ""
    cw = None
    if row and targets:
        code, cout = run(CONSENT, row["reply"], "--", *targets)
        cw = (cout.split() or ["NONE"])[0]
    v = verdict(row, label, cw)
    print(f"{v}  action: {action}   key words: {', '.join(keys)}")
    if row:
        print(f"  newest matching answer {row['when']} session {row['session']}: {row['kind']} / {label}"
              + (f" / scope {cw}" if cw else ""))
        print(f"    he said: \"{row['reply'][:160]}\"\n    to: {row['to'][:200]}")
    for r in hits[1:4]:
        print(f"  earlier: {r['when']} {r['kind']:<7} \"{r['reply'][:70]}\"")
    print(f"  {len(hits)} matching answer(s) of {len(rows)} in the window")
    if v != "LICENSED":
        print("  -> do not act on more than he named; ask him if unsure (decision-menu)")
    return 0 if v == "LICENSED" else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
