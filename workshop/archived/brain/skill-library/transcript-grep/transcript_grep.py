"""transcript_grep - regex search over Claude Code session transcripts (*.jsonl), streamed line by line, masked.

Channels (--in, comma list; default use,err,text):
  use     full tool_use inputs (commands, file paths, Write/Edit contents - the whole input JSON)
  err     tool results flagged is_error
  result  every other tool result
  text    assistant text
  user    what the user typed (string content or text blocks of user records, not tool results)

    python transcript_grep.py REGEX --root PROJECT_DIR [--sub] [--in use,err] [--session 4443f5bc] [--max 40]
                              [--width 200] [--counts] [--exclude REGEX] [--case]
    python transcript_grep.py --at SESSION_OR_FILE LINE[,LINE...] --root PROJECT_DIR [--width 1500]
    python transcript_grep.py --selftest

--sub adds <session>/subagents/*.jsonl. Files are read one line at a time (they reach 100+ MB); a line is only
parsed as JSON when its raw text carries the marker of a requested channel. Every printed string passes mask():
key shapes (sk-, gh*_, github_pat_, AKIA, xox*, PK/AK broker ids), e-mail addresses and the VALUE of NAME=value
pairs whose name says KEY/SECRET/TOKEN/PASSWORD are replaced by <masked N>. A record whose text matches --exclude
(default: personal-notes paths) is skipped and only counted. Output: one line per hit
"session line channel tool excerpt", then per-session counts. Exit 0 hits found, 1 no hits, 2 bad args.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import tempfile
from pathlib import Path

KEYS = re.compile(r"(sk-[A-Za-z0-9_-]{16,}|gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|AKIA[A-Z0-9]{16}"
                  r"|xox[abposr]-[A-Za-z0-9-]{10,}|\b[PA]K[A-Z0-9]{16,}\b|[\w.+-]+@[\w-]+\.[A-Za-z]{2,}[\w.-]*)")
ASSIGN = re.compile(r"(?i)\b([A-Z0-9_]*(?:KEY|SECRET|TOKEN|PASSWORD|PASSWD)[A-Z0-9_]*)(\s*[=:]\s*['\"]?)([^\s'\"]{6,})")
MARK = {"use": '"tool_use"', "err": '"is_error"', "result": '"tool_result"', "text": '"text"', "user": '"user"'}


def mask(s: str) -> str:
    s = ASSIGN.sub(lambda m: f"{m.group(1)}{m.group(2)}<masked {len(m.group(3))}>", s)
    return KEYS.sub(lambda m: f"<masked {len(m.group(0))}>", s)


def _text_of(c) -> str:
    if isinstance(c, str):
        return c
    if isinstance(c, list):
        return " ".join(x.get("text", "") if isinstance(x, dict) else str(x) for x in c)
    return json.dumps(c, ensure_ascii=False)


def pieces(rec: dict, chans: set):
    """Yield (channel, tool_name, text) for the parts of one transcript record in the requested channels."""
    typ = rec.get("type")
    c = (rec.get("message") or {}).get("content")
    if typ == "user" and isinstance(c, str):
        if "user" in chans:
            yield "user", "", c
        return
    if not isinstance(c, list):
        return
    for b in c:
        if not isinstance(b, dict):
            continue
        bt = b.get("type")
        if bt == "tool_use" and "use" in chans:
            yield "use", b.get("name", ""), json.dumps(b.get("input"), ensure_ascii=False)
        elif bt == "tool_result":
            ch = "err" if b.get("is_error") else "result"
            if ch in chans:
                yield ch, "", _text_of(b.get("content"))
        elif bt == "text":
            if typ == "assistant" and "text" in chans:
                yield "text", "", b.get("text", "")
            elif typ == "user" and "user" in chans:
                yield "user", "", b.get("text", "")


def files_of(root: Path, sub: bool, session: str | None) -> list:
    fs = sorted(root.glob("*.jsonl"))
    if sub:
        fs += sorted(root.glob("*/subagents/*.jsonl"))
    if session:
        fs = [f for f in fs if f.name.startswith(session) or f.parent.parent.name.startswith(session)]
    return fs


def sid_of(f: Path) -> str:
    return f.parent.parent.name[:8] + "/" + f.stem[:14] if f.parent.name == "subagents" else f.stem[:8]


def excerpt(text: str, m: re.Match, width: int) -> str:
    flat = " ".join(text.split())
    rx_hit = m.group(0)
    i = flat.find(" ".join(rx_hit.split())) if rx_hit.strip() else 0
    i = max(0, i)
    a = max(0, i - width // 3)
    return mask(flat[a:a + width])


def grep(files: list, rx: re.Pattern, chans: set, exclude: re.Pattern | None, limit: int, width: int, out=print):
    counts: dict = {}
    shown = skipped = 0
    marks = [MARK[c] for c in chans]
    for f in files:
        sid = sid_of(f)
        with open(f, encoding="utf-8", errors="replace") as fh:
            for n, raw in enumerate(fh, 1):
                if not any(mk in raw for mk in marks):
                    continue
                try:
                    rec = json.loads(raw)
                except json.JSONDecodeError:
                    continue
                for ch, tool, text in pieces(rec, chans):
                    m = rx.search(text)
                    if not m:
                        continue
                    if exclude and exclude.search(text):
                        skipped += 1
                        continue
                    counts.setdefault(sid, {}).setdefault(ch, 0)
                    counts[sid][ch] += 1
                    if shown < limit:
                        shown += 1
                        out(f"{sid} {n} {ch} {tool} {excerpt(text, m, width)}".replace("  ", " "))
    return counts, skipped


def show_at(f: Path, lines: set, width: int, exclude: re.Pattern | None, out=print) -> int:
    found = 0
    with open(f, encoding="utf-8", errors="replace") as fh:
        for n, raw in enumerate(fh, 1):
            if n not in lines:
                continue
            found += 1
            rec = json.loads(raw)
            parts = [f"[{ch}{' ' + tool if tool else ''}] {t}" for ch, tool, t in
                     pieces(rec, {"use", "err", "result", "text", "user"})]
            body = "\n".join(parts)
            if exclude and exclude.search(body):
                out(f"===== {n} SKIPPED (matches --exclude)")
                continue
            out(f"===== {n} {rec.get('type')} {rec.get('timestamp', '')}")
            out(mask(body[:width]))
    return found


def main(argv: list) -> int:
    ap = argparse.ArgumentParser(description="streamed, masked regex search over session transcripts")
    ap.add_argument("regex", nargs="?")
    ap.add_argument("--root")
    ap.add_argument("--sub", action="store_true")
    ap.add_argument("--in", dest="chans", default="use,err,text")
    ap.add_argument("--session")
    ap.add_argument("--max", type=int, default=40)
    ap.add_argument("--width", type=int)
    ap.add_argument("--counts", action="store_true")
    ap.add_argument("--exclude", default=r"personal ?notes")
    ap.add_argument("--case", action="store_true")
    ap.add_argument("--at", nargs=2, metavar=("SESSION_OR_FILE", "LINES"))
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return _selftest()
    exclude = re.compile(a.exclude, re.I) if a.exclude else None
    if a.at:
        p = Path(a.at[0])
        if not p.is_file():
            cands = files_of(Path(a.root or "."), True, a.at[0])
            if len(cands) != 1:
                print(f"bad args: {a.at[0]!r} matches {len(cands)} transcripts", file=sys.stderr)
                return 2
            p = cands[0]
        return 0 if show_at(p, {int(x) for x in a.at[1].split(",")}, a.width or 1500, exclude) else 1
    chans = {c.strip() for c in a.chans.split(",") if c.strip()}
    if not a.regex or not a.root or not chans <= set(MARK):
        print(f"bad args: need REGEX, --root and channels from {sorted(MARK)}", file=sys.stderr)
        return 2
    try:
        rx = re.compile(a.regex, 0 if a.case else re.I)
    except re.error as ex:
        print(f"bad regex: {ex}", file=sys.stderr)
        return 2
    files = files_of(Path(a.root), a.sub, a.session)
    counts, skipped = grep(files, rx, chans, exclude, 0 if a.counts else a.max, a.width or 200)
    total = sum(sum(v.values()) for v in counts.values())
    print(f"# {total} hits in {len(counts)} of {len(files)} transcripts; {skipped} skipped by --exclude")
    for sid, v in sorted(counts.items(), key=lambda kv: -sum(kv[1].values())):
        print(f"  {sid:24s} " + " ".join(f"{k}={n}" for k, n in sorted(v.items())))
    return 0 if total else 1


def _selftest() -> int:
    ok = {}
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        fake = "sk-" + "Q" * 30
        recs = [
            {"type": "user", "message": {"content": "please run schtasks for me"}},
            {"type": "assistant", "message": {"content": [
                {"type": "tool_use", "name": "Bash", "input": {"command": f"export OPENAI_API_KEY={fake}; schtasks /query"}}]}},
            {"type": "user", "message": {"content": [
                {"type": "tool_result", "is_error": True, "content": "schtasks: access denied for ann@example.com"}]}},
            {"type": "user", "message": {"content": [{"type": "tool_result", "content": "schtasks ok"}]}},
            {"type": "assistant", "message": {"content": [{"type": "text", "text": "schtasks looks fine"}]}},
            {"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Read",
                                                           "input": {"file_path": "C:/x/maxwellsPersonalnotes/a.md schtasks"}}]}},
        ]
        main_f = root / "aaaaaaaa-1111.jsonl"
        main_f.write_text("\n".join(json.dumps(r) for r in recs) + "\n", encoding="utf-8")
        (root / "aaaaaaaa-1111" / "subagents").mkdir(parents=True)
        sub_f = root / "aaaaaaaa-1111" / "subagents" / "agent-abc.jsonl"
        sub_f.write_text(json.dumps(recs[1]) + "\n", encoding="utf-8")
        lines = []
        rx = re.compile("schtasks", re.I)
        ex = re.compile(r"personal ?notes", re.I)
        counts, skipped = grep(files_of(root, False, None), rx, {"use", "err", "text"}, ex, 99, 200, lines.append)
        ok["default channels find use, err and text"] = counts.get("aaaaaaaa") == {"use": 1, "err": 1, "text": 1}
        ok["typed user text and plain results are off by default"] = not any(" user " in x or " result " in x for x in lines)
        ok["the personal-notes record is skipped and counted"] = skipped == 1
        joined = "\n".join(lines)
        ok["a key-shaped value never prints"] = fake not in joined and "QQQQQQ" not in joined
        ok["an e-mail address never prints"] = "ann@example.com" not in joined
        ok["the NAME of a key variable stays visible"] = "OPENAI_API_KEY" in joined
        ok["line pointers are 1-based file lines"] = any(x.startswith("aaaaaaaa 2 use Bash") for x in lines)
        c2, _ = grep(files_of(root, True, None), rx, {"use"}, ex, 0, 200, lines.append)
        ok["--sub adds subagent transcripts"] = "aaaaaaaa/agent-abc" in c2
        c3, _ = grep(files_of(root, False, None), rx, {"user", "result"}, ex, 0, 200, lines.append)
        ok["user and result channels work when asked"] = c3.get("aaaaaaaa") == {"user": 1, "result": 1}
        got = []
        show_at(main_f, {2}, 500, ex, got.append)
        ok["--at shows the record, masked"] = got and "Bash" in "\n".join(got) and fake not in "\n".join(got)
        ok["a NAME=value secret without a key shape is masked"] = "plainval99" not in mask("DB_PASSWORD=plainval99 x")
        ok["mask keeps a sha256 hex intact"] = mask("a" * 64) == "a" * 64
        ok["exit 1 when nothing matches"] = main(["zzzz-no-hit", "--root", str(root), "--counts"]) == 1
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    print("SELFTEST " + ("OK" if all(ok.values()) else "FAILED"))
    return 0 if all(ok.values()) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
