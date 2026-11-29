"""cold_replicate - replicate a result from its recipe alone, blind to the claimed numbers, and compare.

A number reproduced by the session that built it proves little: the builder knows the answer, the warm cache, the
hand-edited file, the env var. The eager-cray plan (2026-10-13, plans/tv_blend_v3_raw/skills/replicate) required a
cold-session replication before anything is called beyond-done, and was never built. Three steps:

  seal    split the result into a PUBLIC packet (BRIEF.md: the command, the inputs with sha256, which named numbers to
          print - never their values) and a SEALED file (claimed values, tolerances, builder id, brief hash) that the
          replicator must not see.
  run     a clean-room rerun: copies only the declared inputs into a fresh temp dir, runs the command there with a
          scrubbed environment (PATH, SYSTEMROOT, TEMP/TMP only), captures stdout. (For an AGENT replication, give a
          fresh subagent BRIEF.md alone; it writes its numbers to a file.)
  verify  compares the replicator's numbers with the sealed claims: MATCH / MISMATCH (with rel diff) / MISSING per
          claim; refuses a replication by the builder itself (INVALID), a tampered brief, or changed inputs.
Verdicts: REPLICATED (all match), PARTIAL (some match), FAILED (none), INVALID.

    python cold_replicate.py seal --recipe recipe.json --claims claims.json --root REPO --packet pkt --sealed s.json --builder S1
    python cold_replicate.py run pkt --root REPO --out got.txt
    python cold_replicate.py verify pkt --sealed s.json --got got.txt --replicator S2 [--root REPO]
    python cold_replicate.py --selftest
recipe.json: {"command": ["{python}", "stats.py", "data.csv"], "inputs": ["stats.py", "data.csv"], "notes": "..."}
claims.json: {"mean": 2.375, "n": {"value": 8, "tol": 0}}          (default tolerance: relative 1e-9)
Numbers are read from got as JSON ({"name": value}) or as "name = value" / "name: value" lines.
Exit: 0 REPLICATED, 1 PARTIAL/FAILED, 2 INVALID or bad input.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

LINE = re.compile(r"^\s*([A-Za-z_][\w.\-]*)\s*[:=]\s*([-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?|nan|inf)\s*$")


def _sha_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def seal(recipe: dict, claims: dict, root, packet, sealed, builder: str) -> dict:
    root, packet = Path(root), Path(packet)
    packet.mkdir(parents=True, exist_ok=True)
    hashes = {}
    for rel in recipe["inputs"]:
        p = root / rel
        if not p.is_file():
            raise ValueError(f"input not found: {rel}")
        hashes[rel] = _sha_file(p)
    names = sorted(claims)
    brief = ["# Replication brief (cold)", "",
             "You have NO memory of how this was built. Use only this brief and the listed inputs.",
             "Do not look for or open any sealed/claims file; do not ask what the expected numbers are.", "",
             "## Command (run from the folder holding the inputs)", "", "    " + " ".join(recipe["command"]), "",
             "## Inputs (sha256 of LF-normalised bytes)", ""]
    brief += [f"- {rel}  {h}" for rel, h in sorted(hashes.items())]
    brief += ["", "## Report", "", "Print or write one line per number, exactly `name = value`, for:", ""]
    brief += [f"- {n}" for n in names]
    if recipe.get("notes"):
        brief += ["", "## Notes", "", recipe["notes"]]
    text = "\n".join(brief) + "\n"
    (packet / "BRIEF.md").write_bytes(text.encode("utf-8"))
    (packet / "recipe.json").write_bytes((json.dumps({"command": recipe["command"], "inputs": hashes},
                                                     indent=1) + "\n").encode("utf-8"))
    norm = {}
    for k, v in claims.items():
        norm[k] = v if isinstance(v, dict) else {"value": v}
        norm[k].setdefault("tol", 1e-9)
    s = {"builder": builder, "brief_sha": hashlib.sha256(text.encode("utf-8")).hexdigest(), "claims": norm}
    Path(sealed).write_bytes((json.dumps(s, indent=1) + "\n").encode("utf-8"))
    return s


def run(packet, root, timeout: float = 600) -> str:
    rec = json.loads((Path(packet) / "recipe.json").read_text(encoding="utf-8"))
    tmp = Path(tempfile.mkdtemp(prefix="coldrep_"))
    try:
        for rel in rec["inputs"]:
            dst = tmp / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(Path(root) / rel, dst)
        env = {k: os.environ[k] for k in ("PATH", "SYSTEMROOT", "SystemRoot", "TEMP", "TMP", "COMSPEC")
               if k in os.environ}
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        env["PYTHONIOENCODING"] = "utf-8"
        cmd = [sys.executable if c == "{python}" else c for c in rec["command"]]
        r = subprocess.run(cmd, cwd=str(tmp), env=env, capture_output=True, timeout=timeout,
                           stdin=subprocess.DEVNULL)
        out = r.stdout.decode("utf-8", "replace")
        if r.returncode != 0:
            out += f"\n# exit {r.returncode}\n" + r.stderr.decode("utf-8", "replace")
        return out
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def parse_numbers(text: str) -> dict:
    t = text.strip()
    if t.startswith("{"):
        return {k: float(v) for k, v in json.loads(t).items() if isinstance(v, (int, float))}
    out = {}
    for line in text.splitlines():
        m = LINE.match(line)
        if m:
            out[m.group(1)] = float(m.group(2))
    return out


def verify(packet, sealed: dict, got: dict, replicator: str, root=None) -> dict:
    problems = []
    brief = (Path(packet) / "BRIEF.md").read_bytes()
    if hashlib.sha256(brief).hexdigest() != sealed["brief_sha"]:
        problems.append("BRIEF.md changed after sealing")
    if replicator.strip().lower() == str(sealed["builder"]).strip().lower():
        problems.append(f"replicator {replicator!r} is the builder - a self-replication proves nothing")
    for v in sealed["claims"].values():
        if repr(v["value"]) in brief.decode("utf-8") and len(repr(v["value"])) >= 3:
            problems.append(f"claimed value {v['value']!r} appears in the brief - not blind")
    if root is not None:
        rec = json.loads((Path(packet) / "recipe.json").read_text(encoding="utf-8"))
        for rel, h in rec["inputs"].items():
            p = Path(root) / rel
            if not p.is_file() or _sha_file(p) != h:
                problems.append(f"input changed since sealing: {rel}")
    rows = []
    for name, c in sorted(sealed["claims"].items()):
        want, tol = float(c["value"]), float(c["tol"])
        if name not in got:
            rows.append({"name": name, "want": want, "got": None, "result": "MISSING"})
            continue
        g = got[name]
        diff = abs(g - want) / max(abs(want), 1e-300) if want else abs(g)
        ok = g == want or diff <= tol
        rows.append({"name": name, "want": want, "got": g, "rel_diff": diff, "result": "MATCH" if ok else "MISMATCH"})
    m = sum(r["result"] == "MATCH" for r in rows)
    verdict = "INVALID" if problems else ("REPLICATED" if m == len(rows) and rows else ("PARTIAL" if m else "FAILED"))
    return {"verdict": verdict, "problems": problems, "rows": rows}


def format_report(v: dict) -> str:
    out = [f"{'claim':<20}{'claimed':>16}{'replicated':>16}  result"]
    for r in v["rows"]:
        out.append(f"{r['name']:<20}{r['want']:>16.10g}{'' if r['got'] is None else format(r['got'], '.10g'):>16}  "
                   f"{r['result']}" + (f" (rel diff {r['rel_diff']:.3g})" if r["result"] == "MISMATCH" else ""))
    out += [f"PROBLEM {p}" for p in v["problems"]]
    out.append(f"VERDICT {v['verdict']}")
    return "\n".join(out)


# ---------------------------------------------------------------- selftest
def _selftest() -> int:
    fails = 0

    def check(name, cond):
        nonlocal fails
        print(("PASS " if cond else "FAIL ") + name)
        fails += 0 if cond else 1

    tmp = Path(tempfile.mkdtemp(prefix="coldrep_st_"))
    try:
        root = tmp / "repo"
        root.mkdir()
        (root / "data.csv").write_text("1\n2\n3\n3.5\n", encoding="utf-8")
        (root / "stats.py").write_text(
            "import os, sys\nxs = [float(l) for l in open(sys.argv[1]) if l.strip()]\n"
            "print('n =', len(xs))\nprint('mean =', sum(xs) / len(xs))\n"
            "print('leak =', 1 if os.environ.get('SECRET_WARM_CACHE') else 0)\n", encoding="utf-8")
        recipe = {"command": ["{python}", "stats.py", "data.csv"], "inputs": ["stats.py", "data.csv"]}
        claims = {"mean": 2.375, "n": {"value": 4, "tol": 0}, "leak": 0}
        s = seal(recipe, claims, root, tmp / "pkt", tmp / "sealed.json", "builder-A")
        brief = (tmp / "pkt" / "BRIEF.md").read_text(encoding="utf-8")
        check("brief names the numbers but not their values", "- mean" in brief and "2.375" not in brief)
        os.environ["SECRET_WARM_CACHE"] = "1"
        try:
            out = run(tmp / "pkt", root)
        finally:
            del os.environ["SECRET_WARM_CACHE"]
        got = parse_numbers(out)
        check("clean-room run does not inherit the builder's environment", got.get("leak") == 0.0)
        v = verify(tmp / "pkt", s, got, "fresh-B", root)
        check("honest replication is REPLICATED", v["verdict"] == "REPLICATED")
        check("builder replicating itself is INVALID", verify(tmp / "pkt", s, got, "Builder-A")["verdict"] == "INVALID")
        bad = dict(got, mean=2.4)
        vb = verify(tmp / "pkt", s, bad, "fresh-B")
        check("a wrong number is a MISMATCH and the verdict PARTIAL",
              vb["verdict"] == "PARTIAL" and [r["result"] for r in vb["rows"] if r["name"] == "mean"] == ["MISMATCH"])
        check("a missing number is MISSING", verify(tmp / "pkt", s, {"n": 4.0}, "fresh-B")["rows"][0]["result"]
              == "MISSING")
        (root / "data.csv").write_text("1\n2\n3\n9\n", encoding="utf-8")
        check("changed input after sealing is INVALID",
              verify(tmp / "pkt", s, got, "fresh-B", root)["verdict"] == "INVALID")
        (tmp / "pkt" / "BRIEF.md").write_text(brief + "hint: mean = 2.375\n", encoding="utf-8")
        vt = verify(tmp / "pkt", s, got, "fresh-B")
        check("an edited brief that leaks the value is INVALID twice over",
              vt["verdict"] == "INVALID" and len(vt["problems"]) == 2)
        check("JSON and key=value outputs both parse",
              parse_numbers('{"a": 1.5, "b": "x"}') == {"a": 1.5} and parse_numbers("a: -2e-3\nb = x") == {"a": -0.002})
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("selftest:", "ALL PASS" if not fails else f"{fails} FAILED")
    return 0 if not fails else 1


def main(argv) -> int:
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    if argv[0] == "--selftest":
        return _selftest()
    cmd, args = argv[0], list(argv[1:])

    def opt(name, default=None):
        if name in args:
            i = args.index(name)
            v = args[i + 1]
            del args[i:i + 2]
            return v
        return default
    try:
        if cmd == "seal":
            rec = json.loads(Path(opt("--recipe")).read_text(encoding="utf-8"))
            cl = json.loads(Path(opt("--claims")).read_text(encoding="utf-8"))
            s = seal(rec, cl, opt("--root", "."), opt("--packet"), opt("--sealed"), opt("--builder"))
            print(f"sealed {len(s['claims'])} claims; hand over the packet folder only (never the sealed file)")
            return 0
        if cmd == "run":
            out = run(args[0], opt("--root", "."))
            o = opt("--out")
            if o:
                Path(o).write_text(out, encoding="utf-8")
            print(out)
            return 0
        if cmd == "verify":
            s = json.loads(Path(opt("--sealed")).read_text(encoding="utf-8"))
            got = parse_numbers(Path(opt("--got")).read_text(encoding="utf-8"))
            v = verify(args[0], s, got, opt("--replicator", ""), opt("--root"))
            print(format_report(v))
            return {"REPLICATED": 0, "PARTIAL": 1, "FAILED": 1}.get(v["verdict"], 2)
    except (ValueError, KeyError, OSError, IndexError, TypeError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
