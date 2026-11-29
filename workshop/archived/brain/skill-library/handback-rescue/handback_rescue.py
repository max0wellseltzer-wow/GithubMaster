"""handback_rescue - recover a subagent's final hand-back report from session transcripts (backs handback-rescue).

When a subagent could not write its report file, the report still exists inside the transcripts:
  * the parent session's .jsonl carries it as an <agent-message from="ID"> frame (queue-operation 'content' or a user
    message), every report line indented by the harness;
  * the subagent's own subagents/agent-ID.jsonl carries the SubagentHandback tool_use whose input.message is the
    report verbatim.
This tool STREAMS the .jsonl files line by line (they reach 100+ MB), json-parses only lines that contain the agent
id, collects every candidate text, picks the longest, strips the harness indent and saves it. Key-shaped strings
(sk-..., ghp_..., AKIA..., xox?-..., AIza..., private-key blocks, long mixed-case+digit tokens) are replaced with
<REDACTED> in everything printed AND saved; lower-case hex (shas, agent ids, session ids) is kept.

    python handback_rescue.py list TRANSCRIPT.jsonl [MORE.jsonl ...]
    python handback_rescue.py get  TRANSCRIPT.jsonl [MORE.jsonl ...] --agent ID [--out FILE] [--preview N]
    python handback_rescue.py --selftest
Exit: 0 found/saved, 1 nothing found for that id, 2 bad arguments.
"""
from __future__ import annotations

import json
import re
import sys
import tempfile
from pathlib import Path

FRAME = re.compile(r'<agent-message from="([A-Za-z0-9_-]+)">\n?(.*?)(?:</agent-message>|\Z)', re.S)
FOLLOWS = "The report follows:"
KEY_SHAPES = [
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?(-----END [A-Z ]*PRIVATE KEY-----|\Z)", re.S),
    re.compile(r"\b(?:sk|rk|pk)-[A-Za-z0-9_-]{16,}"),
    re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}"),
    re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}"),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    re.compile(r"\bxox[abposr]-[A-Za-z0-9-]{10,}"),
    re.compile(r"\bAIza[0-9A-Za-z_-]{30,}"),
]
LONG_TOKEN = re.compile(r"[A-Za-z0-9_+/=-]{32,}")


def _mixed(tok: str) -> bool:
    return any(c.isupper() for c in tok) and any(c.islower() for c in tok) and any(c.isdigit() for c in tok)


def redact(text: str) -> tuple[str, int]:
    n = 0
    for rx in KEY_SHAPES:
        text, k = rx.subn("<REDACTED>", text)
        n += k
    def _long(m):
        nonlocal n
        if _mixed(m.group(0)):
            n += 1
            return "<REDACTED>"
        return m.group(0)
    return LONG_TOKEN.sub(_long, text), n


def strip_indent(body: str) -> str:
    """Drop the frame preamble (up to 'The report follows:') and the harness's 2-space indent on every line."""
    if FOLLOWS in body:
        body = body.split(FOLLOWS, 1)[1]
        body = body[1:] if body.startswith("\n") else body
    lines = body.split("\n")
    nonblank = [ln for ln in lines if ln.strip()]
    if nonblank and all(ln.startswith("  ") for ln in nonblank):
        lines = [ln[2:] if ln.startswith("  ") else ln.strip() for ln in lines]
    return "\n".join(lines).strip("\n") + "\n"


def _texts(rec) -> list[str]:
    """Every string in a transcript record that can carry a report."""
    out = []
    if isinstance(rec.get("content"), str):
        out.append(rec["content"])
    msg = rec.get("message")
    if isinstance(msg, dict):
        c = msg.get("content")
        if isinstance(c, str):
            out.append(c)
        elif isinstance(c, list):
            for part in c:
                if not isinstance(part, dict):
                    continue
                if isinstance(part.get("text"), str):
                    out.append(part["text"])
                inner = part.get("content")
                if isinstance(inner, str):
                    out.append(inner)
                elif isinstance(inner, list):
                    out.extend(x.get("text", "") for x in inner if isinstance(x, dict))
                if part.get("type") == "tool_use" and part.get("name") == "SubagentHandback":
                    m = (part.get("input") or {}).get("message")
                    if isinstance(m, str):
                        out.append("\x00HANDBACK\x00" + m)
    return out


