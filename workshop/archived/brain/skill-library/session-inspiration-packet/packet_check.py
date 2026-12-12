"""packet_check - check a session inspiration packet before it is pushed.

A packet is N ideas, each a `## <n>. <title>` section holding:
  Moment:  the real moment it came from - a commit id, a file path (and line), or a D/E/GT row id
  Lesson:  one or two sentences
  a fenced code kernel (``` ... ```), at most --max-kernel lines (default 25), copyable as is
  Next:    where it would help next (a project, file or kind of work)
  Receipt: what backs any number or claim in the idea - a receipt file, commit, or the command that printed it
            ("none - no claim" is allowed when the idea makes no factual claim)

    python packet_check.py <INSPIRATION_PACKET.md> [--n 10] [--max-kernel 25] [--root <repo>]
    python packet_check.py --selftest

Prints PROBLEM lines (exit 1) or PACKET_OK. With --root, a Moment/Receipt that names a path must exist under it.
It also refuses secret-shaped strings and e-mail addresses (a branch@sha reference is not an e-mail). It checks that
every idea is traceable, not that the ideas are good. Stdlib only.
"""
from __future__ import annotations

import re
import shutil
import sys
import tempfile
from pathlib import Path

HEAD = re.compile(r"^##\s+(\d+)[.)]\s+(.+)$")
# Field labels, `Moment:` or the 2026-10-13 packet's bold form `**The moment.**`; the value runs to the next label.
ALIASES = {"Moment": "moment", "Lesson": "lesson|law", "Next": "next|shine next|where next|where it would shine next",
           "Receipt": "receipts?"}
FIELD = {k: re.compile(rf"^\s*(?:[-*]\s*)?\*{{0,2}}(?:the\s+)?(?:{a})\s*[.:]\s*\*{{0,2}}[.:]?[ \t]*(.*?)"
                       rf"(?=^\s*\*\*|^\s*(?:{'|'.join(ALIASES.values())})\s*:|^```|\Z)", re.I | re.M | re.S)
         for k, a in ALIASES.items()}
SHA = re.compile(r"\b[0-9a-f]{7,40}\b")
RECORD_ID = re.compile(r"\b(?:D|E|GT)\d{1,3}\b")          # a decision / erratum / build-card row is a record too
PATHISH = re.compile(r"[\w.\-]+/[\w./\-]+|\b[\w\-]+\.(?:py|md|json|jsonl|txt|csv|ps1)\b")
EMAIL = re.compile(r"(?<![\w/.\-])[\w.+\-]+@[A-Za-z0-9\-]+\.[A-Za-z][\w.\-]*")
SECRET = re.compile(r"\b[PA]K[A-Z0-9]{18,24}\b|\bsk-[A-Za-z0-9_\-]{16,}|\bghp_[A-Za-z0-9]{20,}|"
                    r"(?i:\b(?:api[_-]?key|secret|token|password)\b\s*[:=]\s*\S{12,})")


def sections(text: str) -> list:
    out, cur = [], None
    for line in text.splitlines():
        m = HEAD.match(line)
        if m:
            cur = [int(m[1]), m[2].strip(), []]
            out.append(cur)
        elif cur is not None:
            cur[2].append(line)
    return [(n, title, "\n".join(body)) for n, title, body in out]


def check(text: str, n=None, max_kernel=25, root=None) -> list:
    probs = []
    secs = sections(text)
    if n is not None and len(secs) != n:
        probs.append(f"COUNT {len(secs)} ideas, asked for {n}")
    nums = [s[0] for s in secs]
    if nums != list(range(1, len(secs) + 1)):
        probs.append(f"NUMBERING {nums} (want 1..{len(secs)} in order)")
    for num, title, body in secs:
        tag = f"idea {num} ({title[:40]})"
        vals = {}
        for k, rx in FIELD.items():
            m = rx.search(body)
            if m and m[1].strip():
                vals[k] = " ".join(m[1].split())
        if "Receipt" not in vals and (SHA.search(vals.get("Moment", "")) or RECORD_ID.search(vals.get("Moment", ""))):
            vals["Receipt"] = vals["Moment"]          # a moment that names its commit is its own receipt
        for k in ALIASES:
            if k not in vals:
                probs.append(f"MISSING_{k.upper()} {tag}")
        fences = re.findall(r"```[^\n]*\n(.*?)```", body, re.S)
        if not fences:
            probs.append(f"NO_KERNEL {tag}: add a short copyable code block")
        elif len(fences[0].strip("\n").splitlines()) > max_kernel:
            probs.append(f"KERNEL_TOO_LONG {tag}: {len(fences[0].strip().splitlines())} lines > {max_kernel}")
        mo = vals.get("Moment", "")
        if mo and not (SHA.search(mo) or PATHISH.search(mo) or RECORD_ID.search(mo)):
            probs.append(f"MOMENT_UNTRACEABLE {tag}: name a commit id or a file path")
        rc = vals.get("Receipt", "")
        if rc and not (SHA.search(rc) or PATHISH.search(rc) or "`" in rc or rc.lower().startswith("none")):
            probs.append(f"RECEIPT_UNTRACEABLE {tag}: name the receipt file, commit or command")
        if root is not None:
            for v in (mo, rc):
                for p in PATHISH.findall(v):
                    if "/" in p and not (Path(root) / p.split(":")[0]).exists():
                        probs.append(f"PATH_MISSING {tag}: {p}")
    for i, line in enumerate(text.splitlines(), 1):
        if SECRET.search(line):
            probs.append(f"SECRET_SHAPED line {i}")
        if EMAIL.search(line):
            probs.append(f"EMAIL line {i}")
    return probs


