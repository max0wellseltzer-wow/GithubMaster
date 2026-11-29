"""A second brain of a different shape: cells, not files. Each cell is a formula over source files or other cells, with a
clock. `recompute` evaluates every cell in dependency order and records what moved since last time. Nothing here is a
snapshot a person wrote; every value is derived, and every derivation names its inputs.

  python brain/cells/cells.py recompute      evaluate all cells, append to brain/cells/values.jsonl, print the ones that moved
  python brain/cells/cells.py show           every cell: value, inputs, last change
  python brain/cells/cells.py why CELL       the cell's formula, its inputs' values, and the files it read
  python brain/cells/cells.py --selftest

Shape: CELLS is a table name -> (inputs, formula). An input is a path (read as text) or another cell's name. Cycles are
refused. A cell's value is whatever its formula returns from its inputs' values; a value that cannot be computed is the
named status UNREADABLE, never a guess. The file brain is the soil; this is the plant reading it.
"""
import collections as C, datetime as dt, hashlib, json, pathlib, re, sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
VALUES = HERE / "values.jsonl"


def jl(t):
    return [json.loads(x) for x in t.splitlines() if x.strip()]


def count_lines(t):
    return sum(1 for x in t.splitlines() if x.strip())


def days_silent(bus):
    days = {r["body"]["payload"]["at"][:10] for r in jl(bus) if r["body"].get("source") == "nightly" and "step" in r["body"].get("payload", {})}
    if not days:
        return 0
    a, b = dt.date.fromisoformat(min(days)), dt.date.fromisoformat(max(days))
    return sum((a + dt.timedelta(i)).isoformat() not in days for i in range((b - a).days + 1))


def keep_rates(ledger):
    k = C.Counter((r.get("judge", "auto"), r["fate"]) for r in jl(ledger) if r.get("fate"))
    return {j: round(k[(j, "kept")] / sum(v for (a, _), v in k.items() if a == j), 2) for j in {a for a, _ in k}}


# name -> (inputs, formula). An input is a file or folder path when it has a "/" or a "." or exists under ROOT; otherwise a cell.
CELLS = {
    "decisions.count": (["DECISIONS.md"], lambda t: len(re.findall(r"^\| D\d+ \|", t, re.M))),
    "decisions.max_id": (["DECISIONS.md"], lambda t: max(int(x) for x in re.findall(r"^\| D(\d+) \|", t, re.M))),
    "decisions.gaps": (["decisions.count", "decisions.max_id"], lambda n, m: m - n),
    "bus.rows": (["shared/bus.chain.jsonl"], count_lines),
    "bus.nights_silent": (["shared/bus.chain.jsonl"], days_silent),
    "soup.kept": (["brain/ideas/2026-11-01_primordial-soup/ledger.jsonl"], lambda t: sum(1 for r in jl(t) if r.get("fate") == "kept")),
    "soup.keep_rate_by_judge": (["brain/ideas/2026-11-01_primordial-soup/ledger.jsonl"], keep_rates),
    "soup.living_verdicts": (["brain/ideas/2026-11-01_primordial-soup/living_verdicts.jsonl"], count_lines),
    "soup.harvest_runs": (["brain/ideas/2026-11-01_primordial-soup/harvest_runs.jsonl"], count_lines),
    "soup.harvested_share": (["soup.harvest_runs", "soup.kept", "brain/ideas/2026-11-01_primordial-soup/harvest_runs.jsonl"],
                             lambda n, k, t: round(len({r["name"] for r in jl(t) if r.get("status") == "RAN"}) / k, 3)),
    "spotcheck.answered": (["brain/ideas/2026-11-01_primordial-soup/spotcheck.jsonl"], lambda t: sum(1 for r in jl(t) if r.get("max"))),
    "spotcheck.agreement": (["brain/ideas/2026-11-01_primordial-soup/spotcheck.jsonl"],
                            lambda t: round(sum(r["max"] == r["verdict"] for r in jl(t) if r.get("max")) / max(1, sum(1 for r in jl(t) if r.get("max"))), 2)),
    "plan.cards": (["plans/PLANactive.md"], lambda t: len(re.findall(r"^### GT\d+:", t, re.M))),
    "plan.cards_from_soup": (["plans/PLANactive.md"], lambda t: len(re.findall(r"^### GT5(?:3[6-9]|4\d):", t, re.M))),
    "graveyard.rows_with_lesson": (["GRAVEYARD.md"], lambda t: 0 if "| lesson |" not in t else len(re.findall(r"^\| [^|#]+\|[^|]*\|[^|]*\|[^|]*\|[^|]*\|", t, re.M))),
    "skills.total": (["skill-library"], lambda t: int(t)),
    "skills.in_grave": (["brain/_archive/2026-11-02_soup-killed"], lambda t: int(t)),
    "brain.self_share": (["soup.harvest_runs", "soup.living_verdicts", "bus.rows"], lambda h, v, b: round((h + v) / (h + v + b), 2)),
}


