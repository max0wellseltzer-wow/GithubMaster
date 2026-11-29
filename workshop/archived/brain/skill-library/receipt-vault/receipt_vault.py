"""receipt_vault - seal the exact inputs a published number depended on, then prove later it still reproduces.

seal:   for each input file (path relative to --root) record sha256 + size, copy it into VAULT/blobs/<sha256>
        when it is under --cap-mb, and write VAULT/receipts/NAME.json with the inputs, the re-run command, the
        expected numbers (key=value) and a tolerance. Receipts are never overwritten (a new number = a new name).
verify: re-hash each input at --root (SAME / CHANGED / MISSING) and each blob (OK / CORRUPT / NOT-COPIED).
        With --rerun: restore every input into a fresh sandbox (blob, or the live file if it is SAME), run the
        command there, read `key = value` / `key: value` lines from its output and compare each expected number:
        REPRODUCED / DRIFTED / NOT-RUNNABLE (an input neither vaulted nor unchanged, or the command failed).
Include the script itself among the inputs so the sandbox has it. "python" as the first command word is
replaced by the running interpreter. Use forward slashes in --cmd.

    python receipt_vault.py seal   VAULT NAME --root DIR --input data/x.csv --input calc.py --cmd "python calc.py" --expect mean=0.0123
    python receipt_vault.py verify VAULT NAME --root DIR [--rerun]
    python receipt_vault.py --selftest
Exit codes: 0 INTACT/REPRODUCED, 3 CHANGED/DRIFTED, 4 NOT-RUNNABLE or refused.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import hashlib
import json
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

NAME_RE = re.compile(r"^[A-Za-z0-9._-]+$")
KV_RE = re.compile(r"^\s*([A-Za-z_][\w.\-]*)\s*[=:]\s*([-+0-9.eEinfINFnaN]+)\s*$")


class Refused(Exception):
    pass


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _safe_rel(rel: str) -> str:
    r = Path(rel)
    if r.is_absolute() or ".." in r.parts:
        raise Refused(f"input {rel!r} must be a path inside --root (relative, no '..')")
    return r.as_posix()


def seal(vault: Path, name: str, root: Path, inputs: list, cmd: str, expect: dict, cap_mb: float = 20.0,
         tol: float = 1e-9) -> dict:
    if not NAME_RE.match(name):
        raise Refused(f"receipt name {name!r} must match {NAME_RE.pattern}")
    rec_path = vault / "receipts" / f"{name}.json"
    if rec_path.exists():
        raise Refused(f"receipt {name} already sealed - receipts are never overwritten; use a new name")
    (vault / "blobs").mkdir(parents=True, exist_ok=True)
    rec_path.parent.mkdir(parents=True, exist_ok=True)
    items = []
    for rel in inputs:
        rel = _safe_rel(rel)
        src = root / rel
        if not src.is_file():
            raise Refused(f"input {rel} not found under {root}")
        h, size = sha256_file(src), src.stat().st_size
        copied = size <= cap_mb * 1024 * 1024
        if copied:
            dst = vault / "blobs" / h
            if not dst.exists():
                tmp = dst.with_suffix(".tmp")
                shutil.copyfile(src, tmp)
                tmp.replace(dst)
        items.append({"path": rel, "sha256": h, "size": size, "copied": copied})
    rec = {"name": name, "inputs": items, "cmd": cmd, "expect": expect, "tol": tol,
           "sealed": _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds")}
    rec_path.write_text(json.dumps(rec, indent=1) + "\n", encoding="utf-8", newline="\n")
    return rec


def parse_numbers(text: str) -> dict:
    out = {}
    for line in text.splitlines():
        m = KV_RE.match(line)
        if m:
            try:
                out[m.group(1)] = float(m.group(2))
            except ValueError:
                pass
    return out


def verify(vault: Path, name: str, root: Path | None, rerun: bool = False, timeout: int = 600) -> dict:
    rec_path = vault / "receipts" / f"{name}.json"
    if not rec_path.exists():
        raise Refused(f"no receipt {name} in {vault}")
    rec = json.loads(rec_path.read_text(encoding="utf-8"))
    rows = []
    for it in rec["inputs"]:
        live = "MISSING"
        if root is not None and (root / it["path"]).is_file():
            live = "SAME" if sha256_file(root / it["path"]) == it["sha256"] else "CHANGED"
        blob = vault / "blobs" / it["sha256"]
        bstat = "NOT-COPIED" if not it["copied"] else (
            "MISSING" if not blob.exists() else ("OK" if sha256_file(blob) == it["sha256"] else "CORRUPT"))
        rows.append({**it, "live": live, "blob": bstat})
    res = {"name": name, "rows": rows, "verdict": "INTACT" if all(r["live"] == "SAME" for r in rows) else "INPUTS-CHANGED"}
    if not rerun:
        return res
    with tempfile.TemporaryDirectory() as td:
        sb = Path(td)
        for r in rows:
            dst = sb / r["path"]
            dst.parent.mkdir(parents=True, exist_ok=True)
            if r["blob"] == "OK":
                shutil.copyfile(vault / "blobs" / r["sha256"], dst)
            elif r["live"] == "SAME":
                shutil.copyfile(root / r["path"], dst)
            else:
                res.update(verdict="NOT-RUNNABLE", why=f"{r['path']}: blob {r['blob']}, live {r['live']}")
                return res
        argv = shlex.split(rec["cmd"])
        if argv and argv[0] in ("python", "python.exe", "py"):
            argv[0] = sys.executable
        try:
            pr = subprocess.run(argv, cwd=sb, capture_output=True, text=True, timeout=timeout)
        except (OSError, subprocess.TimeoutExpired) as e:
            res.update(verdict="NOT-RUNNABLE", why=f"command failed to run: {e}")
            return res
        if pr.returncode != 0:
            res.update(verdict="NOT-RUNNABLE", why=f"command exit {pr.returncode}: {pr.stderr.strip()[-300:]}")
            return res
        got = parse_numbers(pr.stdout)
    cmp = []
    for k, want in rec["expect"].items():
        g = got.get(k)
        ok = g is not None and abs(g - float(want)) <= rec["tol"]
        cmp.append({"key": k, "expect": float(want), "got": g, "ok": ok})
    res["compare"] = cmp
    res["verdict"] = "REPRODUCED" if all(c["ok"] for c in cmp) else "DRIFTED"
    return res


def render(res: dict) -> str:
    out = [f"receipt {res['name']}"]
    for r in res["rows"]:
        out.append(f"  {r['path']:<40} {r['sha256'][:12]}  live {r['live']:<8} blob {r['blob']}")
    for c in res.get("compare", []):
        out.append(f"  expect: {c['key']} = {c['expect']:.10g}\n    got:  {c['key']} = {c['got']}  "
                   + ("ok" if c["ok"] else "MISMATCH"))
    out.append(f"VERDICT: {res['verdict']}" + (f" - {res['why']}" if res.get("why") else ""))
    return "\n".join(out)


def _selftest() -> int:
    ok = []

    def ck(c, what):
        ok.append(bool(c))
        print(("PASS " if c else "FAIL ") + what)

    with tempfile.TemporaryDirectory() as td:
        root, vault = Path(td) / "work", Path(td) / "vault"
        (root / "data").mkdir(parents=True)
        (root / "data" / "x.csv").write_text("v\n1\n2\n3\n4\n", encoding="utf-8")
        (root / "calc.py").write_text(
            "from pathlib import Path\n"
            "vals = [float(v) for v in Path('data/x.csv').read_text().split()[1:]]\n"
            "print('mean = %r' % (sum(vals) / len(vals)))\nprint('n: %d' % len(vals))\n", encoding="utf-8")
        seal(vault, "r1", root, ["data/x.csv", "calc.py"], "python calc.py", {"mean": 2.5, "n": 4})
        r = verify(vault, "r1", root, rerun=True)
        ck(r["verdict"] == "REPRODUCED", f"fresh receipt reruns in a sandbox -> {r['verdict']}")
        (root / "data" / "x.csv").write_text("v\n1\n2\n3\n40\n", encoding="utf-8")
        r = verify(vault, "r1", root)
        ck(r["verdict"] == "INPUTS-CHANGED" and r["rows"][0]["live"] == "CHANGED", "edited input -> INPUTS-CHANGED")
        r = verify(vault, "r1", root, rerun=True)
        ck(r["verdict"] == "REPRODUCED", "the vaulted copy still reproduces the sealed number after the live edit")
        shutil.rmtree(root / "data")
        r = verify(vault, "r1", root, rerun=True)
        ck(r["verdict"] == "REPRODUCED" and r["rows"][0]["live"] == "MISSING", "input deleted (temp purge) -> vault reproduces")
        blob = vault / "blobs" / r["rows"][0]["sha256"]
        blob.write_text("v\n9\n", encoding="utf-8")
        r = verify(vault, "r1", root, rerun=True)
        ck(r["rows"][0]["blob"] == "CORRUPT" and r["verdict"] == "NOT-RUNNABLE", "tampered blob -> CORRUPT, NOT-RUNNABLE")
        (root / "data").mkdir()
        (root / "data" / "x.csv").write_text("v\n1\n2\n3\n4\n", encoding="utf-8")
        seal(vault, "r2", root, ["data/x.csv", "calc.py"], "python calc.py", {"mean": 2.75, "n": 4}, cap_mb=0)
        r = verify(vault, "r2", root, rerun=True)
        ck(r["verdict"] == "DRIFTED" and all(x["blob"] == "NOT-COPIED" for x in r["rows"]),
           "over-cap inputs not copied; a wrong sealed number -> DRIFTED")
        try:
            seal(vault, "r2", root, ["calc.py"], "python calc.py", {})
            ck(False, "re-sealing an existing name is refused")
        except Refused:
            ck(True, "re-sealing an existing name is refused")
        (Path(td) / "escape.txt").write_text("outside\n", encoding="utf-8")      # exists, so only the rule refuses
        try:
            seal(vault, "r3", root, ["../escape.txt"], "python calc.py", {})
            ck(False, "an input outside --root is refused")
        except Refused:
            ck(True, "an input outside --root is refused")
        ck(parse_numbers("a = 1.5\r\nb: -2e-3\nnoise line\n") == {"a": 1.5, "b": -0.002}, "key=value / key: value parsing, CRLF ok")
    print(f"{sum(ok)}/{len(ok)} passed")
    return 0 if all(ok) else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("cmd", nargs="?", choices=["seal", "verify"])
    ap.add_argument("vault", nargs="?")
    ap.add_argument("name", nargs="?")
    ap.add_argument("--root")
    ap.add_argument("--input", action="append", default=[])
    ap.add_argument("--cmd", dest="run")
    ap.add_argument("--expect", action="append", default=[])
    ap.add_argument("--cap-mb", type=float, default=20.0)
    ap.add_argument("--tol", type=float, default=1e-9)
    ap.add_argument("--rerun", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return _selftest()
    if not (a.cmd and a.vault and a.name):
        ap.error("seal|verify VAULT NAME ... or --selftest")
    try:
        if a.cmd == "seal":
            if not (a.root and a.input and a.run):
                ap.error("seal needs --root, --input and --cmd")
            exp = dict(e.split("=", 1) for e in a.expect)
            rec = seal(Path(a.vault), a.name, Path(a.root), a.input, a.run, exp, a.cap_mb, a.tol)
            print(f"SEALED {a.name}: {len(rec['inputs'])} inputs, {sum(i['copied'] for i in rec['inputs'])} vaulted")
            return 0
        res = verify(Path(a.vault), a.name, Path(a.root) if a.root else None, a.rerun)
    except Refused as e:
        print(f"REFUSED: {e}")
        return 4
    print(render(res))
    return {"INTACT": 0, "REPRODUCED": 0, "INPUTS-CHANGED": 3, "DRIFTED": 3}.get(res["verdict"], 4)


if __name__ == "__main__":
    sys.exit(main())
