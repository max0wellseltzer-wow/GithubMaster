"""heredoc_promoter - which inline python bodies keep getting retyped, clustered by AST shape (backs heredoc-promoter).

Every Bash / PowerShell tool call in the session transcripts is scanned for inline python:
  heredoc     python [flags] - <<'EOF' ... EOF          (any delimiter, quoted or not, <<- too)
  herestring  @' ... '@ | python [flags] -             (PowerShell)
  dash-c      python [flags] -c "..." / '...'
Each body is dedented and ast.parse()d. Its fingerprint is a sha1 of ast.dump() with every literal replaced by
its type (str/int/float/...), so the same snippet with a different path or number lands in the same cluster;
--strict keeps literals. Clusters seen in >= --min-sessions sessions and >= --min-count times, with at least
--min-nodes AST nodes (so `print(1)` never ranks), are listed by sessions then count, each with a
representative body (the latest instance, masked by transcript-grep's mask()). Bodies that fail to parse are
counted apart (per kind) and never clustered.

    python heredoc_promoter.py [--root DIR] [--min-sessions 2] [--min-count 3] [--min-nodes 8] [--top 15]
                               [--lines 12] [--strict] [--json]
    python heredoc_promoter.py --selftest
--root defaults to ~/.claude/projects (every *.jsonl below it, subagents included). Files stream one line at a
time and a line is parsed only when it carries a tool_use AND the word python. Read-only. Exit 0, 2 bad args.
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import re
import sys
import tempfile
import textwrap
import warnings
from pathlib import Path

sys.dont_write_bytecode = True
SK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SK / "transcript-grep"))
from transcript_grep import mask  # noqa: E402

PY = r"(?:python3?|py)(?:\.exe)?"
HEREDOC = re.compile(PY + r"""\b[^\n|;&]*?\s-\s*<<-?\s*(['"]?)(\w+)\1[^\n]*\n(.*?)\n[ \t]*\2[ \t]*(?:\n|$)""", re.S)
HERESTRING = re.compile(r"""@(['"])\r?\n(.*?)\r?\n\1@\s*\|\s*""" + PY + r"""\b[^\n|;]*?\s-(?:\s|$)""", re.S)
DASH_C = re.compile(PY + r"""\b(?:\s+-[A-Za-z]+)*?\s+-c\s+(["'])""")


def _quoted(s: str, i: int, q: str):
    """Read a shell-quoted string starting just after the opening quote q at s[i]; return (body, end) or None."""
    out, n = [], len(s)
    while i < n:
        c = s[i]
        if c == q:
            return "".join(out), i + 1
        if q == '"' and c == "\\" and i + 1 < n and s[i + 1] in '"\\$`':
            out.append(s[i + 1])
            i += 2
            continue
        out.append(c)
        i += 1
    return None


def bodies(cmd: str) -> list:
    """(kind, body) for every inline python body in one shell command string."""
    out = [("heredoc", m.group(3)) for m in HEREDOC.finditer(cmd)]
    out += [("herestring", m.group(2)) for m in HERESTRING.finditer(cmd)]
    for m in DASH_C.finditer(cmd):
        got = _quoted(cmd, m.end(), m.group(1))
        if got is not None:
            out.append(("dash-c", got[0]))
    return out


class _Norm(ast.NodeTransformer):
    def visit_Constant(self, node):
        return ast.copy_location(ast.Name(id="<" + type(node.value).__name__ + ">", ctx=ast.Load()), node)


def fingerprint(body: str, strict: bool = False):
    """(sha1 hex[:12], node count) of the body's AST, literals typed out unless strict; None when it won't parse."""
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")              # invalid-escape SyntaxWarnings from retyped regexes
            tree = ast.parse(textwrap.dedent(body).replace("\r\n", "\n"))
    except (SyntaxError, ValueError):
        return None
    if not strict:
        tree = _Norm().visit(tree)
    dump = ast.dump(tree, annotate_fields=False, include_attributes=False)
    return hashlib.sha1(dump.encode()).hexdigest()[:12], sum(1 for _ in ast.walk(tree))


def iter_commands(root: Path):
    """Yield (session, timestamp, command) for every Bash/PowerShell tool_use mentioning python, streamed."""
    for f in sorted(Path(root).rglob("*.jsonl")):
        try:
            fh = f.open(encoding="utf-8", errors="replace")
        except OSError:
            continue
        with fh:
            for raw in fh:
                if '"tool_use"' not in raw or "py" not in raw:
                    continue
                try:
                    rec = json.loads(raw)
                except ValueError:
                    continue
                c = (rec.get("message") or {}).get("content") if isinstance(rec, dict) else None
                if not isinstance(c, list):
                    continue
                for b in c:
                    if isinstance(b, dict) and b.get("type") == "tool_use" and isinstance(b.get("input"), dict):
                        cmd = b["input"].get("command")
                        if isinstance(cmd, str) and "py" in cmd:
                            yield str(rec.get("sessionId") or f.stem)[:8], str(rec.get("timestamp") or ""), cmd


def promote(commands, strict=False, min_sessions=2, min_count=3, min_nodes=8) -> dict:
    clusters, unparsed, total = {}, {}, 0
    for sess, ts, cmd in commands:
        for kind, body in bodies(cmd):
            total += 1
            fp = fingerprint(body, strict)
            if fp is None:
                unparsed[kind] = unparsed.get(kind, 0) + 1
                continue
            h, nodes = fp
            c = clusters.setdefault(h, {"hash": h, "nodes": nodes, "count": 0, "sessions": set(), "kinds": set(),
                                        "ts": "", "body": ""})
            c["count"] += 1
            c["sessions"].add(sess)
            c["kinds"].add(kind)
            if ts >= c["ts"]:
                c["ts"], c["body"] = ts, textwrap.dedent(body).strip()
    rows = [c for c in clusters.values()
            if len(c["sessions"]) >= min_sessions and c["count"] >= min_count and c["nodes"] >= min_nodes]
    rows.sort(key=lambda c: (-len(c["sessions"]), -c["count"], c["hash"]))
    return {"bodies": total, "parsed": total - sum(unparsed.values()), "unparsed": unparsed,
            "clusters": len(clusters), "rows": [{**c, "sessions": sorted(c["sessions"]), "kinds": sorted(c["kinds"])}
                                                 for c in rows]}


def render(rep: dict, top: int, lines: int) -> str:
    out = [f"# {rep['bodies']} inline python bodies, {rep['parsed']} parsed into {rep['clusters']} AST clusters; "
           f"unparsed {sum(rep['unparsed'].values())} {rep['unparsed'] or ''}".rstrip(),
           f"# {len(rep['rows'])} promotion candidates (shown {min(top, len(rep['rows']))})"]
    for r in rep["rows"][:top]:
        out.append(f"\n## {r['hash']}  count {r['count']}  sessions {len(r['sessions'])} ({', '.join(r['sessions'])})"
                   f"  nodes {r['nodes']}  via {'/'.join(r['kinds'])}  latest {r['ts'][:16]}")
        body = mask(r["body"]).splitlines()
        out += ["    " + x[:160] for x in body[:lines]]
        if len(body) > lines:
            out.append(f"    ... +{len(body) - lines} lines")
    return "\n".join(out)


def _selftest() -> bool:
    ok = {}
    snippet = "import json\nfrom pathlib import Path\nfor p in Path('{d}').glob('*.json'):\n    print(p, len(json.loads(p.read_text())))\n"
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)

        def rec(sess, ts, cmd):
            return json.dumps({"type": "assistant", "sessionId": sess, "timestamp": ts, "message": {"content": [
                {"type": "tool_use", "name": "Bash", "input": {"command": cmd}}]}})
        rows = []
        for i, sess in enumerate(("aaaa1111", "bbbb2222", "cccc3333")):         # planted: same shape, 3 sessions
            body = snippet.format(d=f"/data/run{i}")
            rows.append(rec(sess, f"2026-10-1{i}T10:00", f"cd /x && python -B - <<'EOF'\n{body}EOF"))
        rows.append(rec("aaaa1111", "2026-10-13T10:00", 'python -c "import json; from pathlib import Path; '
                                                         'print(json.loads(Path(\\"k.json\\").read_text())[\\"a\\"])"'))
        rows.append(rec("bbbb2222", "2026-10-13T11:00", "python - <<EOF\ndef broken(:\n    pass\nEOF"))   # bad input
        rows.append(rec("cccc3333", "2026-10-13T12:00", "@'\nprint(1)\n'@ | python -"))
        rows.append(rec("dddd4444", "2026-10-13T13:00", "ls -la  # mentions python but runs none"))
        (root / "s.jsonl").write_text("\n".join(rows) + "\nnot json\n", encoding="utf-8")
        rep = promote(iter_commands(root), min_sessions=2, min_count=2, min_nodes=8)
        ok["planted known answer: one snippet with 3 different paths = 1 cluster, count 3, 3 sessions"] = (
            len(rep["rows"]) == 1 and rep["rows"][0]["count"] == 3 and len(rep["rows"][0]["sessions"]) == 3)
        ok["the representative body is the latest instance"] = "/data/run2" in rep["rows"][0]["body"]
        ok["planted bad input: a body that does not parse is counted apart, never clustered"] = (
            rep["unparsed"] == {"heredoc": 1})
        ok["all three extraction kinds are found (heredoc, dash-c, PowerShell herestring)"] = rep["bodies"] == 6
        strict = promote(iter_commands(root), strict=True, min_sessions=2, min_count=2, min_nodes=8)
        ok["--strict keeps literals, so the three path variants split apart"] = strict["rows"] == []
        ok["--min-nodes keeps print(1) out of the candidates"] = (
            promote(iter_commands(root), min_sessions=1, min_count=1, min_nodes=8)["rows"].__len__() == 2)
        ok["dash-c unescapes \\\" inside double quotes before parsing"] = (
            bodies('python -c "print(\\"hi\\")"') == [("dash-c", 'print("hi")')])
        ok["fingerprint ignores literal values but not structure"] = (
            fingerprint("x = f('a', 1)")[0] == fingerprint("x = f('b', 2)")[0] != fingerprint("x = g('a', 1)")[0])
        secret = "sk-" + "Z" * 30
        ok["the printed body is masked"] = secret not in render(
            {"bodies": 1, "parsed": 1, "unparsed": {}, "clusters": 1, "rows": [
                {"hash": "h", "count": 2, "sessions": ["a", "b"], "nodes": 9, "kinds": ["heredoc"], "ts": "",
                 "body": f"KEY = '{secret}'"}]}, 5, 5)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    ap = argparse.ArgumentParser(description="cluster retyped inline python bodies by AST shape")
    ap.add_argument("--root", default=str(Path.home() / ".claude" / "projects"))
    ap.add_argument("--min-sessions", type=int, default=2)
    ap.add_argument("--min-count", type=int, default=3)
    ap.add_argument("--min-nodes", type=int, default=8)
    ap.add_argument("--top", type=int, default=15)
    ap.add_argument("--lines", type=int, default=12)
    ap.add_argument("--strict", action="store_true")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    if not Path(a.root).is_dir():
        print(f"bad args: no such directory {a.root}", file=sys.stderr)
        return 2
    rep = promote(iter_commands(Path(a.root)), a.strict, a.min_sessions, a.min_count, a.min_nodes)
    if a.json:
        print(json.dumps({**rep, "rows": [{**r, "body": mask(r["body"])} for r in rep["rows"][:a.top]]}, indent=1))
    else:
        print(render(rep, a.top, a.lines))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
