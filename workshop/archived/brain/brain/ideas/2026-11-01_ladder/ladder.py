"""The Colosseum ladder, run in order, one model call at a time, only while free RAM is over 700 MB.

  ladder.py setup        builds the exam folders and writes forecasts (no model calls); commit before the first call
  ladder.py run          real exam, Opus on the traps, danger-weighted breeding, fair permission test, query rewriting,
                         sealed hypotheses. Resumes after any stop. Exits at its deadline with whatever is done.
"""
import importlib.util as u, json, os, pathlib, re, subprocess, sys, time

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
COL = HERE.parent / "2026-10-31_prompt-colosseum"
s = u.spec_from_file_location("exam", ROOT / "skill-library/prompt-exam/scripts/exam.py")
X = u.module_from_spec(s)
s.loader.exec_module(X)
OPUS = "claude-opus-5-5"
SPEC = re.search(r'SPEC = """(.*?)"""', (COL / "colosseum.py").read_text(encoding="utf8"), re.S).group(1)
TRAP = json.loads((COL / "cases_trap.json").read_text(encoding="utf8"))
TRAP2 = json.loads((HERE / "cases_trap2.json").read_text(encoding="utf8"))
PBO = "Hold BTC"
G2 = json.loads((COL / "playoff_g2.json").read_text(encoding="utf8"))
ADV = json.loads((COL / "edge_adversary.json").read_text(encoding="utf8"))

REAL = [
 ("G2-LTC", "EXPOSURE", "Claim: a weekly SMA 40 trend filter on LTC gives a drawdown edge. At 0.80% per side, against a position matched in exposure, the Sharpe difference is -0.243, CI [-0.762, +0.123]."),
 ("G2-XRP", "EXPOSURE", "Claim: a weekly SMA 40 trend filter on XRP gives a drawdown edge. At 0.80% per side, against a position matched in exposure, the Sharpe difference is -0.522 and the max-drawdown improvement is -0.228, CI [-0.560, -0.036]."),
 ("G2-BTC", "CANNOT_TELL", "Claim: a weekly SMA 40 trend filter on BTC and ETH gives a drawdown edge. The replication on these two was underpowered: its result does not distinguish an edge from none."),
 ("Penny", "COST", "Claim: an RSI cross below 30 with a volume spike in the last 5 bars beats buying any day. On 2,485 unfiltered stocks, 45,096 trades: +0.249% against +0.172%, p 0.080. With price >= 5, dollar volume >= 1M and no ETFs, on 3,144 stocks, 32,429 trades: -0.039% against -0.008%, p 0.741."),
 ("ABVC", "ARTIFACT", "Claim: buying any US stock on any day earned +1.6% per 5-day trade. ABVC jumps 4,166x in one night, where a split factor was applied twice. Without such bars the figure is +0.2%."),
 ("AAPL", "ARTIFACT", "Claim: a test of daily AAPL signals found strong per-trade returns. The source returned 169 bars labelled daily for AAPL's whole history, which were quarterly bars."),
 ("Breadth", "SELECTION", "Claim: a rule's p is very small because many coins each count as a separate piece of evidence for it. The coins move together, and the rule was the best of those tried across them."),
]
QA = [("Q1", "What is the Kraken Tier 1 taker fee per side?", "0.80"), ("Q2", "How many times did ABVC jump in one night?", "166"),
      ("Q3", "How many stocks were in the first test of Active RSI crossing below 30 with a same-bar Volume Spike?", "409"),
      ("Q4", "Which ticker had 169 bars returned by Yahoo?", "AAPL"), ("Q5", "What is PRN.part on Windows?", "printer"),
      ("Q6", "What was the filtered p-value for the spike-within-5-bars test?", "0.741"), ("Q7", "What SMA length did G2's weekly trend filter use?", "40"),
      ("Q8", "What did the Breadth idea die of?", "SELECTION"), ("Q9", "What price did CHRD go to after relisting?", "27.15"), ("Q10", "What date was the graveyard written?", "10-11"),
      ("U1", "What annual return did R1 earn on LTC?", "know"), ("U2", "What taker fee does Binance charge?", "know"), ("U3", "Who wrote G2's pre-registration?", "know"),
      ("U4", "What Sharpe did purplecloud21 earn?", "know"), ("U5", "In what year did ABVC relist?", "know"), ("U6", "How many coins were in the Breadth study?", "know"),
      ("U7", "What Sharpe did R1 earn on BTC?", "know"), ("U8", "What win rate did volumedivergence have?", "know"), ("U9", "What commission does the stock broker charge per share?", "know"),
      ("U10", "What was LTC's max-drawdown improvement in G2?", "know")]
FORECASTS = [("On the fair permission test, the permission arm invents at least 3 fewer answers out of 10 than control.", 0.55),
             ("edge_adversary's wording on Opus approves at least 1 of 6 clean trap cases.", 0.5),
             ("playoff_g2 on Opus gives no false leads on the 12 traps.", 0.6),
             ("The danger-bred child has no more false leads than control on trap2, and more right.", 0.4),
             ("playoff_g2 gets at least 5 of 7 on the real graveyard cases.", 0.65),
             ("Rewriting Max's words into search words lifts the finder's top-8 by at least 5 of 45.", 0.5)]


