"""Append-only, tamper-evident prompt archive: extract Max's prompts from a Claude Code transcript, redact secrets,
append them verbatim with timestamps, and refuse to rewrite earlier entries.

`extract_prompts(jsonl)` reads ordinary `user` lines (string content or text parts; tool results dropped) and mid-turn
`queue-operation` lines with `operation: enqueue`, drops system notices (text starting with `<`), de-duplicates by exact
text and keeps timestamp + transcript line number. `redact()` replaces credentials ("key/secret/token/password" followed
by a long value, PK/AK key ids, bearer tokens, sk- keys, 36-50 char mixed-case secrets) with `[REDACTED: <what>]`.
`append_prompts()` first VERIFIES the ledger (every entry's sha256 must still match its text and numbering must be
1..n with no gaps), refuses to write if verification fails, skips prompts already archived, and only ever opens the
file in append mode. Typos stay: text is stored exactly (after redaction).

Usage:
    python prompt_ledger.py append LEDGER.md TRANSCRIPT.jsonl [--heading "session a1"]
    python prompt_ledger.py verify LEDGER.md
    python prompt_ledger.py --selftest
"""
import hashlib
import json
import os
import re
import sys
import tempfile

_OPEN = re.compile(r"^<!-- P(\d{4}) ts=(\S*) line=(\d*) sha=([0-9a-f]{16}) -->$", re.MULTILINE)
_REDACT = [
    (re.compile(r"(?i)\b(api[_ -]?key|secret|token|password)(\s*[:=]\s*|\s+)([A-Za-z0-9_\-./+]{16,})"),
     lambda m: "%s%s[REDACTED: %s]" % (m.group(1), m.group(2), m.group(1).lower())),
    (re.compile(r"\b(?:PK|AK)[A-Z0-9]{18,24}\b"), lambda m: "[REDACTED: alpaca key id]"),
    (re.compile(r"\b[Bb]earer\s+[A-Za-z0-9_\-.=]{10,}"), lambda m: "[REDACTED: bearer token]"),
    (re.compile(r"\bsk-[A-Za-z0-9_\-]{10,}"), lambda m: "[REDACTED: sk- key]"),
    (re.compile(r"(?<![A-Za-z0-9/])(?=[A-Za-z0-9]*[a-z])(?=[A-Za-z0-9]*[A-Z])(?=[A-Za-z0-9]*[0-9])"
                r"[A-Za-z0-9]{36,50}(?![A-Za-z0-9])"),
     lambda m: "[REDACTED: long mixed-case secret]"),
]


def _sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def redact(text):
    n = 0
    for rx, fn in _REDACT:
        text, k = rx.subn(fn, text)
        n += k
    return text, n


def _text_of(content):
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = [c.get("text", "") for c in content if isinstance(c, dict) and c.get("type") == "text"]
        return "\n".join(parts) if parts else None
    return None


def extract_prompts(jsonl_path):
    out, seen = [], set()
    with open(jsonl_path, encoding="utf-8") as f:
        for lineno, raw in enumerate(f, 1):
            try:
                rec = json.loads(raw)
            except ValueError:
                continue
            text = None
            if rec.get("type") == "user":
                msg = rec.get("message") or {}
                if msg.get("role", "user") == "user":
                    text = _text_of(msg.get("content"))
            elif rec.get("type") == "queue-operation" and rec.get("operation") == "enqueue":
                text = _text_of(rec.get("content"))
            if not text or not text.strip() or text.lstrip().startswith("<") or text in seen:
                continue
            seen.add(text)
            out.append({"text": text, "ts": rec.get("timestamp", ""), "line": lineno})
    return out


def read_entries(ledger_path):
    if not os.path.exists(ledger_path):
        return []
    with open(ledger_path, encoding="utf-8", newline="") as f:
        body = f.read()
    entries = []
    for m in _OPEN.finditer(body):
        n = int(m.group(1))
        close = "\n<!-- /P%04d -->" % n
        end = body.find(close, m.end())
        text = body[m.end() + 1:end] if end >= 0 else None
        entries.append({"n": n, "ts": m.group(2), "line": m.group(3), "sha": m.group(4), "text": text})
    return entries


def verify(ledger_path):
    probs = []
    for i, e in enumerate(read_entries(ledger_path), 1):
        if e["n"] != i:
            probs.append("entry numbering broken at P%04d (expected P%04d)" % (e["n"], i))
        if e["text"] is None:
            probs.append("P%04d has no closing marker" % e["n"])
        elif _sha(e["text"]) != e["sha"]:
            probs.append("P%04d text changed after it was archived (sha mismatch)" % e["n"])
    return probs


