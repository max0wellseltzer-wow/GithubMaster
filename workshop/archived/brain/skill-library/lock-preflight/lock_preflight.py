"""lock-preflight: before an irreversible lock (a CONFIRM card, a pushed pre-registration), print what it will cause
and where every parameter came from.

    python lock_preflight.py CARD.json [--prereg PREREG.md] [--cards-dir DIR] [--tests DIR ...]
                             [--rate-per-year N | --fires FILE] [--required N] [--harness DIR]
                             [--feed-venue NAME] [--exec-venue NAME] [--json]
    python lock_preflight.py --selftest

CARD.json is a card file ({"content": ..., "required_times": ...}) or a bare content dict (a draft). It prints:
  TIME TO VERDICT   needed firings (required_times, min_trades) / firing rate, against every wait the prereg states
  PASS BAR          0.05 / CONFIRM cards before and after this lock, and every other CONFIRM card it under-sizes
  FIXTURE           any card value equal to a literal in a tests/ directory (FIXTURE_COPY when 2+ keys of one dict
                    match one test dict literal: the CF1 bug)
  COSTS             each cost tagged FEED venue / EXECUTION venue / REFERENCE, and compared with the parent card
  UNSTATED          card values the preregistration never states next to their name
and ends with VERDICT CLEAR / REVIEW / BLOCK (exit 1 on BLOCK). Read-only; pure stdlib.
"""
from __future__ import annotations

import ast
import json
import math
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.dont_write_bytecode = True

BASE_ALPHA = 0.05
GATE_NULLS = 1000
TRIVIAL = {0.0, 1.0, -1.0}
CONVENTIONAL = {0.8, 0.9, 0.95, 0.05, 0.01}
VENUES = ["Binance", "Gemini", "Coinbase", "Kraken", "Bitstamp", "Alpaca", "Kalshi", "Polymarket", "OKX", "Bybit",
          "IBKR", "Interactive Brokers", "Robinhood", "Schwab", "Fidelity", "Tradier", "Webull", "Bitfinex", "Yahoo",
          "Polygon", "TradingView"]
COST_KEY = re.compile(r"cost|fee|slippage|spread|commission", re.I)
FEE_WORD = re.compile(r"\b(fee|fees|taker|maker|commission|cost)\b", re.I)
UNIT_YEARS = {"day": 1 / 365.25, "week": 7 / 365.25, "month": 1 / 12, "year": 1.0}


# ---------------------------------------------------------------- text helpers
def chunks(text: str) -> list[dict]:
    """Markdown split into items (a header, a bullet, or a paragraph), continuation lines joined, each with its
    ancestors (the section header and less-indented bullets above it)."""
    items, stack, header = [], [], ""
    cur = None
    for raw in text.splitlines():
        line = raw.rstrip()
        if not line.strip():
            cur = None
            continue
        ind = len(line) - len(line.lstrip())
        s = line.strip()
        if s.startswith("#"):
            header, stack, cur = s, [], None
            items.append({"text": s, "ctx": s})
            continue
        if re.match(r"([-*+]|\d+\.)\s", s) or cur is None:
            while stack and stack[-1][0] >= ind:
                stack.pop()
            ctx = " ".join([header] + [t["text"] for _, t in stack])
            cur = {"text": s, "ctx": ctx, "ind": ind}
            items.append(cur)
            stack.append((ind, cur))
        else:
            cur["text"] += " " + s
    for it in items:
        it["ctx"] = it["ctx"] + " " + it["text"]
    return items


def reps(v) -> list[str]:
    """Ways a number is written in prose: 0.001 -> 0.001, 0.1%, 0.10%, 10 bps."""
    if isinstance(v, bool):
        return []
    if isinstance(v, int):
        return [str(v)]
    out = {f"{v:g}", repr(v)}
    if 0 < abs(v) < 1:
        for f in ("{:g}%", "{:.2f}%", "{:.1f}%", "{:.0f}%"):
            out.add(f.format(v * 100))
        out.add(f"{v * 1e4:g} bps")
    return sorted(out, key=len, reverse=True)


def has_value(text: str, v) -> bool:
    for r in reps(v):
        tail = r"(?![\d])" if r.endswith(("%", "bps")) else r"(?!\.?\d|\s*%)"   # 0.5 is not the 0.5 in "0.5%"
        if re.search(r"(?<![\d.])" + re.escape(r) + tail, text):
            return True
    return False


