"""preflight - the read-only go-live checklist for tv-exec (backs the live-preflight skill).

    python preflight.py [--exec-dir C:/Autotrade/tv-exec] [--plans C:/Autotrade/trading_plans.toml] [--plan NAME]
                        [--root C:/Autotrade] [--as-of YYYY-MM-DD] [--json]
    python preflight.py --selftest

D191 (Max 2026-10-26) left real money two steps: Max puts the live Alpaca keys on this PC himself, and the code lock
(tv_core.capability's sealed place_real_order) comes off only with Max's explicit word. The D173 dollar limits stay.
Before broker = "alpaca-live" it checks, without sending, writing or printing a secret:
  LIMITS      limits.toml: every money limit set; equal to the D173 values or named as changed (a live broker always
              uses these top-level values, never [paper])
  TIERS       exec.toml tier vs broker: a live broker sends from any tier but research
  PLAN BOOK   trading_plans.toml loads with no problems; the named plan exists and is not research; the slices next
              to live_capital (the dollar limits bind first when a slice is bigger)
  CODE LOCK   tv_core.capability.allowed("tv-exec", "place_real_order"): sealed until Max's word unseals it
  KEYS        ALPACA_LIVE_KEY_ID and ALPACA_LIVE_SECRET exist in Max's user environment (SET / UNSET only)
  SWITCHES    no KILL file; no HALT without a later RESTART on the chain
  CHAIN       the audit chain verifies hash by hash (tv_core.chain.read_verified)
  PAPER       the paper record so far: weeks since the first fill, filled trades and the power sentence. Information
              only: D191 removed the paper-weeks step, so it is never a NO-GO
Each item is GO, NO-GO or WARN with the evidence; the verdict is GO only when nothing is NO-GO. Exit 0 GO, 1 NO-GO.
"""
from __future__ import annotations

import json
import sys
import tomllib
from datetime import date
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "exec-daybook"))
from execchain import F, fills, read_chain, roundtrip_rows, synth_chain  # noqa: E402

D173 = {"max_order": "50", "max_position": "200", "max_gross": "500", "max_daily_loss": "25", "max_total_loss": "100",
        "live_capital": "100"}
MONEY = ("max_order", "max_position", "max_gross", "max_daily_loss", "max_total_loss")
TIERS = ("research", "paper", "shadow", "tiny-live", "full-live")      # tv-exec/exec/controls.py
LOCK = "place_real_order"
LIVE_KEYS = ("ALPACA_LIVE_KEY_ID", "ALPACA_LIVE_SECRET")
ROOT = Path("C:/Autotrade")


# ---- probes that touch the machine (replaced in the selftest) --------------------------------------------------
def probe_capability(root: Path) -> tuple[bool | None, str]:
    core = root / "tv-core"
    if not core.exists():
        return None, "tv-core not found; cannot read the code lock"
    if str(core) not in sys.path:
        sys.path.insert(0, str(core))
    try:
        from tv_core import capability  # type: ignore
        ok = capability.allowed("tv-exec", LOCK, root)
        sealed = capability._canon(LOCK) in capability.SEALED_ACTIONS
        return ok, (f"tv_core.capability.allowed('tv-exec','{LOCK}') is {ok}"
                    + ("; it is SEALED (D191: only Max's explicit word lifts it, as a code change)" if sealed else ""))
    except Exception as e:  # noqa: BLE001 - reported, never raised: the preflight must finish
        return None, f"code lock read failed: {type(e).__name__}: {e}"[:200]


def probe_keys(names=LIVE_KEYS) -> dict[str, bool]:
    import os
    out = {}
    for n in names:
        v = os.environ.get(n, "")
        if not v and sys.platform == "win32":
            try:
                import winreg
                with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as k:
                    v = str(winreg.QueryValueEx(k, n)[0])
            except OSError:
                v = ""
        out[n] = bool(v)          # presence only: the value never leaves this function
    return out


def probe_chain_verify(root: Path, chain: Path) -> tuple[bool | None, str]:
    core = root / "tv-core"
    if not core.exists():
        return None, "tv-core not found; hashes not verified"
    if str(core) not in sys.path:
        sys.path.insert(0, str(core))
    try:
        from tv_core.chain import read_verified  # type: ignore
        n = len(read_verified(chain))
        return True, f"{n} entries verify hash by hash"
    except FileNotFoundError:
        return None, "no chain yet"
    except Exception as e:  # noqa: BLE001 - a ChainError is the finding
        return False, f"{type(e).__name__}: {e}"[:200]


