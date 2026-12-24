"""Check a spreadsheet before handing it over: formula count, totals typed in as numbers, likely #REF!/#DIV/0!.
Needs openpyxl (pip install openpyxl).
    python3 check_xlsx.py book.xlsx
    python3 check_xlsx.py --selftest"""
import re
import sys

TOTAL = re.compile(r"\b(total|sum|subtotal|balance|net|grand|average|avg)\b", re.I)


def check(path):
    from openpyxl import load_workbook
    wb = load_workbook(path)  # formulas, not cached values
    out, nform = [], 0
    for ws in wb.worksheets:
        for row in ws.iter_rows():
            labels = [c for c in row if isinstance(c.value, str) and TOTAL.search(c.value) and not str(c.value).startswith("=")]
            for c in row:
                v = c.value
                if isinstance(v, str) and v.startswith("="):
                    nform += 1
                    if "#REF!" in v:
                        out.append(f"{ws.title}!{c.coordinate}: formula has #REF!")
                    for m in re.finditer(r"/\s*([A-Z]{1,3}\d+)", v):
                        ref = ws[m.group(1)].value
                        if ref in (0, None, ""):
                            out.append(f"{ws.title}!{c.coordinate}: divides by {m.group(1)}, which is empty or 0")
            if labels:
                nums = [c for c in row if isinstance(c.value, (int, float)) and c.column > labels[0].column]
                for c in nums:
                    out.append(f"{ws.title}!{c.coordinate}: '{labels[0].value}' row holds a typed number {c.value}, not a formula")
    return nform, out


def selftest():
    import os, tempfile
    from openpyxl import Workbook
    wb = Workbook(); ws = wb.active
    ws.append(["Item", "Cost"]); ws.append(["A", 5]); ws.append(["B", 7]); ws.append(["Total", "=SUM(B2:B3)"])
    ws.append(["Total typed", 12]); ws.append(["Ratio", "=B2/C9"])
    p = os.path.join(tempfile.mkdtemp(), "t.xlsx"); wb.save(p)
    n, out = check(p)
    assert n == 2 and any("typed number 12" in x for x in out) and any("divides by C9" in x for x in out), (n, out)
    print("selftest: ok")


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        selftest(); sys.exit(0)
    if len(sys.argv) != 2 or sys.argv[1] in ("-h", "--help"):
        sys.exit(print(__doc__) if sys.argv[1:] in (["-h"], ["--help"]) else __doc__)
    try:
        n, out = check(sys.argv[1])
    except Exception as e:  # missing file, not a workbook, no openpyxl: one line, never a traceback
        sys.exit(f"check_xlsx: {e}")
    print(f"{n} formula cells")
    print("\n".join(out) or "OK")
    sys.exit(1 if out else 0)