def norm(text: str) -> str:
    return text.replace("_", " ").replace("`", "")


# ---------------------------------------------------------------- card helpers
def leaves(d, path=""):
    if isinstance(d, dict):
        for k, v in d.items():
            yield from leaves(v, f"{path}.{k}" if path else k)
    else:
        yield path, d


def nontrivial(v) -> bool:
    if isinstance(v, bool) or v is None:
        return False
    if isinstance(v, (int, float)):
        return float(v) not in TRIVIAL and float(v) not in CONVENTIONAL
    if isinstance(v, (list, tuple)):
        return any(nontrivial(x) for x in v)
    return False


def canon(v):
    if isinstance(v, bool) or v is None or isinstance(v, str):
        return v
    if isinstance(v, (int, float)):
        return float(v)
    if isinstance(v, (list, tuple)):
        return tuple(canon(x) for x in v)
    return None


def load_card(path: Path) -> tuple[dict, dict]:
    d = json.loads(path.read_text(encoding="utf-8"))
    return (d["content"], d) if "content" in d else (d, {"content": d})


# ---------------------------------------------------------------- fixture scan
def fixture_index(dirs: list[Path]) -> tuple[dict, list]:
    """(key, value) -> [file:line] and every dict literal in the test files (key -> canon value)."""
    idx, dicts = {}, []
    for d in dirs:
        for f in ([Path(d)] if Path(d).is_file() else sorted(Path(d).rglob("*.py"))):
            try:
                tree = ast.parse(f.read_text(encoding="utf-8", errors="replace"))
            except (SyntaxError, ValueError):
                continue
            for node in ast.walk(tree):
                pairs = []
                if isinstance(node, ast.Dict):
                    dd = {}
                    for k, v in zip(node.keys, node.values):
                        if isinstance(k, ast.Constant) and isinstance(k.value, str):
                            try:
                                dd[k.value] = canon(ast.literal_eval(v))
                            except (ValueError, TypeError, SyntaxError, MemoryError, RecursionError):
                                continue
                    pairs = list(dd.items())
                    if dd:
                        dicts.append((f"{f}:{node.lineno}", dd))
                elif isinstance(node, ast.Call):
                    for kw in node.keywords:
                        if kw.arg:
                            try:
                                pairs.append((kw.arg, canon(ast.literal_eval(kw.value))))
                            except (ValueError, TypeError, SyntaxError, MemoryError, RecursionError):
                                pass
                elif isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
                    try:
                        pairs.append((node.targets[0].id, canon(ast.literal_eval(node.value))))
                    except (ValueError, TypeError, SyntaxError, MemoryError, RecursionError):
                        pass
                for k, v in pairs:
                    if v is not None:
                        idx.setdefault((k, v), []).append(f"{f}:{node.lineno}")
    return idx, dicts


def source_dirs(tests: list[Path]) -> list[Path]:
    """Production code next to each tests dir: its parent's .py files outside any test/venv/cache folder."""
    return [Path(t).parent for t in tests]


SKIP_PARTS = re.compile(r"^(tests?|\..*|venv|site-packages|__pycache__|.*egg-info|node_modules|build|dist)$")


def prod_index(roots: list[Path]) -> tuple[dict, list]:
    files = []
    for r in roots:
        for f in sorted(Path(r).rglob("*.py")):
            rel = f.relative_to(r).parts[:-1]
            if not any(SKIP_PARTS.match(x) for x in rel) and not f.name.startswith("test_"):
                files.append(f)
    return fixture_index(files)