def candidates(paths, agent: str | None):
    """Yield (agent_id, source, text) for every hand-back found; streams each file line by line."""
    for p in paths:
        p = Path(p)
        own = None
        m = re.match(r"agent-([A-Za-z0-9_-]+)\.jsonl$", p.name)
        if m:
            own = m.group(1)
        with p.open("r", encoding="utf-8", errors="replace") as fh:
            for i, line in enumerate(fh, 1):
                if agent is not None and agent not in line and own != agent:
                    continue
                if agent is None and "<agent-message" not in line and "SubagentHandback" not in line:
                    continue
                try:
                    rec = json.loads(line)
                except ValueError:
                    continue
                for t in _texts(rec):
                    if t.startswith("\x00HANDBACK\x00"):
                        if own and (agent is None or own == agent):
                            yield own, f"{p.name}:{i} SubagentHandback", t[len("\x00HANDBACK\x00"):].strip("\n") + "\n"
                        continue
                    for fm in FRAME.finditer(t):
                        if agent is None or fm.group(1) == agent:
                            yield fm.group(1), f"{p.name}:{i} agent-message", strip_indent(fm.group(2))


def expand(paths, agent: str | None) -> list[Path]:
    """Add the subagent transcripts that sit beside a parent transcript: <session>.jsonl -> <session>/subagents/
    agent-<ID>.jsonl (only that one for get; every agent-*.jsonl for list). A directory argument is searched the
    same way (its subagents/ folder, or itself if it holds agent-*.jsonl files)."""
    out = []
    for p in map(Path, paths):
        dirs = []
        if p.is_dir():
            dirs = [p / "subagents", p]
        else:
            out.append(p)
            dirs = [p.with_suffix("") / "subagents"]
        for d in dirs:
            if d.is_dir():
                pat = f"agent-{agent}.jsonl" if agent else "agent-*.jsonl"
                out.extend(sorted(x for x in d.glob(pat) if x.is_file()))
    seen, uniq = set(), []
    for p in out:
        k = str(p.resolve()).lower()
        if k not in seen:
            seen.add(k)
            uniq.append(p)
    return uniq


def best(paths, agent: str):
    top = None
    for aid, src, text in candidates(paths, agent):
        if top is None or len(text) > len(top[2]):
            top = (aid, src, text)
    return top


def main(argv) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if argv[:1] == ["--selftest"]:
        return 0 if _selftest() else 1
    if not argv or argv[0] not in ("list", "get"):
        print(__doc__)
        return 2
    cmd, args = argv[0], argv[1:]
    opts = {}
    for flag in ("--agent", "--out", "--preview"):
        if flag in args:
            i = args.index(flag)
            if i + 1 >= len(args):
                print(f"REFUSED: {flag} needs a value", file=sys.stderr)
                return 2
            opts[flag] = args[i + 1]
            del args[i:i + 2]
    given = [Path(a) for a in args]
    missing = [str(p) for p in given if not p.exists()]
    if not given or missing:
        print(f"REFUSED: no transcript or missing: {missing}", file=sys.stderr)
        return 2
    paths = expand(given, opts.get("--agent") if cmd == "get" else None)
    if cmd == "list":
        sizes = {}
        for aid, src, text in candidates(paths, None):
            if len(text) > sizes.get(aid, (0, ""))[0]:
                sizes[aid] = (len(text), src)
        for aid, (n, src) in sorted(sizes.items()):
            print(f"{aid}\t{n} chars\t{src}")
        print(f"{len(sizes)} agent(s) with a hand-back")
        return 0 if sizes else 1
    agent = opts.get("--agent")
    if not agent:
        print("REFUSED: get needs --agent ID", file=sys.stderr)
        return 2
    hit = best(paths, agent)
    if hit is None:
        print(f"NOT FOUND: no hand-back for {agent}")
        return 1
    text, n = redact(hit[2])
    print(f"FOUND {agent}: {len(text)} chars, {text.count(chr(10))} lines, from {hit[1]}, {n} key-shaped string(s) redacted")
    if "--out" in opts:
        Path(opts["--out"]).write_text(text, encoding="utf-8", newline="\n")
        print(f"saved {opts['--out']}")
    k = int(opts.get("--preview", "0") or 0)
    for ln in text.splitlines()[:k]:
        print("  | " + ln)
    return 0


