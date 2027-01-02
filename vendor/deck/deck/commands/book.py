"""deck book: the brace book: preregister a head-to-head, count every try, let the gate judge, bury the dead.

  deck book                                   every claim, its status (worked out from the records) and tries
  deck book claim ID --what W --treat ARM --control ARM --metric M --better lower|higher --n N --falsifier TEXT
        --quality M:higher [--quality ...] [--bar X] [--guard M:lower]... [--fires NAME] [--null] [--source TEXT]
  deck book ingest ID RESULTS.jsonl --arm NAME=treat|control|twin ...   every row is a try, crashes and all
        (twin: the control arm again under another name; its runs set the A/A floor of the three-way check)
  deck book judge ID                          the gate's verdict, written to the chain
  deck book bury ID CAUSE --lesson TEXT --reopen-if TEXT   |  deck book revive ID REASON
  deck book graveyard | nulls | verify
Records: records/book.chain.jsonl (deck/brace/book.py says how it works).
"""
from deck.base import args
from deck.brace import book

USAGE = "[claim|ingest|judge|bury|revive|graveyard|nulls|verify] ..."
JOB = "pass"
EXAMPLES = [(["verify"], "chain")]


def run(a: list, as_json: bool) -> int:
    by = args.who()
    sub = a.pop(0) if a else ""
    try:
        if sub == "":
            print(book.lines())
        elif sub == "verify":
            ok, n, head, why = book.verify()
            print(f"chain {'OK' if ok else 'BROKEN'}: {n} records, head {head[:12]}" + (f" ({why})" if why else ""))
            return 0 if ok else 1
        elif sub == "claim":
            guards = args.flag(a, "--guard", many=True) or []
            quality = args.flag(a, "--quality", many=True) or []
            kw = {k: args.flag(a, "--" + k.replace("_", "-")) for k in ("what", "treat", "control", "metric",
                                                                       "better", "n", "falsifier", "bar", "fires",
                                                                       "source")}
            null = args.boolean(a, "--null")
            r = book.claim(a[0] if a else "", kw["what"], kw["treat"], kw["control"], kw["metric"], kw["better"],
                           int(kw["n"] or 0), kw["falsifier"], by, bar=float(kw["bar"] or 0), guards=guards,
                           fires=kw["fires"] or "", null=null, source=kw["source"] or "", quality=quality)
            print(f"preregistered {r['data']['id']} at line {r['n']} ({r['hash'][:12]}); commit the book before the "
                  "first run, so the commit time proves the order")
        elif sub == "ingest":
            arms = dict(x.split("=", 1) for x in (args.flag(a, "--arm", many=True) or []))
            got = book.ingest(a[0], a[1], arms, by)
            print(f"{len(got)} tries counted for {a[0]}")
        elif sub == "judge":
            v = book.judge(a[0], by)
            if as_json:
                args.out_json(v)
            else:
                print(f"{a[0]}: {v['verdict']} ({v['tries']} tries)")
                for c in v["checks"]:
                    print(f"  {'ok  ' if c['passed'] else 'NO  '} {c['check']}: {c['evidence']}")
        elif sub == "bury":
            book.bury(a[0], a[1], args.flag(a, "--lesson") or "", args.flag(a, "--reopen-if") or "", by)
            print(f"{a[0]} buried ({a[1]})")
        elif sub == "revive":
            book.revive(a[0], " ".join(a[1:]), by)
            print(f"{a[0]} reopened")
        elif sub == "graveyard":
            dead = [e for e in book.status().values() if e["status"] == "dead"]
            print("\n".join(f"{e['claim']['id']}: {e['grave']['cause']}: {e['grave']['lesson']} | reopen if "
                            f"{e['grave']['reopen_if']}" for e in dead) or "the graveyard is empty")
        elif sub == "nulls":
            n = book.nulls()
            print(f"{n['passed']} of {n['null_claims']} null claims passed; false-pass rate <= {n['bound95']} (95%)")
        else:
            print(__doc__)
            return 2
    except (ValueError, IndexError, OSError) as e:
        print(f"deck book {sub}: {e}")
        return 2
    return 0