def fixture_findings(content: dict, idx: dict, dicts: list, pidx: dict | None = None) -> list[dict]:
    """FIXTURE_COPY: 2+ non-trivial keys of one card dict equal one test dict literal, and NOT all of them equal a
    production-code literal too (a value the code itself defaults to, e.g. cards.DEFAULT_REGIME, is no leak)."""
    pidx = pidx or {}
    out = []
    groups = {"": content}
    for k, v in content.items():
        if isinstance(v, dict):
            groups[k] = v
    for gname, g in groups.items():
        mine = {k: canon(v) for k, v in g.items() if not isinstance(v, dict) and nontrivial(v)}
        best = None
        for loc, dd in dicts:
            shared = sorted(k for k, v in mine.items() if k in dd and dd[k] == v)
            if len(shared) >= 2 and (best is None or len(shared) > len(best[1])):
                best = (loc, shared)
        prod_keys = {k for k, v in mine.items() if pidx.get((k, v))}
        if best:
            if set(best[1]) <= prod_keys:
                out.append({"kind": "PRODUCTION_DEFAULT", "group": gname or "(top)", "keys": best[1],
                            "where": pidx[(best[1][0], mine[best[1][0]])][0], "level": "OK"})
            else:
                out.append({"kind": "FIXTURE_COPY", "group": gname or "(top)", "keys": best[1], "where": best[0],
                            "level": "BLOCK"})
        for k, v in mine.items():
            locs = idx.get((k, v))
            if locs and k not in prod_keys:
                out.append({"kind": "FIXTURE_VALUE", "field": f"{gname}.{k}" if gname else k, "value": g[k],
                            "where": locs[0], "hits": len(locs), "level": "NOTE"})
    return out


# ---------------------------------------------------------------- time to verdict
RATE_RE = re.compile(r"(\d[\d,]*(?:\.\d+)?)\s+(?:times|firings|fires|entries|trades|signals)\s+(?:a|per)\s+year", re.I)
WAIT_RE = re.compile(r"(?:about|around|roughly|~)?\s*(\d+(?:\.\d+)?)(?:\s*(?:to|-|–)\s*(\d+(?:\.\d+)?))?\s*"
                     r"(day|week|month|year)s?\b", re.I)


def rate_from_prereg(items: list[dict], signals: list[str]) -> tuple[float | None, str]:
    cands = []
    for it in items:
        for m in RATE_RE.finditer(it["text"]):
            named = any(s and s.lower() in it["text"].lower() for s in signals) or "signal" in it["text"].lower()
            cands.append((named, float(m.group(1).replace(",", "")), it["text"][:160]))
    if not cands:
        return None, ""
    named = [c for c in cands if c[0]] or cands
    vals = [c[1] for c in named]
    pick = max(set(vals), key=vals.count)
    src = next(c[2] for c in named if c[1] == pick)
    return pick, src


def rate_from_fires(path: Path) -> tuple[float | None, str]:
    ts = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        m = re.search(r"\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}(?::\d{2})?", line)
        if m:
            ts.append(datetime.fromisoformat(m.group(0).replace(" ", "T")).replace(tzinfo=timezone.utc).timestamp())
            continue
        m = re.search(r"(?<!\d)(1[0-9]{9})(?!\d)", line)
        if m:
            ts.append(float(m.group(1)))
    if len(ts) < 2:
        return None, f"{path}: fewer than 2 timestamps"
    span = (max(ts) - min(ts)) / (365.25 * 86400)
    return (len(ts) - 1) / span if span > 0 else None, f"{path}: {len(ts)} firings over {span:.2f} years (measured)"


def wait_claims(items: list[dict]) -> list[dict]:
    out = []
    for it in items:
        low = it["text"].lower()
        if not re.search(r"\bwait|expected|look comes|verdict in|away\b", low):
            continue
        for m in WAIT_RE.finditer(it["text"]):
            lo = float(m.group(1))
            hi = float(m.group(2) or m.group(1))
            u = UNIT_YEARS[m.group(3).lower()]
            if re.match(r"\s*-?(bar|hour)", it["text"][m.end():m.end() + 6]):
                continue
            if re.search(r"\bnot\s*$", it["text"][max(0, m.start() - 6):m.start() + 1]):
                continue                                   # "6.4 years, not 4 to 8 months": a retraction
            out.append({"text": m.group(0).strip(), "lo_years": lo * u, "hi_years": hi * u, "line": it["text"][:140]})
    return out


def human_years(y: float) -> str:
    if y >= 1.5:
        return f"{y:.1f} years"
    if y >= 2 / 12:
        return f"{y * 12:.1f} months"
    return f"{y * 365.25:.0f} days"


