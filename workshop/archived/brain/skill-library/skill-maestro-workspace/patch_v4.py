"""Maestro v4 (argv[1] = maestro.py): the mechanisms from Max's own protocol corpora (SLOPOG, SLOPprotocols;
research files in the workspace):
- dial panel (maestro_dials.md): EXPECTED_DIALS count and a LOCKED spine, checked at load; its sha in every run row
- excitement tax: fascination never counts as evidence (opening book uses `useful` only); at most one pick per sheet
  may owe its place to the fascination/favour bonus, and it is marked for one extra check
- a useful/fascinating/favourite rating needs a READ receipt for that skill in that run
- audit debt: earlier runs with unrated picks are printed at the top of the next sheet
- S-grades per pick (S1 useful on a similar task, S2 read at this version, S3 unread) and the ranking labelled
  ORGANIZED, not VERIFIED"""
import sys
from pathlib import Path

p = Path(sys.argv[1])
t = p.read_text(encoding="utf-8")


def rep(a: str, b: str) -> None:
    global t
    assert t.count(a) == 1, f"{t.count(a)}: {a[:70]}"
    t = t.replace(a, b)


rep('''STATE = Path.home() / ".claude" / "skill-maestro-state"''', '''STATE = Path.home() / ".claude" / "skill-maestro-state"
DIALS = HERE / "maestro_dials.md"
LOCKED = {"margin": "0.15", "book_ratings": "useful", "fascination_picks_max": "1", "rate_needs_read": "yes",
          "debt_shown": "yes", "ranking_label": "ORGANIZED", "bonuses_capped": "yes"}   # the spine maestro.py was tested with
BOOK_RATINGS = ("useful",)
FASC_PICKS_MAX = 1


class DialError(ValueError):
    pass


def load_dials(path: Path = DIALS) -> tuple[dict[str, str], str]:
    """Read the dial panel: rows `| Mnn | name | value | locked | meaning |`. Halts (DialError) when the rows do not
    number EXPECTED_DIALS or a LOCKED dial differs from the value maestro.py was tested with."""
    if not path.is_file():
        return {}, "no-panel"
    txt = path.read_text(encoding="utf-8")
    m = re.search(r"^EXPECTED_DIALS:\\s*(\\d+)", txt, re.M)
    rows = re.findall(r"^\\| (M\\d+) \\| ([a-z_]+) \\| ([^|]+?) \\| (yes|no) \\|", txt, re.M)
    if not m or int(m.group(1)) != len(rows):
        raise DialError(f"DIAL_COUNT: header says {m.group(1) if m else '?'}, panel has {len(rows)} rows")
    dials = {name: val.strip() for _, name, val, _ in rows}
    for _, name, val, locked in rows:
        if locked == "yes" and name in LOCKED and val.strip() != LOCKED[name]:
            raise DialError(f"LOCKED_DIAL_CHANGED: {name} = {val.strip()} (tested value {LOCKED[name]})")
    return dials, hashlib.sha256(txt.encode()).hexdigest()[:12]


def apply_dials(d: dict[str, str]) -> None:
    global MARGIN, POOL, W_USE, W_FASC, W_FAV, RRF_K, MEMORY_SIM, FAMILY_CAP
    num = lambda k, cur, f=float: f(d[k]) if k in d else cur  # noqa: E731
    MARGIN, POOL = num("margin", MARGIN), num("pool", POOL, int)
    W_USE, W_FASC, W_FAV = num("w_use", W_USE), num("w_fasc", W_FASC), num("w_fav", W_FAV)
    RRF_K, MEMORY_SIM, FAMILY_CAP = num("rrf_k", RRF_K, int), num("memory_sim", MEMORY_SIM), num("family_cap", FAMILY_CAP, int)
    for k in ("raw", "body", "network", "intents"):
        if f"weight_{k}" in d:
            WEIGHTS[k] = float(d[f"weight_{k}"])''')

# excitement tax in the opening book
rep('''        elif rating in ("useful", "favourite", "fascinating"):
            book[skill] = max(book.get(skill, 0.0), sim)''', '''        elif rating in BOOK_RATINGS:                     # fascination and favour are never evidence (excitement tax)
            book[skill] = max(book.get(skill, 0.0), sim)''')

# excitement tax on picks, grades, debt
rep('''    for c in chosen:
        c["family"] = lib.family(c["name"])''', '''    fit_order = sorted(pool, key=lambda r: (-r["score"], r["name"]))
    fit_top = {r["name"] for r in fit_order[:top]}
    weighed_all = {r["name"]: r for r in weigh(pool, st.stats(), st.favourites())}
    taxed = 0
    for i, c in enumerate(list(chosen)):
        w = weighed_all.get(c["name"], c)
        if c["name"] not in fit_top and not c.get("role_added") and (w.get("fasc", 0) or w.get("fav", 0)):
            if taxed < FASC_PICKS_MAX:
                c["taxed"] = "FASCINATION PICK: its place is owed to the fascination/favour bonus; run one extra check before using it"
                taxed += 1
            else:
                alt = next((r for r in fit_order if r["name"] not in {x["name"] for x in chosen}), None)
                if alt is not None:
                    notes.append({"demoted": c["name"], "for": alt["name"], "fit_gap": 0,
                                  "why": "EXCITEMENT_TAX (a second pick owed only to fascination/favour)"})
                    chosen[i] = {**weighed_all.get(alt["name"], alt)}
    reads = {(r["skill"], r.get("sha")) for r in st.rows() if r.get("kind") == "READ"}
    for c in chosen:
        c["family"] = lib.family(c["name"])''')
