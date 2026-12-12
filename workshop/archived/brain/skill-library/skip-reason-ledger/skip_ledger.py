"""skip_ledger - count pytest skip reasons across many recorded runs and flag the tests that never run
(backs the skip-reason-ledger skill).

Inputs: any mix of pytest console output files (.txt/.log/.out) and JUnit XML files (.xml). A text file is cut
into runs at each pytest result line ("228 passed, 6 skipped in 328.59s"); a JUnit file is one run per
<testsuite>. Recognised records:
  SKIPPED [N] path:line: reason            (-rs / -ra short summary; identity = path:line, weight N)
  path::test SKIPPED (reason) / PASSED     (-v progress lines; identity = node id)
  PASSED path::test / FAILED path::test    (-rA summary)
  <testcase ...><skipped message=.../>     (JUnit; no child = passed, failure/error = failed)
Per test identity it reports runs seen, runs skipped, runs passed, and the reasons; per reason the total weight,
runs and tests. A test is ALWAYS-SKIPPED when it was skipped in every run it appeared in (>= --min-runs runs) and
never passed anywhere. When the only evidence is -rs summaries (which never list passes), "never passed" is
marked `no-pass-evidence` rather than claimed.

    python skip_ledger.py PATH_OR_GLOB [...] [--min-runs 2] [--json]
    python skip_ledger.py --selftest
Directories are searched recursively for *.txt *.log *.out *.xml that look like pytest output. Read-only.
Exit 0, 2 bad args / nothing parseable.
"""
from __future__ import annotations

import glob
import json
import os
import re
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

sys.dont_write_bytecode = True
RESULT = re.compile(r"^=*\s*(?:\d+ (?:passed|failed|skipped|errors?|deselected|xfailed|xpassed|warnings?)"
                    r"(?:, )?)+ in [\d.]+s\b")
SHORT_SKIP = re.compile(r"^SKIPPED \[(\d+)\] (.+?):(\d+): (.*)$")
VERBOSE = re.compile(r"^(\S+::\S+?)\s+(PASSED|FAILED|SKIPPED|ERROR|XFAIL|XPASS)(?:\s+\((.*?)\))?\s*(?:\[\s*\d+%\])?\s*$")
RA = re.compile(r"^(PASSED|FAILED|ERROR) (\S+::\S+)")
LOOKS = re.compile(r"short test summary info|^SKIPPED \[\d+\]|::\S+ (PASSED|SKIPPED)|\d+ passed", re.M)
EXTS = {".txt", ".log", ".out", ".xml"}


def norm_reason(r: str) -> str:
    r = re.sub(r"^(Skipped|skip)\s*:\s*", "", r.strip(), flags=re.I)
    return re.sub(r"\s+", " ", re.sub(r"\d+(\.\d+)?", "N", r)).strip().lower()


def _id(path: str, rest: str = "") -> str:
    return path.replace("\\", "/") + rest


def parse_text(text: str, source: str) -> list:
    """List of runs; a run = {"source", "skips": [(id, reason, weight)], "passed": set, "failed": set}."""
    runs, cur = [], None

    def new():
        return {"source": source, "skips": [], "passed": set(), "failed": set(), "result": ""}
    for line in text.splitlines():
        line = line.rstrip()
        if cur is None:
            cur = new()
        m = SHORT_SKIP.match(line)
        if m:
            cur["skips"].append((_id(m.group(2), ":" + m.group(3)), m.group(4).strip(), int(m.group(1))))
            continue
        m = VERBOSE.match(line)
        if m:
            nid, st, why = _id(m.group(1)), m.group(2), m.group(3) or ""
            if st == "SKIPPED":
                cur["skips"].append((nid, why.strip(), 1))
            elif st in ("PASSED", "XPASS"):
                cur["passed"].add(nid)
            elif st in ("FAILED", "ERROR"):
                cur["failed"].add(nid)
            continue
        m = RA.match(line)
        if m:
            (cur["passed"] if m.group(1) == "PASSED" else cur["failed"]).add(_id(m.group(2)))
            continue
        if RESULT.match(line.strip("= ")) or RESULT.match(line):
            cur["result"] = line.strip("= ")
            runs.append(cur)
            cur = None
    if cur and (cur["skips"] or cur["passed"] or cur["failed"]):
        runs.append(cur)
    return runs


