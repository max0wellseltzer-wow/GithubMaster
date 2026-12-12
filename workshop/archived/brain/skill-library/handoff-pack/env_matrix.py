"""env_matrix.py - what can each environment (this PC, a cloud session, a fresh window) actually do? Probe this one,
merge the rows into one capability table, and route a job to the environments that can do it.

    python env_matrix.py probe --name pc --out pc.json [--domain data.binance.vision --domain api.github.com]
                               [--key ALPACA_API_KEY_ID] [--writable <dir>] [--declare repo-create=no --declare push:Autotrade=yes]
    python env_matrix.py matrix pc.json cloud.json            # one markdown table, every capability x environment
    python env_matrix.py route --needs windows,gh-auth,domain:data.binance.vision pc.json cloud.json
    python env_matrix.py --selftest

probe measures: os, windows (can run .bat checks), python version, git and gh on PATH, gh-auth (exit code of
`gh auth status` only - its output is never read or stored), each --domain (a TCP connect to port 443, 3 s, no
request is sent), each --key (whether an environment variable of that NAME is set; the value is never read), each
--writable dir (create and delete one temp file). What cannot be probed without doing it (create a repo, push to a
repo, read a vendor's terms page) is --declare'd and marked "declared", with the date. Unknown is "?", never yes.
route exits 0 when some environment has every need, 1 when none does (the job is impossible as written), 2 bad input.
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import shutil
import socket
import subprocess
import sys
import tempfile
from datetime import date
from pathlib import Path


def reach(host: str, port: int = 443, timeout: float = 3.0) -> bool:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def writable(d: Path) -> bool:
    try:
        fd, p = tempfile.mkstemp(dir=str(d), prefix=".envprobe_")
        os.close(fd)
        os.unlink(p)
        return True
    except OSError:
        return False


def gh_auth() -> str:
    if not shutil.which("gh"):
        return "no"
    try:
        r = subprocess.run(["gh", "auth", "status"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=20)
    except (OSError, subprocess.TimeoutExpired):
        return "?"
    return "yes" if r.returncode == 0 else "no"


def probe(name: str, domains: list[str], keys: list[str], dirs: list[str], declares: list[str],
          port: int = 443, run_gh: bool = True) -> dict:
    caps: dict = {}

    def put(cap, val, how="measured"):
        caps[cap] = {"value": val, "how": how}

    put("os", platform.system() or "?")
    put("windows", "yes" if os.name == "nt" else "no")
    put("python", platform.python_version())
    put("git", "yes" if shutil.which("git") else "no")
    put("gh", "yes" if shutil.which("gh") else "no")
    if run_gh:
        put("gh-auth", gh_auth())
    for dmn in domains:
        put(f"domain:{dmn}", "yes" if reach(dmn, port) else "no")
    for k in keys:
        put(f"key:{k}", "yes" if os.environ.get(k) else "no")
    for d in dirs:
        put(f"writable:{d}", "yes" if writable(Path(d)) else "no")
    for dcl in declares:
        cap, _, val = dcl.partition("=")
        if not cap or val not in ("yes", "no", "?"):
            raise ValueError(f"--declare wants cap=yes|no|?, got {dcl!r}")
        put(cap, val, f"declared {date.today().isoformat()}")
    return {"env": name, "caps": caps}


def load_rows(paths: list[str]) -> list[dict]:
    rows = [json.loads(Path(p).read_text(encoding="utf-8")) for p in paths]
    for r in rows:
        if "env" not in r or "caps" not in r:
            raise ValueError("not an env_matrix row (needs env and caps)")
    return rows


def matrix(rows: list[dict]) -> list[str]:
    caps = sorted({c for r in rows for c in r["caps"]})
    out = ["| capability | " + " | ".join(r["env"] for r in rows) + " |",
           "|---|" + "---|" * len(rows)]
    for c in caps:
        cells = []
        for r in rows:
            v = r["caps"].get(c)
            cells.append("?" if v is None else v["value"] + (" (decl.)" if v["how"].startswith("declared") else ""))
        out.append(f"| {c} | " + " | ".join(cells) + " |")
    return out


def route(rows: list[dict], needs: list[str]) -> tuple[list[str], list[str]]:
    """-> (environments that have every need, lines explaining each)."""
    able, lines = [], []
    for r in rows:
        missing = [n for n in needs if (r["caps"].get(n) or {}).get("value") != "yes"]
        if missing:
            lines.append(f"{r['env']}: CANNOT - " + ", ".join(
                f"{n}={(r['caps'].get(n) or {}).get('value', '?')}" for n in missing))
        else:
            able.append(r["env"])
            lines.append(f"{r['env']}: CAN")
    return able, lines


def _selftest() -> bool:
    ok = {}
    d = Path(tempfile.mkdtemp(prefix="envm_"))
    srv = socket.socket()
    srv.bind(("127.0.0.1", 0))
    srv.listen(1)
    open_port = srv.getsockname()[1]
    probe_sock = socket.socket()
    probe_sock.bind(("127.0.0.1", 0))
    closed_port = probe_sock.getsockname()[1]
    probe_sock.close()
    os.environ["ENVM_SELFTEST_KEY"] = "x"
    row = probe("here", ["127.0.0.1"], ["ENVM_SELFTEST_KEY", "ENVM_SURELY_UNSET_9"], [str(d), str(d / "missing")],
                ["repo-create=no", "push:Autotrade=yes"], port=open_port, run_gh=False)
    c = row["caps"]
    ok["open port reached"] = c["domain:127.0.0.1"]["value"] == "yes"
    ok["closed port not reached"] = not reach("127.0.0.1", closed_port, 1.0)
    srv.close()
    ok["key presence by name, value never stored"] = c["key:ENVM_SELFTEST_KEY"]["value"] == "yes" and \
        c["key:ENVM_SURELY_UNSET_9"]["value"] == "no" and '"x"' not in json.dumps(row)
    ok["writable dir yes, missing dir no"] = c[f"writable:{d}"]["value"] == "yes" and c[f"writable:{d / 'missing'}"]["value"] == "no"
    ok["declared caps marked declared"] = c["repo-create"] == {"value": "no", "how": f"declared {date.today().isoformat()}"}
    ok["windows matches os.name"] = c["windows"]["value"] == ("yes" if os.name == "nt" else "no")
    try:
        probe("x", [], [], [], ["bad"], run_gh=False)
        ok["bad --declare refused"] = False
    except ValueError:
        ok["bad --declare refused"] = True
    cloud = {"env": "cloud", "caps": {"windows": {"value": "no", "how": "measured"},
                                      "domain:data.binance.vision": {"value": "no", "how": "measured"},
                                      "gh-auth": {"value": "yes", "how": "measured"}}}
    pc = {"env": "pc", "caps": {"windows": {"value": "yes", "how": "measured"},
                                "domain:data.binance.vision": {"value": "yes", "how": "measured"},
                                "gh-auth": {"value": "yes", "how": "measured"},
                                "repo-create": {"value": "no", "how": "declared 2026-10-12"}}}
    (d / "pc.json").write_text(json.dumps(pc), encoding="utf-8")
    (d / "cloud.json").write_text(json.dumps(cloud), encoding="utf-8")
    rows = load_rows([str(d / "pc.json"), str(d / "cloud.json")])
    m = matrix(rows)
    ok["matrix: header + one row per capability"] = m[0] == "| capability | pc | cloud |" and len(m) == 2 + 4
    ok["matrix: missing cap is ?, declared tagged"] = "| repo-create | no (decl.) | ? |" in m
    able, lines = route(rows, ["windows", "domain:data.binance.vision"])
    ok["route: only pc can"] = able == ["pc"] and lines[1].startswith("cloud: CANNOT - windows=no")
    able, _ = route(rows, ["repo-create"])
    ok["route: nobody can create a repo (declared no / unknown)"] = able == []
    for k, good in ok.items():
        print(("PASS " if good else "FAIL ") + k)
    return all(ok.values())


def main(argv: list[str]) -> int:
    if argv[:1] == ["--selftest"]:
        return 0 if _selftest() else 1
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd")
    p = sub.add_parser("probe")
    p.add_argument("--name", required=True)
    p.add_argument("--out")
    p.add_argument("--domain", action="append", default=[])
    p.add_argument("--key", action="append", default=[])
    p.add_argument("--writable", action="append", default=[])
    p.add_argument("--declare", action="append", default=[])
    m = sub.add_parser("matrix")
    m.add_argument("rows", nargs="+")
    r = sub.add_parser("route")
    r.add_argument("--needs", required=True)
    r.add_argument("rows", nargs="+")
    a = ap.parse_args(argv)
    try:
        if a.cmd == "probe":
            row = probe(a.name, a.domain, a.key, a.writable, a.declare)
            text = json.dumps(row, indent=1)
            if a.out:
                Path(a.out).write_text(text, encoding="utf-8")
            print(text)
            return 0
        if a.cmd == "matrix":
            print("\n".join(matrix(load_rows(a.rows))))
            return 0
        if a.cmd == "route":
            able, lines = route(load_rows(a.rows), [n.strip() for n in a.needs.split(",") if n.strip()])
            print("\n".join(lines))
            print(f"ROUTE: {', '.join(able)}" if able else "ROUTE: none - no environment can do this job as written")
            return 0 if able else 1
    except (OSError, ValueError) as exc:
        print(f"BAD INPUT {exc}")
        return 2
    ap.print_usage()
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