rep('''        c["first_cmd"] = first_command(md)''', '''        c["first_cmd"] = first_command(md)
        c["grade"] = "S1" if c["name"] in book else ("S2" if (c["name"], c["sha"]) in reads else "S3")''')
rep('''    run_id = hashlib.sha256(f"{task}|{time.time()}".encode()).hexdigest()[:10]
    st.append({"kind": "SCORE",''', '''    rated = {(r.get("run"), r.get("skill")) for r in st.rows() if r.get("kind") == "RATE"}
    debt = [r["run"] for r in st.rows() if r.get("kind") == "SCORE" and r.get("chosen")
            and not any((r["run"], n) in rated for n in r["chosen"])]
    run_id = hashlib.sha256(f"{task}|{time.time()}".encode()).hexdigest()[:10]
    st.append({"kind": "SCORE", "dials": DIAL_SHA,''')
rep('''            "context": plan_ctx, "agenda": phased,''', '''            "context": plan_ctx, "agenda": phased, "debt": debt,''')
rep('''    for line in sheet.get("context", []):
        L.append("CONTEXT " + line)''', '''    if sheet.get("debt"):
        L.insert(0, f"AUDIT DEBT: {len(sheet['debt'])} earlier run(s) chose skills that were never rated "
                    f"(latest {', '.join(sheet['debt'][-3:])}); rate them or say they went unused")
    L[-1] = L[-1] + "  [ranking ORGANIZED, not VERIFIED: S1 useful on a similar task, S2 read at this version, S3 unread]"
    for line in sheet.get("context", []):
        L.append("CONTEXT " + line)''')
rep('''    L.append("rank skill                          total  fit   use   fasc  fav  [T/D] lines why")''',
    '''    L.append("rank skill                          total  fit   use   fasc  fav  [T/D] lines grade why")''')
rep('''                 f"[{'T' if c.get('tool') else 'D'}] {c.get('lines', 0):>4}  {why}")
        if c.get("kept_because"):''', '''                 f"[{'T' if c.get('tool') else 'D'}] {c.get('lines', 0):>4}  {c.get('grade', 'S3')}    {why}")
        if c.get("taxed"):
            L.append(f"       {c['taxed']}")
        if c.get("kept_because"):''')

# rate needs read; wrong may carry a reason
rep('''    elif cmd == "rate" and len(pos) > 3 and pos[3] in RATINGS:
        st.append({"kind": "RATE", "run": pos[1], "skill": pos[2], "rating": pos[3], "t": int(time.time())})
        print(f"RATED {pos[2]} {pos[3]}")''', '''    elif cmd == "rate" and len(pos) > 3 and pos[3] in RATINGS:
        read = any(r.get("kind") == "READ" and r.get("run") == pos[1] and r.get("skill") == pos[2] for r in st.rows())
        if pos[3] in ("useful", "fascinating", "favourite") and not read:
            print(f"RATE_REFUSED: {pos[2]} has no READ receipt in run {pos[1]}; read it (`maestro.py read {pos[1]} {pos[2]}`) "
                  "before calling it useful")
            return 3
        st.append({"kind": "RATE", "run": pos[1], "skill": pos[2], "rating": pos[3], "t": int(time.time()),
                   "why": " ".join(pos[4:])[:300]})
        print(f"RATED {pos[2]} {pos[3]}" + (f" ({' '.join(pos[4:])})" if pos[4:] else ""))''')

# load dials at start of main (before anything uses the constants)
rep('''    root = Path(_opt(argv, "--root", ROOT))
    st = State(Path(_opt(argv, "--state", STATE)))''', '''    global DIAL_SHA
    try:
        dials, DIAL_SHA = load_dials()
        apply_dials(dials)
    except DialError as exc:
        print(f"HALT {exc}  ({DIALS})")
        return 4
    root = Path(_opt(argv, "--root", ROOT))
    st = State(Path(_opt(argv, "--state", STATE)))''')
rep('''FAMILY_CAP = 2 ''', '''DIAL_SHA = "defaults"
FAMILY_CAP = 2 ''')

# selftest: dial panel count + lock, book excludes fascination
rep('''    wf = water_fill({"a": 30, "b": 200, "c": 120}, 240)''', '''    import tempfile
    with tempfile.TemporaryDirectory() as td:
        good = DIALS.read_text(encoding="utf-8") if DIALS.is_file() else ""
        fp = Path(td) / "d.md"
        fp.write_text(good.replace("EXPECTED_DIALS: 18", "EXPECTED_DIALS: 17"), encoding="utf-8")
        try:
            load_dials(fp)
            bad_count = False
        except DialError:
            bad_count = True
        fp.write_text(good.replace("| M01 | margin | 0.15 | yes |", "| M01 | margin | 0.5 | yes |"), encoding="utf-8")
        try:
            load_dials(fp)
            bad_lock = False
        except DialError:
            bad_lock = True
        ok.append(bad_count and bad_lock and load_dials()[0].get("margin") == "0.15")
    b2, _ = recall([({"a", "b", "c"}, "shiny", "fascinating"), ({"a", "b", "c"}, "solid", "useful")], {"a", "b", "c"})
    ok.append("solid" in b2 and "shiny" not in b2)
    wf = water_fill({"a": 30, "b": 200, "c": 120}, 240)''')
p.write_text(t, encoding="utf-8", newline="\n")
print("v4 patched")
