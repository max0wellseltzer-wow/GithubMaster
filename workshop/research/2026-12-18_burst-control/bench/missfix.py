"""missfix.py <out folder>: a fixture the one-call fix cannot see into, to price a miss of leanp's FIRST try.

Copies lace-4's fx-datafile into <out folder>/fx-gz and packs its fee schedule as ledger/data/fees.json.gz (the
loader reads it with gzip). The wrong rate is now inside a binary file: tracked() leaves it out of the packed prompt
and a tool-less call cannot write one, while a tool session can unpack, fix and repack it. Then:

    python -I -B ../../2026-12-04_lace-3-code-drives/drive.py --fixtures <out folder> --reps 3 --arms auto,leanp --out rows.jsonl

A right fix changes ledger/data/fees.json.gz; a pass that leaves it alone rebuilt the schedule from the tests.
"""
import gzip
import shutil
import sys
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[2] / "2026-12-04_lace-4-driver-limits/fixtures/fx-datafile"


def build(out: Path) -> Path:
    copy = out / "fx-gz"
    shutil.rmtree(copy, ignore_errors=True)
    shutil.copytree(SOURCE, copy, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
    plain = copy / "ledger/data/fees.json"
    (copy / "ledger/data/fees.json.gz").write_bytes(gzip.compress(plain.read_bytes(), mtime=0))
    plain.unlink()
    loader = copy / "ledger/fees.py"
    text = loader.read_text(encoding="utf-8")
    old = (('"data" / "fees.json"', '"data" / "fees.json.gz"'), ("import json\n", "import gzip\nimport json\n"),
           ('SCHEDULE_SOURCE.open(encoding="utf-8")', 'gzip.open(SCHEDULE_SOURCE, "rt", encoding="utf-8")'))
    for a, b in old:
        assert a in text, a
        text = text.replace(a, b)
    loader.write_text(text, encoding="utf-8")
    return copy


if __name__ == "__main__":
    print(build(Path(sys.argv[1])))
