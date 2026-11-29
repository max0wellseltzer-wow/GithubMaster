"""peer_verify - re-derive a peer session's numbers and "tests green" claims before acting on them (backs peer-verify).

Two steps:
  extract PEER.txt > claims.txt   every sentence of the peer post with a number or a pass/green word becomes a
                                  claim line with an EMPTY command for you to fill in.
  verify claims.txt               re-runs each command and checks its expectation.

Claim line format (one per line, '#' lines ignored):
    <label> :: <command> :: <expectation>
Expectations:
    rc=0                    exit code equals N ("tests green")
    re:<regex>              the output matches the regex
    num:<key>=<value>       the output has "<key> = <number>" or "<key>: <number>" equal to value (default rel tol 1e-6)
    num:<key>=<value>~<tol> ... within absolute tolerance tol
    pytest:<N>              pytest summary says exactly N passed and nothing failed or errored
Verdicts per claim: VERIFIED, CONTRADICTED (with what the rerun showed), UNRUNNABLE (timeout or command not found),
UNBACKED (no command given). Overall ACT only if every claim is VERIFIED, else HOLD (exit 1).

    python peer_verify.py extract peer_post.txt > claims.txt
    python peer_verify.py verify claims.txt --timeout 600
    python peer_verify.py --selftest
"""
from __future__ import annotations

import re
import subprocess
import sys
import tempfile
from pathlib import Path

NUM = r"[-+]?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?"
CLAIMY = re.compile(r"\d|\b(green|pass(?:ed|es)?|all tests|clean|no failures?)\b", re.I)


def extract(text: str) -> list[str]:
    sents = re.split(r"(?<=[.!?])\s+|\n+", text)
    out = []
    for i, s in enumerate(s.strip() for s in sents):
        if s and CLAIMY.search(s):
            out.append(f"c{len(out) + 1} {s.replace('::', ':')[:120]} ::  :: ")
    return out


def parse(line: str):
    parts = [p.strip() for p in line.split("::")]
    if len(parts) != 3:
        raise ValueError(f"need 'label :: command :: expectation': {line!r}")
    return parts


def judge(expect: str, rc: int, out: str) -> tuple[bool, str]:
    if expect.startswith("rc="):
        want = int(expect[3:])
        return rc == want, f"rc={rc}"
    if expect.startswith("re:"):
        return bool(re.search(expect[3:], out)), "pattern " + ("found" if re.search(expect[3:], out) else "absent")
    if expect.startswith("num:"):
        key, _, val = expect[4:].partition("=")
        val, _, tol = val.partition("~")
        m = re.search(re.escape(key.strip()) + r"\s*[=:]\s*(" + NUM + ")", out)
        if not m:
            return False, f"{key.strip()} not in output"
        got, want = float(m.group(1)), float(val)
        ok = abs(got - want) <= (float(tol) if tol else 1e-6 * max(1.0, abs(want)))
        return ok, f"{key.strip()}={m.group(1)}"
    if expect.startswith("pytest:"):
        want = int(expect[7:])
        p = re.search(r"(\d+) passed", out)
        bad = re.search(r"(\d+) (failed|error)", out)
        got = int(p.group(1)) if p else 0
        return got == want and not bad, f"{got} passed" + (f", {bad.group(0)}" if bad else "")
    raise ValueError(f"unknown expectation {expect!r}")


def verify(lines: list[str], timeout: int = 600) -> list[tuple[str, str, str]]:
    res = []
    for ln in lines:
        if not ln.strip() or ln.lstrip().startswith("#"):
            continue
        label, cmd, expect = parse(ln)
        if not cmd or not expect:
            res.append((label, "UNBACKED", "no command or expectation - the claim cannot be re-derived"))
            continue
        try:
            r = subprocess.run(cmd, shell=True, capture_output=True, text=True, errors="replace", timeout=timeout)
        except subprocess.TimeoutExpired:
            res.append((label, "UNRUNNABLE", f"timeout after {timeout}s"))
            continue
        out = (r.stdout or "") + (r.stderr or "")
        if r.returncode in (127, 9009) or (r.returncode == 1 and re.search(
                r"is not recognized as an internal or external command|command not found", out, re.I)):
            res.append((label, "UNRUNNABLE", "command not found"))
            continue
        ok, saw = judge(expect, r.returncode, out)
        res.append((label, "VERIFIED" if ok else "CONTRADICTED", f"expected {expect}; rerun shows {saw}"))
    return res


