"""deck exp: pre-registered experiments; every try counted, a noise control as the bar, a budget as the stopping rule (new, try, run, show, list)"""
from deck.commands._kit import _bool, _flag, _json, p

USAGE = ("deck exp new NAME --metric M [--better higher|lower] [--predict V] [--budget N] [--plateau N] | "
         "deck exp try NAME VARIANT VALUE [--noise] [--resume WHY] | deck exp run NAME VARIANT [--noise] -- CMD... | "
         "deck exp show NAME | deck exp list")
JOB = "work"
TOOL = None
EXAMPLES = [(["list"], "")]
COVERED_BY = ("tests/test_fire_exp.py",)


def _show(name: str, as_json: bool) -> int:
    from deck.work import exp
    e, v = exp.load(name), None
    v = exp.verdict(e)
    if as_json:
        _json({"experiment": e, "verdict": v})
        return 0
    p(f"{name}: {v['word']}  ({v['tries']}/{v['budget']} tries, {v['variants']} variants; "
      f"{e['metric']}, {e['better']} is better)" + ("  STOPPED: budget spent" if v["stopped"] else "")
      + (f"  PAUSED: {v['flat']} tries in a row beat nothing (next try needs --resume WHY)" if v.get("paused") else ""))
    if v["champion"]:
        p(f"  champion   {v['champion']['variant']} = {v['champion']['value']:g}")
    if v["noise_bar"]:
        p(f"  noise bar  {v['noise_bar']['variant']} = {v['noise_bar']['value']:g}  (best of "
          f"{sum(r['noise'] for r in e['tries'])} noise tries)")
    if "predict_miss" in v:
        p(f"  predicted  {e['predict']:g}; champion is {v['predict_miss']:+g} from it")
    return 0


def run(a: list, as_json: bool) -> int:
    import subprocess
    from deck.work import exp
    if not a or a[0] == "list":
        for n in exp.names():
            v = exp.verdict(exp.load(n))
            p(f"{n:24} {v['word']:17} {v['tries']}/{v['budget']}")
        return 0
    cmd, rest = a[0], a[1:]
    try:
        if cmd == "new":
            pr = _flag(rest, "--predict", "")
            e = exp.new(rest[0], _flag(rest, "--metric", "value"), _flag(rest, "--better", "higher"),
                        float(pr) if pr else None, int(_flag(rest, "--budget", "20")), _flag(rest, "--why", ""),
                        int(_flag(rest, "--plateau", "5")))
            p(f"registered {e['name']}: {e['metric']}, {e['better']} is better, budget {e['budget']}"
              + (f", predicted {e['predict']:g}" if e["predict"] is not None else "")
              + ". Add at least one --noise try as the bar.")
            return 0
        if cmd == "try":
            exp.add(rest[0], rest[1], float(rest[2]), _bool(rest, "--noise"), resume=_flag(rest, "--resume", ""))
            return _show(rest[0], as_json)
        if cmd == "run":
            if "--" not in rest:
                p("usage: " + USAGE)
                return 2
            argv = rest[rest.index("--") + 1:]
            out = subprocess.run(argv, capture_output=True, text=True, encoding="utf-8", errors="replace")
            val = exp.last_number(out.stdout)
            if val is None:
                p(f"no number in the command's output (exit {out.returncode}); nothing recorded")
                return 1
            head = rest[:rest.index("--")]
            exp.add(rest[0], rest[1], val, _bool(head, "--noise"), " ".join(argv)[:200], _flag(head, "--resume", ""))
            return _show(rest[0], as_json)
        if cmd == "show":
            return _show(rest[0], as_json)
    except (KeyError, ValueError, IndexError) as e:
        p(f"deck exp: {e}")
        return 2
    p("usage: " + USAGE)
    return 2
