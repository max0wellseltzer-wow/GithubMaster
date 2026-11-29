"""hapax - the vocabulary of hand-typed shell commands across sessions: what is said once, what keeps being said.

Corpus linguistics counts word types: a hapax legomenon occurs once; the rank-frequency curve follows Zipf's law.
Here the "words" are command SHAPES. Every Bash / PowerShell tool call in the session transcripts is split at
shell separators (&&, ||, ;, |, newlines) into clauses; each clause is normalised - quoted strings -> S, paths ->
P (a script keeps its file name: P:tool.py), long hex -> H, numbers -> N - and its first --width tokens form the
shape. The tool reports distinct shapes, the HAPAX share (shapes typed once), the Zipf slope of rank vs frequency,
and the AUTOMATION CANDIDATES: shapes repeated in at least --min-sessions sessions, tagged SKILL-TOOL when the
script it runs already lives in --skills-root (adopted) or HAND when it does not.

    python hapax.py --root PROJECT_DIR [--sub] [--skills-root DIR] [--width 4] [--min-sessions 3] [--min-count 10]
                    [--top 25] [--json]
    python hapax.py --selftest
Read-only; shapes carry no strings or paths, so no secret can print. Exit 0, 2 bad args.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
import tempfile
from pathlib import Path

SEP = re.compile(r"&&|\|\||;|\r?\n")
HEREDOC = re.compile(r"<<-?\s*['\"]?(\w+)['\"]?[^\n]*\n.*?\n\s*\1\b", re.S)
HERESTRING = re.compile(r"@(['\"])\r?\n.*?\r?\n\1@", re.S)
QUOTED = re.compile(r"\"(?:[^\"\\]|\\.)*\"|'[^']*'")
SCRIPT = re.compile(r"[\w.-]+\.(?:py|bat|cmd|sh|ps1)$", re.I)
STOP = {"cd", "echo", "pwd", "sleep", "exit", "true", "set", "fi", "done", "do", "then", "else", "}", "{", ")", "("}


def norm_token(tok: str) -> str:
    if "/" in tok or "\\" in tok:
        m = SCRIPT.search(tok.rstrip("\"'"))
        return "P:" + m.group(0).lower() if m else "P"
    if re.fullmatch(r"[0-9a-fA-F]{7,}", tok):
        return "H"
    if re.fullmatch(r"[-+]?\d+(?:\.\d+)?[a-zA-Z%]{0,2}", tok):
        return "N"
    m = SCRIPT.fullmatch(tok)
    return "P:" + tok.lower() if m else tok


def shapes(cmd: str, width: int) -> list:
    """Live run 2026-10-16: without these rules the top 'candidates' were pipe filters (head N, tail N,
    Select-Object -Last N) and here-doc bodies (EOF, from pathlib import Path) - not commands anyone typed."""
    cmd = HEREDOC.sub(" HEREDOC ", cmd)
    cmd = HERESTRING.sub(" S ", cmd)
    out = []
    for clause in SEP.split(QUOTED.sub(" S ", cmd)):
        clause = clause.split("|", 1)[0]            # the head of a pipeline is the command; the rest are filters
        toks = [norm_token(t) for t in clause.split()]
        toks = [t for t in toks if t]
        if not toks or toks[0].lower() in STOP or toks[0].startswith("#") or toks[0] in ("S", "P", "N", "H") \
                or toks[0].startswith("P:"):
            continue
        out.append(" ".join(toks[:width]))
    return out


def corpus(files: list, width: int) -> tuple[dict, dict]:
    count: dict = {}
    sess: dict = {}
    for f in files:
        sid = f.parent.parent.name[:8] if f.parent.name == "subagents" else f.stem[:8]
        with open(f, encoding="utf-8", errors="replace") as fh:
            for raw in fh:
                if '"tool_use"' not in raw:
                    continue
                try:
                    rec = json.loads(raw)
                except json.JSONDecodeError:
                    continue
                for b in (rec.get("message") or {}).get("content") or []:
                    if isinstance(b, dict) and b.get("type") == "tool_use" and b.get("name") in ("Bash", "PowerShell"):
                        cmd = (b.get("input") or {}).get("command")
                        if isinstance(cmd, str):
                            for s in shapes(cmd, width):
                                count[s] = count.get(s, 0) + 1
                                sess.setdefault(s, set()).add(sid)
    return count, sess


def zipf_slope(counts: list, top: int = 200) -> float | None:
    c = sorted(counts, reverse=True)[:top]
    if len(c) < 3:
        return None
    xs = [math.log(r) for r in range(1, len(c) + 1)]
    ys = [math.log(v) for v in c]
    mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
    sxx = sum((x - mx) ** 2 for x in xs)
    return sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sxx


def skill_tools(root: Path | None) -> set:
    if not root or not root.is_dir():
        return set()
    return {p.name.lower() for p in root.glob("*/*.py")} | {p.name.lower() for p in root.glob("*/scripts/*.py")}


def report(count: dict, sess: dict, tools: set, min_sessions: int, min_count: int) -> dict:
    distinct = len(count)
    hapax = sum(1 for v in count.values() if v == 1)
    cands = []
    for s, n in count.items():
        if len(sess[s]) >= min_sessions and n >= min_count:
            scripts = [t[2:] for t in s.split() if t.startswith("P:")]
            runs = s.split()[0].lower() in ("python", "python3", "py", "bash", "sh", "powershell", "pwsh", "cmd")
            tag = "SKILL-TOOL" if runs and any(x in tools for x in scripts) else "HAND"   # grep P:x.py is not a run
            cands.append({"shape": s, "count": n, "sessions": len(sess[s]), "tag": tag})
    cands.sort(key=lambda r: -(r["count"] * r["sessions"]))
    return {"calls_clauses": sum(count.values()), "distinct": distinct, "hapax": hapax,
            "hapax_share": hapax / distinct if distinct else 0.0, "zipf_slope": zipf_slope(list(count.values())),
            "candidates": cands}


def main(argv: list) -> int:
    ap = argparse.ArgumentParser(description="command-shape vocabulary across sessions: hapax share, Zipf, candidates")
    ap.add_argument("--root")
    ap.add_argument("--sub", action="store_true")
    ap.add_argument("--skills-root")
    ap.add_argument("--width", type=int, default=4)
    ap.add_argument("--min-sessions", type=int, default=3)
    ap.add_argument("--min-count", type=int, default=10)
    ap.add_argument("--top", type=int, default=25)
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
    count, sess = corpus(files, a.width)
    r = report(count, sess, skill_tools(Path(a.skills_root) if a.skills_root else None), a.min_sessions, a.min_count)
    if a.json:
        print(json.dumps(r))
        return 0
    z = "n/a" if r["zipf_slope"] is None else f"{r['zipf_slope']:.2f}"
    print(f"hapax-commands: {r['calls_clauses']} command clauses, {r['distinct']} distinct shapes, "
          f"hapax {r['hapax']} ({100 * r['hapax_share']:.0f}%), Zipf slope {z}")
    hand = [c for c in r["candidates"] if c["tag"] == "HAND"]
    print(f"  {len(r['candidates'])} shapes repeated in >= {a.min_sessions} sessions and >= {a.min_count} times; "
          f"{len(hand)} still HAND-typed")
    for c in r["candidates"][:a.top]:
        print(f"  {c['count']:6d} x  {c['sessions']:2d} sessions  {c['tag']:10s}  {c['shape']}")
    return 0


def _selftest() -> int:
    ok = {}
    ok["quoted strings, paths, numbers and hex are masked"] = shapes(
        'git commit -m "fix 12" && python C:/x/tools/run_it.py --n 5 abcdef1234', 6) == \
        ["git commit -m S", "python P:run_it.py --n N H"]
    ok["separators split clauses, cd is a stop word, pipe filters are dropped"] = \
        shapes("cd /c/x; ls -la | grep foo", 4) == ["ls -la"]
    ok["a here-doc body is not a command"] = shapes("python - <<'EOF'\nfrom pathlib import Path\nprint(1)\nEOF", 4) \
        == ["python - HEREDOC"]
    ok["width caps the shape"] = shapes("a b c d e f", 3) == ["a b c"]
    ok["Zipf slope does not depend on input order"] = \
        abs(zipf_slope([5, 1000, 2, 300, 50, 9]) - zipf_slope([1000, 300, 50, 9, 5, 2])) < 1e-12
    ok["Zipf slope of 1/r counts is about -1"] = abs(zipf_slope([1000 // r for r in range(1, 101)]) + 1) < 0.05
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        def sess_file(name, cmds):
            recs = [{"type": "assistant", "message": {"content": [
                {"type": "tool_use", "name": "Bash", "input": {"command": c}}]}} for c in cmds]
            recs.append({"type": "assistant", "message": {"content": [
                {"type": "tool_use", "name": "Read", "input": {"command": "git log"}}]}})
            (root / name).write_text("\n".join(json.dumps(r) for r in recs) + "\n", encoding="utf-8")
        for i, s in enumerate(("aaaa1111", "bbbb2222", "cccc3333")):
            sess_file(f"{s}.jsonl", ["git status --short"] * 4 + [f"python D:/s/skill/tool_x.py --n {i}"] * 4
                      + ["grep -n 'def' D:/s/skill/tool_x.py"] * 4 + [f"unique_cmd_{s}"]
                      + (["solo_heavy x"] * 12 + ["twice y"] * 2 if i == 0 else []))
        sk = root / "skills" / "tool-x"
        sk.mkdir(parents=True)
        (sk / "tool_x.py").write_text("x = 1\n", encoding="utf-8")
        count, sess = corpus(sorted(root.glob("*.jsonl")), 4)
        r = report(count, sess, skill_tools(root / "skills"), 3, 10)
        cand = {c["shape"]: c for c in r["candidates"]}
        ok["a shape repeated across sessions is a candidate with its counts"] = \
            cand.get("git status --short", {}).get("count") == 12 and cand["git status --short"]["sessions"] == 3
        ok["a repeated call of a skill's tool is SKILL-TOOL, a plain command is HAND"] = \
            cand.get("python P:tool_x.py --n N", {}).get("tag") == "SKILL-TOOL" and \
            cand["git status --short"]["tag"] == "HAND" and cand.get("grep -n S P:tool_x.py", {}).get("tag") == "HAND"
        ok["one-off shapes are hapax; non-shell tools are ignored"] = r["hapax"] == 3 and r["distinct"] == 8
        ok["a shape typed often but in ONE session is not a candidate"] = "solo_heavy x" not in cand
        ok["exit 2 without a root"] = main([]) == 2
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    print("SELFTEST " + ("OK" if all(ok.values()) else "FAILED"))
    return 0 if all(ok.values()) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
