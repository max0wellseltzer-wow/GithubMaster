"""brood - lay a marked canary record in a TEMP COPY of a scheduled job's real input and check the job's guard
rejects it (backs the brood-parasite-check skill).

The cuckoo lays its egg in a real nest; here the egg is one bad record (duplicate, future timestamp, NaN, banned
source...) carrying a unique id. The job runs on a copy of its real input folder, so the guards meet real data plus
one known fault. Nothing is installed in any scheduler and the original folder is hashed before and after.

    python brood.py --input-dir DATA --file ticks.jsonl --canary '{"ts":"2099-01-01T00:00","id":"{ID}"}' \
        --cmd "python {PY} job.py --data {ROOT}" --refusal "future timestamp"
    python brood.py --selftest

Placeholders in --cmd: {ROOT} = the temp copy, {PY} = this Python. --canary must contain {ID}.
The job runs twice: CONTROL (no canary) then CANARY. Verdicts:
  FIRED         the refusal pattern appears only in the canary run and the id reached no output file   exit 0
  LEAKED        the canary id was written into some other file in the copy (it got through)            exit 2
  SILENT        no refusal and no leak: the bad record vanished with no alarm                           exit 3
  INCONCLUSIVE  the refusal pattern already appears in the CONTROL run, so it proves nothing            exit 4
  CONTROL-FAILED the job fails on the clean copy                                                         exit 5
"""
from __future__ import annotations

import argparse
import hashlib
import re
import secrets
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

IGNORE = shutil.ignore_patterns(".git", "__pycache__")


def tree_hash(root: Path) -> str:
    h = hashlib.sha256()
    for p in sorted(root.rglob("*")):
        if p.is_file() and ".git" not in p.parts:
            h.update(str(p.relative_to(root)).replace("\\", "/").encode() + b"\0" + p.read_bytes() + b"\0")
    return h.hexdigest()


def lay(target: Path, line: str, at_line: int | None) -> None:
    """Insert one line, keeping the file's newline style (CRLF stays CRLF)."""
    raw = target.read_bytes() if target.exists() else b""
    nl = b"\r\n" if b"\r\n" in raw else b"\n"
    lines = raw.split(nl)
    trailing = bool(raw) and raw.endswith(nl)
    if trailing:
        lines = lines[:-1]
    lines = [ln for ln in lines] if raw else []
    pos = len(lines) if at_line is None else max(0, min(at_line - 1, len(lines)))
    lines.insert(pos, line.encode("utf-8"))
    target.write_bytes(nl.join(lines) + nl)


def _run(cmd: str, root: Path, timeout: int) -> tuple[int, str]:
    cmd = cmd.replace("{ROOT}", f'"{root}"').replace("{PY}", f'"{sys.executable}"')
    try:
        r = subprocess.run(cmd, shell=True, cwd=str(root), capture_output=True, text=True, errors="replace",
                           timeout=timeout)
        return r.returncode, (r.stdout or "") + (r.stderr or "")
    except subprocess.TimeoutExpired:
        return -999, "TIMEOUT"


def check(input_dir: str, file: str, canary: str, cmd: str, refusal: str, at_line: int | None = None,
          timeout: int = 600) -> dict:
    if "{ID}" not in canary:
        raise ValueError("--canary must contain {ID} so the egg can be traced")
    src = Path(input_dir).resolve()
    before = tree_hash(src)
    cid = "CANARY-" + secrets.token_hex(6)
    pat = re.compile(refusal)
    out = {"canary_id": cid}
    with tempfile.TemporaryDirectory(prefix="brood_") as td:
        ctrl, nest = Path(td) / "control", Path(td) / "nest"
        shutil.copytree(src, ctrl, ignore=IGNORE)
        shutil.copytree(src, nest, ignore=IGNORE)
        out["control_rc"], ctrl_txt = _run(cmd, ctrl, timeout)
        lay(nest / file, canary.replace("{ID}", cid), at_line)
        out["canary_rc"], nest_txt = _run(cmd, nest, timeout)
        leaks = []
        for p in sorted(nest.rglob("*")):
            if p.is_file() and p != (nest / file):
                try:
                    if cid.encode() in p.read_bytes():
                        leaks.append(str(p.relative_to(nest)))
                except OSError:
                    pass
        out["leaks"] = leaks
        out["control_fired"] = bool(pat.search(ctrl_txt))
        out["canary_fired"] = bool(pat.search(nest_txt))
    out["original_untouched"] = tree_hash(src) == before
    if out["control_rc"] not in (0,) and not out["control_fired"]:
        out["verdict"] = "CONTROL-FAILED"
    elif out["control_fired"]:
        out["verdict"] = "INCONCLUSIVE"
    elif leaks:
        out["verdict"] = "LEAKED"
    elif out["canary_fired"]:
        out["verdict"] = "FIRED"
    else:
        out["verdict"] = "SILENT"
    return out