def _selftest() -> bool:
    ok = True

    def t(name, cond):
        nonlocal ok
        ok &= bool(cond)
        print(("PASS " if cond else "FAIL ") + name)

    py = f'"{sys.executable}"'
    with tempfile.TemporaryDirectory() as td:
        s = Path(td) / "calc.py"
        s.write_text("print('sharpe = 0.82'); print('trades: 140'); print('12 passed in 0.5s')\n", encoding="utf-8")
        lines = [
            f"a :: {py} \"{s}\" :: num:sharpe=0.82",
            f"b :: {py} \"{s}\" :: num:sharpe=1.10",
            f"c :: {py} \"{s}\" :: num:trades=141~1",
            f"d :: {py} \"{s}\" :: pytest:12",
            f"e :: {py} \"{s}\" :: pytest:13",
            f"k :: {py} \"{s}\" :: pytest:11",
            f"f :: {py} -c \"raise SystemExit(1)\" :: rc=0",
            "g ::  :: ",
            f"h :: {py} \"{s}\" :: re:trades:\\s*140",
            f"i :: {py} -c \"print('3 passed, 1 failed')\" :: pytest:3",
        ]
        v = {lab: verdict for lab, verdict, _ in verify(lines, 60)}
        t("matching number VERIFIED", v["a"] == "VERIFIED")
        t("wrong number CONTRADICTED", v["b"] == "CONTRADICTED")
        t("number within stated tolerance VERIFIED", v["c"] == "VERIFIED")
        t("pytest count VERIFIED", v["d"] == "VERIFIED")
        t("pytest count off by one either way CONTRADICTED", v["e"] == v["k"] == "CONTRADICTED")
        t("'tests green' with rc=1 CONTRADICTED", v["f"] == "CONTRADICTED")
        t("claim with no command UNBACKED", v["g"] == "UNBACKED")
        t("regex expectation VERIFIED", v["h"] == "VERIFIED")
        t("passed count right but a failure present CONTRADICTED", v["i"] == "CONTRADICTED")
        ex = extract("Rebased cleanly. Sharpe is 0.82 on 140 trades.\nAll tests green. I think it is fine.")
        t("extract keeps the 2 claim sentences, skips the others", len(ex) == 2 and "0.82" in ex[0]
          and "green" in ex[1] and all(parse(x)[1] == "" for x in ex))
        v2 = verify(["j :: definitely_not_a_command_xyz_123 :: rc=0"], 60)
        t("missing command UNRUNNABLE (not CONTRADICTED)", v2[0][1] == "UNRUNNABLE")
    print("SELFTEST", "PASS" if ok else "FAIL")
    return ok


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    if argv[0] == "extract":
        print("# label :: command :: expectation   (rc=0 | re:REGEX | num:key=value[~tol] | pytest:N)")
        for ln in extract(Path(argv[1]).read_text(encoding="utf-8", errors="replace")):
            print(ln)
        return 0
    if argv[0] == "verify":
        timeout = int(argv[argv.index("--timeout") + 1]) if "--timeout" in argv else 600
        res = verify(Path(argv[1]).read_text(encoding="utf-8").splitlines(), timeout)
        for lab, verdict, why in res:
            print(f"{lab:<10} {verdict:<13} {why}")
        good = sum(v == "VERIFIED" for _, v, _ in res)
        print(f"VERIFIED {good}/{len(res)} -> {'ACT' if res and good == len(res) else 'HOLD'}")
        return 0 if res and good == len(res) else 1
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.stdout.reconfigure(errors="replace")
    sys.exit(main(sys.argv[1:]))
