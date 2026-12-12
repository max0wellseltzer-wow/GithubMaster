"""key_triage - for every key-shaped string in some files, decide REAL vs FIXTURE without ever printing it.

    python key_triage.py PATH [PATH ...] [--transcripts DIR] [--user-env] [--json]
    python key_triage.py --selftest

For each DISTINCT hit (identified by an index H1, H2 ... and its shape + length, never its text):
  env_match    its sha256 equals the sha256 of a value in this process's environment (and, with --user-env, of a
               value under the Windows user environment HKCU\\Environment, read-only) - compared as hashes only
  first_seen   with --transcripts: where it FIRST appeared in the session transcripts (streamed): USER-TYPED (the
               user pasted it), TOOL-INPUT (a tool call carried it), TOOL-RESULT (a tool printed it), ASSISTANT-TEXT
               (the model wrote it), or NOT-SEEN
  fixture      the hit or its line looks made up: a word like fake/fixture/example/dummy/sentinel/placeholder/test
               on the line, a test or fixtures path, a run of 6+ identical characters, or low character entropy
VERDICT: REAL (env_match, or first_seen USER-TYPED) | FIXTURE (fixture signs and neither of those) |
         UNKNOWN-TREAT-AS-REAL (nothing proves it fake).
Output is booleans, counts, shape names, lengths, file paths and line numbers ONLY: no key text, no part of a
key, no environment value, no line content, no e-mail address. Exit 0 no REAL/UNKNOWN hit, 1 at least one, 2 bad args.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import math
import os
import re
import sys
import tempfile
from contextlib import redirect_stdout
from pathlib import Path

SHAPES = [("anthropic", r"sk-ant-[A-Za-z0-9_-]{20,}"), ("openai", r"sk-(?:proj-)?[A-Za-z0-9_-]{20,}"),
          ("github", r"gh[pousr]_[A-Za-z0-9]{30,}"), ("github-pat", r"github_pat_[A-Za-z0-9_]{30,}"),
          ("aws", r"AKIA[A-Z0-9]{16}"), ("slack", r"xox[abposr]-[A-Za-z0-9-]{10,}"),
          ("broker-id", r"\b[PA]K[A-Z0-9]{16,}\b")]
SHAPE_RX = re.compile("|".join(f"(?P<g{i}>{rx})" for i, (_, rx) in enumerate(SHAPES)))
FAKE_WORDS = re.compile(r"(?i)fake|fixture|example|dummy|sentinel|placeholder|redact|\btest|mock|sample|xxxx")
PRUNE = {".git", "__pycache__", "node_modules", ".venv", "venv"}


def sha(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def entropy(s: str) -> float:
    n = len(s)
    return -sum(c / n * math.log2(c / n) for c in (s.count(ch) for ch in set(s))) if n else 0.0


def looks_fake(value: str, line: str, path: str) -> bool:
    body = re.sub(r"^(sk-ant-|sk-proj-|sk-|gh[pousr]_|github_pat_|AKIA|xox[abposr]-|PK|AK)", "", value)
    return bool(FAKE_WORDS.search(line.replace(value, " ")) or re.search(r"(?i)[\\/](tests?|fixtures?)[\\/]", path)
                or re.search(r"(.)\1{5,}", body) or entropy(body) < 3.0)


def files_of(paths: list) -> list:
    out = []
    for p in map(Path, paths):
        if p.is_dir():
            for d, dirs, fs in os.walk(p):
                dirs[:] = [x for x in dirs if x not in PRUNE]
                out += [Path(d) / f for f in fs]
        elif p.is_file():
            out.append(p)
    return out


def scan(files: list) -> dict:
    hits: dict = {}
    for f in files:
        try:
            fh = open(f, encoding="utf-8", errors="replace")
        except OSError:
            continue
        with fh:
            for n, line in enumerate(fh, 1):
                for m in SHAPE_RX.finditer(line):
                    v = m.group(0)
                    shape = SHAPES[int(m.lastgroup[1:])][0]
                    h = hits.setdefault(sha(v), {"shape": shape, "len": len(v), "value": v, "where": [],
                                                 "fake_votes": 0, "occ": 0})
                    h["occ"] += 1
                    h["fake_votes"] += looks_fake(v, line, str(f))
                    if len(h["where"]) < 5:
                        h["where"].append(f"{f}:{n}")
    return hits


def env_hashes(environ: dict, user_env: bool = False) -> set:
    vals = [v for v in environ.values() if isinstance(v, str) and len(v) >= 16]
    if user_env and os.name == "nt":
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as k:
                i = 0
                while True:
                    try:
                        _, v, _ = winreg.EnumValue(k, i)
                    except OSError:
                        break
                    if isinstance(v, str) and len(v) >= 16:
                        vals.append(v)
                    i += 1
        except OSError:
            pass
    return {sha(v.strip().strip("'\"")) for v in vals}


def first_seen(folder: Path, hits: dict) -> dict:
    """{hash: (timestamp, channel)} of the earliest record carrying each hit, streamed."""
    values = {h["value"]: k for k, h in hits.items()}
    seen: dict = {}
    for f in sorted(folder.rglob("*.jsonl")):
        with open(f, encoding="utf-8", errors="replace") as fh:
            for raw in fh:
                present = [v for v in values if v in raw]
                if not present:
                    continue
                try:
                    rec = json.loads(raw)
                except json.JSONDecodeError:
                    continue
                ts = rec.get("timestamp") or ""
                c = (rec.get("message") or {}).get("content")
                parts = []
                if isinstance(c, str):
                    parts.append(("USER-TYPED" if rec.get("type") == "user" else "ASSISTANT-TEXT", c))
                elif isinstance(c, list):
                    for b in c:
                        if not isinstance(b, dict):
                            continue
                        t = b.get("type")
                        if t == "tool_use":
                            parts.append(("TOOL-INPUT", json.dumps(b.get("input"), ensure_ascii=False)))
                        elif t == "tool_result":
                            parts.append(("TOOL-RESULT", json.dumps(b.get("content"), ensure_ascii=False)))
                        elif t == "text":
                            parts.append(("USER-TYPED" if rec.get("type") == "user" else "ASSISTANT-TEXT",
                                          b.get("text", "")))
                for v in present:
                    for ch, txt in parts:
                        if v in txt:
                            k = values[v]
                            if k not in seen or (ts and ts < seen[k][0]):
                                seen[k] = (ts, ch)
                            break
    return seen


def triage(hits: dict, envh: set, seen: dict | None) -> list:
    rows = []
    for i, (k, h) in enumerate(sorted(hits.items(), key=lambda kv: (kv[1]["shape"], kv[1]["where"][0])), 1):
        env_match = k in envh
        fs = seen.get(k, ("", "NOT-SEEN"))[1] if seen is not None else "NOT-CHECKED"
        fixture = h["fake_votes"] > 0
        verdict = "REAL" if env_match or fs == "USER-TYPED" else ("FIXTURE" if fixture else "UNKNOWN-TREAT-AS-REAL")
        rows.append({"id": f"H{i}", "shape": h["shape"], "len": h["len"], "occurrences": h["occ"],
                     "env_match": env_match, "first_seen": fs, "user_paste": fs == "USER-TYPED",
                     "fixture_signs": fixture, "verdict": verdict, "where": h["where"]})
    return rows


def main(argv: list, environ: dict | None = None) -> int:
    ap = argparse.ArgumentParser(description="REAL vs FIXTURE for key-shaped hits; prints no secret")
    ap.add_argument("paths", nargs="*")
    ap.add_argument("--transcripts")
    ap.add_argument("--user-env", action="store_true")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return _selftest()
    files = files_of(a.paths)
    if not files:
        print("bad args: no readable file in the given paths", file=sys.stderr)
        return 2
    hits = scan(files)
    seen = first_seen(Path(a.transcripts), hits) if a.transcripts else None
    rows = triage(hits, env_hashes(os.environ if environ is None else environ, a.user_env), seen)
    if a.json:
        print(json.dumps(rows))
    else:
        print(f"key-hit-triage: {len(rows)} distinct key-shaped hits in {len(files)} files")
        for r in rows:
            print(f"  {r['id']:4s} <{r['shape']} len {r['len']}> occ={r['occurrences']} env_match={r['env_match']} "
                  f"user_paste={r['user_paste']} first_seen={r['first_seen']} fixture_signs={r['fixture_signs']}"
                  f"  -> {r['verdict']}")
            for w in r["where"]:
                print(f"         at {w}")
        tally: dict = {}
        for r in rows:
            tally[r["verdict"]] = tally.get(r["verdict"], 0) + 1
        print("  totals: " + (" ".join(f"{k}={v}" for k, v in sorted(tally.items())) or "none"))
    return 1 if any(r["verdict"] != "FIXTURE" for r in rows) else 0


def _selftest() -> int:
    ok = {}
    real_key = "sk-" + "".join("Ab3Xy9Qw7Rt5Lm2Np8Kj4Hg6Fd1Sz0Vc"[i % 32] for i in range(7, 47))
    pasted = "ghp_" + "Zq8Wn3Lk5Rt7Yp2Xm9Bv4Cs6Df1Gh0Jk3Lm8Np"
    fixture = "sk-" + "FAKE" + "x" * 30
    unknown = "AKIA" + "Q7W2E9R4T6Y1U8I3"
    with tempfile.TemporaryDirectory() as td:
        d = Path(td)
        (d / "src").mkdir()
        (d / "src" / "cfg.py").write_text(f"API = '{real_key}'\nGH = '{pasted}'\nAWS = '{unknown}'\n", encoding="utf-8")
        (d / "tests").mkdir()
        (d / "tests" / "test_scan.py").write_text(f"FAKE = '{fixture}'  # sentinel\nAGAIN = '{real_key}'\n",
                                                  encoding="utf-8")
        tx = d / "tx"
        tx.mkdir()
        (tx / "s.jsonl").write_text("\n".join(json.dumps(r) for r in [
            {"type": "user", "timestamp": "2026-10-16T02:00:00Z", "message": {"content": [
                {"type": "tool_result", "content": f"env dump {unknown}"}]}},
            {"type": "assistant", "timestamp": "2026-10-16T02:30:00Z", "message": {"content": [
                {"type": "tool_use", "input": {"command": f"grep {fixture}"}}]}},
            {"type": "user", "timestamp": "2026-10-16T01:00:00Z", "message": {"content": f"here is my key {pasted}"}},
            {"type": "user", "timestamp": "2026-10-16T03:00:00Z", "message": {"content": [
                {"type": "tool_result", "content": f"found {pasted}"}]}}]) + "\n", encoding="utf-8")
        env = {"OPENAI_API_KEY": real_key, "PATH": "x"}
        hits = scan(files_of([str(d / "src"), str(d / "tests")]))
        rows = {r["shape"] + str(r["len"]): r for r in triage(hits, env_hashes(env), first_seen(tx, hits))}
        by = {r["verdict"]: r for r in rows.values()}
        ok["four distinct hits (a repeat is one hit with 2 occurrences)"] = len(hits) == 4 and \
            max(h["occ"] for h in hits.values()) == 2
        r_real = [r for r in rows.values() if r["env_match"]]
        ok["the env-matching key is REAL by env_match"] = len(r_real) == 1 and r_real[0]["verdict"] == "REAL"
        r_paste = [r for r in rows.values() if r["shape"] == "github"][0]
        ok["a key first typed by the user is REAL, even though a tool printed it later"] = \
            r_paste["first_seen"] == "USER-TYPED" and r_paste["verdict"] == "REAL"
        r_fake = [r for r in rows.values() if r["fixture_signs"] and not r["env_match"]]
        ok["a FAKE sentinel in tests is FIXTURE"] = any(r["verdict"] == "FIXTURE" for r in r_fake)
        r_unk = [r for r in rows.values() if r["shape"] == "aws"][0]
        ok["a key first seen in a tool RESULT is not a user paste: UNKNOWN-TREAT-AS-REAL"] = \
            r_unk["first_seen"] == "TOOL-RESULT" and r_unk["verdict"] == "UNKNOWN-TREAT-AS-REAL"
        ok["a key first seen in a tool call is TOOL-INPUT"] = any(r["first_seen"] == "TOOL-INPUT" for r in r_fake)
        ok["env values are compared as hashes"] = sha(real_key) in env_hashes(env)
        ok["low entropy body is a fixture sign"] = looks_fake("sk-" + "ab" * 12, "x", "src/a.py")
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = main([str(d / "src"), str(d / "tests"), "--transcripts", str(tx)], environ=env)
            main([str(d / "src"), "--json"], environ=env)
        out = buf.getvalue()
        ok["exit 1 when a REAL or UNKNOWN hit exists"] = code == 1
        ok["no key text or 8-character key fragment is ever printed"] = not any(
            v[i:i + 8] in out for v in (real_key, pasted, fixture, unknown) for i in range(len(v) - 7))
        ok["no line content is printed"] = "API =" not in out and "here is my key" not in out
        (d / "only").mkdir()
        (d / "only" / "f.txt").write_text(f"x = '{fixture}'\n", encoding="utf-8")
        with redirect_stdout(io.StringIO()):
            ok["exit 0 when every hit is a FIXTURE"] = main([str(d / "only")], environ={}) == 0
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    print("SELFTEST " + ("OK" if all(ok.values()) else "FAILED"))
    return 0 if all(ok.values()) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