CODES = {"FIRED": 0, "LEAKED": 2, "SILENT": 3, "INCONCLUSIVE": 4, "CONTROL-FAILED": 5}


def _selftest() -> bool:
    ok = True

    def t(name, cond):
        nonlocal ok
        ok &= bool(cond)
        print(("PASS " if cond else "FAIL ") + name)

    job = (
        "import json, sys\nfrom pathlib import Path\nmode = sys.argv[1]\nrows=[]\n"
        "for ln in Path('ticks.jsonl').read_text(encoding='utf-8').splitlines():\n"
        "    r = json.loads(ln)\n"
        "    if mode != 'leaky' and r['ts'] > '2090':\n"
        "        if mode == 'guarded': print('REFUSED future timestamp', r['id']); continue\n"
        "        continue\n"
        "    rows.append(r)\n"
        "Path('out.json').write_text(json.dumps(rows), encoding='utf-8')\n"
        "if mode == 'noisy': print('REFUSED future timestamp (always says this)')\n"
        "if mode == 'crash': sys.exit(1)\n")
    with tempfile.TemporaryDirectory() as td:
        d = Path(td) / "data"
        d.mkdir()
        (d / "ticks.jsonl").write_bytes(b'{"ts":"2026-10-15T10:00","id":"a"}\r\n{"ts":"2026-10-15T11:00","id":"b"}\r\n')
        (d / "job.py").write_text(job, encoding="utf-8")
        egg = '{"ts":"2099-01-01T00:00","id":"{ID}"}'

        def run(mode):
            return check(str(d), "ticks.jsonl", egg, "{PY} job.py " + mode, r"REFUSED future", timeout=60)

        r = run("guarded")
        t("guarded job refuses the canary -> FIRED", r["verdict"] == "FIRED")
        t("original folder untouched", r["original_untouched"])
        t("leaky job writes the canary id to out.json -> LEAKED", run("leaky")["verdict"] == "LEAKED"
          and run("leaky")["leaks"] == ["out.json"])
        t("job that drops it with no message -> SILENT", run("quiet")["verdict"] == "SILENT")
        t("refusal text already in control -> INCONCLUSIVE", run("noisy")["verdict"] == "INCONCLUSIVE")
        t("job failing on clean copy -> CONTROL-FAILED", run("crash")["verdict"] == "CONTROL-FAILED")
        f = Path(td) / "crlf.txt"
        f.write_bytes(b"x\r\ny\r\n")
        lay(f, "Z", 2)
        t("lay keeps CRLF and inserts at line 2", f.read_bytes() == b"x\r\nZ\r\ny\r\n")
        try:
            check(str(d), "ticks.jsonl", "no id here", "x", "y")
            t("canary without {ID} refused", False)
        except ValueError:
            t("canary without {ID} refused", True)
    print("SELFTEST", "PASS" if ok else "FAIL")
    return ok


def main(argv) -> int:
    if argv and argv[0] == "--selftest":
        return 0 if _selftest() else 1
    ap = argparse.ArgumentParser(prog="brood.py")
    ap.add_argument("--input-dir", required=True)
    ap.add_argument("--file", required=True, help="file inside input-dir that receives the canary line")
    ap.add_argument("--canary", required=True, help="one line containing {ID}")
    ap.add_argument("--cmd", required=True, help="job command; {ROOT} and {PY} are substituted")
    ap.add_argument("--refusal", required=True, help="regex the guard prints when it rejects the canary")
    ap.add_argument("--at-line", type=int)
    ap.add_argument("--timeout", type=int, default=600)
    a = ap.parse_args(argv)
    r = check(a.input_dir, a.file, a.canary, a.cmd, a.refusal, a.at_line, a.timeout)
    for k in ("canary_id", "control_rc", "canary_rc", "control_fired", "canary_fired", "leaks", "original_untouched"):
        print(f"{k:<20} {r[k]}")
    print("VERDICT", r["verdict"])
    return CODES[r["verdict"]]


if __name__ == "__main__":
    sys.stdout.reconfigure(errors="replace")
    sys.exit(main(sys.argv[1:]))
