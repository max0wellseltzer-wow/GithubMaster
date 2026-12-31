"""Builds the held-out exam repo `tally` (never seen by any GHM preset) into ./scratch/repo, and its sheet + hidden test."""
import pathlib, subprocess, textwrap, random

ROOT = pathlib.Path(__file__).parent
R = ROOT / "scratch" / "repo"      # scratch: git and the twin check pass it by; left beside the sheet it refused a commit (2026-12-31)
assert not R.exists(), "scratch/repo exists; take it away first"
F = {}

F["README.md"] = """# tally

Small invoicing library and CLI. Standard-library Python 3.11+, no dependencies.

Run tests: `python -B -m unittest discover -s tests`

## Conventions
- Money is held as integer cents everywhere (`tally.money`). Never store floats.
- CSV export uses `,` as separator.
- Tax is computed per line (`tally.tax.line_tax`).
- Every public function has a docstring. New modules go under `tally/`.

## Layout
- `tally/money.py` parse and format amounts
- `tally/invoice.py` Invoice and Line
- `tally/tax.py` tax rates and tax
- `tally/discounts.py` discount codes
- `tally/export/` csv and json writers
- `tally/reports/` aging, summary and other reports
- `tally/util/` small helpers
- `tally/cli.py` the `tally` command
- `data/` sample invoices (large)
"""
F["tally/__init__.py"] = '"""tally: invoicing in integer cents."""\n'
F["tally/money.py"] = '''"""Amounts as integer cents."""
from decimal import Decimal, ROUND_HALF_UP


def parse_cents(text: str) -> int:
    """'12.34' -> 1234. Accepts an optional leading '-'."""
    d = Decimal(text.strip())
    return int((d * 100).quantize(Decimal(1), rounding=ROUND_HALF_UP))


def fmt(cents: int) -> str:
    """1234 -> '12.34'; -5 -> '-0.05'."""
    sign = "-" if cents < 0 else ""
    cents = abs(cents)
    return f"{sign}{cents // 100}.{cents % 100:02d}"


def round_cents(value, rounding=ROUND_HALF_UP) -> int:
    """A Decimal amount of cents (may hold fractions) to whole cents."""
    return int(Decimal(value).quantize(Decimal(1), rounding=rounding))
'''
F["tally/invoice.py"] = '''"""Invoices and their lines."""
from dataclasses import dataclass, field


@dataclass
class Line:
    """One line: quantity, unit price in cents, tax rate name (see tally.tax.RATES)."""
    sku: str
    qty: int
    unit_cents: int
    rate: str = "standard"

    def net(self) -> int:
        """qty * unit price, in cents."""
        return self.qty * self.unit_cents


@dataclass
class Invoice:
    """An invoice: number, customer id, ISO date, lines, and discount codes applied."""
    number: str
    customer: str
    date: str
    lines: list = field(default_factory=list)
    discounts: list = field(default_factory=list)

    def net(self) -> int:
        """Sum of line nets, in cents."""
        return sum(l.net() for l in self.lines)

    def total(self) -> int:
        """Net plus tax, in cents."""
        from tally import tax
        return self.net() + sum(tax.line_tax(l) for l in self.lines)

    def old_total(self) -> int:
        """Old name for total(), kept for callers outside this repo."""
        return self.total()
'''
F["tally/tax.py"] = '''"""Tax rates and tax."""
from decimal import Decimal
from tally.money import round_cents

RATES = {"standard": Decimal("0.20"), "reduced": Decimal("0.05"), "zero": Decimal("0")}


def line_tax(line) -> int:
    """Tax on one line, rounded half up to whole cents."""
    return round_cents(Decimal(line.net()) * RATES[line.rate])
'''
F["tally/discounts.py"] = '''"""Discount codes. CODES maps a code to a percent off."""
CODES = {"SPRING10": 10, "VIP25": 25, "STAFF50": 50}


def known(code: str) -> bool:
    """True when the code is in CODES."""
    return code in CODES
'''
F["tally/export/__init__.py"] = ""
F["tally/export/csv_out.py"] = '''"""CSV export."""
import csv
import io


def export_invoices(invoices) -> str:
    """One row per invoice: number, customer, date, net. Header first."""
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\\n")
    w.writerow(["number", "customer", "date", "net"])
    for inv in invoices:
        w.writerow([inv.number, inv.customer, inv.date, inv.net()])
    return buf.getvalue()
'''
F["tally/export/json_out.py"] = '''"""JSON export."""
import json


def export_invoices(invoices) -> str:
    """A JSON list of invoices with their net in cents."""
    return json.dumps([{"number": i.number, "customer": i.customer, "date": i.date, "net": i.net()}
                       for i in invoices], indent=1)
'''
F["tally/store.py"] = '''"""Load and save invoices as JSON files."""
import json
from tally.invoice import Invoice, Line


def load(path) -> list:
    """Invoices from a JSON file written by save()."""
    with open(path, encoding="utf-8") as f:
        raw = json.load(f)
    return [Invoice(r["number"], r["customer"], r["date"], [Line(**l) for l in r["lines"]], r.get("discounts", []))
            for r in raw]


def save(path, invoices) -> None:
    """Write invoices to a JSON file."""
    out = [{"number": i.number, "customer": i.customer, "date": i.date, "discounts": i.discounts,
            "lines": [l.__dict__ for l in i.lines]} for i in invoices]
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1)
'''
F["tally/cli.py"] = '''"""The tally command: `python -m tally.cli total FILE`, `python -m tally.cli export FILE --format csv|json`."""
import argparse
import sys
from tally import store
from tally.money import fmt
from tally.export import csv_out, json_out


def main(argv=None) -> int:
    """Entry point."""
    ap = argparse.ArgumentParser(prog="tally")
    sub = ap.add_subparsers(dest="cmd", required=True)
    t = sub.add_parser("total")
    t.add_argument("file")
    e = sub.add_parser("export")
    e.add_argument("file")
    e.add_argument("--format", choices=["csv", "json"], default="csv")
    a = ap.parse_args(argv)
    invs = store.load(a.file)
    if a.cmd == "total":
        for i in invs:
            print(f"{i.number} {fmt(i.total())}")
    else:
        sys.stdout.write((csv_out if a.format == "csv" else json_out).export_invoices(invs))
    return 0


if __name__ == "__main__":
    sys.exit(main())
'''
F["tests/__init__.py"] = ""
F["tests/test_basic.py"] = '''import unittest
from tally.invoice import Invoice, Line
from tally.money import parse_amount, fmt


class Basic(unittest.TestCase):
    def test_money(self):
        self.assertEqual(parse_amount("12.34"), 1234)
        self.assertEqual(fmt(-5), "-0.05")

    def test_net(self):
        inv = Invoice("A1", "c1", "2026-01-02", [Line("x", 2, 150), Line("y", 1, 99, "reduced")])
        self.assertEqual(inv.net(), 399)


if __name__ == "__main__":
    unittest.main()
'''