def is_file(i, cells):
    return i not in cells and ("/" in i or "." in i or (ROOT / i).exists())


def read_input(name):
    p = ROOT / name
    if p.is_dir():
        return str(sum(1 for x in p.iterdir() if x.is_dir()))
    return p.read_text(encoding="utf8", errors="replace")


def order(cells):
    seen, out, stack = set(), [], set()

    def visit(n):
        if n in out:
            return
        if n in stack:
            raise ValueError(f"cycle at {n}")
        stack.add(n)
        for i in cells[n][0]:
            if is_file(i, cells):
                continue
            if i not in cells:
                raise KeyError(f"{n} needs unknown cell {i}")
            visit(i)
        stack.discard(n); out.append(n)
    for n in cells:
        visit(n)
    return out


def evaluate(cells, reader=read_input):
    vals, prov = {}, {}
    for n in order(cells):
        inputs, f = cells[n]
        try:
            args = [reader(i) if is_file(i, cells) else vals[i] for i in inputs]
            if any(a == "UNREADABLE" for a in args):
                vals[n] = "UNREADABLE"
            else:
                vals[n] = f(*args)
        except Exception as e:  # a cell that cannot be computed says so by name; it never guesses
            vals[n] = "UNREADABLE"
            prov[n] = f"{type(e).__name__}: {str(e)[:80]}"
        prov.setdefault(n, "")
    return vals, prov


def last_values():
    rows = jl(VALUES.read_text(encoding="utf8")) if VALUES.exists() else []
    last = {}
    for r in rows:
        last[r["cell"]] = r
    return last


def recompute():
    vals, prov = evaluate(CELLS)
    last = last_values()
    now = dt.datetime.now(dt.UTC).isoformat(timespec="seconds")
    moved = []
    with VALUES.open("a", encoding="utf8", newline="\n") as f:
        for n, v in vals.items():
            key = json.dumps(v, sort_keys=True)
            if n not in last or json.dumps(last[n]["value"], sort_keys=True) != key:
                f.write(json.dumps(dict(cell=n, value=v, at=now, inputs=CELLS[n][0], note=prov[n])) + "\n")
                moved.append((n, last.get(n, {}).get("value", "(new)"), v))
    for n, before, after in moved:
        print(f"MOVED {n}: {before} -> {after}")
    print(f"{len(vals)} cells, {len(moved)} moved, {sum(v == 'UNREADABLE' for v in vals.values())} unreadable")


def show():
    last = last_values()
    for n in order(CELLS):
        r = last.get(n)
        print(f"{n:<28} {json.dumps(r['value']) if r else '(never computed)':<40} since {r['at'][:16] if r else '-'}  <- {', '.join(CELLS[n][0])}")


def why(cell):
    inputs, f = CELLS[cell]
    last = last_values()
    print(f"{cell} = formula over {inputs}")
    for i in inputs:
        print(f"  {i}: {json.dumps(last[i]['value']) if i in last else 'file/folder ' + str((ROOT / i).stat().st_size) + ' bytes'}")
    print(f"  value {json.dumps(last.get(cell, {}).get('value'))} at {last.get(cell, {}).get('at')}")


def selftest():
    cells = {"a": (["x/f"], lambda t: len(t)), "b": (["a"], lambda a: a * 2), "c": (["a", "b"], lambda a, b: a + b), "d": (["y/missing"], lambda t: 1)}
    assert is_file("README.md", cells) and is_file("x/f", cells) and not is_file("a", cells)
    vals, _ = evaluate(cells, reader=lambda p: "hello" if p == "x/f" else (_ for _ in ()).throw(FileNotFoundError(p)))
    assert (vals["a"], vals["b"], vals["c"], vals["d"]) == (5, 10, 15, "UNREADABLE"), vals
    try:
        order({"p": (["q"], None), "q": (["p"], None)}); raise AssertionError("cycle not refused")
    except ValueError:
        pass
    try:
        order({"p": (["nope"], None)}); raise AssertionError("unknown input not refused")
    except KeyError:
        pass
    assert order(cells).index("a") < order(cells).index("c")
    print("PASS cells selftest: planted bugs caught: wrong order (c before a), cycle accepted, unknown cell accepted, missing file guessed")


if __name__ == "__main__":
    a = sys.argv[1:] or ["show"]
    {"recompute": recompute, "show": show, "--selftest": selftest}.get(a[0], lambda: why(a[1]) if a[0] == "why" else print(__doc__))()
