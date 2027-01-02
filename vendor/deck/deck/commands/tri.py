"""deck tri: one effect measured three ways (mean, rank, the A/A floor), and where they disagree (deck/tri.py).

  deck tri RESULTS.jsonl --treat ARM --control ARM [--null ARM] [--metric M]... [--better lower|higher] [--by KEY]
        each metric (default: tokens_in, cost_usd, turns) measured three ways; BETTER / WORSE / NOISE from each,
        a verdict when all three agree and the reason when they split. --null: the control's A/A twin (same arm
        under another name), whose runs set the A/A floor. --by: compare only runs with the same KEY (e.g. task).
        A metric NAME:higher sets its own direction (e.g. score:higher).
  deck tri RESULTS.jsonl --calibrate --control ARM --null ARM [--metric M]... [--trials N]
        on real A/A runs, how often each way (and all three) calls BETTER at a known effect of 0, 10, 20, 30%
  deck tri RESULTS.jsonl --plan --control ARM [--null ARM] [--metric M]... [--effect 0.2]... [--power 0.8]
        runs per arm the next round needs to see that effect, from the real runs' own spread
"""
import json

from deck.base import args
from deck import tri

USAGE = ("RESULTS.jsonl --treat ARM --control ARM [--null ARM] [--metric M[:higher]]... [--by KEY] "
         "[--calibrate | --plan [--effect X]... [--power P]]")
JOB = "pass"
EXAMPLES = [([], "deck tri RESULTS.jsonl")]  # (argv, text the output holds): tests/test_plugins.py runs each


def run(a: list, as_json: bool) -> int:
    treat, control, null = args.flag(a, "--treat", ""), args.flag(a, "--control", ""), args.flag(a, "--null", "")
    metrics = args.flag(a, "--metric", many=True) or ["tokens_in", "cost_usd", "turns"]
    better, by = args.flag(a, "--better", "lower"), args.flag(a, "--by", "")
    cal, trials = args.boolean(a, "--calibrate"), int(args.flag(a, "--trials", "200"))
    pl, power = args.boolean(a, "--plan"), float(args.flag(a, "--power", "0.8"))
    effects = [float(x) for x in args.flag(a, "--effect", many=True) or ["0.2"]]
    if not a or not control or not (treat or cal or pl) or (cal and not null):
        print("usage: deck tri " + USAGE)
        return 2
    try:
        rows = tri.load(a[0])
    except OSError as e:
        print(f"deck tri: {e}")
        return 2
    out = []
    for m in metrics:
        name, _, way = m.partition(":")
        way = way or better
        try:
            if pl:
                for eff in effects:
                    r = tri.plan(rows, control, null, name, way, eff, by=by, trials=trials, power=power)
                    out.append(r)
                    if not as_json:
                        print(tri.plan_text(r))
                continue
            r = (tri.calibrate(rows, control, null, name, way, by=by, trials=trials) if cal
                 else tri.three(rows, treat, control, name, way, null=null, by=by))
        except ValueError as e:
            print(f"deck tri: {e}")
            return 2
        out.append(r)
        if not as_json:
            print(tri.calib_text(r) if cal else tri.text(r))
    if as_json:
        print(json.dumps(out, indent=1, default=str))
    return 0