# ---------------------------------------------------------------- pass bar
def confirm_cards(d: Path | None) -> list[dict]:
    out = []
    if not d or not Path(d).is_dir():
        return out
    for f in sorted(Path(d).glob("*.json")):
        try:
            card = json.loads(f.read_text(encoding="utf-8"))
        except ValueError:
            continue
        c = card.get("content") or {}
        if c.get("track") == "CONFIRM" and card.get("lock"):
            p = c.get("power") or {}
            out.append({"id": card["lock"].get("sha256", f.stem)[:12], "locked": card["lock"].get("locked_utc", ""),
                        "model": c.get("power_model", "brier"),
                        "alpha": float(p["alpha"]) if c.get("power_model") == "returns" and "alpha" in p else None,
                        "sha": card["lock"].get("sha256", "")})
    return out


# ---------------------------------------------------------------- costs
def venue_in(text: str) -> list[str]:
    return [v for v in VENUES if re.search(r"\b" + re.escape(v) + r"\b", text, re.I)]


def cost_findings(content: dict, items: list[dict], feed: str | None, exe: str | None, parent: dict | None):
    out = []
    feed_l, exe_l = (feed or "").lower(), (exe or "").lower()
    costs = [(k, v) for k, v in leaves(content) if COST_KEY.search(k.split(".")[-1]) and isinstance(v, (int, float))
             and not isinstance(v, bool)]
    for k, v in costs:
        srcs = [it for it in items if has_value(it["text"], v) and FEE_WORD.search(it["text"] + " " + k)]
        tags = []
        for it in srcs:
            for ven in venue_in(it["text"]):
                role = "EXECUTION" if ven.lower() == exe_l else "FEED" if ven.lower() == feed_l else "REFERENCE"
                tags.append((ven, role, it["text"][:150]))
        row = {"field": k, "value": v, "tags": tags}
        if any(r == "FEED" for _, r, _ in tags) and feed_l != exe_l:
            row.update(kind="COST_FROM_FEED_VENUE", level="BLOCK",
                       why=f"{feed} is the price feed, not where orders fill (execution venue: {exe or 'none chosen'})")
        elif not srcs:
            row.update(kind="COST_UNSOURCED", level="WARN", why="no prereg line states this cost with its source")
        elif exe and any(r == "EXECUTION" for _, r, _ in tags):
            row.update(kind="COST_EXECUTION", level="OK", why=f"sourced from the execution venue {exe}")
        else:
            row.update(kind="COST_REFERENCE", level="OK",
                       why=("no execution venue chosen; " if not exe else "") + "source: "
                       + (", ".join(sorted({t[0] for t in tags})) or "stated without a venue"))
        if parent is not None:
            pv = dict(leaves(parent)).get(k)
            if pv is not None and pv != v:
                row["parent"] = f"COST_DIFFERS_FROM_PARENT: parent {k} = {pv}"
                row["level"] = "BLOCK" if row["level"] != "BLOCK" else row["level"]
            elif pv is not None:
                row["parent"] = f"same as parent ({pv})"
        out.append(row)
    used = {float(v) for _, v in costs}
    for it in items:
        if feed and re.search(r"\b" + re.escape(feed) + r"\b", it["text"], re.I) and FEE_WORD.search(it["text"]):
            for m in re.finditer(r"(\d+(?:\.\d+)?)\s*%", it["text"]):
                f = float(m.group(1)) / 100
                if all(abs(f - u) > 1e-12 for u in used):
                    out.append({"field": "(prose)", "value": f, "kind": "FEED_FEE_NOT_USED", "level": "OK",
                                "why": f"the feed venue's fee {m.group(0)} is named and not used", "tags": [],
                                "line": it["text"][:150]})
    return out


# ---------------------------------------------------------------- unstated
def toks(key: str) -> list[str]:
    return [t.lower().rstrip("s") for t in key.split("_") if len(t) >= 3 and t not in ("rule", "limit", "min", "max")]


def word_in(tok: str, text: str) -> bool:
    return re.search(r"\b" + re.escape(tok) + r"s?\b", text) is not None


def unstated(content: dict, items: list[dict]) -> list[str]:
    out = []
    for path, v in leaves(content):
        vals = v if isinstance(v, list) else [v]
        if not all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in vals) or not nontrivial(v):
            continue
        parts = path.split(".")
        leaf_tokens = toks(parts[-1]) or [parts[-1]]
        ok = False
        for it in items:
            ctx, txt = norm(it["ctx"]).lower(), norm(it["text"])
            if not all(has_value(txt, x) for x in vals):
                continue
            if not any(word_in(t, norm(it["text"]).lower()) for t in leaf_tokens):
                continue
            if len(parts) > 1 and not all(any(word_in(t, ctx) for t in (toks(p) or [p])) for p in parts[:-1]):
                continue
            ok = True
            break
        if not ok:
            out.append(f"{path} = {v}")
    return out


