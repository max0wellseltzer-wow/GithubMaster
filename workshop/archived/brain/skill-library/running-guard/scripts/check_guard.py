"""Find commands that replace, stop or remove a scheduled task, service or process without first checking whether it
is RUNNING. Reads .ps1 / .bat / .cmd / .py / .sh text; writes nothing.

    python check_guard.py FILE [FILE ...]

Earned 2026-10-12 22:30: re-registering the AutotradeNightly task (Register-ScheduledTask -Force) while it ran killed
that night's run (0xC000013A) and left a stale lock. A replace is a stop. The fix (tools/schedule_nightly.ps1
fc0ecfc) calls Stop-IfRunning before each Register/Unregister. A line counts as guarded when a running check
appears in the GUARD_WINDOW lines above it: a guard call (Stop-IfRunning, Assert-NotRunning, Test-...Running), a
`.State -eq 'Running'` test, or `schtasks /query`. `# guard-ok: <why>` on the line waives it after review.
Exit 1 if anything is unguarded, 0 if clean, 2 on bad usage.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

GUARD_WINDOW = 15
DESTRUCTIVE = re.compile(
    r"\b(Register-ScheduledTask\b[^\n]*-Force|Unregister-ScheduledTask|Stop-ScheduledTask|Disable-ScheduledTask|"
    r"Set-ScheduledTask|Stop-Service|Restart-Service|Remove-Service|Stop-Process)\b"
    r"|\bschtasks(\.exe)?\s+/(delete|end|change)\b|\bschtasks(\.exe)?\s+/create\b[^\n]*\s/f\b"
    r"|\bsc(\.exe)?\s+(stop|delete|config)\b",
    re.IGNORECASE)
GUARD = re.compile(r"Stop-IfRunning|Assert-NotRunning|Test-\w*Running|\bState\s+-(eq|ne)\s+['\"]Running|"
                   r"schtasks(\.exe)?\s+/query|Get-Process\b|\bStatus\s+-(eq|ne)\s+['\"]Running", re.IGNORECASE)
WAIVE = "# guard-ok:"


def scan_text(text: str, path: str = "<text>") -> list[str]:
    lines = text.splitlines()
    out = []
    for i, ln in enumerate(lines):
        code = ln.split("#", 1)[0] if not ln.lstrip().startswith("#") else ""
        if not DESTRUCTIVE.search(code) or WAIVE in ln:
            continue
        if re.match(r"\s*function\b", ln):
            continue
        above = "\n".join(lines[max(0, i - GUARD_WINDOW):i])
        if not GUARD.search(above):
            out.append(f"{path}:{i + 1}: UNGUARDED {DESTRUCTIVE.search(code).group(0).strip()} - check it is not "
                       "running first (a replace or stop of a running task kills the run)")
    return out


def _selftest() -> bool:
    """Detection logic on synthetic script text plus one temp file; never reads or changes a real task or hook."""
    import shutil
    import tempfile
    ok: dict[str, bool] = {}
    planted = "$t = 'Nightly'\nRegister-ScheduledTask -TaskName $t -Action $a -Force\n"
    ok["planted unguarded Register -Force is flagged"] = len(scan_text(planted)) == 1
    guarded = "Stop-IfRunning $t\nRegister-ScheduledTask -TaskName $t -Action $a -Force\n"
    ok["guard call above it clears it"] = scan_text(guarded) == []
    ok["planted schtasks /delete is flagged"] = len(scan_text("schtasks /delete /tn Nightly /f\n")) == 1
    ok["schtasks /query above clears it"] = scan_text("schtasks /query /tn Nightly\nschtasks /end /tn Nightly\n") == []
    ok["waiver comment clears it"] = scan_text("Stop-Process -Id $p  # guard-ok: our own child\n") == []
    ok["a commented-out stop is not flagged"] = scan_text("# Stop-Service Foo\n") == []
    far = "Get-Process x\n" + "\n" * (GUARD_WINDOW + 1) + "Stop-Service Foo\n"
    ok["a guard outside the window does not count"] = len(scan_text(far)) == 1
    tmp = tempfile.mkdtemp(prefix="rg_selftest_")
    try:
        p = Path(tmp) / "planted.ps1"
        p.write_text(planted, encoding="utf-8")
        hits = scan_text(p.read_text(encoding="utf-8-sig"), str(p))
        ok["file finding names file:line"] = len(hits) == 1 and hits[0].startswith(f"{p}:2:")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv: list[str]) -> int:
    if argv and argv[0] == "--selftest":
        return 0 if _selftest() else 1
    if not argv:
        print(__doc__.strip().splitlines()[3])
        return 2
    found = [f for a in argv for f in scan_text(Path(a).read_text(encoding="utf-8-sig", errors="replace"), a)]
    for f in found:
        print(f)
    print(f"SUMMARY: {len(found)} unguarded in {len(argv)} file(s)")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