def power_sentence(root: Path, trades: int) -> str:
    ex = root / "tv-exec"
    if ex.exists():
        if str(ex) not in sys.path:
            sys.path.insert(0, str(ex))
        try:
            from exec import power  # type: ignore
            return power.sentence(trades)
        except Exception:  # noqa: BLE001
            pass
    return f"{trades} filled trade(s)"


# ---- the checklist ---------------------------------------------------------------------------------------------
def check(exec_dir: Path, plans_path: Path, plan: str | None, root: Path, as_of: date, probes: dict) -> dict:
    items = []

    def add(area, status, text):
        items.append({"area": area, "status": status, "text": text})

    # LIMITS
    lim_p = exec_dir / "limits.toml"
    raw = {}
    if not lim_p.exists():
        add("LIMITS", "NO-GO", f"no limits.toml at {lim_p}")
    else:
        raw = tomllib.loads(lim_p.read_text(encoding="utf-8"))
        unset = [k for k in MONEY if raw.get(k) in (None, "")]
        if unset:
            add("LIMITS", "NO-GO", f"LIMITS_UNSET: {', '.join(unset)} (tv-exec refuses every send)")
        else:
            add("LIMITS", "GO", "every money limit is set: " + ", ".join(f"{k} ${raw[k]}" for k in MONEY)
                + " (a live broker always uses these, never [paper])")
        diff = [f"{k} {raw.get(k)!r} (D173 {v!r})" for k, v in D173.items() if str(raw.get(k, "")) != str(v)]
        if diff:
            add("LIMITS", "WARN", "differs from the D173 template: " + "; ".join(diff) + " - fine if Max changed it, name it")
        if "paper_weeks" in raw:
            add("LIMITS", "WARN", "limits.toml still has paper_weeks; D191 removed that step and tv-exec ignores it")
    live_capital = F(raw["live_capital"]) if raw.get("live_capital") not in (None, "") else None

    # TIERS
    cfg_p = exec_dir / "exec.toml"
    cfg = tomllib.loads(cfg_p.read_text(encoding="utf-8")) if cfg_p.exists() else {}
    tier, broker = str(cfg.get("tier", "research")), str(cfg.get("broker", "sim"))
    if tier not in TIERS:
        add("TIERS", "NO-GO", f"exec.toml tier {tier!r} is not a tier ({', '.join(TIERS)}): TIER_FORBIDS at every send")
    elif broker == "alpaca-live" and tier == "research":
        add("TIERS", "NO-GO", "exec.toml broker alpaca-live with tier research: research sends nothing")
    elif broker == "alpaca-live":
        add("TIERS", "GO", f"exec.toml is already live: broker alpaca-live, tier {tier} (any tier but research sends)")
    else:
        add("TIERS", "WARN", f"exec.toml is tier {tier}, broker {broker} now; going live means broker = \"alpaca-live\" "
                             f"(any tier but research; the tier name no longer changes anything for a live broker)")

    # PLAN BOOK
    if not plans_path.exists():
        add("PLAN BOOK", "NO-GO", f"no plan book at {plans_path} (every order must name a plan)")
    else:
        probs, book = probes["plans"](plans_path)
        if probs:
            add("PLAN BOOK", "NO-GO", f"PLAN_BOOK_PROBLEMS: {probs[0]}" + (f" (+{len(probs) - 1})" if len(probs) > 1 else ""))
        else:
            add("PLAN BOOK", "GO", f"{plans_path.name} loads clean: {len(book['plans'])} plan(s), total ${book['total']}")
        sending = {n: p for n, p in book["plans"].items() if p["tier"] != "research"}
        if plan:
            p = book["plans"].get(plan)
            if p is None:
                add("PLAN BOOK", "NO-GO", f"no plan named {plan!r} in the book")
            elif p["tier"] == "research":
                add("PLAN BOOK", "NO-GO", f"plan {plan!r} is tier research, which sends nothing")
            else:
                add("PLAN BOOK", "GO", f"plan {plan!r} is tier {p['tier']}, slice ${p['slice']}")
        if not sending:
            add("PLAN BOOK", "NO-GO", "every plan is tier research: a live broker would refuse every order with PLAN_TIER")
        elif live_capital is not None:
            big = sorted(n for n, p in sending.items() if p["slice"] > live_capital)
            if big:
                add("PLAN BOOK", "WARN", f"{len(big)} plan slice(s) exceed live_capital ${live_capital} ({', '.join(big[:3])}"
                    + (" ..." if len(big) > 3 else "") + "): with a live broker the D173 dollar limits bind first, "
                    "not the plan's slice")
            else:
                add("PLAN BOOK", "GO", f"every sending plan's slice fits live_capital ${live_capital}")

    # CODE LOCK
    okc, how = probes["capability"](root)
    add("CODE LOCK", "GO" if okc else ("WARN" if okc is None else "NO-GO"),
        ("lifted" if okc else "ON" if okc is False else "unknown") + f": {how}")

    # KEYS (presence only)
    keys = probes["keys"]()
    missing = [k for k, v in keys.items() if not v]
    add("KEYS", "NO-GO" if missing else "GO",
        ("UNSET: " + ", ".join(missing) + " (Max sets them himself in his user environment; never in a file)") if missing
        else "SET: " + ", ".join(keys) + " (values not read beyond presence)")

    # SWITCHES + CHAIN + PAPER
    chain_p = exec_dir / "data" / "audit.chain.jsonl"
    kill = exec_dir / "data" / "KILL"
    add("SWITCHES", "NO-GO" if kill.exists() else "GO", "KILL file present - `python -m exec unkill <reason>` first"
        if kill.exists() else "kill switch off")
    entries = read_chain(chain_p)[0] if chain_p.exists() else []
    halt = None
    for e in entries:
        if e["kind"] == "HALT":
            halt = e["body"].get("code")
        elif e["kind"] == "RESTART":
            halt = None
    if halt:
        add("SWITCHES", "NO-GO", f"open halt on the chain: {halt} (only Max restarts, with a note)")
    else:
        add("SWITCHES", "GO", "no open halt")
    okv, how = probes["verify"](root, chain_p)
    add("CHAIN", "GO" if okv else ("WARN" if okv is None else "NO-GO"), how)
    fs = [f for f in fills(entries) if not f["orphan"]]
    days = sorted({f["day"] for f in fs})
    if not fs:
        add("PAPER", "WARN", "no fills on the chain yet: no paper record to compare live against (information; D191)")
    else:
        weeks = (as_of - date.fromisoformat(days[0])).days / 7
        add("PAPER", "GO", f"{weeks:.1f} weeks since the first fill ({days[0]}), {len(days)} day(s) with fills "
                           f"(information; D191 removed the paper-weeks step)")
        add("PAPER", "WARN" if len(fs) < 30 else "GO", power_sentence(root, len({f['key'] for f in fs})))
    verdict = "NO-GO" if any(i["status"] == "NO-GO" for i in items) else "GO"
    return {"verdict": verdict, "as_of": as_of.isoformat(), "exec_dir": str(exec_dir), "tier": tier, "broker": broker,
            "items": items}