# ---------------------------------------------------------------- main analysis
def analyse(card_path: Path, prereg: Path | None = None, cards_dir: Path | None = None, tests: list[Path] = (),
            rate: float | None = None, fires: Path | None = None, required: int | None = None,
            harness: Path | None = None, feed: str | None = None, exe: str | None = None) -> dict:
    content, card = load_card(card_path)
    text = prereg.read_text(encoding="utf-8") if prereg else ""
    items = chunks(text)
    res = {"card": str(card_path), "findings": []}
    F = res["findings"]

    # required size
    req, req_src = card.get("required_times"), "card file"
    if req is None and required is not None:
        req, req_src = required, "--required"
    if req is None and harness:
        try:
            sys.path.insert(0, str(harness))
            from harness.cards import required_times  # type: ignore
            req, req_src = required_times(content), f"derived by {harness}/harness/cards.py"
        except Exception as e:  # noqa: BLE001 - report, never crash the preflight
            F.append({"kind": "SIZE_UNDERIVED", "level": "WARN", "why": f"{type(e).__name__}: {e}"})
    min_trades = content.get("min_trades")
    res["required_times"], res["required_src"], res["min_trades"] = req, req_src, min_trades
    if req is None:
        F.append({"kind": "SIZE_UNKNOWN", "level": "BLOCK", "why": "no required_times: pass --required or --harness"})
    if content.get("power_model") != "returns" and content.get("track") == "CONFIRM":
        F.append({"kind": "POWER_MODEL_NOT_GATE", "level": "WARN",
                  "why": "no power_model 'returns': sized by the legacy Brier model, not the CONFIRM gate's test"})

    # rate and time to verdict
    sigs = [s.get("signal", "") for s in content.get("signals", []) if isinstance(s, dict)]
    rate_src = "--rate-per-year"
    if rate is None and fires:
        rate, rate_src = rate_from_fires(fires)
    if rate is None and items:
        rate, rate_src = rate_from_prereg(items, sigs)
        rate_src = f"stated in the prereg, not measured: \"{rate_src}\"" if rate else ""
    res["rate_per_year"], res["rate_src"] = rate, rate_src
    if rate:
        need = max(x for x in (req or 0, min_trades or 0))
        yrs = need / rate
        res["years"] = yrs
        res["binding"] = "required_times" if (req or 0) >= (min_trades or 0) else "min_trades"
        for w in wait_claims(items):
            ok = w["lo_years"] / 1.25 <= yrs <= w["hi_years"] * 1.25
            F.append({"kind": "WAIT_MATCH" if ok else "WAIT_MISMATCH", "level": "OK" if ok else "BLOCK",
                      "why": f"prereg says '{w['text']}', computed {human_years(yrs)}", "line": w["line"]})
    else:
        F.append({"kind": "RATE_UNKNOWN", "level": "WARN", "why": "no firing rate: pass --fires or --rate-per-year"})

    # pass bar
    cc = confirm_cards(cards_dir)
    me = (card.get("lock") or {}).get("sha256")
    others = [c for c in cc if c["sha"] != me]
    if content.get("track") == "CONFIRM":
        before = len(others)
        t0 = BASE_ALPHA / before if before else None
        t1 = BASE_ALPHA / (before + 1)
        res["pass_bar"] = {"confirm_cards_before": before, "threshold_before": t0, "threshold_after": t1,
                           "resolvable": 1 / (GATE_NULLS + 1) < t1}
        for c in others:
            sized = c["alpha"] if c["alpha"] is not None else BASE_ALPHA
            lvl = "WARN" if sized > t1 + 1e-15 else "OK"
            F.append({"kind": "UNDERSIZED_AFTER_LOCK" if lvl == "WARN" else "SIZED_FOR_NEW_BAR", "level": lvl,
                      "why": f"card {c['id']} ({c['model']}) sized at alpha {sized:g}"
                             f"{'' if c['alpha'] is not None else ' (Brier model: alpha not declared)'}; "
                             f"its pass bar becomes {t1:g}"})
        if content.get("power_model") == "returns":
            a = float((content.get("power") or {}).get("alpha", BASE_ALPHA))
            if abs(a - t1) > 1e-12:
                F.append({"kind": "ALPHA_MISMATCH", "level": "BLOCK",
                          "why": f"this card is sized at alpha {a:g}, but the gate will use {t1:g} after its lock"})

    # fixtures
    if tests:
        idx, dicts = fixture_index(list(tests))
        pidx, _ = prod_index(source_dirs(list(tests)))
        F.extend(fixture_findings(content, idx, dicts, pidx))

    # costs
    feed = feed or next((a.split(":")[0].title() for a in content.get("assets", []) if ":" in a), None)
    parent = None
    if cards_dir and content.get("parent"):
        p = Path(cards_dir) / f"{content['parent'][:12]}.json"
        if p.is_file():
            parent = load_card(p)[0]
    res["feed_venue"], res["exec_venue"] = feed, exe
    for row in cost_findings(content, items, feed, exe, parent):
        F.append(row)

    if items:
        for u in unstated(content, items):
            F.append({"kind": "UNSTATED", "level": "WARN", "why": f"{u} is not stated by name in the prereg"})

    lv = {f["level"] for f in F}
    res["verdict"] = "BLOCK" if "BLOCK" in lv else "REVIEW" if "WARN" in lv else "CLEAR"
    return res


