"""parity - prove a change to the skill library left its rankers' answers unchanged (backs skill-move-parity).

A ranker (skill-finder, SKILL Maestro, any command that prints ranked skill names) is run on a fixed probe set BEFORE a
change and the top-N names are stored; after the change the same probes run again and every difference is listed.
"SAME on N probes" is a receipt; "it should still work" is not. Stdlib only.

    python parity.py snapshot before.json --probes probes.txt -- <ranker command with {probe}>
    python parity.py compare before.json after.json          # exit 1 on any difference
    python parity.py snapshot after.json --probes probes.txt -- <same command>
    python parity.py --selftest

probes.txt: one task per line (use Max's own past prompts). The ranker command's stdout is parsed for skill names:
lines that start with a rank or a score (`  1. name`, `14.25  name`, `0.9 name [T]`) - and only when no line is ranked,
lines that start with a bare name; --top N keeps the first N (default 6). Plugin skills (`plugin:name`) are kept whole.
Ranked lines win because SKILL Maestro's sheet (v20.1.0+, 2026-10-28) also prints indented lane labels (`  precise
reach ...`) that a bare-name reader takes for skills - the top 6 were then the same nine labels for every probe, and
every before/after compared SAME without reading a single pick.
"""
from __future__ import annotations

import json
import re
import shlex
import subprocess
import sys
import tempfile
from pathlib import Path

_NAME = r"([a-z][a-z0-9-]+[a-z0-9](?::[a-z0-9][a-z0-9-]*)?)(?![\w:-])"
RANKED = re.compile(r"^\s*(?:\d+(?:\.\d*)?|\.\d+)\s+" + _NAME)
BARE = re.compile(r"^\s*" + _NAME)
NOT_NAMES = ("rank", "run", "maestro", "no")


def parse_names(out: str, top: int) -> list:
    lines = out.splitlines()
    found = [m.group(1) for m in map(RANKED.match, lines) if m]
    if not found:                                    # a ranker that prints bare names, one per line
        found = [m.group(1) for m in map(BARE.match, lines) if m]
    names = []
    for n in found:
        if n not in names and n not in NOT_NAMES:
            names.append(n)
        if len(names) >= top:
            break
    return names


def snapshot(probes: list, cmd: list, top: int, run=None) -> dict:
    run = run or (lambda c: subprocess.run(c, capture_output=True, text=True, encoding="utf-8", errors="replace",
                                         timeout=600).stdout)
    return {p: parse_names(run([a.replace("{probe}", p) for a in cmd]), top) for p in probes}


def compare(before: dict, after: dict) -> list:
    diffs = []
    for p in before:
        if p not in after:
            diffs.append((p, before[p], None))
        elif before[p] != after[p]:
            diffs.append((p, before[p], after[p]))
    for p in after:
        if p not in before:
            diffs.append((p, None, after[p]))
    return diffs


def _selftest() -> bool:
    fake = {"a": "rank skill\n   1 pbo-overfit 1.18\n   2 sharpe-diff 1.12\n", "b": "0.9 hurst [T]\n0.5 half-life [T]\n"}
    before = snapshot(["a", "b"], ["x", "{probe}"], 6, run=lambda c: fake[c[1]])
    ok = {"good: names parsed from maestro-style and finder-style output":
          before == {"a": ["pbo-overfit", "sharpe-diff"], "b": ["hurst", "half-life"]},
          "good: identical snapshots compare empty": compare(before, dict(before)) == []}
    fake2 = dict(fake, a="rank skill\n   1 pbo-overfit 1.18\n   2 heritability 0.85\n")
    after = snapshot(["a", "b"], ["x", "{probe}"], 6, run=lambda c: fake2[c[1]])
    d = compare(before, after)
    ok["bad: a changed second place is reported"] = d == [("a", ["pbo-overfit", "sharpe-diff"], ["pbo-overfit", "heritability"])]
    ok["bad: a probe missing after is reported"] = compare(before, {"a": before["a"]})[0][2] is None
    ok["--top truncates"] = snapshot(["a"], ["x", "{probe}"], 1, run=lambda c: fake[c[1]]) == {"a": ["pbo-overfit"]}
    sheet = ("MAESTRO ab12: 3 picks from 42 [ORGANIZED, not VERIFIED]\nLANES precise: backtest-verdict | proof: sharpe-diff\n"
             "  precise     reach (nearest the ask <-> farthest still in the lane): backtest-verdict <-> pbo-overfit\n"
             "  guard       reach (nearest the ask <-> farthest still in the lane): deny-list-advisor <-> own-writes-guard\n"
             "  1. backtest-verdict             [words] S3 <precise> One call\n       run: invoke /backtest-verdict\n"
             "  2. anthropic-skills:pdf         [meaning] S3 <precise> concept\n  3. sharpe-diff  S3 <proof> verify role\n"
             "FINDER ALSO SAYS (judge these too): pbo-overfit, deflated-sharpe\n")
    ok["bad: Maestro lane labels are not read as skills; plugin names stay whole"] = (
        parse_names(sheet, 6) == ["backtest-verdict", "anthropic-skills:pdf", "sharpe-diff"])
    ok["bare-name output still parses when nothing is ranked"] = parse_names("hurst\nhalf-life\n", 6) == ["hurst", "half-life"]
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    if argv[0] == "compare":
        b, a = (json.loads(Path(x).read_text(encoding="utf-8")) for x in argv[1:3])
        d = compare(b, a)
        for p, x, y in d:
            print(f"DIFF {p!r}\n  before {x}\n  after  {y}")
        print(f"{'SAME' if not d else 'DIFFERENT'} on {len(b)} probes ({len(d)} differ)")
        return 1 if d else 0
    if argv[0] == "snapshot":
        out = Path(argv[1])
        top = int(argv[argv.index("--top") + 1]) if "--top" in argv else 6
        probes = [ln.strip() for ln in Path(argv[argv.index("--probes") + 1]).read_text(encoding="utf-8").splitlines()
                  if ln.strip()]
        cmd = argv[argv.index("--") + 1:]
        snap = snapshot(probes, cmd, top)
        out.write_text(json.dumps(snap, indent=1), encoding="utf-8")
        print(f"{len(snap)} probes -> {out}")
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
