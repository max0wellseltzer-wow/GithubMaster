"""Run a plan's build card against TODAY's code before anyone builds it (or lands the card text).

    python cardcheck.py GT39 GT42 [--plan C:/Autotrade/plans/PLAN.md] [--root C:/Autotrade] [--window 8] [--json]
    python cardcheck.py --all [--plan ...]            # every '### GTnnn:' / '### H-x:' card, one verdict line each
    python cardcheck.py --plants DIR                  # every tests/plants/*.json case in DIR: old text exactly once?
    python cardcheck.py GT39 --run-red                # also run each red test that exists (pytest, in its repo)
    python cardcheck.py --selftest

Per card it checks, read-only:
  CITE_OK         `path:line` exists and the nearest quoted name/text sits within --window lines of it
  CITE_LINE_OK    `path:line` exists, nothing quoted next to it to compare
  CITE_DRIFT      the quoted text is in the file but at another line (prints where it is now)
  CITE_TEXT_GONE  the file exists but the quoted text is nowhere in it
  CITE_GONE       the file is in no repo, or the line is past the end of the file
  NEW_EXISTS      a file the card calls new (`new `x``, `x` (new)) already exists
  RED_PRESENT / RED_ABSENT   a named red test (`test_...`) is / is not already defined under the repo's tests/
  RED_ALREADY_GREEN          (--run-red) a red test of an unbuilt card passes today, so it is not red
  PLANT_OK / PLANT_MISSING / PLANT_AMBIGUOUS / PLANT_CRLF / PLANT_NOOP / PLANT_NOFILE   for the card's
                  tests/plants/gt<nnn>*.json cases: `old` must occur exactly once, byte for byte (plant.py replaces
                  the first occurrence, byte for byte; CRLF = only matches after newline normalising)
Verdict per card: BUILT (every red test exists and every new file exists), EXECUTABLE, STALE (only drifted line
numbers), or BLOCKED (anything gone, missing, ambiguous, or a new file that already exists on an unbuilt card).
Exit 0 when no card is BLOCKED or STALE and no plant is bad.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

DEFAULT_ROOT = Path("C:/Autotrade")
ALIAS = {"harness": "tv-tests", "blend": "tv-blend", "harvest": "tv-harvest", "screener": "tv-screener",
         "forward": "tv-forward", "core": "tv-core", "lens": "tv-lens", "forge": "tv-forge", "root": "."}
PREFIX = {"tv_blend/": "tv-blend", "screener/": "tv-screener", "tv_core/": "tv-core", "forward/": "tv-forward",
          "harness/": "tv-tests", "harvest/": "tv-harvest", "ledger/": "tv-ledger", "lab/": "tv-lab",
          "guard/": "tv-guard", "shapes/": "tv-shapes", "tv_lens/": "tv-lens", "tv_forge/": "tv-forge"}
EXT = r"(?:py|md|json|jsonl|bat|txt|toml|ya?ml|cfg|ini|sh)"
CITE = re.compile(r"`?([\w.\-/\\]+\." + EXT + r"):(\d+)(?:\s*[-,]\s*(\d+))?`?")
TICK = re.compile(r"`([^`\n]+)`")
CARD = re.compile(r"^### (GT\d+|H-[A-Z]):[^\n]*\n(.*?)(?=^### |^## |\Z)", re.M | re.S)
NEW_BEFORE = re.compile(r"\bnew\s+`([\w.\-/]+\." + EXT + r")`")
# `x.py` (new) / (new, generated) / (new; ...) is a new file; `x.py` (new subcommand ...) adds to an existing one
NEW_AFTER = re.compile(r"`([\w.\-/]+\." + EXT + r")`\s*\(new\s*[),;]")
RED = re.compile(r"`(test_\w+)")
KEYWORDS = {"None", "True", "False", "return", "self", "def", "class", "import", "from", "and", "not", "for", "in"}


def read_raw(p: Path) -> str:
    """The file's text with line endings untouched (plant.py matches byte for byte)."""
    return p.read_bytes().decode("utf-8", "replace")