def render(res: dict) -> str:
    L = [f"[lock-preflight] {res['card']}"]
    L.append("CONSEQUENCES")
    r, rate = res.get("required_times"), res.get("rate_per_year")
    L.append(f"  size: required_times {r} ({res.get('required_src')}), min_trades {res.get('min_trades')}")
    if rate:
        L.append(f"  rate: {rate:g} firings/year ({res['rate_src']})")
        L.append(f"  TIME TO VERDICT: {human_years(res['years'])} (binding: {res['binding']})")
    pb = res.get("pass_bar")
    if pb:
        b = "none" if pb["threshold_before"] is None else f"{pb['threshold_before']:g}"
        L.append(f"  PASS BAR: CONFIRM cards before this lock {pb['confirm_cards_before']}; threshold {b} -> "
                 f"{pb['threshold_after']:g} for every CONFIRM card (resolvable with {GATE_NULLS} nulls: "
                 f"{pb['resolvable']})")
    L.append(f"  venues: feed {res.get('feed_venue')}, execution {res.get('exec_venue') or 'none chosen'}")
    for f in res["findings"]:
        if f["kind"] == "FIXTURE_COPY":
            L.append(f"  {f['level']:5} FIXTURE_COPY {f['group']}: keys {f['keys']} equal one test dict at {f['where']}")
        elif f["kind"] == "PRODUCTION_DEFAULT":
            L.append(f"  {f['level']:5} PRODUCTION_DEFAULT {f['group']}: keys {f['keys']} equal test AND code "
                     f"literals (code: {f['where']}); a default, not a leak")
        elif f["kind"] == "FIXTURE_VALUE":
            L.append(f"  {f['level']:5} FIXTURE_VALUE {f['field']} = {f['value']} also in {f['hits']} test "
                     f"literal(s), first {f['where']}")
        elif "field" in f:
            tags = "; ".join(f"{v}={role}" for v, role, _ in f.get("tags", []))
            L.append(f"  {f['level']:5} {f['kind']} {f['field']} = {f['value']}: {f['why']}"
                     + (f" [{tags}]" if tags else "") + (f" ({f['parent']})" if f.get("parent") else ""))
        else:
            L.append(f"  {f['level']:5} {f['kind']}: {f['why']}")
    L.append(f"VERDICT {res['verdict']}")
    return "\n".join(L)