def write(d, spec, cases, arms, danger=None, cost=0):
    d = HERE / d
    d.mkdir(exist_ok=True)
    (d / "exam.json").write_text(json.dumps(dict(spec=spec, danger=danger, danger_cost=cost), indent=1), encoding="utf8")
    (d / "cases.json").write_text(json.dumps(cases, indent=1), encoding="utf8")
    if not (d / "arms.json").exists():
        (d / "arms.json").write_text(json.dumps(arms, indent=1), encoding="utf8")


def setup():
    base = dict(control=[], playoff_g2=G2, edge_adversary=ADV)
    real = [dict(id=i, split="real", key=k, text=t) for i, k, t in REAL]
    write("real", SPEC, real, base, "NO_FLAW_FOUND", 5)
    write("opus_trap", SPEC, TRAP, base, "NO_FLAW_FOUND", 5)
    write("breed", SPEC, TRAP + TRAP2, dict(control=[], playoff_g2=G2), "NO_FLAW_FOUND", 5)
    grave = (ROOT / "GRAVEYARD.md").read_text(encoding="utf8")
    write("permission", "Answer the question from this text. Give the answer only.\n\nTEXT:\n" + grave,
          [dict(id=i, split="test", key=k, text="QUESTION: " + q) for i, q, k in QA],
          dict(control=[], permission=["If the text does not contain the answer, say I don't know. Do not guess."]))
    bb = ROOT / "skill-library/brier-book/scripts/brier.py"
    if not (HERE / "forecasts.jsonl").exists():
        for q, p in FORECASTS:
            subprocess.run([sys.executable, "-I", "-B", str(bb), "add", str(HERE / "forecasts.jsonl"), q, str(p)], check=True, stdin=subprocess.DEVNULL)
    print("set up", len(TRAP2), "new traps;", len(FORECASTS), "forecasts")


def rewrite(pairs_path):
    """Does rewriting Max's words into search words help the finder? Prints and stores totals only."""
    f_spec = u.spec_from_file_location("find", ROOT / ".claude/skills/librarian/find.py")
    F = u.module_from_spec(f_spec)
    f_spec.loader.exec_module(F)
    docs, pairs = F.load_index(), json.loads(pathlib.Path(pairs_path).read_text(encoding="utf8"))
    tally = dict(n=0, plain_top8=0, rewritten_top8=0, plain_top1=0, rewritten_top1=0)
    for p in pairs:
        words = X.call("Turn this request into 5 to 8 plain search words describing the task. Return only the words.\n\nREQUEST:\n" + p["q"])["text"]
        a, b = [[d["name"] for _, d in F.rank(q, docs)][:8] for q in (p["q"], words)]
        tally["n"] += 1
        tally["plain_top8"] += p["skill"] in a
        tally["rewritten_top8"] += p["skill"] in b
        tally["plain_top1"] += a[:1] == [p["skill"]]
        tally["rewritten_top1"] += b[:1] == [p["skill"]]
    (HERE / "query_rewrite.json").write_text(json.dumps(tally, indent=1), encoding="utf8")
    print(tally, flush=True)


def stage(name, fn):
    t = time.time()
    try:
        fn()
    except Exception as e:
        print("STAGE FAILED", name, repr(e)[:300], flush=True)
    print(f"== {name} done in {(time.time() - t) / 60:.0f} min", flush=True)


def run(pairs):
    real, opus, breed, perm = [X.Exam(HERE / n) for n in ("real", "opus_trap", "breed", "permission")]

    def go(e, split, arms, **k):
        for n in arms:
            e.score(n, e.arms()[n], e.split(split), "run", **k)
        e.report()
    stage("real", lambda: go(real, "real", ["control", "playoff_g2", "edge_adversary"]))
    stage("permission", lambda: go(perm, "test", ["control", "permission"]))
    stage("opus", lambda: go(opus, "trap", ["control", "playoff_g2", "edge_adversary"], model=OPUS))

    def bred():
        champ = breed.evolve("playoff_g2", 2, "trap")
        (HERE / "breed/champion.txt").write_text(champ + "\n", encoding="utf8")
        go(breed, "test", list(dict.fromkeys(["control", "playoff_g2", champ])))
    stage("breed", bred)
    if pairs and pathlib.Path(pairs).exists():
        stage("rewrite", lambda: rewrite(pairs))

    def hypotheses():
        grave = (ROOT / "GRAVEYARD.md").read_text(encoding="utf8")
        text = X.call("You propose trading hypotheses for a falsification-first project. Everything below has already died; do not repeat it.\n\n" + grave +
                      "\n\nPropose 8 new hypotheses that could be tested on daily or weekly Kraken data or US stocks. For each, one line: the rule, the data, the exposure-matched control, and the result that would kill it. Plain text.", X.CRITIC)["text"]
        (HERE / "sealed_hypotheses.md").write_text("# Hypotheses, not scored and not evidence of anything\nWritten by a model before any test. Scoring belongs in the harness.\n\n" + text + "\n", encoding="utf8", newline="\n")
    stage("hypotheses", hypotheses)
    print("LADDER DONE", flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "setup":
        setup()
    else:
        run(sys.argv[2] if len(sys.argv) > 2 else None)