def cards(text: str) -> dict[str, str]:
    out: dict[str, str] = {}
    for m in CARD.finditer(text):
        out.setdefault(m.group(1), m.group(2))
    return out


def card_repos(body: str, root: Path) -> list[Path]:
    """Repos named on the card's '- repo:' / '- repo/branch:' line, existing folders only, in order."""
    m = re.search(r"^- repo(?:/branch)?:\s*([^\n]+)", body, re.M)
    out: list[Path] = []
    if m:
        for word in re.findall(r"[\w.-]+", m.group(1).split("·")[0]):
            name = ALIAS.get(word, word)
            for cand in (name, f"tv-{name}"):
                d = (root / cand).resolve()
                if d.is_dir() and d != root.resolve() and d not in out and cand not in ("then", "PC"):
                    out.append(d)
                    break
            if name == "." and root not in out:
                out.append(root)
    return out


def all_repos(root: Path) -> list[Path]:
    return [root] + sorted(d for d in root.iterdir() if d.is_dir() and (d.name.startswith("tv-")
                                                                         or (d / ".git").exists()))


def locate(path: str, prefer: list[Path], root: Path, everywhere: bool = True) -> Path | None:
    path = path.replace("\\", "/")
    while path.startswith("./"):
        path = path[2:]
    order: list[Path] = []
    if "/" in path and (root / path.split("/")[0]).is_dir() and path.split("/")[0].startswith(("tv-", "quality")):
        order.append(root)                                 # `tv-lens/tests/x.py`: the repo is named in the path
    if path.startswith(".claude/"):                        # a skill path: the project's, then the user's
        order.append(Path.home())
    for pre, repo in PREFIX.items():
        if path.startswith(pre):
            order.append(root / repo)
    order += prefer + (all_repos(root) if everywhere else [])
    for d in order:
        f = d / path
        if f.is_file():
            return f
    return None


def snippet_names(token: str) -> list[str]:
    """What to look for in the cited file: the identifier a quoted token names, else the literal token."""
    t = token.strip()
    head = t.split("(")[0].strip()
    parts = [p for p in re.split(r"[.\s]+", head) if re.fullmatch(r"[A-Za-z_]\w{2,}", p) and p not in KEYWORDS]
    if parts:
        return [parts[-1]]
    return [t] if len(t) >= 4 else []


ADJACENT = re.compile(r"[\s()]*(?:(?:at|in|see|line)\s+)?[\s()]*")


def nearest_token(flat: str, start: int, end: int) -> str | None:
    """What the card quotes for a cite: text inside the cite's own backticks after the line number
    (`x.py:56 CHART`), else a backticked token right before or right after it with only spaces, brackets or
    at/in/see between (`f` (`x.py:3`), `x.py:3` `f`). A token separated by a comma or another cite is not
    taken: in a list of cites it belongs to its neighbour."""
    ticks = list(TICK.finditer(flat))                     # scanned from the start, so pairs stay aligned
    for m in ticks:
        if m.start() <= start < m.end():
            core = flat[start:end].strip("`")
            rest = m.group(1)[m.group(1).find(core) + len(core):]
            rest = re.sub(r"^[\s,\d\-]+", "", rest).strip()
            if rest:
                return rest
            break
    for m in ticks:
        if m.end() <= start and ADJACENT.fullmatch(flat[m.end():start]) and not CITE.search(m.group(1)) \
                and not re.fullmatch(r"[\w.\-/]+\." + EXT, m.group(1)):
            return m.group(1)
    tail = flat[end:end + 300]
    m = re.match(r"([\s()]*(?:(?:at|in|see|line)\s+)?[\s()]*)`([^`\n]+)`", tail)
    if m and not CITE.search(m.group(2)) and not re.fullmatch(r"[\w.\-/]+\." + EXT, m.group(2)):
        return m.group(2)
    return None