# ---------------------------------------------------------------- selftest
def _selftest() -> int:
    import tempfile
    ok = {}
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        tests = td / "tests"
        tests.mkdir()
        (tests / "test_x.py").write_text(
            'CARD = {"power": {"times": 60, "assets": 2, "rho": 0.5, "gap_noise": [0.12, 0.08], "seed": 11}}\n'
            'def test_a():\n    simulate(400, 10, rho=0.6, gap_noise=(0.12, 0.08), seed=1)\n'
            'REG = {"choppy_adx_below": 20.0, "min_share": 0.2}\n', encoding="utf-8")
        (td / "pkg").mkdir()
        (td / "pkg" / "cards.py").write_text('DEFAULT_REGIME = {"choppy_adx_below": 20.0, "min_share": 0.2}\n',
                                             encoding="utf-8")
        cards = td / "cards"
        cards.mkdir()
        old = {"content": {"track": "CONFIRM", "power_model": "returns", "power": {"alpha": 0.05}},
               "lock": {"sha256": "aaaa" * 16, "locked_utc": "2026-10-19T10:00:00Z"}, "required_times": 50}
        (cards / "aaaaaaaaaaaa.json").write_text(json.dumps(old), encoding="utf-8")
        parent = {"content": {"track": "EXPLORE", "cost_per_trade": 0.001}, "lock": {"sha256": "bbbb" * 16}}
        (cards / "bbbbbbbbbbbb.json").write_text(json.dumps(parent), encoding="utf-8")
        bad = {"track": "CONFIRM", "assets": ["GEMINI:BTCUSD"], "cost_per_trade": 0.012, "min_trades": 100,
               "parent": "bbbb" * 16, "signals": [{"signal": "Donchian Breakout Up"}],
               "power": {"times": 100, "assets": 1, "rho": 0.5, "gap_noise": [0.12, 0.08], "seed": 11},
               "regime": {"choppy_adx_below": 20.0, "min_share": 0.2}}
        (td / "bad.json").write_text(json.dumps({"content": bad, "required_times": 1901}), encoding="utf-8")
        (td / "bad.md").write_text(
            "## Fills\n- **Cost per side:** 0.012 (1.2%), Gemini's base-tier taker fee.\n"
            "## Look\n- A fired about 47 times a year.\n"
            "- The screener's `Donchian Breakout Up` fired about 296 times a year.\n"
            "- **Expected wait:** about 4 to 8 months from the lock.\n"
            "## Amendment\nThe expected wait is about 6.4 years, not 4 to 8 months.\n", encoding="utf-8")
        good = {"track": "CONFIRM", "assets": ["GEMINI:BTCUSD"], "cost_per_trade": 0.001, "min_trades": 100,
                "parent": "bbbb" * 16, "signals": [{"signal": "Donchian Breakout Up"}], "power_model": "returns",
                "power": {"effect": 0.005, "noise": 0.0232, "rho": 0.0, "assets": 1, "drift": 0.0, "alpha": 0.025,
                          "target": 0.8}}
        (td / "good.json").write_text(json.dumps({"content": good, "required_times": 171}), encoding="utf-8")
        (td / "good.md").write_text(
            "## Fills\n- **Cost per side:** 0.001 (0.10%), Binance spot's standard taker fee, as EXPLORE.\n"
            "  - Gemini is the price feed only; its fee (1.2% taker) is not used.\n"
            "## The size\n- **Model:** power_model returns. The inputs:\n  - `effect` 0.005: the edge;\n"
            "  - `noise` 0.0232: measured;\n  - `alpha` 0.025: 0.05/2.\n"
            "- **Expected wait:** about 7 months at about 296 firings a year. min_trades is 100.\n", encoding="utf-8")
        b = analyse(td / "bad.json", td / "bad.md", cards, [tests])
        g = analyse(td / "good.json", td / "good.md", cards, [tests])
        kinds = lambda r: [f["kind"] for f in r["findings"]]  # noqa: E731
        ok["bad: power copied from a test fixture is FIXTURE_COPY (rho, gap_noise, seed)"] = any(
            f["kind"] == "FIXTURE_COPY" and set(f["keys"]) == {"rho", "gap_noise", "seed"} for f in b["findings"])
        ok["bad: a regime equal to a production-code default is PRODUCTION_DEFAULT, not FIXTURE_COPY"] = any(
            f["kind"] == "PRODUCTION_DEFAULT" and f["group"] == "regime" for f in b["findings"]) and not any(
            f["kind"] == "FIXTURE_COPY" and f["group"] == "regime" for f in b["findings"])
        ok["amendment: '6.4 years' matches and the retracted 'not 4 to 8 months' is skipped"] = (
            [f["kind"] for f in b["findings"] if f["kind"].startswith("WAIT")] == ["WAIT_MISMATCH", "WAIT_MATCH"])
        ok["good: a measured returns-model power is not a fixture copy"] = "FIXTURE_COPY" not in kinds(g)
        ok["rate picks the chunk that names the signal (296, not 47)"] = b["rate_per_year"] == 296.0
        ok["bad: 1901/296 = 6.4 years vs '4 to 8 months' is WAIT_MISMATCH"] = (
            "WAIT_MISMATCH" in kinds(b) and abs(b["years"] - 1901 / 296) < 1e-9)
        ok["good: 171/296 = 6.9 months vs 'about 7 months' is WAIT_MATCH"] = (
            "WAIT_MATCH" in kinds(g) and "WAIT_MISMATCH" not in kinds(g))
        ok["pass bar 0.05 -> 0.025; the old card sized at 0.05 is UNDERSIZED_AFTER_LOCK"] = (
            g["pass_bar"]["threshold_before"] == 0.05 and g["pass_bar"]["threshold_after"] == 0.025
            and "UNDERSIZED_AFTER_LOCK" in kinds(g))
        ok["good: alpha 0.025 equals the new bar (no ALPHA_MISMATCH)"] = "ALPHA_MISMATCH" not in kinds(g)
        cb = [f for f in b["findings"] if f.get("field") == "cost_per_trade"]
        ok["bad: Gemini fee on a Gemini-fed card is COST_FROM_FEED_VENUE + differs from parent"] = bool(
            cb and cb[0]["kind"] == "COST_FROM_FEED_VENUE" and "DIFFERS" in cb[0].get("parent", ""))
        cg = [f for f in g["findings"] if f.get("field") == "cost_per_trade"]
        ok["good: Binance cost is COST_REFERENCE, Gemini's 1.2% is FEED_FEE_NOT_USED"] = bool(
            cg and cg[0]["kind"] == "COST_REFERENCE" and "FEED_FEE_NOT_USED" in kinds(g))
        ok["bad: power.times/rho/gap_noise are UNSTATED in the prereg"] = sum(
            1 for f in b["findings"] if f["kind"] == "UNSTATED" and f["why"].startswith(("power.times", "power.rho",
                                                                                         "power.gap_noise"))) == 3
        ok["good: power.effect/noise/alpha are stated"] = not any(
            f["kind"] == "UNSTATED" and f["why"].startswith(("power.effect", "power.noise", "power.alpha"))
            for f in g["findings"])
        ok["verdicts: bad BLOCK, good not BLOCK"] = b["verdict"] == "BLOCK" and g["verdict"] != "BLOCK"
        fires = td / "fires.txt"
        fires.write_text("\n".join(f"2026-0{m}-01T00:00:00" for m in range(1, 8)), encoding="utf-8")
        r, _ = rate_from_fires(fires)
        ok["--fires measures a rate from timestamps (7 fires over 6 months ~ 12/yr)"] = r is not None and 11 < r < 13
        ok["has_value: 0.001 is found as 0.10% but 0.5 is not found inside 0.5%"] = (
            has_value("cost 0.10% per side", 0.001) and not has_value("a 0.5% move", 0.5))
    n = sum(ok.values())
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    print(f"SELFTEST {n}/{len(ok)} PASS")
    return 0 if n == len(ok) else 1


def main(argv: list[str]) -> int:
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 2
    if argv[0] == "--selftest":
        return _selftest()
    opts, pos, multi = {}, [], {"--tests": []}
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--json":
            opts[a] = True
        elif a in ("--tests",):
            multi[a].append(Path(argv[i + 1]))
            i += 1
        elif a.startswith("--"):
            opts[a] = argv[i + 1]
            i += 1
        else:
            pos.append(a)
        i += 1
    res = analyse(Path(pos[0]), Path(opts["--prereg"]) if "--prereg" in opts else None,
                  Path(opts["--cards-dir"]) if "--cards-dir" in opts else None, multi["--tests"],
                  float(opts["--rate-per-year"]) if "--rate-per-year" in opts else None,
                  Path(opts["--fires"]) if "--fires" in opts else None,
                  int(opts["--required"]) if "--required" in opts else None,
                  Path(opts["--harness"]) if "--harness" in opts else None,
                  opts.get("--feed-venue"), opts.get("--exec-venue"))
    print(json.dumps(res, indent=1, default=str) if opts.get("--json") else render(res))
    return 1 if res["verdict"] == "BLOCK" else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
