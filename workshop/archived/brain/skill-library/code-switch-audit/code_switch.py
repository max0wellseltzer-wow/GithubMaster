"""code_switch - find shell commands written in the wrong language for the shell they were sent to, and their cost.

Linguists call switching languages mid-utterance code-switching. Agent sessions on Windows do it with shells: a
PowerShell-dialect command sent to the Bash tool, or a POSIX-dialect one sent to the PowerShell tool. This tool
streams session transcripts, classifies every Bash / PowerShell tool call's command by dialect markers, pairs each
call with its tool result (by tool_use_id), and reports the mismatch count and the ERROR RATE of mismatched calls
against matched ones (with the relative risk), per session and per marker.

    python code_switch.py --root PROJECT_DIR [--sub] [--session PREFIX] [--examples 5] [--json]
    python code_switch.py --selftest

Dialect of a command = the side with more marker hits (PS: $env:, Verb-Noun cmdlets, -ErrorAction, $null, here-
strings @' '@, backtick line continuation; POSIX: export X=, 2>/dev/null, here-docs <<, if/then/fi, for/do/done,
grep/sed/awk/head/tail/xargs pipes, $(...) with POSIX tools, &&/|| chains - which Windows PowerShell 5.1 rejects).
A tie or no markers = NEUTRAL (not counted as matched or mismatched). Examples print masked and cut to 120 chars.
Exit 0, 2 bad args.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import tempfile
from pathlib import Path

PS = {"$env:": r"\$env:\w+", "cmdlet": r"\b(?:Get|Set|New|Remove|Select|Where|ForEach|Write|Test|Start|Stop|Out|"
      r"Invoke|Measure|Sort|Copy|Move|Join|Split|Import|Export|ConvertTo|ConvertFrom)-[A-Z][A-Za-z]+",
      "-ErrorAction": r"-ErrorAction\b", "$null": r"\$null\b", "here-string": r"@['\"]\s*$|^\s*['\"]@",
      "backtick-continuation": r"`\s*$", "$true/$false": r"\$(?:true|false)\b"}
POSIX = {"export": r"(?:^|[;&|]\s*)export\s+\w+=", "/dev/null": r"/dev/null", "heredoc": r"<<-?\s*['\"]?\w+",
         "if-then-fi": r"\bthen\b[\s\S]*\bfi\b", "for-do-done": r"\bdo\b[\s\S]*\bdone\b",
         "posix-tools": r"\|\s*(?:grep|sed|awk|head|tail|xargs|wc|cut|sort|uniq|tr)\b",
         "&&/||": r"&&|\|\|", "$(...)": r"\$\((?:ls|cat|find|grep|date|pwd|dirname|basename)\b"}
PS_RX = {k: re.compile(v, re.M) for k, v in PS.items()}
POSIX_RX = {k: re.compile(v, re.M) for k, v in POSIX.items()}
TOOL_DIALECT = {"Bash": "POSIX", "PowerShell": "PS"}
SECRET = re.compile(r"(sk-[A-Za-z0-9_-]{16,}|gh[pousr]_[A-Za-z0-9]{20,}|AKIA[A-Z0-9]{16}|\b[PA]K[A-Z0-9]{16,}\b"
                    r"|[\w.+-]+@[\w-]+\.[A-Za-z]{2,}[\w.-]*)")


QUOTED = re.compile(r"\"(?:[^\"\\]|\\.)*\"|'[^']*'")      # multi-line quotes too (python -c "...")


def dialect(cmd: str) -> tuple[str, list]:
    """Markers inside quoted strings do not count: `cmd /c "a && b"` in PowerShell or `powershell -Command
    "Get-Item x"` in Bash hand the quoted text to ANOTHER shell (live run 2026-10-16: 4 of the first 17
    mismatches were cmd /c strings). Here-doc / here-string openers are read on the raw text."""
    bare = QUOTED.sub("Q", cmd)
    ps = [k for k, rx in PS_RX.items() if rx.search(cmd if k == "here-string" else bare)]
    px = [k for k, rx in POSIX_RX.items() if rx.search(cmd if k == "heredoc" else bare)]
    if len(ps) > len(px):
        return "PS", ps
    if len(px) > len(ps):
        return "POSIX", px
    return "NEUTRAL", ps + px


def audit(files: list) -> dict:
    sessions: dict = {}
    markers: dict = {}
    examples: list = []
    for f in files:
        sid = f.parent.parent.name[:8] + "/sub" if f.parent.name == "subagents" else f.stem[:8]
        s = sessions.setdefault(sid, {"calls": 0, "matched": 0, "mismatched": 0, "neutral": 0,
                                      "err_matched": 0, "err_mismatched": 0})
        pending: dict = {}
        with open(f, encoding="utf-8", errors="replace") as fh:
            for n, raw in enumerate(fh, 1):
                if '"tool_use"' not in raw and '"tool_result"' not in raw:
                    continue
                try:
                    rec = json.loads(raw)
                except json.JSONDecodeError:
                    continue
                for b in (rec.get("message") or {}).get("content") or []:
                    if not isinstance(b, dict):
                        continue
                    if b.get("type") == "tool_use" and b.get("name") in TOOL_DIALECT:
                        cmd = (b.get("input") or {}).get("command")
                        if not isinstance(cmd, str):
                            continue
                        d, mk = dialect(cmd)
                        s["calls"] += 1
                        if d == "NEUTRAL":
                            s["neutral"] += 1
                            continue
                        mis = d != TOOL_DIALECT[b["name"]]
                        s["mismatched" if mis else "matched"] += 1
                        pending[b.get("id")] = (mis, mk, b["name"], cmd, n)
                    elif b.get("type") == "tool_result" and b.get("tool_use_id") in pending:
                        mis, mk, tool, cmd, line = pending.pop(b["tool_use_id"])
                        err = bool(b.get("is_error"))
                        s["err_mismatched" if mis else "err_matched"] += err
                        if mis:
                            for k in mk:
                                m = markers.setdefault(f"{tool}<-{k}", [0, 0])
                                m[0] += 1
                                m[1] += err
                            examples.append((sid, line, tool, err, SECRET.sub("<masked>", " ".join(cmd.split()))[:120]))
    tot = {k: sum(s[k] for s in sessions.values()) for k in
           ("calls", "matched", "mismatched", "neutral", "err_matched", "err_mismatched")}
    rate_m = tot["err_mismatched"] / tot["mismatched"] if tot["mismatched"] else None
    rate_ok = tot["err_matched"] / tot["matched"] if tot["matched"] else None
    rr = (rate_m / rate_ok) if rate_m is not None and rate_ok else None
    return {"sessions": sessions, "total": tot, "err_rate_mismatched": rate_m, "err_rate_matched": rate_ok,
            "relative_risk": rr, "markers": markers, "examples": examples}


def main(argv: list) -> int:
    ap = argparse.ArgumentParser(description="shell dialect mismatches in transcripts and their error cost")
    ap.add_argument("--root")
    ap.add_argument("--sub", action="store_true")
    ap.add_argument("--session")
    ap.add_argument("--examples", type=int, default=5)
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
        print(json.dumps({k: v for k, v in r.items() if k != "examples"}))
        return 0
    t = r["total"]
    pct = lambda x: "n/a" if x is None else f"{100 * x:.1f}%"
    print(f"code-switch-audit: {t['calls']} shell calls in {len(files)} transcripts; matched {t['matched']}, "
          f"MISMATCHED {t['mismatched']}, neutral {t['neutral']}")
    rr = "n/a" if r["relative_risk"] is None else f"{r['relative_risk']:.2f}"
    print(f"  error rate mismatched {pct(r['err_rate_mismatched'])} vs matched {pct(r['err_rate_matched'])}"
          f"  relative risk {rr}" + ("   (TOO FEW mismatches - under 20 - for the risk to mean anything)"
                                     if t["mismatched"] < 20 else ""))
    for k, (n, e) in sorted(r["markers"].items(), key=lambda kv: -kv[1][0])[:10]:
        print(f"  marker {k:32s} {n:5d} calls  {e:4d} errors")
    for sid, s in sorted(r["sessions"].items(), key=lambda kv: -kv[1]["mismatched"]):
        if s["mismatched"]:
            print(f"  session {sid:14s} mismatched {s['mismatched']:4d} (errors {s['err_mismatched']})  "
                  f"matched {s['matched']:5d} (errors {s['err_matched']})")
    for ex in r["examples"][:a.examples]:
        print(f"  e.g. {ex[0]} L{ex[1]} {ex[2]} {'ERROR' if ex[3] else 'ok'}: {ex[4]}")
    return 0


def _selftest() -> int:
    ok = {}
    ok["PowerShell syntax is PS"] = dialect("Get-ChildItem -Recurse | Where-Object { $_.Length -gt 0 }")[0] == "PS"
    ok["$env: and -ErrorAction are PS"] = dialect("$env:X='1'; Remove-Item a -ErrorAction SilentlyContinue")[0] == "PS"
    ok["export and /dev/null are POSIX"] = dialect("export A=1; ls 2>/dev/null")[0] == "POSIX"
    ok["a pipe into grep is POSIX"] = dialect("git log | grep fix | head -3")[0] == "POSIX"
    ok["a plain command is NEUTRAL"] = dialect("python -m pytest tests -q")[0] == "NEUTRAL"
    ok["&& counts as POSIX"] = dialect("cd x && make")[0] == "POSIX"
    ok["&& inside a quoted cmd /c string does not count"] = dialect('cmd /c "cd /d C:\\x && init.bat"')[0] == "NEUTRAL"
    ok["a quoted PowerShell command handed over from Bash does not count"] = \
        dialect('powershell -Command "Get-ChildItem C:/x"')[0] == "NEUTRAL"
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        recs = []
        def call(i, tool, cmd, err):
            recs.append({"type": "assistant", "message": {"content": [
                {"type": "tool_use", "id": f"t{i}", "name": tool, "input": {"command": cmd}}]}})
            recs.append({"type": "user", "message": {"content": [
                {"type": "tool_result", "tool_use_id": f"t{i}", "is_error": err, "content": "x"}]}})
        call(1, "Bash", "Get-ChildItem C:/x | Select-Object Name", True)        # mismatch, error
        call(2, "Bash", "$env:A=1; Write-Host $env:A", False)                   # mismatch, ok
        call(3, "PowerShell", "cd x && python run.py", True)                    # mismatch, error
        call(4, "Bash", "ls | grep a | head -2", False)                         # matched
        call(5, "Bash", "export A=1; cat f 2>/dev/null", True)                  # matched, error
        call(6, "PowerShell", "Get-Process python | Select-Object Id", False)   # matched
        call(7, "Bash", "python x.py", True)                                    # neutral
        call(8, "Read", "Get-ChildItem", True)                                  # not a shell tool
        (root / "abcdefgh-1.jsonl").write_text("\n".join(json.dumps(r) for r in recs) + "\n", encoding="utf-8")
        r = audit(sorted(root.glob("*.jsonl")))
        t = r["total"]
        ok["counts matched, mismatched, neutral; other tools ignored"] = \
            (t["calls"], t["matched"], t["mismatched"], t["neutral"]) == (7, 3, 3, 1)
        ok["errors pair to their own call by tool_use_id"] = (t["err_mismatched"], t["err_matched"]) == (2, 1)
        ok["relative risk = (2/3) / (1/3) = 2"] = r["relative_risk"] is not None and abs(r["relative_risk"] - 2) < 1e-9
        ok["markers are keyed by tool and marker"] = r["markers"].get("PowerShell<-&&/||") == [1, 1]
        two = [{"type": "assistant", "message": {"content": [
                   {"type": "tool_use", "id": "a", "name": "Bash", "input": {"command": "Get-ChildItem | Select-Object N"}},
                   {"type": "tool_use", "id": "b", "name": "Bash", "input": {"command": "ls | grep x"}}]}},
               {"type": "user", "message": {"content": [
                   {"type": "tool_result", "tool_use_id": "b", "is_error": True, "content": "x"},
                   {"type": "tool_result", "tool_use_id": "a", "is_error": False, "content": "x"}]}}]
        (root / "zzzz-2.jsonl").write_text("\n".join(json.dumps(r) for r in two) + "\n", encoding="utf-8")
        r2 = audit([root / "zzzz-2.jsonl"])["total"]
        ok["results arriving out of order still pair by id"] = (r2["err_mismatched"], r2["err_matched"]) == (0, 1)
        ok["a tie between dialects is NEUTRAL"] = dialect("Get-Item x | grep y")[0] == "NEUTRAL"
        ok["exit 2 without a root"] = main([]) == 2
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    print("SELFTEST " + ("OK" if all(ok.values()) else "FAILED"))
    return 0 if all(ok.values()) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