def main(argv: list) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    if argv[:1] == ["--selftest"]:
        return 0 if _selftest() else 1
    if not argv:
        print(__doc__)
        return 2
    opts = dict(zip(argv[1::2], argv[2::2]))
    probs = check(Path(argv[0]).read_text(encoding="utf-8"), int(opts["--n"]) if "--n" in opts else None,
                  int(opts.get("--max-kernel", 25)), opts.get("--root"))
    for p in probs:
        print("PROBLEM " + p)
    print("PACKET_OK" if not probs else f"{len(probs)} problem(s)")
    return 1 if probs else 0


GOOD = """# Inspiration packet

## 1. Prove the null on worlds with no edge
Moment: tv-screener/tests/test_trackrec_blocked_null.py, commit a5d00c5
Lesson: a luck test must call luck about alpha of the time on clustered no-edge worlds.
```python
rate = false_alarm_rate(null, worlds=100, seed=20261013)
assert rate <= 0.10
```
Next: every new luck test in tv-blend.
Receipt: `python null_audit_sweep.py run builtin:per_stock_scatter` printed 0.32

## 2. Liveness is not staleness
Moment: shared/writer.chain.jsonl seq 317
Lesson: a dead pid behind a pen claim says nothing.
```
claim; check exit code; then write
```
Next: any lock with a short-lived CLI pid.
Receipt: none - no claim
"""


def _selftest() -> bool:
    ok = {}
    ok["a complete packet passes"] = check(GOOD, 2) == []
    ok["a wrong count fails"] = any(p.startswith("COUNT") for p in check(GOOD, 3))
    bad = GOOD.replace("Receipt: none - no claim", "").replace("Moment: shared/writer.chain.jsonl seq 317",
                                                                 "Moment: that time it broke")
    probs = check(bad, 2)
    ok["missing receipt and untraceable moment are caught"] = (
        "MISSING_RECEIPT idea 2 (Liveness is not staleness)" in probs and any("MOMENT_UNTRACEABLE" in p for p in probs))
    long_k = GOOD.replace("claim; check exit code; then write", "\n".join(f"x{i}" for i in range(30)))
    ok["a kernel over the line cap is caught"] = any(p.startswith("KERNEL_TOO_LONG") for p in check(long_k, 2))
    no_k = GOOD.replace("```\nclaim; check exit code; then write\n```", "claim; check exit code; then write")
    ok["an idea with no code kernel is NO_KERNEL"] = [p for p in check(no_k, 2) if p.startswith("NO_KERNEL")] == [
        "NO_KERNEL idea 2 (Liveness is not staleness): add a short copyable code block"]
    leak = GOOD + "\nsee wip/max-a1/inspiration-packet@4f2a9c1 and mail someone@example.com token=abcdefabcdefabcdef\n"
    probs = check(leak, 2)
    ok["an e-mail and a secret are refused; branch@sha is not an e-mail"] = (
        sum(p.startswith("EMAIL") for p in probs) == 1 and any(p.startswith("SECRET_SHAPED") for p in probs))
    t = Path(tempfile.mkdtemp(prefix="packet_"))
    (t / "tv-screener" / "tests").mkdir(parents=True)
    (t / "tv-screener" / "tests" / "test_trackrec_blocked_null.py").write_text("x", encoding="utf-8")
    probs = check(GOOD, 2, root=t)
    ok["--root: a named path that does not exist is PATH_MISSING"] = probs == ["PATH_MISSING idea 2 (Liveness is not "
                                                                              "staleness): shared/writer.chain.jsonl"]
    shutil.rmtree(t, ignore_errors=True)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
