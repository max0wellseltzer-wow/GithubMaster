"""carry.py quote ID [LEDGER]: print a claim with its `limit` field; a row with no limit prints NO LIMIT.

Rows: JSON lines in config/claims.jsonl, {"id", "claim", "limit"}. The quote adds the limit and 'id:' only. Reads only.
python carry.py --selftest
"""

from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path


def quote(lines: list[str], rid: str) -> str | None:
    for text in lines:
        try:
            row = json.loads(text)
        except ValueError:
            continue
        if isinstance(row, dict) and str(row.get("id")) == rid:
            return f"{rid}: {row.get('claim', '')} | limit: {str(row.get('limit') or '').strip() or 'NO LIMIT'}"
    return None


def main(argv: list[str]) -> int:
    if len(argv) < 2 or argv[0] != "quote":
        print(__doc__)
        return 2
    try:
        lines = Path(argv[2] if len(argv) > 2 else "config/claims.jsonl").read_text(encoding="utf-8").splitlines()
    except OSError as err:
        print(f"no ledger: {err}")
        return 1
    said = quote(lines, argv[1])
    print(said or f"{argv[1]}: no such row")
    return 0 if said else 1


def selftest() -> int:
    lines = ['{"id":"a","claim":"x is fast","limit":"only on linux"}', '{"id":"b","claim":"y works"}',
             '{"id":"c","claim":"z","limit":"  "}', "junk"]
    bad = []
    bad += ["limit not carried"] * (quote(lines, "a") != "a: x is fast | limit: only on linux")
    bad += ["no limit not said"] * (not quote(lines, "b").endswith("NO LIMIT"))
    bad += ["blank limit passed"] * (not quote(lines, "c").endswith("NO LIMIT"))
    bad += ["missing row quoted"] * (quote(lines, "q") is not None)
    bad += ["quote adds over 60 bytes"] * (len(quote(lines, "a")) - len("x is fast") - len("only on linux") > 60)
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "c.jsonl"
        path.write_text("\n".join(lines), encoding="utf-8")
        bad += ["exit"] * (main(["quote", "a", str(path)]) != 0 or main(["quote", "q", str(path)]) != 1)
    for item in bad:
        print("  " + item)
    print("CLAIMS CARRY FAILED" if bad else "CLAIMS CARRY OK")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(selftest() if sys.argv[1:2] == ["--selftest"] else main(sys.argv[1:]))