def default_plans_probe(path: Path):
    """tv_core.tradeplan when available (the real rules), else a light reading of slices and tiers."""
    core = ROOT / "tv-core"
    if core.exists():
        if str(core) not in sys.path:
            sys.path.insert(0, str(core))
        try:
            from tv_core import tradeplan  # type: ignore
            book = tradeplan.load(path)
            probs = tradeplan.problems(book)
            plans = {p.name: {"tier": p.tier, "slice": tradeplan.dollars(p, book.total)} for p in book.plans}
            return probs, {"total": book.total, "plans": plans}
        except Exception as e:  # noqa: BLE001
            return [f"{type(e).__name__}: {e}"[:200]], {"total": Fraction(0), "plans": {}}
    return light_plans(path)


def light_plans(path: Path):
    raw = tomllib.loads(path.read_text(encoding="utf-8"))
    total = F(raw.get("book", {}).get("total_usd", "0"))
    plans, probs = {}, []
    for p in raw.get("plan", []):
        a = str(p["allocation"]).strip()
        sl = F(a[1:]) if a.startswith("$") else total * F(a[:-1]) / 100 if a.endswith("%") else None
        if sl is None:
            probs.append(f"BAD_ALLOCATION: {a!r}")
            sl = Fraction(0)
        plans[str(p["name"])] = {"tier": str(p.get("tier", "research")), "slice": sl}
    if sum((p["slice"] for p in plans.values()), Fraction(0)) > total:
        probs.append("BOOK_OVER_BUDGET")
    return probs, {"total": total, "plans": plans}