def _selftest() -> bool:
    ok = {}
    fake_key = "sk-" + "ab1" * 10                      # built at runtime, never a literal key
    mixed = "Q" + "w9" * 20
    report = f"## Group X: all built\n\nselftest 5/5 PASS\n- path C:\\a\\b sha 0123456789abcdef0123456789abcdef01234567\n- leaked {fake_key} and {mixed}\n"
    framed = ('Another Claude session sent a message:\n<agent-message from="abc123def">\n[Subagent hand-back] '
              'The text below is the final report. The report follows:\n'
              + "\n".join("  " + ln if ln else "  " for ln in report.split("\n")) + "</agent-message>\ntrailer")
    short = '<agent-message from="abc123def">\nThe report follows:\n  short note\n</agent-message>'
    other = '<agent-message from="zzz999">\nThe report follows:\n  other agent\n</agent-message>'
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        parent = td / "parent.jsonl"
        rows = [
            {"type": "user", "message": {"role": "user", "content": "unrelated " * 50}},
            {"type": "queue-operation", "operation": "enqueue", "content": short},
            {"type": "user", "message": {"role": "user", "content": framed}},
            {"type": "user", "message": {"role": "user", "content": [{"type": "text", "text": other + chr(10) + framed}]}},
        ]
        with parent.open("w", encoding="utf-8", newline="\n") as fh:
            for r in rows:
                fh.write(json.dumps(r) + "\n")
            fh.write("{not json abc123def\n")
        sub = td / "agent-def456.jsonl"
        hb = {"type": "assistant", "message": {"content": [
            {"type": "tool_use", "name": "SubagentHandback", "input": {"message": "## Sub report\nline two\n" * 3}}]}}
        sub.write_text(json.dumps({"type": "user", "message": {"content": "task"}}) + "\n" + json.dumps(hb) + "\n",
                       encoding="utf-8")
        top = best([parent], "abc123def")
        ok["the longest frame for the id wins over a shorter one"] = top is not None and "all built" in top[2]
        ok["the harness indent and preamble are stripped"] = top is not None and top[2].startswith("## Group X") \
            and "\nselftest 5/5 PASS\n" in top[2] and "The report follows" not in top[2]
        txt, n = redact(top[2]) if top else ("", 0)
        ok["key-shaped strings are redacted (sk- and a long mixed token)"] = fake_key not in txt and mixed not in txt and n == 2
        ok["lower-case hex shas survive redaction"] = "0123456789abcdef0123456789abcdef01234567" in txt
        ok["another agent's frame is not picked"] = "other agent" not in (top[2] if top else "")
        zz = best([parent], "zzz999")
        ok["the agent filter picks only that agent's frame"] = zz is not None and zz[2].strip() == "other agent"
        sess = td / "parent" / "subagents"
        sess.mkdir(parents=True)
        (sess / sub.name).write_bytes(sub.read_bytes())
        ok["a parent transcript pulls in its sibling subagents/agent-ID.jsonl"] = (
            [x.name for x in expand([parent], "def456")] == ["parent.jsonl", "agent-def456.jsonl"])
        sb = best([sub], "def456")
        ok["a subagent's own SubagentHandback tool_use is found"] = sb is not None and sb[2].count("## Sub report") == 3
        ok["an absent id returns nothing"] = best([parent], "nope000") is None
        out = td / "saved.md"
        import contextlib, io
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = main(["get", str(parent), "--agent", "abc123def", "--out", str(out), "--preview", "3"])
            rc_miss = main(["get", str(parent), "--agent", "nope000"])
            rc_list = main(["list", str(parent), str(sub)])
        printed = buf.getvalue()
        ok["get saves the report and exits 0"] = rc == 0 and out.read_text(encoding="utf-8").startswith("## Group X")
        ok["nothing key-shaped is printed or saved"] = fake_key not in printed and fake_key not in out.read_text(encoding="utf-8")
        ok["a missing id exits 1"] = rc_miss == 1
        ok["list names every agent with a hand-back"] = rc_list == 0 and all(a in printed for a in ("abc123def", "zzz999", "def456"))
        ok["get without --agent is refused (2)"] = main(["get", str(parent)]) == 2
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