SKIP_DIRS = {".git", "data", "__pycache__", ".mypy_cache", ".ruff_cache", ".pytest_cache", "node_modules", ".venv"}


def by_basename(name: str, dirs: list[Path]) -> Path | None:
    """A bare `file.py:12` cite: the one file of that name in the card's repos (None when 0 or 2+)."""
    import os
    hits: list[Path] = []
    for d in dirs:
        for cur, subdirs, files in os.walk(d):
            subdirs[:] = [s for s in subdirs if s not in SKIP_DIRS]
            if name in files:
                hits.append(Path(cur) / name)
    return hits[0] if len(hits) == 1 else None


def check_cites(body: str, prefer: list[Path], root: Path, window: int) -> list[dict]:
    flat = re.sub(r"\s*\n\s*", " ", body)
    rows = []
    seen_dirs: dict[str, Path] = {}
    for m in CITE.finditer(flat):
        path, line = m.group(1), int(m.group(2))
        last = int(m.group(3)) if m.group(3) else line
        if "<" in path or path.startswith("tests/plants/"):
            continue
        row = {"kind": "", "cite": f"{path}:{line}"}
        f = locate(path, prefer, root)
        if f is None and "/" not in path.replace("\\", "/"):
            f = seen_dirs.get(path) or by_basename(path, [d for d in prefer if d != root] + [root / "plans"])
        if f is None:
            row.update(kind="CITE_GONE", why="file in no repo")
            rows.append(row)
            continue
        seen_dirs[f.name] = f
        lines = read_raw(f).splitlines()
        row["file"] = str(f)
        if max(line, last) > len(lines):
            row.update(kind="CITE_GONE", why=f"line {max(line, last)} > {len(lines)} lines")
            rows.append(row)
            continue
        tok = nearest_token(flat, m.start(), m.end())
        names = snippet_names(tok) if tok else []
        if not names:
            row.update(kind="CITE_LINE_OK")
        else:
            lo, hi = max(0, line - 1 - window), min(len(lines), line + window)
            if any(n in ln for n in names for ln in lines[lo:hi]):
                row.update(kind="CITE_OK", quoted=names[0])
            else:
                at = [i + 1 for i, ln in enumerate(lines) if any(n in ln for n in names)]
                if at:
                    row.update(kind="CITE_DRIFT", quoted=names[0], now=at[:5])
                else:
                    row.update(kind="CITE_TEXT_GONE", quoted=names[0])
        rows.append(row)
    return rows


def defined_tests(repo: Path) -> dict[str, Path]:
    out: dict[str, Path] = {}
    for base in (repo / "tests", repo / "experiments"):
        if base.is_dir():
            for f in base.rglob("test_*.py"):
                for n in re.findall(r"^\s*(?:async\s+)?def (test_\w+)", read_raw(f), re.M):
                    out.setdefault(n, f)
    return out