def parse_junit(path: Path) -> list:
    root = ET.parse(path).getroot()
    suites = [root] if root.tag == "testsuite" else root.findall(".//testsuite")
    runs = []
    for s in suites:
        run = {"source": str(path), "skips": [], "passed": set(), "failed": set(), "result": s.get("name", "")}
        for tc in s.iter("testcase"):
            f = tc.get("file") or tc.get("classname", "").replace(".", "/") + ".py"
            nid = _id(f, "::" + tc.get("name", "?"))
            sk = tc.find("skipped")
            if sk is not None:
                run["skips"].append((nid, (sk.get("message") or sk.text or "").strip(), 1))
            elif tc.find("failure") is not None or tc.find("error") is not None:
                run["failed"].add(nid)
            else:
                run["passed"].add(nid)
        runs.append(run)
    return runs


def collect(inputs) -> tuple:
    """(runs, refused): every input path / glob / directory expanded and parsed; unparseable files are refused."""
    files = []
    for i in inputs:
        p = Path(i)
        if p.is_dir():
            for dp, dns, fns in os.walk(p):
                dns[:] = [d for d in dns if d not in (".git", "__pycache__", "node_modules")]
                files += [Path(dp) / f for f in fns if Path(f).suffix.lower() in EXTS]
        elif p.is_file():
            files.append(p)
        else:
            files += [Path(x) for x in glob.glob(i, recursive=True)]
    runs, refused = [], []
    for f in sorted(set(files)):
        try:
            if f.suffix.lower() == ".xml":
                head = f.read_text(encoding="utf-8", errors="replace")[:4000]
                if "<testsuite" not in head:
                    continue
                runs += parse_junit(f)
            else:
                if f.stat().st_size > 50_000_000:
                    continue
                text = f.read_text(encoding="utf-8", errors="replace")
                if not LOOKS.search(text):
                    continue
                runs += parse_text(text, str(f))
        except (ET.ParseError, OSError) as e:
            refused.append((str(f), type(e).__name__))
    return runs, refused


def ledger(runs: list, min_runs: int = 2) -> dict:
    tests, reasons = {}, {}
    any_pass_lists = any(r["passed"] for r in runs)
    for i, r in enumerate(runs):
        seen = {}
        for nid, why, w in r["skips"]:
            seen.setdefault(nid, set()).add(why)
            k = norm_reason(why)
            rr = reasons.setdefault(k, {"reason": why, "weight": 0, "runs": set(), "tests": set()})
            rr["weight"] += w
            rr["runs"].add(i)
            rr["tests"].add(nid)
        for nid in set(seen) | r["passed"] | r["failed"]:
            t = tests.setdefault(nid, {"id": nid, "runs": 0, "skipped": 0, "passed": 0, "failed": 0, "reasons": set()})
            t["runs"] += 1
            t["skipped"] += nid in seen
            t["passed"] += nid in r["passed"]
            t["failed"] += nid in r["failed"]
            t["reasons"] |= {norm_reason(x) for x in seen.get(nid, ())}
    passed_ids = {t["id"] for t in tests.values() if t["passed"]}
    passed_files = {i.split("::")[0] for i in passed_ids}
    always = []
    for t in tests.values():
        if t["skipped"] == t["runs"] and t["runs"] >= min_runs and not t["passed"]:
            loc_only = "::" not in t["id"]
            evidence = ("no-pass-evidence (summary-only output never lists passes)" if loc_only or not any_pass_lists
                        else "never passed in any run")
            if loc_only and t["id"].rsplit(":", 1)[0] in passed_files:
                evidence = "location only; other tests in this file passed"
            always.append({**t, "reasons": sorted(t["reasons"]), "evidence": evidence})
    always.sort(key=lambda t: (-t["runs"], t["id"]))
    rs = sorted(({"reason": v["reason"], "key": k, "weight": v["weight"], "runs": len(v["runs"]),
                  "tests": len(v["tests"])} for k, v in reasons.items()), key=lambda x: (-x["weight"], x["key"]))
    return {"runs": len(runs), "sources": len({r["source"] for r in runs}), "reasons": rs, "always_skipped": always,
            "tests_seen": len(tests), "results": [r["result"] for r in runs]}