def append_prompts(ledger_path, prompts, heading=None):
    probs = verify(ledger_path)
    if probs:
        raise ValueError("refusing to append to a ledger that fails verification: " + "; ".join(probs))
    entries = read_entries(ledger_path)
    known = {e["sha"] for e in entries}
    n, added, redactions = len(entries), 0, 0
    chunks = []
    for p in prompts:
        text, k = redact(p["text"])
        if _sha(text) in known:
            continue
        known.add(_sha(text))
        redactions += k
        n += 1
        added += 1
        note = "\n(redacted %d credential(s); original only in the transcript)" % k if k else ""
        chunks.append("<!-- P%04d ts=%s line=%s sha=%s -->\n%s\n<!-- /P%04d -->%s\n\n"
                      % (n, p.get("ts", "") or "-", p.get("line", ""), _sha(text), text, n, note))
    if chunks:
        with open(ledger_path, "a", encoding="utf-8", newline="") as f:
            if heading:
                f.write("## %s\n\n" % heading)
            f.write("".join(chunks))
    return added, redactions


def _selftest():
    ok = True

    def check(cond, desc):
        nonlocal ok
        print(("PASS " if cond else "FAIL ") + desc)
        ok = ok and bool(cond)

    # fake credentials are assembled at run time so no credential-shaped literal sits in this file
    fake_id = "P" + "K" + "".join(chr(65 + i) for i in range(20))
    fake_bearer = "Bear" + "er " + "q" * 16
    with tempfile.TemporaryDirectory() as d:
        tr, led = os.path.join(d, "t.jsonl"), os.path.join(d, "L.md")
        recs = [
            {"type": "user", "timestamp": "2026-10-15T10:00:00Z", "message": {"role": "user", "content": "buld the thing"}},
            {"type": "user", "message": {"role": "user", "content": [{"type": "tool_result", "content": "x"}]}},
            {"type": "user", "message": {"role": "user", "content": "<system-reminder>noise</system-reminder>"}},
            {"type": "queue-operation", "operation": "enqueue", "timestamp": "t2", "content": "also do Y mid-turn"},
            {"type": "user", "message": {"role": "user", "content": "buld the thing"}},
            {"type": "user", "message": {"role": "user", "content": [{"type": "text", "text": "id " + fake_id + " ok"}]}},
        ]
        with open(tr, "w", encoding="utf-8") as f:
            f.write("\n".join(json.dumps(r) for r in recs) + "\n")
        ps = extract_prompts(tr)
        check([p["text"] for p in ps][:2] == ["buld the thing", "also do Y mid-turn"] and len(ps) == 3,
              "extracts user + enqueued prompts, drops tool results/notices/duplicates, keeps typos")
        check(ps[1]["line"] == 4, "keeps the transcript line number")
        added, red = append_prompts(led, ps, heading="session a1")
        with open(led, encoding="utf-8") as f:
            body = f.read()
        check(added == 3 and red == 1 and fake_id not in body, "appends 3 entries and redacts the key id")
        check(verify(led) == [], "fresh ledger verifies")
        check(append_prompts(led, ps)[0] == 0, "re-appending the same transcript adds nothing")
        with open(led, "w", encoding="utf-8", newline="") as f:
            f.write(body.replace("buld the thing", "build the thing"))
        check(any("text changed" in p for p in verify(led)), "detects an earlier entry rewritten (typo 'fixed')")
        try:
            append_prompts(led, [{"text": "new"}])
            refused = False
        except ValueError:
            refused = True
        check(refused, "refuses to append to a tampered ledger")
        check(redact("Authorization: " + fake_bearer)[1] == 1 and redact("plain words here")[1] == 0,
              "redacts a bearer token and leaves plain text alone")
    return ok


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    if argv[0] == "verify":
        probs = verify(argv[1])
        print("\n".join(probs) if probs else "ledger OK: %d entries" % len(read_entries(argv[1])))
        return 1 if probs else 0
    if argv[0] == "append":
        heading = argv[argv.index("--heading") + 1] if "--heading" in argv else None
        added, red = append_prompts(argv[1], extract_prompts(argv[2]), heading)
        print("appended %d prompt(s), %d redaction(s)" % (added, red))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
