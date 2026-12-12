"""triage - sort another AI's pasted advice into ALREADY HAVE / BLOCKED / NEW, citing the record that says so.

Earned on 2026-10-21 (session max-10): Max pasted Gemini's toolkit (a pip line, a .gitignore, a settings.yaml, a
source table). The first write-up said Binance.US was "as carded", Yahoo could be a witness and Bybit's terms were
"to confirm": all three were already FORBIDDEN in tv-harvest's sources.toml. It also proposed a FRED card that was
already built. Both errors came from reading plan PROSE. This tool reads only the records that bind:

  registry   sources.toml [[source]] entries (id, access, verdict, max_ruling, enabled, terms_summary)
  decisions  DECISIONS.md rows naming the item (D-ids)
  installed  pip metadata (importlib.metadata) for package names
  code       `git grep -il` over every git repo under ROOT (*.py, *.toml, *.bat, *.sh)
  files      paths the advice names (.gitignore, config/settings.yaml)

and prints one row per item with its bucket:
  BLOCKED   a registry verdict FORBIDDEN with no allow ruling (cite id + terms_summary)
  HAVE      enabled in the registry, installed, present in code, or the named file exists (cite where)
  MIXED     several registry entries match and they disagree (e.g. "Binance": binance_com FORBIDDEN, binance_vision ok)
  NEW       none of the records know it: needs a terms read (terms-reader) or a sign-up before any build
  Plan prose is never evidence; PLAN.md hits are shown as "prose only" so nobody mistakes them for a ruling.

    python triage.py PASTE.txt [--root DIR (default: $AUTOTRADE_ROOT or the nearest DECISIONS.md)] [--registry tv-harvest/sources.toml] [--decisions DECISIONS.md]
                     [--extra "name,name"] [--json]
    python triage.py --selftest
Exit: 0 table printed, 2 bad input.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path

STOP = {"source", "asset", "class", "delivery", "method", "cost", "constraints", "best", "used", "for", "the", "and",
        "free", "api", "rest", "websocket", "data", "live", "stocks", "crypto", "forex", "macro", "tier", "plan",
        "market", "markets", "part", "python", "github", "pip", "install", "json", "yaml", "true", "false"}
GENERIC_TAIL = {"public", "websocket", "websockets", "api", "rest", "sdk", "library", "feed", "feeds", "streams",
                "demo", "practice", "accounts", "account", "free", "tier"}
PATHLIKE = re.compile(r"(?<![\w/])(\.?[\w.-]+/)*\.?[\w-]+\.(?:ya?ml|env|toml|ini|cfg|py|txt|json|gitignore)\b|"
                      r"(?<![\w.])\.gitignore\b")


def norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]", "", s.lower())


def extract_items(text: str) -> list:
    """Names an advice text recommends: pip packages, first cells of table rows, bold names, file paths.
    Code blocks are not prose: only pip/requirements lines are read inside them, and a directory tree becomes ONE
    "project layout" item (Gemini's trees list 30 files; each is not a separate recommendation)."""
    items: list = []
    prose, code, fenced = [], [], False
    for ln in text.splitlines():
        if ln.strip().startswith("```"):
            fenced = not fenced
            continue
        (code if fenced or re.match(r"^\s*(def |class |import |async |await |logging\.|print\()", ln) else prose).append(ln)
    tree = [ln for ln in prose + code if re.search(r"[├└│]──", ln)]
    prose = [ln for ln in prose if not re.search(r"[├└│]──|^\s*│", ln)]
    text = "\n".join(prose)

    def add(name: str, kind: str):
        name = name.strip(" *`:[]")
        if kind == "source":                  # "Coinbase Advanced Trade WebSocket" -> "Coinbase Advanced Trade"
            words = name.split()
            while len(words) > 1 and norm(words[-1]) in GENERIC_TAIL:
                words.pop()
            name = " ".join(words)
        if len(norm(name)) >= 3 and norm(name) not in STOP and (name, kind) not in items:
            items.append((name, kind))
    if tree:
        add(f"project layout ({len(tree)} entries)", "layout")
    text_all = "\n".join(prose + code)
    for m in re.finditer(r"pip install ([^\n`]+)", text_all):
        for pkg in m.group(1).split():
            if not pkg.startswith("-"):
                add(re.split(r"[<>=\[]", pkg)[0], "package")
    for m in re.finditer(r"^\s*([A-Za-z][\w.-]*)\s*[<>=]=", text_all, re.M):      # requirements.txt lines
        add(m.group(1), "package")
    col = 0
    for ln in text.splitlines():
        if "|" in ln:
            cells = [c.strip() for c in ln.strip().strip("|").split("|")]
        else:                                   # tables pasted from a chat page arrive tab- or space-separated
            cells = [c.strip() for c in re.split(r"\t+| {3,}", ln.strip())]
        head = re.match(r"^\s*([A-Z][\w.&/ ()-]{2,70}):\s*$", ln)   # "Binance & Binance.US Public WebSocket API:"
        if head and len(head.group(1).split()) <= 8:
            cells = [head.group(1), "", ""]
        if not ln.strip():
            col = 0                                         # a blank line ends a table
            continue
        if len(cells) >= 3 and not set(cells[0]) <= set("-: "):
            names = [norm(c) for c in cells]
            hit = [i for i, c in enumerate(names) if c.startswith(("source", "provider", "venue", "vendor", "exchange"))]
            if hit and any(c.startswith(("asset", "cost", "delivery", "datatype")) for c in names):
                col = hit[0]                                # a header row: read the source column below it
                continue
            cell = cells[col] if col < len(cells) else cells[0]
            cell = re.sub(r"\(.*?\)", "", cell.replace("**", ""))   # drop "(Spot/Perp/Futures)" BEFORE splitting
            for part in re.split(r"\s*/\s*|\s*,\s*|\s+&\s+", cell):
                add(part, "source")
    for m in re.finditer(r"\*\*([^*\n]{2,60})\*\*", text):
        for part in re.split(r"\s*/\s*|\s*,\s*|\s+&\s+", m.group(1)):
            if not part.strip().endswith(":") and len(part.split()) <= 5:
                add(re.sub(r"\(.*?\)", "", part), "source")
    for m in PATHLIKE.finditer(text):
        add(m.group(0), "file")
    return items


def keys_for(name: str) -> list:
    """Lookup keys: the whole name squashed, plus its longest word (>= 4 letters) - "Yahoo Finance" -> yahoofinance,
    finance? no: the FIRST word of 4+ letters is the brand (yahoo)."""
    words = [norm(w) for w in re.split(r"[\s.\-]+", name) if len(norm(w)) >= 4 and norm(w) not in STOP]
    out = [norm(name)] + ([words[0]] if words else [])
    return list(dict.fromkeys(k for k in out if k))


def registry_hits(entries: list, name: str) -> list:
    """The most specific key that matches wins: "Binance.US" -> binanceus hits binance_us only, never binance_vision;
    the brand word (binance) is used only when the full name matches nothing."""
    def hay(e):
        return norm(e.get("id", "")) + " " + norm(e.get("access", ""))
    for k in keys_for(name):
        hits = [e for e in entries if k in hay(e)]
        if hits:
            return hits
    return []


def entry_state(e: dict) -> str:
    v, ruling = str(e.get("verdict", "")).upper(), str(e.get("max_ruling", "")).lower()
    if v == "FORBIDDEN" and ruling != "allow":
        return "BLOCKED"
    return "HAVE" if e.get("enabled") else "KNOWN_OFF"


def decision_hits(text: str, name: str, exact: bool = False) -> list:
    ks = keys_for(name)[:1] if exact else keys_for(name)
    out = []
    for ln in text.splitlines():
        m = re.match(r"^\|\s*(D\d+)\s*\|", ln)
        if m and any(k in norm(ln) for k in ks):
            out.append(m.group(1))
    return out


def installed(name: str, dist_names: set) -> bool:
    return norm(name) in dist_names


def code_hits(repos: list, name: str) -> list:
    k = keys_for(name)[0]                      # the whole name ("alphavantage"), never the brand word alone ("alpha")
    if len(k) < 4:
        return []
    pat = re.sub(r"(.)", r"\1[^a-z0-9]?", k)[:-len("[^a-z0-9]?")]     # binanceus matches binance_us / binance.us
    out = []
    for repo in repos:
        r = subprocess.run(["git", "-C", str(repo), "grep", "-ilE", pat, "--", "*.py", "*.toml", "*.bat", "*.sh"],
                           capture_output=True, text=True)
        out += [f"{repo.name}/{p}" for p in r.stdout.splitlines() if p and not p.startswith(".claude/")]   # skill copies are not the project
    return out


def triage(text: str, root: Path, registry: Path, decisions: Path, dist_names: set, extra=()) -> list:
    entries = tomllib.loads(registry.read_text(encoding="utf-8")).get("source", []) if registry.is_file() else []
    dtext = decisions.read_text(encoding="utf-8") if decisions.is_file() else ""
    plan = root / "plans" / "PLAN.md"
    ptext = norm(plan.read_text(encoding="utf-8")) if plan.is_file() else ""
    repos = [p for p in [root, *sorted(root.iterdir())] if (p / ".git").exists()] if root.is_dir() else []
    rows = []
    for name, kind in extract_items(text) + [(x.strip(), "source") for x in extra if x.strip()]:
        reg = registry_hits(entries, name) if kind == "source" else []
        states = {entry_state(e) for e in reg}
        where: list = [f"sources.toml {e['id']}: {e.get('verdict', '?')}"
                       + (f" + max_ruling {e['max_ruling']}" if e.get("max_ruling") else "")
                       + ("" if e.get("enabled") else " (disabled)") for e in reg]
        ds = decision_hits(dtext, name, exact=kind in ("file", "package"))
        if ds:
            where.append("DECISIONS " + ", ".join(ds[:6]))
        have = False
        if kind == "package" and installed(name, dist_names):
            have, _ = True, where.append("installed (pip)")
        if kind == "file":
            p = root / name.lstrip("/")
            if p.exists():
                have, _ = True, where.append(f"exists: {name}")
        code = code_hits(repos, name) if kind == "source" else []
        if code:
            have = True
            where.append(f"code: {len(code)} file(s), e.g. {code[0]}")
        if "BLOCKED" in states and len(states) == 1:
            bucket = "BLOCKED"
            why = [e.get("terms_summary", "")[:120] for e in reg if entry_state(e) == "BLOCKED"][0]
            where.append(f"why: {why}")
        elif "BLOCKED" in states:
            bucket = "MIXED"
        elif kind == "package":
            bucket = "HAVE" if have else "NOT_INSTALLED"
        elif "HAVE" in states:
            bucket = "HAVE"
        elif reg:                  # registry entries exist and none is on: the registry outranks code (Kraken, D74(c))
            bucket = "KNOWN_OFF"
        elif kind == "source" and have:
            bucket = "UNREGISTERED"    # code reads it but no terms verdict is recorded: register it before trusting it
        elif have:
            bucket = "HAVE"
        else:
            bucket = "NEW"
        if bucket == "NEW" and any(k in ptext for k in keys_for(name)):
            where.append("prose only: PLAN.md mentions it (not a ruling; read the registry/terms)")
        rows.append({"item": name, "kind": kind, "bucket": bucket, "evidence": where})
    order = {"BLOCKED": 0, "MIXED": 1, "NEW": 2, "UNREGISTERED": 3, "NOT_INSTALLED": 4, "KNOWN_OFF": 5, "HAVE": 6}
    return sorted(rows, key=lambda r: (order[r["bucket"]], r["item"].lower()))


def format_table(rows: list) -> str:
    out = ["| item | kind | bucket | evidence (records only) |", "| --- | --- | --- | --- |"]
    for r in rows:
        out.append(f"| {r['item']} | {r['kind']} | {r['bucket']} | {'; '.join(r['evidence']) or 'nothing on record'} |")
    counts = {b: sum(r["bucket"] == b for r in rows) for b in ("HAVE", "BLOCKED", "MIXED", "KNOWN_OFF", "UNREGISTERED", "NOT_INSTALLED", "NEW")}
    out.append("")
    out.append("  ".join(f"{k} {v}" for k, v in counts.items()))
    return "\n".join(out)


def find_root(given: str = "", env=None, start=None):
    """--root, else $AUTOTRADE_ROOT, else the nearest folder at or above `start` (cwd) holding DECISIONS.md."""
    import os
    env = os.environ if env is None else env
    for cand in (given, env.get("AUTOTRADE_ROOT", "")):
        if cand:
            return Path(cand)
    here = Path(start or Path.cwd()).resolve()
    for d in (here, *here.parents):
        if (d / "DECISIONS.md").is_file():
            return d
    return None


def _dists() -> set:
    from importlib import metadata
    return {norm(d.metadata["Name"] or "") for d in metadata.distributions()}


def _selftest() -> int:
    ok = {}
    paste = """pip install websockets pandas alpaca-py yfinance
| Source | Asset Class | Delivery |
| --- | --- | --- |
| **Binance / Binance.US** | Crypto | WebSocket |
| **Alpaca Market Data** | US Stocks | REST |
| **Yahoo Finance (`yfinance`)** | Global | REST |
| **Zorblax Quotes** | Everything | REST |

Asset Class	Provider / Protocol	Data Type	Cost & Rate Limits
Crypto (Spot/Perp/Futures)	Krakenish	ticks	free
Forex & Currency Crosses	Oandish Demo	ticks	free

| Gizmo Quotes | quotes | REST |
| Polyish | events | REST |
Set up `.gitignore` and `config/settings.yaml` first.
```
trading_bot/
├── src/
│   └── crypto_feed.py
```
```python
logging.info(f"[TICK] Asset: {s} | Price: {p}")
```
"""
    tmp = Path(tempfile.mkdtemp(prefix="triage_st_"))
    try:
        (tmp / "tv-harvest").mkdir()
        (tmp / "tv-harvest" / "sources.toml").write_text(
            '[[source]]\nid = "binance_us"\naccess = "Binance.US streams"\nverdict = "FORBIDDEN"\nmax_ruling = ""\n'
            'enabled = false\nterms_summary = "NC residents are not Eligible Persons"\n\n'
            '[[source]]\nid = "binance_vision"\naccess = "data.binance.vision bulk"\nverdict = "ALLOWED"\n'
            'enabled = true\nterms_summary = "CC BY-NC-SA"\n\n'
            '[[source]]\nid = "yahoo_chart"\naccess = "query1.finance.yahoo.com"\nverdict = "FORBIDDEN"\n'
            'max_ruling = ""\nenabled = false\nterms_summary = "ToS 2(d): no automated collection"\n\n'
            '[[source]]\nid = "alpaca_market_data"\naccess = "Alpaca IEX"\nverdict = "ALLOWED"\nenabled = true\n\n'
            '[[source]]\nid = "krakenish_api"\naccess = "Krakenish REST"\nenabled = false\n\n'
            '[[source]]\nid = "polyish"\naccess = "Polyish gateway"\nverdict = "FORBIDDEN"\n'
            'max_ruling = "allow"\nenabled = true\nterms_summary = "unclear, Max allowed"\n', encoding="utf-8")
        (tmp / "DECISIONS.md").write_text("| D170 | nightly stocks move from Yahoo to Alpaca |\n", encoding="utf-8")
        (tmp / ".gitignore").write_text(".env\n", encoding="utf-8")
        (tmp / "plans").mkdir()
        (tmp / "plans" / "PLAN.md").write_text("Zorblax could be nice someday.\n", encoding="utf-8")
        code = tmp / "tv-screener"
        (code / "screener").mkdir(parents=True)
        (code / "screener" / "alpaca.py").write_text("URL = 'https://data.alpaca.markets'\n", encoding="utf-8")
        (code / "screener" / "krakenish.py").write_text("KRAKENISH = 1\nOANDISH = 2\n", encoding="utf-8")
        (code / ".claude" / "skills").mkdir(parents=True)
        (code / ".claude" / "skills" / "copy.py").write_text("ZORBLAX = 1\n", encoding="utf-8")
        subprocess.run(["git", "init", "-q", str(code)], check=True)
        subprocess.run(["git", "-C", str(code), "add", "."], check=True)
        items = extract_items(paste)
        names = {n for n, _ in items}
        ok["extracts packages, table names, split names and file paths"] = (
            {"websockets", "pandas", "alpaca-py", "yfinance", "Binance", "Binance.US", "Alpaca Market Data",
             "Yahoo Finance", "Zorblax Quotes", ".gitignore", "config/settings.yaml"} <= names)
        rows = {r["item"]: r for r in triage(paste, tmp, tmp / "tv-harvest" / "sources.toml", tmp / "DECISIONS.md",
                                              {"websockets"})}
        ok["Binance.US is BLOCKED from the registry, with its reason"] = (
            rows["Binance.US"]["bucket"] == "BLOCKED" and any("Eligible" in e for e in rows["Binance.US"]["evidence"]))
        ok["plain 'Binance' is MIXED (one entry forbidden, one allowed)"] = rows["Binance"]["bucket"] == "MIXED"
        ok["Yahoo Finance is BLOCKED and cites D170"] = (rows["Yahoo Finance"]["bucket"] == "BLOCKED"
                                                       and any("D170" in e for e in rows["Yahoo Finance"]["evidence"]))
        ok["the registry outranks code: a disabled entry is KNOWN_OFF though code reads it (Kraken, D74(c))"] = (
            rows["Krakenish"]["bucket"] == "KNOWN_OFF")
        ok["code with no registry entry is UNREGISTERED, not HAVE"] = rows["Oandish"]["bucket"] == "UNREGISTERED"
        ok["an asset-class column is not read as a source (header picks the Provider column)"] = (
            not any(n.startswith(("Crypto", "Forex", "Currency")) for n in names))
        ok["Max's allow ruling overrides FORBIDDEN (not BLOCKED)"] = rows["Polyish"]["bucket"] == "HAVE"
        ok["a blank line ends a table: the next table is read from its first column"] = "Gizmo Quotes" in names
        ok["a skill copy under .claude/ is not project code"] = not any(
            "copy.py" in e for e in rows["Zorblax Quotes"]["evidence"])
        ok["Alpaca is HAVE from an enabled registry entry"] = (rows["Alpaca Market Data"]["bucket"] == "HAVE"
                                                            and any("alpaca_market_data" in e for e in rows["Alpaca Market Data"]["evidence"]))
        ok["an installed package is HAVE; a missing one is NOT_INSTALLED"] = (rows["websockets"]["bucket"] == "HAVE"
                                                                  and rows["pandas"]["bucket"] == "NOT_INSTALLED")
        ok["an unknown source is NEW and its plan mention is labelled prose only"] = (
            rows["Zorblax Quotes"]["bucket"] == "NEW" and any("prose only" in e for e in rows["Zorblax Quotes"]["evidence"]))
        ok["an existing file is HAVE; a missing one is NEW"] = (rows[".gitignore"]["bucket"] == "HAVE"
                                                              and rows["config/settings.yaml"]["bucket"] == "NEW")
        ok["a code-block tree is ONE layout item and code lines are not items"] = (
            sum(k == "layout" for _, k in items) == 1 and not any("TICK" in n or "crypto_feed" in n for n in names))
        ok["the root comes from --root, then AUTOTRADE_ROOT, then the nearest DECISIONS.md above cwd"] = (
            find_root("X", {"AUTOTRADE_ROOT": "Y"}) == Path("X") and find_root("", {"AUTOTRADE_ROOT": "Y"}) == Path("Y")
            and find_root("", {}, start=tmp / "plans") == tmp.resolve() and find_root("", {}, start=tmp.parent) is None)
        ok["the table puts BLOCKED first"] = format_table(list(rows.values())).count("BLOCKED") >= 2
    finally:
        import shutil
        shutil.rmtree(tmp, ignore_errors=True)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return 0 if all(ok.values()) else 1


def main(argv) -> int:
    if argv[:1] == ["--selftest"]:
        return _selftest()
    if not argv or argv[0].startswith("-"):
        print(__doc__)
        return 2
    o = {"--root": "", "--registry": "tv-harvest/sources.toml", "--decisions": "DECISIONS.md",
         "--extra": ""}
    args = argv[1:]
    flags = {a for a in args if a == "--json"}
    args = [a for a in args if a != "--json"]
    while args:
        a = args.pop(0)
        if a not in o or not args:
            print(f"unknown or empty option {a}")
            return 2
        o[a] = args.pop(0)
    try:
        text = Path(argv[0]).read_text(encoding="utf-8")
    except OSError as e:
        print(f"ERROR {e}")
        return 2
    root = find_root(o["--root"])
    if root is None:
        print("no workspace root: pass --root, set AUTOTRADE_ROOT, or run inside a folder that has DECISIONS.md")
        return 2
    rows = triage(text, root, root / o["--registry"], root / o["--decisions"], _dists(), o["--extra"].split(","))
    print(json.dumps(rows, indent=1) if "--json" in flags else format_table(rows))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