def render(rep: dict) -> str:
    out = [f"# {rep['runs']} pytest run(s) from {rep['sources']} file(s); {rep['tests_seen']} test ids seen",
           "## skip reasons (weight = skipped tests summed over runs)"]
    out += [f"  {r['weight']:5d}  runs {r['runs']:3d}  tests {r['tests']:3d}  {r['reason'][:110]}" for r in rep["reasons"]]
    out.append(f"## ALWAYS-SKIPPED ({len(rep['always_skipped'])}): skipped in every run they appeared in")
    out += [f"  {t['id']:60s} {t['skipped']}/{t['runs']} runs  [{'; '.join(t['reasons'])[:60]}]  {t['evidence']}"
            for t in rep["always_skipped"]]
    return "\n".join(out)


def _selftest() -> bool:
    ok = {}
    with tempfile.TemporaryDirectory() as td:
        d = Path(td)
        short = ("....s..s\n=========================== short test summary info ===\n"
                 "SKIPPED [1] tests\\test_live.py:34: network test; run with -m network\n"
                 "SKIPPED [2] tests\\test_gpu.py:10: no CUDA device 0\n"
                 "228 passed, 3 skipped in 328.59s (0:05:28)\n")
        (d / "run1.txt").write_text(short, encoding="utf-8")
        (d / "run2.log").write_text(short.replace("device 0", "device 1"), encoding="utf-8")
        verbose = ("tests/test_a.py::test_fast PASSED [ 33%]\n"
                   "tests/test_a.py::test_net SKIPPED (network test; run with -m network) [ 66%]\n"
                   "tests/test_a.py::test_flaky SKIPPED (flaky on windows) [100%]\n"
                   "==== 1 passed, 2 skipped in 0.12s ====\n"
                   "tests/test_a.py::test_fast PASSED\ntests/test_a.py::test_net SKIPPED (network test; run with -m network)\n"
                   "tests/test_a.py::test_flaky PASSED\n==== 2 passed, 1 skipped in 0.10s ====\n")
        (d / "verbose.out").write_text(verbose, encoding="utf-8")
        (d / "junit.xml").write_text(
            '<testsuites><testsuite name="ci"><testcase file="tests/test_a.py" name="test_net">'
            '<skipped message="network test; run with -m network"/></testcase>'
            '<testcase file="tests/test_a.py" name="test_fast"/></testsuite></testsuites>', encoding="utf-8")
        (d / "broken.xml").write_text("<testsuite><testcase name='x'>", encoding="utf-8")
        (d / "notes.txt").write_text("nothing to see here\n", encoding="utf-8")
        runs, refused = collect([str(d)])
        rep = ledger(runs)
        R = {r["key"]: r for r in rep["reasons"]}
        ok["runs are cut at each result line (2 short + 2 verbose + 1 junit = 5)"] = rep["runs"] == 5
        net = R.get(norm_reason("network test; run with -m network"), {})
        ok["planted known answer: 'network test' weight 5 across 5 runs"] = net.get("weight") == 5 and net.get("runs") == 5
        ok["SKIPPED [2] counts weight 2, and digits normalise ('device 0' = 'device 1')"] = (
            R.get("no cuda device n", {}).get("weight") == 4)
        A = {t["id"]: t for t in rep["always_skipped"]}
        ok["test_net (skipped in all 3 runs it appeared in, never passed) is ALWAYS-SKIPPED"] = (
            A.get("tests/test_a.py::test_net", {}).get("evidence") == "never passed in any run")
        ok["test_flaky passed once, so it is not always-skipped"] = "tests/test_a.py::test_flaky" not in A
        ok["a summary-only location is flagged with no-pass-evidence, not 'never passed'"] = (
            A.get("tests/test_live.py:34", {}).get("evidence", "").startswith("no-pass-evidence"))
        ok["planted bad input: a malformed JUnit file is refused and named"] = (
            [Path(x).name for x, _ in refused] == ["broken.xml"])
        ok["a non-pytest text file is ignored"] = all("notes.txt" not in r["source"] for r in runs)
        ok["no args with nothing parseable exits 2"] = main([str(d / "notes.txt")]) == 2
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    argv = list(argv)
    min_runs = 2
    if "--min-runs" in argv:
        i = argv.index("--min-runs")
        min_runs = int(argv[i + 1])
        del argv[i:i + 2]
    as_json = "--json" in argv
    inputs = [a for a in argv if not a.startswith("--")]
    runs, refused = collect(inputs)
    for f, why in refused:
        print(f"refused {f}: {why}", file=sys.stderr)
    if not runs:
        print("no pytest output found in the inputs", file=sys.stderr)
        return 2
    rep = ledger(runs, min_runs)
    print(json.dumps(rep, indent=1, default=sorted) if as_json else render(rep))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