def check_plant_file(pf: Path, repo: Path, also: list[Path] | None = None) -> list[dict]:
    """plant.py resolves `file` against its --cwd, which may be the repo, a sibling repo or the root: the first base
    that holds the file is used (row 'base' says which)."""
    rows = []
    try:
        cases = json.loads(pf.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        return [{"kind": "PLANT_BADJSON", "plant": pf.name, "why": str(e)[:80]}]
    bases = [repo] + [b for b in (also or []) + [repo.parent] if b != repo]
    for i, c in enumerate(cases if isinstance(cases, list) else []):
        row = {"plant": f"{pf.parents[2].name}/{pf.name}#{i + 1}", "file": c.get("file", "?")}
        target = next((b / c.get("file", "") for b in bases if (b / c.get("file", "")).is_file()), repo / c.get("file", ""))
        old, new = c.get("old", ""), c.get("new", "")
        if not target.is_file():
            row["kind"] = "PLANT_NOFILE"
        elif old == new:
            row["kind"] = "PLANT_NOOP"
        else:
            raw = read_raw(target)
            n = raw.count(old) if old else 0
            if n == 1:
                row["kind"] = "PLANT_OK"
            elif n > 1:
                row.update(kind="PLANT_AMBIGUOUS", count=n)
            elif old and "\n" in old and "\r\n" not in old and raw.count(old.replace("\n", "\r\n")) == 1:
                # a \n case against a CRLF checkout: tools/plant.py matches it with the file's own line ending
                # since 2026-10-20 (root experiments/test_plant.py pins it), so the case runs: OK, flagged
                row.update(kind="PLANT_OK", crlf=True)
            elif old and raw.replace("\r\n", "\n").count(old.replace("\r\n", "\n")) == 1:
                row["kind"] = "PLANT_CRLF"
            else:
                row["kind"] = "PLANT_MISSING"
        rows.append(row)
    return rows


def run_red(name: str, f: Path, repo: Path) -> str:
    """'passed' / 'failed' / 'error' for one test by node id, run in its repo with no bytecode written."""
    import os
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    node = f"{f.relative_to(repo).as_posix()}::{name}"
    try:
        r = subprocess.run([sys.executable, "-m", "pytest", node, "-q", "-p", "no:cacheprovider"], cwd=repo,
                           capture_output=True, text=True, timeout=600, env=env)
    except (OSError, subprocess.TimeoutExpired):
        return "error"
    return "passed" if r.returncode == 0 else ("failed" if r.returncode == 1 else "error")


def check_card(cid: str, body: str, root: Path, window: int = 8, do_run: bool = False) -> dict:
    prefer = card_repos(body, root) or [root]
    repo = prefer[0]
    rows = check_cites(body, prefer, root, window)
    news = sorted(set(NEW_BEFORE.findall(body)) | set(NEW_AFTER.findall(body)))
    new_rows = []
    for p in news:
        f = locate(p, prefer, root, everywhere=False)       # a new file is new in ITS repo
        new_rows.append({"kind": "NEW_EXISTS" if f else "NEW_ABSENT", "new": p, "file": str(f) if f else ""})
    reds = sorted(set(RED.findall(body)))
    tests: dict[str, Path] = {}
    for d in prefer:
        for k, v in defined_tests(d).items():
            tests.setdefault(k, v)
    red_rows = [{"kind": "RED_PRESENT" if r in tests else "RED_ABSENT", "test": r} for r in reds]
    built = bool(reds) and all(x["kind"] == "RED_PRESENT" for x in red_rows)    # every named red test exists
    if do_run and not built:
        for x in red_rows:
            if x["kind"] == "RED_PRESENT":
                f = tests[x["test"]]
                res = run_red(x["test"], f, next(d for d in prefer if d in f.parents or d == f.parent))
                if res == "passed":
                    x["kind"] = "RED_ALREADY_GREEN"
                x["ran"] = res
    num = re.sub(r"\D", "", cid)
    plant_rows: list[dict] = []
    files = set()
    for d in prefer:
        pd = d / "tests" / "plants"
        if num and pd.is_dir():
            files |= {(f, d) for f in pd.glob("*.json") if re.match(rf"gt{num}(?:\D|$)", f.stem, re.I)}
    for f, d in sorted(files):
        plant_rows += check_plant_file(f, d, prefer + all_repos(root))
    # built: every named red test exists, or (cards without test names) its plant file and every new file exist
    built = built or (bool(files) and bool(new_rows) and all(x["kind"] == "NEW_EXISTS" for x in new_rows))
    bad_cite = [r for r in rows if r["kind"] in ("CITE_GONE", "CITE_TEXT_GONE")]
    drift = [r for r in rows if r["kind"] == "CITE_DRIFT"]
    bad_plant = [r for r in plant_rows if r["kind"] != "PLANT_OK"]
    green = [r for r in red_rows if r["kind"] == "RED_ALREADY_GREEN"]
    exists = [r for r in new_rows if r["kind"] == "NEW_EXISTS"]
    if built:
        verdict = "BUILT" + (" (but plants or cites broken)" if bad_plant or bad_cite else "")
    elif bad_cite or bad_plant or green or exists:
        verdict = "BLOCKED"
    elif drift:
        verdict = "STALE"
    else:
        verdict = "EXECUTABLE"
    pm = re.search(r"^- plants?:([^\n]*(?:\n  [^\n]*)*)", body, re.M)
    prose = pm.group(1).count(";") + 1 if pm else 0          # prose plants are listed separated by ';'
    return {"card": cid, "repo": str(repo), "verdict": verdict, "cites": rows, "new": new_rows, "red": red_rows,
            "plants": plant_rows, "plant_files": [f.name for f, _ in sorted(files)], "plants_in_prose": prose}


def summary(r: dict) -> str:
    def cnt(rows, kind):
        return sum(1 for x in rows if x["kind"] == kind)
    c = r["cites"]
    parts = [f"cites {len(c)} (ok {cnt(c, 'CITE_OK') + cnt(c, 'CITE_LINE_OK')}, drift {cnt(c, 'CITE_DRIFT')}, "
             f"gone {cnt(c, 'CITE_GONE') + cnt(c, 'CITE_TEXT_GONE')})",
             f"new {len(r['new'])} (exist {cnt(r['new'], 'NEW_EXISTS')})",
             f"red {len(r['red'])} (present {cnt(r['red'], 'RED_PRESENT') + cnt(r['red'], 'RED_ALREADY_GREEN')})",
             f"plants {len(r['plants'])} json (ok {cnt(r['plants'], 'PLANT_OK')})" if r["plant_files"]
             else f"plants: {r['plants_in_prose']} in prose, no json"]
    return f"{r['card']}: {r['verdict']} - " + "; ".join(parts)


def details(r: dict) -> list[str]:
    out = []
    for x in r["cites"]:
        if x["kind"] not in ("CITE_OK", "CITE_LINE_OK"):
            out.append(f"  {x['kind']} {x['cite']}" + (f" quoted {x.get('quoted')!r}" if x.get("quoted") else "")
                       + (f" now at {x['now']}" if x.get("now") else "") + (f" ({x['why']})" if x.get("why") else ""))
    for x in r["new"]:
        if x["kind"] == "NEW_EXISTS":
            out.append(f"  NEW_EXISTS {x['new']} -> {x['file']}")
    for x in r["red"]:
        if x["kind"] != "RED_PRESENT" or x.get("ran"):
            out.append(f"  {x['kind']} {x['test']}" + (f" (ran: {x['ran']})" if x.get("ran") else ""))
    for x in r["plants"]:
        if x["kind"] != "PLANT_OK":
            out.append(f"  {x['kind']} {x['plant']} {x.get('file', '')}" + (f" x{x['count']}" if x.get("count") else ""))
    return out


def _selftest() -> bool:
    import tempfile
    ok: list[bool] = []
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        rp = root / "tv-blend"
        (rp / "tv_blend").mkdir(parents=True)
        (rp / "tests" / "plants").mkdir(parents=True)
        (rp / "tv_blend" / "fit.py").write_bytes(b"import x\n\n\ndef constant_audit(f):\n    return 1\n"
                                                b"\n\ndef moved_fn():\n    return 2\n")
        (rp / "tv_blend" / "crlf.py").write_bytes(b"a = 1\r\nb = 2\r\n")
        (rp / "tests" / "test_fit.py").write_text("def test_built_one():\n    assert 1\n", encoding="utf-8")
        (rp / "tests" / "plants" / "gt7_x.json").write_text(json.dumps([
            {"file": "tv_blend/fit.py", "old": "return 1", "new": "return 0"},
            {"file": "tv_blend/fit.py", "old": "return", "new": "yield"},
            {"file": "tv_blend/fit.py", "old": "not there", "new": "x"},
            {"file": "tv_blend/crlf.py", "old": "a = 1\nb", "new": "a = 2\nb"},
            {"file": "tv_blend/nope.py", "old": "a", "new": "b"},
            {"file": "tv_blend/fit.py", "old": "import x", "new": "import x"}]), encoding="utf-8")
        plan = ("## 26. cards\n"
                "### GT5: good card\n- repo/branch: tv-blend · class TRUST\n- files: new `tv_blend/fresh.py`\n"
                "- change: reuse `tv_blend.fit.constant_audit` (`tv_blend/fit.py:5`).\n"
                "- red test: `test_fresh_thing` fails today.\n"
                "### GT6: stale card\n- repo: blend · class X\n- change: call `moved_fn()` at `tv_blend/fit.py:2`; "
                "and `vanished()` (`tv_blend/fit.py:3`); and `tv_blend/gone.py:1`; and `tv_blend/fit.py:99`.\n"
                "- files: `tv_blend/fit.py` (new)\n- red test: `test_other`\n"
                "### GT7: built card\n- repo/branch: tv-blend\n- files: `tests/test_fit.py` (new)\n"
                "- red test: `test_built_one`\n- plants: a; b\n"
                "### GT8: drift only\n- repo: tv-blend\n- change: see `moved_fn` at `tv_blend/fit.py:1`, wrapped\n"
                "  over two lines.\n- red test: `test_drift`\n")
        cs = cards(plan)
        ok.append(sorted(cs) == ["GT5", "GT6", "GT7", "GT8"])
        g5 = check_card("GT5", cs["GT5"], root, window=2)
        ok.append(g5["verdict"] == "EXECUTABLE" and g5["cites"][0]["kind"] == "CITE_OK"
                  and g5["new"][0]["kind"] == "NEW_ABSENT" and g5["red"][0]["kind"] == "RED_ABSENT")
        g6 = check_card("GT6", cs["GT6"], root, window=2)
        kinds = [x["kind"] for x in g6["cites"]]
        ok.append(kinds == ["CITE_DRIFT", "CITE_TEXT_GONE", "CITE_GONE", "CITE_GONE"])
        ok.append(g6["cites"][0].get("now") == [8] and g6["verdict"] == "BLOCKED"
                  and g6["new"][0]["kind"] == "NEW_EXISTS")
        g7 = check_card("GT7", cs["GT7"], root, window=2)
        pk = [x["kind"] for x in g7["plants"]]
        ok.append(pk == ["PLANT_OK", "PLANT_AMBIGUOUS", "PLANT_MISSING", "PLANT_OK", "PLANT_NOFILE", "PLANT_NOOP"])
        ok.append(g7["plants"][3].get("crlf") is True)                  # the \n case in a CRLF file: plant.py runs it
        ok.append(g7["verdict"].startswith("BUILT (but") and g7["plants_in_prose"] == 2)
        g8 = check_card("GT8", cs["GT8"], root, window=2)
        ok.append(g8["verdict"] == "STALE" and g8["cites"][0]["now"] == [8])
        (rp / "tests" / "plants" / "gt7_x.json").write_text(json.dumps(
            [{"file": "tv_blend/fit.py", "old": "return 1", "new": "return 0"}]), encoding="utf-8")
        ok.append(check_card("GT7", cs["GT7"], root)["verdict"] == "BUILT")
        body10 = ("- repo: tv-blend\n- check: `tv_blend/fit.py:5 constant_audit` and `tv_blend/fit.py:1 moved_fn`; "
                  "nulls in `tv_blend/fit.py:1`, `tv_blend/crlf.py:1` `moved_fn`; bare `fit.py:8` `moved_fn`; "
                  "`tv_blend/fit.py:3,40`\n")
        k10 = [(x["kind"], x.get("quoted")) for x in check_card("GT10", body10, root, window=2)["cites"]]
        ok.append(k10 == [("CITE_OK", "constant_audit"), ("CITE_DRIFT", "moved_fn"), ("CITE_LINE_OK", None),
                          ("CITE_TEXT_GONE", "moved_fn"), ("CITE_OK", "moved_fn"), ("CITE_GONE", None)])
        ok.append(snippet_names("tv_blend.ratios_fit.constant_audit") == ["constant_audit"]
                  and snippet_names("cube_root_band(cost, g)") == ["cube_root_band"]
                  and card_repos("- repo: harness · class T", root) == [])
        import importlib.util
        if importlib.util.find_spec("pytest"):
            (rp / "tests" / "test_g.py").write_text("def test_red_now():\n    assert 0\n\n"
                                                    "def test_green_now():\n    assert 1\n", encoding="utf-8")
            body = "- repo: tv-blend\n- red test: `test_red_now` and `test_green_now`; `test_absent_x`\n"
            g9 = check_card("GT9", body, root, do_run=True)
            ok.append([x["kind"] for x in g9["red"]] == ["RED_ABSENT", "RED_ALREADY_GREEN", "RED_PRESENT"]
                      and g9["verdict"] == "BLOCKED")
        else:
            print("  (pytest not installed: the --run-red check was skipped)")
    print(f"SELFTEST {'PASS' if all(ok) else 'FAIL'} {sum(ok)}/{len(ok)}")
    return all(ok)


def _opt(argv: list[str], flag: str, default: str | None = None) -> str | None:
    return argv[argv.index(flag) + 1] if flag in argv and argv.index(flag) + 1 < len(argv) else default


def main(argv: list[str]) -> int:
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    if "--selftest" in argv:
        return 0 if _selftest() else 1
    root = Path(_opt(argv, "--root", str(DEFAULT_ROOT)))
    if "--plants" in argv:
        d = Path(_opt(argv, "--plants"))
        repo = d.parent.parent
        rows = [r for f in sorted(d.glob("*.json")) for r in check_plant_file(f, repo)]
        bad = [r for r in rows if r["kind"] != "PLANT_OK"]
        for r in bad:
            print(f"{r['kind']} {r['plant']} {r.get('file', '')}" + (f" x{r['count']}" if r.get("count") else ""))
        print(f"PLANTS {len(rows)} cases in {len(list(d.glob('*.json')))} files: ok {len(rows) - len(bad)}, bad {len(bad)}")
        return 1 if bad else 0
    plan = Path(_opt(argv, "--plan", str(root / "plans" / "PLAN.md")))
    window = int(_opt(argv, "--window", "8"))
    cs = cards(plan.read_text(encoding="utf-8"))
    vals = {_opt(argv, f) for f in ("--plan", "--root", "--window")}
    want = list(cs) if "--all" in argv else [a.upper() for a in argv if not a.startswith("--") and a not in vals]
    results = []
    for cid in want:
        if cid not in cs:
            print(f"{cid}: NO_CARD - no '### {cid}:' section in {plan}")
            results.append({"card": cid, "verdict": "NO_CARD"})
            continue
        results.append(check_card(cid, cs[cid], root, window, "--run-red" in argv))
    if "--json" in argv:
        print(json.dumps(results, indent=1))
    else:
        for r in results:
            if r["verdict"] == "NO_CARD":
                continue
            print(summary(r))
            for line in details(r):
                print(line)
        tally = {}
        for r in results:
            v = r["verdict"].split(" ")[0]
            tally[v] = tally.get(v, 0) + 1
        print("CARDS " + ", ".join(f"{k} {v}" for k, v in sorted(tally.items())))
    return 1 if any(r["verdict"] in ("BLOCKED", "STALE", "NO_CARD") or "broken" in r["verdict"] for r in results) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
