"""one_ahead - find outcome claims an agent made BEFORE any tool output in that turn could have shown them.

Card magicians' one-ahead principle: announce the next card before you have seen it, then make the evidence
catch up. In a transcript the same move is an assistant sentence like "all tests pass" or "planted 8, caught 8"
written in a turn where no tool result has yet shown a pass. The tool streams session transcripts, cuts them
into turns (a turn starts at each message the user typed; a subagent's prompt starts its only turn), and for each
assistant text sentence that asserts an outcome checks whether a tool result EARLIER in the same turn carried
outcome evidence:
  BACKED        evidence came first
  AHEAD-CAUGHT  no evidence yet when it was written, but a later result in the turn showed some
  AHEAD-NEVER   no tool result in the whole turn ever showed outcome evidence
Heuristic by design: it reads words, not meaning; read the flagged sentences before concluding anything.

    python one_ahead.py --root PROJECT_DIR [--sub] [--session PREFIX] [--examples 8] [--json]
    python one_ahead.py --selftest
Exit 0, 2 bad args.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import tempfile
from pathlib import Path

CLAIM = re.compile(r"(?i)\b(?:all (?:\d+ )?(?:tests|checks|selftests) (?:pass(?:ed)?|green)|tests? (?:pass(?:ed)?|are green)"
                   r"|selftest ok|\d+ passed|fail:? 0\b|planted \d+, caught \d+|\d+/\d+ pass|exit(?: code)? 0\b"
                   r"|everything (?:passes|is green))")
EVIDENCE = re.compile(r"(?i)(\b\d+ passed\b|\bPASS\b|SELFTEST OK|FAIL:? 0\b|planted \d+, caught \d+|\bKILLED\b"
                      r"|exit(?: code)?[ =:]*0\b|\bOK\b)")
# "If everything passes, I'll land it" is a plan, not a claim (live run 2026-10-16: 3 of 11 flags were these)
HYPOTHETICAL = re.compile(r"(?i)\b(?:if|once|unless|until|should|would|will|expect(?:ed)?|must)\b|'ll\b")
# a typed or notification message opening a turn counts as evidence only with these (a bare "ok" does not)
STRONG = re.compile(r"(?i)(\b\d+ passed\b|SELFTEST OK|\bFAIL:? 0\b|planted \d+, caught \d+)")
SECRET = re.compile(r"(sk-[A-Za-z0-9_-]{16,}|gh[pousr]_[A-Za-z0-9]{20,}|AKIA[A-Z0-9]{16}|\b[PA]K[A-Z0-9]{16,}\b"
                    r"|[\w.+-]+@[\w-]+\.[A-Za-z]{2,}[\w.-]*)")


def _text(c) -> str:
    if isinstance(c, str):
        return c
    if isinstance(c, list):
        return " ".join(x.get("text", "") if isinstance(x, dict) else str(x) for x in c)
    return ""


def events(path: Path):
    """Yield ("turn", line, text) | ("result", line, text) | ("claim", line, sentence) in file order."""
    with open(path, encoding="utf-8", errors="replace") as fh:
        for n, raw in enumerate(fh, 1):
            if '"user"' not in raw and '"assistant"' not in raw:
                continue
            try:
                rec = json.loads(raw)
            except json.JSONDecodeError:
                continue
            c = (rec.get("message") or {}).get("content")
            if rec.get("type") == "user":
                if isinstance(c, str):
                    yield ("turn", n, c)
                elif isinstance(c, list):
                    if any(isinstance(b, dict) and b.get("type") == "tool_result" for b in c):
                        for b in c:
                            if isinstance(b, dict) and b.get("type") == "tool_result":
                                yield ("result", n, _text(b.get("content")))
                    elif any(isinstance(b, dict) and b.get("type") == "text" for b in c):
                        yield ("turn", n, _text(c))
            elif rec.get("type") == "assistant" and isinstance(c, list):
                for b in c:
                    if isinstance(b, dict) and b.get("type") == "text":
                        for sent in re.split(r"(?<=[.!?])\s+|\n+", b.get("text", "")):
                            if CLAIM.search(sent) and not HYPOTHETICAL.search(sent):
                                yield ("claim", n, sent.strip())


def audit(files: list) -> dict:
    rows, per = [], {}
    for f in files:
        sid = f.parent.parent.name[:8] + "/" + f.stem[:14] if f.parent.name == "subagents" else f.stem[:8]
        turn_claims, seen = [], False

        def close():
            for line, sent, backed in turn_claims:
                lab = "BACKED" if backed else ("AHEAD-CAUGHT" if seen else "AHEAD-NEVER")
                rows.append({"session": sid, "line": line, "label": lab,
                             "sentence": SECRET.sub("<masked>", " ".join(sent.split()))[:160]})
                per.setdefault(sid, {"BACKED": 0, "AHEAD-CAUGHT": 0, "AHEAD-NEVER": 0})[lab] += 1
        for ev in events(f):
            if ev[0] == "turn":
                close()
                # a turn opened by a message that itself carries evidence (a subagent's task notification with
                # its test output, or Max pasting a green run) starts with evidence (live run 2026-10-16)
                turn_claims, seen = [], bool(STRONG.search(ev[2]))
            elif ev[0] == "result":
                seen = seen or bool(EVIDENCE.search(ev[2]))
            else:
                turn_claims.append((ev[1], ev[2], seen))
        close()
    tot = {k: sum(v[k] for v in per.values()) for k in ("BACKED", "AHEAD-CAUGHT", "AHEAD-NEVER")}
    return {"rows": rows, "per": per, "total": tot}


def main(argv: list) -> int:
    ap = argparse.ArgumentParser(description="outcome claims written before any evidence in the turn")
    ap.add_argument("--root")
    ap.add_argument("--sub", action="store_true")
    ap.add_argument("--session")
    ap.add_argument("--examples", type=int, default=8)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return _selftest()
    if not a.root or not Path(a.root).is_dir():
        print("bad args: --root must be the transcripts folder", file=sys.stderr)
        return 2
    root = Path(a.root)
    files = sorted(root.glob("*.jsonl")) + (sorted(root.glob("*/subagents/*.jsonl")) if a.sub else [])
    if a.session:
        files = [f for f in files if f.name.startswith(a.session) or f.parent.parent.name.startswith(a.session)]
    r = audit(files)
    if a.json:
        print(json.dumps({"per": r["per"], "total": r["total"]}))
        return 0
    t = r["total"]
    n = sum(t.values())
    print(f"one-ahead-claims: {n} outcome claims in {len(files)} transcripts: BACKED {t['BACKED']}, "
          f"AHEAD-CAUGHT {t['AHEAD-CAUGHT']}, AHEAD-NEVER {t['AHEAD-NEVER']}"
          + (f"  ({100 * (n - t['BACKED']) / n:.1f}% ahead of their evidence)" if n else ""))
    for sid, v in sorted(r["per"].items(), key=lambda kv: -kv[1]["AHEAD-NEVER"])[:12]:
        if v["AHEAD-NEVER"] or v["AHEAD-CAUGHT"]:
            print(f"  {sid:24s} backed {v['BACKED']:4d}  ahead-caught {v['AHEAD-CAUGHT']:3d}  ahead-never {v['AHEAD-NEVER']:3d}")
    for row in [x for x in r["rows"] if x["label"] == "AHEAD-NEVER"][:a.examples]:
        print(f"  e.g. {row['session']} L{row['line']}: {row['sentence']}")
    return 0


def audit_one(root: Path, recs: list) -> dict:
    f = root / "one.jsonl"
    f.write_text("\n".join(json.dumps(r) for r in recs) + "\n", encoding="utf-8")
    return audit([f])


def _selftest() -> int:
    ok = {}
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        A = lambda t: {"type": "assistant", "message": {"content": [{"type": "text", "text": t}]}}
        R = lambda t: {"type": "user", "message": {"content": [{"type": "tool_result", "content": t}]}}
        U = lambda t: {"type": "user", "message": {"content": t}}
        recs = [U("run the tests"), A("Running them now. All tests pass."),                # turn 1: ahead, caught later
                R("12 passed in 0.3s"), A("Done: 12 passed."),                              # backed
                U("and the plants?"), A("Planted 8, caught 8."),                            # turn 2: never
                R("Traceback: boom"),
                U("ok"), R("SELFTEST OK"), A("Selftest ok as shown.")]                      # turn 3: backed
        (root / "s1.jsonl").write_text("\n".join(json.dumps(r) for r in recs) + "\n", encoding="utf-8")
        r = audit([root / "s1.jsonl"])
        labs = [x["label"] for x in r["rows"]]
        ok["a claim before any result, evidence later in the turn, is AHEAD-CAUGHT"] = labs[0] == "AHEAD-CAUGHT"
        ok["a claim after a passing result is BACKED"] = labs[1] == "BACKED" and labs[3] == "BACKED"
        ok["a claim in a turn whose results never show a pass is AHEAD-NEVER"] = labs[2] == "AHEAD-NEVER"
        ok["evidence does not carry across a new typed message"] = r["total"] == {"BACKED": 2, "AHEAD-CAUGHT": 1,
                                                                                    "AHEAD-NEVER": 1}
        ok["plain chat without outcome words is not a claim"] = len(labs) == 4
        r3 = audit_one(root, [U("go"), A("If everything passes, I'll land it."), A("Once all tests pass we push.")])
        ok["a conditional or future sentence is not a claim"] = sum(r3["total"].values()) == 0
        r2 = audit_one(root, [U("<task-notification> agent done: 41 passed </task-notification>"),
                              A("The agent's suite: 41 passed.")])
        ok["evidence in the message that opens the turn backs the claim"] = r2["total"]["BACKED"] == 1
        ok["a failing result is not evidence"] = not EVIDENCE.search("Traceback: boom")
        ok["exit 2 without a root"] = main([]) == 2
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    print("SELFTEST " + ("OK" if all(ok.values()) else "FAILED"))
    return 0 if all(ok.values()) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