# Distractors: realistic report and util modules, so finding matters (and a whole-repo read is costly).
rnd = random.Random(7)
reports = ["aging", "summary", "by_customer", "by_month", "by_sku", "overdue", "top_customers", "vat_return",
           "cashflow", "forecast", "refunds", "credit_notes"]
for name in reports:
    body = [f'"""Report: {name.replace("_", " ")}."""', "from collections import defaultdict", "from tally.money import fmt", ""]
    for k in range(rnd.randint(6, 10)):
        fn = f"{name}_{['group', 'rank', 'window', 'bucket', 'filter', 'sum', 'split', 'merge', 'scale', 'trim'][k]}"
        body += ["", f"def {fn}(invoices, limit=10):",
                 f'    """{name.replace("_", " ").capitalize()}: {fn.split("_")[-1]} step; amounts in cents."""',
                 "    acc = defaultdict(int)", "    for inv in invoices:",
                 f"        acc[inv.{rnd.choice(['customer', 'date', 'number'])}] += inv.net()",
                 "    rows = sorted(acc.items(), key=lambda kv: -kv[1])[:limit]",
                 "    return [(k, fmt(v)) for k, v in rows]", ""]
    F[f"tally/reports/{name}.py"] = "\n".join(body) + "\n"
F["tally/reports/__init__.py"] = ""
utils = ["dates", "ids", "text", "paths", "cache", "retry", "log", "config"]
for name in utils:
    body = [f'"""Helpers: {name}."""', ""]
    for k in range(rnd.randint(5, 9)):
        body += ["", f"def {name}_{k}(value, *, strict=False):", f'    """{name} helper {k}."""',
                 "    if strict and value is None:", "        raise ValueError(value)", f"    return value if value else {k}", ""]
    F[f"tally/util/{name}.py"] = "\n".join(body) + "\n"
F["tally/util/__init__.py"] = ""

# A big sample-data file (a whole read costs ~40k tokens).
import json
inv = []
for n in range(600):
    inv.append({"number": f"INV-{n:05d}", "customer": f"C{rnd.randint(1, 80):03d}", "date": f"2026-{rnd.randint(1, 12):02d}-{rnd.randint(1, 28):02d}",
                "discounts": [], "lines": [{"sku": f"SKU{rnd.randint(1, 300)}", "qty": rnd.randint(1, 9), "unit_cents": rnd.randint(50, 90000),
                                            "rate": rnd.choice(["standard", "standard", "reduced", "zero"])} for _ in range(rnd.randint(1, 4))]})
F["data/sample.json"] = json.dumps(inv, indent=1)
F["CHANGELOG.md"] = "# Changelog\n\n" + "\n".join(f"- 0.{n}.0: {rnd.choice(['reports', 'export', 'cli', 'store'])} tweaks; see commit history." for n in range(80, 0, -1)) + "\n"

for path, text in F.items():
    p = R / path
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")
subprocess.run(["git", "init", "-q", "-b", "main"], cwd=R, check=True)
subprocess.run(["git", "add", "-A"], cwd=R, check=True)
subprocess.run(["git", "-c", "user.name=exam", "-c", "user.email=exam@example.invalid", "commit", "-qm", "tally 0.80"], cwd=R, check=True)
print("built", R, len(F), "files")