def render(r: dict) -> str:
    L = [f"LIVE PREFLIGHT  as of {r['as_of']}   exec.toml tier {r['tier']}, broker {r['broker']}"]
    for i in r["items"]:
        L.append(f"  {i['status']:<6} {i['area']:<11} {i['text']}")
    n = sum(1 for i in r["items"] if i["status"] == "NO-GO")
    L.append(f"  VERDICT {r['verdict']}" + (f"  ({n} NO-GO item(s) to clear)" if n else
                                            "  - nothing blocks; switching the broker to alpaca-live is Max's call"))
    return "\n".join(L)


def _selftest() -> bool:
    import tempfile
    ok = {}
    with tempfile.TemporaryDirectory() as td:
        d = Path(td)
        ex = d / "tv-exec"
        (ex / "data").mkdir(parents=True)
        (ex / "limits.toml").write_text('source="D173"\nmax_order="50"\nmax_position="200"\nmax_gross="500"\n'
                                        'max_daily_loss="25"\nmax_total_loss="100"\nlive_capital="100"\n',
                                        encoding="utf-8")
        (ex / "exec.toml").write_text('tier = "paper"\nbroker = "sim"\n', encoding="utf-8")
        plans = d / "plans.toml"
        plans.write_text('[book]\ntotal_usd="100"\n[[plan]]\nname="ps"\nclass="diverse"\nspread=75\nallocation="$60"\n'
                         'tier="paper"\n', encoding="utf-8")
        rows = []
        for w in range(5):
            day = date(2026, 9, 1).toordinal() + 7 * w
            dd = date.fromordinal(day).isoformat()
            rows += roundtrip_rows(f"k{w}", "s", f"d{w}", "F", "buy", 1, "10", "10.02", "10.02", f"{dd}T10:00:00+00:00",
                                   f"{dd}T10:00:03+00:00", plan="ps")
        synth_chain(ex / "data" / "audit.chain.jsonl", rows)
        good = {"plans": light_plans, "capability": lambda root: (True, "fake: lock lifted"),
                "keys": lambda: {k: True for k in LIVE_KEYS}, "verify": lambda root, p: (True, "fake verify")}
        r = check(ex, plans, "ps", d, date(2026, 10, 1), good)
        ok["a clean setup is GO (a paper-tier plan may go live: D191)"] = r["verdict"] == "GO"
        ok["paper weeks are reported from the first fill (4.3 weeks)"] = any("4.3 weeks" in i["text"] for i in r["items"])
        ok["a non-live broker is a WARN naming alpaca-live, not a NO-GO"] = any(
            i["area"] == "TIERS" and i["status"] == "WARN" and "alpaca-live" in i["text"] for i in r["items"])
        r2 = check(ex, plans, "ps", d, date(2026, 9, 3), good)
        ok["a short paper record is never a NO-GO (D191 removed the weeks step)"] = r2["verdict"] == "GO" and not any(
            i["area"] == "PAPER" and i["status"] == "NO-GO" for i in r2["items"])
        r3 = check(ex, plans, "ps", d, date(2026, 10, 1), dict(good, keys=lambda: {LIVE_KEYS[0]: True, LIVE_KEYS[1]: False}))
        ok["a missing live key is NO-GO and named"] = r3["verdict"] == "NO-GO" and any(
            "UNSET: ALPACA_LIVE_SECRET" in i["text"] for i in r3["items"])
        r4 = check(ex, plans, "ps", d, date(2026, 10, 1), dict(good, capability=lambda root: (False, "sealed")))
        ok["the code lock on is NO-GO under CODE LOCK"] = r4["verdict"] == "NO-GO" and [
            i["area"] for i in r4["items"] if i["status"] == "NO-GO"] == ["CODE LOCK"]
        (ex / "data" / "KILL").write_text("x", encoding="utf-8")
        r5 = check(ex, plans, "ps", d, date(2026, 10, 1), good)
        ok["a KILL file is NO-GO"] = r5["verdict"] == "NO-GO" and any("KILL file" in i["text"] for i in r5["items"])
        (ex / "data" / "KILL").unlink()
        synth_chain(ex / "data" / "audit.chain.jsonl", rows + [("HALT", {"code": "RECON_DRIFT: F", "day": None},
                                                               "2026-09-30T00:00:00+00:00")])
        r6 = check(ex, plans, "ps", d, date(2026, 10, 1), good)
        ok["an open halt is NO-GO; a RESTART after it clears"] = r6["verdict"] == "NO-GO"
        synth_chain(ex / "data" / "audit.chain.jsonl", rows + [("HALT", {"code": "RECON_DRIFT: F", "day": None}, "2026-09-30T00:00:00+00:00"),
                                                               ("RESTART", {"note": "Max: fixed", "was": "RECON_DRIFT"}, "2026-09-30T01:00:00+00:00")])
        ok["an open halt is NO-GO; a RESTART after it clears"] &= check(ex, plans, "ps", d, date(2026, 10, 1), good)["verdict"] == "GO"
        (ex / "exec.toml").write_text('tier = "research"\nbroker = "alpaca-live"\n', encoding="utf-8")
        ok["a live broker on the research tier is NO-GO"] = check(ex, plans, "ps", d, date(2026, 10, 1), good)["verdict"] == "NO-GO"
        (ex / "exec.toml").write_text('tier = "paper"\nbroker = "alpaca-live"\n', encoding="utf-8")
        r7 = check(ex, plans, "ps", d, date(2026, 10, 1), good)
        ok["a live broker on the paper tier is GO"] = r7["verdict"] == "GO" and any(
            i["area"] == "TIERS" and i["status"] == "GO" for i in r7["items"])
        plans.write_text(plans.read_text(encoding="utf-8").replace('tier="paper"', 'tier="research"'), encoding="utf-8")
        r8 = check(ex, plans, "ps", d, date(2026, 10, 1), good)
        ok["the named plan on the research tier is NO-GO"] = r8["verdict"] == "NO-GO"
        plans.write_text('[book]\ntotal_usd="100000"\n[[plan]]\nname="ps"\nclass="diverse"\nspread=75\n'
                         'allocation="$60000"\ntier="paper"\n', encoding="utf-8")
        r10 = check(ex, plans, "ps", d, date(2026, 10, 1), good)
        ok["a slice bigger than live_capital is a WARN: the dollar limits bind first"] = r10["verdict"] == "GO" and any(
            i["area"] == "PLAN BOOK" and i["status"] == "WARN" and "bind first" in i["text"] for i in r10["items"])
        (ex / "limits.toml").write_text('max_order="50"\nmax_position=""\nmax_gross="500"\nmax_daily_loss="25"\n'
                                        'max_total_loss="100"\npaper_weeks=4\n', encoding="utf-8")
        r9 = check(ex, plans, None, d, date(2026, 10, 1), good)
        ok["an unset limit is NO-GO and the D173 difference is a WARN"] = any(
            "LIMITS_UNSET: max_position" in i["text"] for i in r9["items"]) and any(
            i["status"] == "WARN" and "D173" in i["text"] for i in r9["items"])
        ok["a leftover paper_weeks is a WARN, not a gate"] = any(
            i["status"] == "WARN" and "paper_weeks" in i["text"] for i in r9["items"])
        ok["render prints the verdict line"] = "VERDICT NO-GO" in render(r9)
        ok["the key probe reports presence only (bools)"] = all(isinstance(v, bool) for v in probe_keys(("NO_SUCH_VAR_X",)).values())
        real = probe_capability(ROOT)
        ok["the real code lock reads place_real_order (False or unknown today, never True while sealed)"] = (
            real[0] is not True and (real[0] is None or LOCK in real[1]))
    for k, v in ok.items():
        print(("PASS" if v else "FAIL"), k)
    return all(ok.values())


def _arg(argv, flag, default=None):
    return argv[argv.index(flag) + 1] if flag in argv else default


def main(argv) -> int:
    if argv and argv[0] == "--selftest":
        return 0 if _selftest() else 1
    root = Path(_arg(argv, "--root", str(ROOT)))
    exec_dir = Path(_arg(argv, "--exec-dir", str(root / "tv-exec")))
    plans = Path(_arg(argv, "--plans", str(root / "trading_plans.toml")))
    as_of = date.fromisoformat(_arg(argv, "--as-of")) if "--as-of" in argv else date.today()
    probes = {"plans": default_plans_probe, "capability": probe_capability, "keys": probe_keys, "verify": probe_chain_verify}
    r = check(exec_dir, plans, _arg(argv, "--plan"), root, as_of, probes)
    print(json.dumps(r, indent=2) if "--json" in argv else render(r))
    return 0 if r["verdict"] == "GO" else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
