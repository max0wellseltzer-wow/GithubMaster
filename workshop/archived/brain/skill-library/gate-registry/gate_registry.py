"""gate_registry - a gate counts only after a recorded planted fault turned it red (backs the gate-registry skill).

A registry (JSON) lists each gate: the command that runs it, the source files it consists of, and one planted
fault (file, old text, new text). `prove` copies the gate's root to a temp dir, runs the command clean (must exit
0), plants the fault in the copy (old must occur exactly once) and runs again (must exit non-zero). Only then is
the gate ARMED, and the proof stores the sha256 of its sources. Later edits to the sources make it STALE.

    python gate_registry.py add gates.json no-dup-ticks --root REPO --cmd "python check_ticks.py data" \
        --sources check_ticks.py --plant-file check_ticks.py --old "if dup:" --new "if False:"
    python gate_registry.py prove gates.json no-dup-ticks
    python gate_registry.py status gates.json            # ARMED / STALE / UNPROVEN / DUD / BROKEN / MISSING-PLANT / AMBIGUOUS-PLANT
    python gate_registry.py require gates.json no-dup-ticks other-gate   # exit 0 only if all ARMED
    python gate_registry.py --selftest

The command runs through the shell with the temp copy as working directory. The real root is never modified.
Exit codes: status/require 0 = all ARMED, 1 = some not armed, 2 = usage error.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

IGNORE = shutil.ignore_patterns(".git", "__pycache__", "node_modules", ".venv", "*.pyc")


def _load(reg: Path) -> dict:
    if not reg.exists():
        return {"gates": {}}
    return json.loads(reg.read_text(encoding="utf-8"))


def _save(reg: Path, data: dict) -> None:
    tmp = reg.with_suffix(reg.suffix + ".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    tmp.replace(reg)


def source_hash(root: Path, sources: list[str]) -> str:
    """sha256 over (path, CRLF-normalised bytes) of every source, in sorted order; a missing file hashes as MISSING."""
    h = hashlib.sha256()
    for rel in sorted(sources):
        p = root / rel
        h.update(rel.replace("\\", "/").encode("utf-8") + b"\0")
        h.update(p.read_bytes().replace(b"\r\n", b"\n") if p.is_file() else b"<MISSING>")
        h.update(b"\0")
    return h.hexdigest()


def _purge_bytecode(root: Path) -> None:
    """Drop every __pycache__ in the temp copy before a run: the planted run reuses the clean run's copy, and a
    same-size plant written within the same second keeps the .pyc's source mtime+size stamp, so Python would run the
    clean bytecode and call a working gate a DUD (see plant-the-bug/pyc_fresh.py; found in plant-ledger 2026-10-16)."""
    for d in sorted(Path(root).rglob("__pycache__"), reverse=True):
        shutil.rmtree(d, ignore_errors=True)


def _run(cmd: str, cwd: Path, timeout: int) -> int:
    _purge_bytecode(cwd)
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")    # ignored under python -I, hence the purge above
    try:
        return subprocess.run(cmd, shell=True, cwd=str(cwd), capture_output=True, timeout=timeout,
                              env=env).returncode
    except subprocess.TimeoutExpired:
        return -999


def prove(gate: dict, timeout: int = 600) -> dict:
    """Run clean and planted in a temp copy; return a proof dict with verdict ARMED / DUD / BROKEN / MISSING-PLANT."""
    root = Path(gate["root"])
    plant = gate["plant"]
    with tempfile.TemporaryDirectory(prefix="gate_reg_") as td:
        work = Path(td) / "root"
        shutil.copytree(root, work, ignore=IGNORE)
        target = work / plant["file"]
        text = target.read_text(encoding="utf-8") if target.is_file() else ""
        count = text.count(plant["old"])
        proof = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "source_hash": source_hash(root, gate["sources"]),
                 "plant_count": count, "clean_rc": None, "planted_rc": None}
        if count != 1:
            proof["verdict"] = "MISSING-PLANT" if count == 0 else "AMBIGUOUS-PLANT"
            return proof
        proof["clean_rc"] = _run(gate["cmd"], work, timeout)
        if proof["clean_rc"] != 0:
            proof["verdict"] = "BROKEN"
            return proof
        target.write_bytes(text.replace(plant["old"], plant["new"]).encode("utf-8"))
        proof["planted_rc"] = _run(gate["cmd"], work, timeout)
        proof["verdict"] = "ARMED" if proof["planted_rc"] != 0 else "DUD"
        return proof


def status_of(gate: dict) -> str:
    proof = gate.get("proof")
    if not proof:
        return "UNPROVEN"
    if proof["verdict"] != "ARMED":
        return proof["verdict"]
    if source_hash(Path(gate["root"]), gate["sources"]) != proof["source_hash"]:
        return "STALE"
    return "ARMED"


def cmd_add(a) -> int:
    reg = Path(a.registry)
    data = _load(reg)
    data["gates"][a.name] = {"root": str(Path(a.root).resolve()), "cmd": a.cmd, "sources": a.sources,
                             "plant": {"file": a.plant_file, "old": a.old, "new": a.new}, "proof": None}
    _save(reg, data)
    print(f"added {a.name} (UNPROVEN until `prove`)")
    return 0


def cmd_prove(a) -> int:
    reg = Path(a.registry)
    data = _load(reg)
    names = a.names or list(data["gates"])
    bad = 0
    for n in names:
        if n not in data["gates"]:
            print(f"{n:<28} UNKNOWN")
            bad += 1
            continue
        p = prove(data["gates"][n], a.timeout)
        data["gates"][n]["proof"] = p
        print(f"{n:<28} {p['verdict']:<14} clean_rc={p['clean_rc']} planted_rc={p['planted_rc']} "
              f"plant_count={p['plant_count']}")
        bad += p["verdict"] != "ARMED"
    _save(reg, data)
    return 1 if bad else 0


def cmd_status(a, names=None) -> int:
    data = _load(Path(a.registry))
    names = names or list(data["gates"])
    bad = 0
    for n in names:
        s = status_of(data["gates"][n]) if n in data["gates"] else "UNKNOWN"
        when = (data["gates"].get(n, {}).get("proof") or {}).get("ts", "-")
        print(f"{n:<28} {s:<14} proved {when}")
        bad += s != "ARMED"
    print(f"ARMED {len(names) - bad}/{len(names)}")
    return 1 if bad else 0


def _selftest() -> bool:
    ok = True

    def check(name, cond):
        nonlocal ok
        ok &= bool(cond)
        print(("PASS " if cond else "FAIL ") + name)

    py = f'"{sys.executable}"'
    with tempfile.TemporaryDirectory() as td:
        t = Path(td)
        root = t / "proj"
        root.mkdir()
        (root / "data.txt").write_text("1\n2\n3\n", encoding="utf-8")
        (root / "gate.py").write_text(
            "import sys\nrows=open('data.txt').read().split()\ndup=len(rows)!=len(set(rows))\n"
            "bad=dup or (len(rows)==0)\nsys.exit(1 if bad else 0)\n", encoding="utf-8")
        (root / "deco.py").write_text("import sys\nsys.exit(0)\n", encoding="utf-8")
        reg = t / "gates.json"
        ns = argparse.Namespace
        cmd_add(ns(registry=str(reg), name="real", root=str(root), cmd=f"{py} gate.py", sources=["gate.py"],
                   plant_file="data.txt", old="3\n", new="2\n"))
        cmd_add(ns(registry=str(reg), name="deco", root=str(root), cmd=f"{py} deco.py", sources=["deco.py"],
                   plant_file="data.txt", old="3\n", new="2\n"))
        cmd_add(ns(registry=str(reg), name="gone", root=str(root), cmd=f"{py} gate.py", sources=["gate.py"],
                   plant_file="gate.py", old="NOT THERE", new="x"))
        cmd_add(ns(registry=str(reg), name="twice", root=str(root), cmd=f"{py} gate.py", sources=["gate.py"],
                   plant_file="data.txt", old="\n", new=""))
        cmd_add(ns(registry=str(reg), name="broken", root=str(root), cmd=f"{py} -c \"raise SystemExit(3)\"",
                   sources=["gate.py"], plant_file="data.txt", old="3\n", new="2\n"))
        data = _load(reg)
        check("unproven before prove", status_of(data["gates"]["real"]) == "UNPROVEN")
        v = {n: prove(g, 60)["verdict"] for n, g in data["gates"].items()}
        check("real gate goes red on planted duplicate -> ARMED", v["real"] == "ARMED")
        check("always-green gate -> DUD", v["deco"] == "DUD")
        check("plant text absent -> MISSING-PLANT", v["gone"] == "MISSING-PLANT")
        check("plant text occurs 3 times -> AMBIGUOUS-PLANT", v["twice"] == "AMBIGUOUS-PLANT")
        check("red on clean input -> BROKEN", v["broken"] == "BROKEN")
        check("real root untouched by the plant", (root / "data.txt").read_text(encoding="utf-8") == "1\n2\n3\n")
        cmd_prove(ns(registry=str(reg), names=["real"], timeout=60))
        data = _load(reg)
        check("status ARMED after prove", status_of(data["gates"]["real"]) == "ARMED")
        raw = (root / "gate.py").read_bytes().replace(b"\r\n", b"\n")
        (root / "gate.py").write_bytes(raw.replace(b"\n", b"\r\n") if b"\r\n" not in (root / "gate.py").read_bytes()
                                       else raw)
        check("CRLF-only rewrite stays ARMED", status_of(data["gates"]["real"]) == "ARMED")
        (root / "gate.py").write_text((root / "gate.py").read_text(encoding="utf-8") + "# edit\n", encoding="utf-8")
        check("edited source -> STALE", status_of(data["gates"]["real"]) == "STALE")
        rc = cmd_status(ns(registry=str(reg)), ["real"])
        check("require/status exits 1 when not armed", rc == 1)
    print("SELFTEST", "PASS" if ok else "FAIL")
    return ok


def main(argv) -> int:
    if argv and argv[0] == "--selftest":
        return 0 if _selftest() else 1
    ap = argparse.ArgumentParser(prog="gate_registry.py")
    sub = ap.add_subparsers(dest="op", required=True)
    p = sub.add_parser("add")
    p.add_argument("registry"); p.add_argument("name")
    p.add_argument("--root", required=True); p.add_argument("--cmd", required=True)
    p.add_argument("--sources", nargs="+", required=True)
    p.add_argument("--plant-file", required=True); p.add_argument("--old", required=True)
    p.add_argument("--new", required=True)
    p = sub.add_parser("prove")
    p.add_argument("registry"); p.add_argument("names", nargs="*"); p.add_argument("--timeout", type=int, default=600)
    p = sub.add_parser("status")
    p.add_argument("registry")
    p = sub.add_parser("require")
    p.add_argument("registry"); p.add_argument("names", nargs="+")
    a = ap.parse_args(argv)
    if a.op == "add":
        return cmd_add(a)
    if a.op == "prove":
        return cmd_prove(a)
    if a.op == "status":
        return cmd_status(a)
    return cmd_status(a, a.names)


if __name__ == "__main__":
    sys.stdout.reconfigure(errors="replace")
    sys.exit(main(sys.argv[1:]))
