"""forecastGHM.py: record a guess before a bench run, score it against the rows later. No session, no tokens.

    python -B workshop/bench/forecastGHM.py bet WHO ARM SHEET P_RIGHT COST_USD [--model M] [--runs N]
                       WHO is the predictor (a session id, a person, a model); P_RIGHT 0-1 is the chance ONE run is RIGHT;
                       COST_USD is the guessed mean cost of a run; SHEET is a word of the exam's sheet name
    python -B workshop/bench/forecastGHM.py score          every bet that has N runs after it, graded; then per predictor
    python -B workshop/bench/forecastGHM.py score --curve  per predictor, settled bets in order: Brier first half vs second
                       half against a "no change" predictor (the arm's RIGHT share on the sheet before the bet; 0.5 when
                       none); LEARNING needs 10 settled, a later half better than the first and skill above 0 (idea C3)
    python -B workshop/bench/forecastGHM.py bots [--dry]   the repo's own tools bet now on every open tournament plan
    python -B workshop/bench/forecastGHM.py --selftest

Reads: workshop/bench/usage.txt (armsGHM.load, armsGHM.whole_sessions), forecasts.txt. Writes: forecasts.txt, one JSON
line a bet (append only; never edit). Settled by the first N (default 3) whole sessions of that arm (and model, if given)
on a sheet holding SHEET whose `t` is after the bet's. Fewer than N: the bet is open and scores nothing.
Brier = mean of (P - outcome)^2 over those runs, outcome 1 for RIGHT, 0 else (0 is perfect; always saying 0.5 scores 0.25).
Cost error = guess / measured mean cost (1.00 is exact). Per predictor: bets settled, mean Brier, mean |log2 cost error|,
and a calibration line (mean P said vs share RIGHT) for P below 0.5 and from 0.5 up, which says over- or underconfidence.
soupGHM.calibrate grades the soup's cost-ratio guesses for a preset; this grades anyone's guess of RIGHT and cost for any arm.
It judges guessers, never arms; a few bets say little, and the field of runs is the bench's, not a random draw.
Per predictor it also prints the log score (mean -ln of the chance given to what happened, P held in [0.01, 0.99]):
Brier forgives a sure wrong bet more than the log score does, so the two can rank predictors differently.

`bots`: the bench's own tools as predictors (BOTS). For every `series:` line of every plan in tournaments/open/
(seriesGHM.tournament_series), each tool bets on each arm, now, before the runs: P_RIGHT and mean cost of one run.
  nextGHM   the mean of its Beta(1 + right, 1 + wrong) per question, over the questions it has rows for (what its
            price draws use); cost the measured mean per question; the note keeps its price per RIGHT and P(best)
  soupGHM   bare's RIGHT share and mean cost on the sheet, moved by the soup's guess for the arm's genes (RIGHT points,
            cost ratio against bare), priced on that sheet's rows only (every version)
  itemsGHM  the Rasch P(RIGHT) = sigmoid(ability - difficulty), mean over the sheet's questions, fitted on the exam's
            rows (every version pooled); cost the respondent's measured mean on that exam
A tool with nothing to go on for an arm (no rows of it, a preset that is gone) abstains and says why: an abstention
is not a bet and scores nothing. A bet is settled by the arm's first (series runs x questions) sessions after it, on
the sheet as it is now (its label holds its sha), so a sheet edited since is never graded with old rows. Run again,
a tool does not bet twice on one (sheet, model, arm) while that bet is open, nor once per plan when two plans run
the same arm on the same sheet: the first plan's bet stands for both, so no arm is counted twice in a tool's score. `score` then grades the tools'
calibration like anyone's. `--dry` prints the bets and writes nothing.
"""
import argparse
import json
import math
import statistics
import sys
import tempfile
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import armsGHM

BETS = Path(__file__).resolve().parent / "forecasts.txt"


def forecast_read(path: Path) -> list[dict]:
    if not Path(path).exists():
        return []
    out = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        try:
            out.append(json.loads(line))
        except ValueError:
            continue
    return out


def forecast_bet(path: Path, who: str, arm: str, sheet: str, p: float, cost: float, model: str = "", runs: int = 3,
                 now: str = "", note: dict | None = None) -> dict:
    if not 0.0 <= p <= 1.0:
        raise ValueError("P_RIGHT must be between 0 and 1")
    if cost <= 0 or runs < 1:
        raise ValueError("COST_USD must be above 0 and runs at least 1")
    bet = {"t": now or datetime.now().strftime("%Y-%m-%dT%H:%M:%S"), "who": who, "arm": arm, "sheet": sheet,
           "model": model, "p": p, "cost": cost, "runs": runs, **({"note": note} if note else {})}
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(bet) + "\n")
    return bet


def forecast_settle(bet: dict, sessions: list[dict]) -> dict | None:
    """The bet graded on its first `runs` sessions after it, or None while there are fewer."""
    mine = sorted((r for r in sessions if r.get("arm") == bet["arm"] and bet["sheet"] in str(r.get("sheet"))
                   and (not bet["model"] or r.get("model") == bet["model"]) and str(r.get("t")) > bet["t"]
                   and r.get("verdict") in ("RIGHT", "WRONG")), key=lambda r: str(r["t"]))[:bet["runs"]]
    if len(mine) < bet["runs"]:
        return None
    outs = [1.0 if r["verdict"] == "RIGHT" else 0.0 for r in mine]
    cost = statistics.fmean(armsGHM.cost(r) for r in mine)
    held = min(0.99, max(0.01, bet["p"]))
    return {"brier": statistics.fmean((bet["p"] - o) ** 2 for o in outs), "right": sum(outs) / len(outs),
            "log": statistics.fmean(-math.log(held if o else 1 - held) for o in outs),
            "cost_x": bet["cost"] / cost if cost > 0 else None}


def forecast_score(bets: list[dict], rows: list[dict]) -> list[str]:
    sessions = armsGHM.whole_sessions(rows)
    done, lines = {}, []
    for b in bets:
        s = forecast_settle(b, sessions)
        if s is None:
            lines.append(f"open     {b['who']:12} {b['arm']:14} {b['sheet']:14} P {b['p']:.2f} ${b['cost']:.3f}")
            continue
        done.setdefault(b["who"], []).append((b, s))
        lines.append(f"settled  {b['who']:12} {b['arm']:14} {b['sheet']:14} P {b['p']:.2f} right {s['right']:.2f} "
                     f"brier {s['brier']:.3f} cost x{s['cost_x'] or 0:.2f}")
    for who, got in sorted(done.items()):
        errs = [abs(math.log2(s["cost_x"])) for _, s in got if s["cost_x"]]
        low = [(b["p"], s["right"]) for b, s in got if b["p"] < 0.5]
        high = [(b["p"], s["right"]) for b, s in got if b["p"] >= 0.5]
        cal = "; ".join(f"{name} said {statistics.fmean(p for p, _ in g):.2f} got {statistics.fmean(r for _, r in g):.2f}"
                        for name, g in (("P<0.5", low), ("P>=0.5", high)) if g)
        lines.append(f"{who}: {len(got)} settled, brier {statistics.fmean(s['brier'] for _, s in got):.3f}, "
                     f"log {statistics.fmean(s['log'] for _, s in got):.3f}, "
                     f"cost off by x{2 ** statistics.fmean(errs) if errs else 0:.2f} (geometric); {cal}")
    return lines


def forecast_curve(bets: list[dict], rows: list[dict], need: int = 10) -> list[str]:
    """Predict-first as a learning curve (Keystone A3, idea C3). Each settled bet is set beside what "no change" would
    have said: the arm's RIGHT share on that sheet and model in the sessions before the bet (0.5 with none). Skill =
    1 - Brier / Brier(no change). LEARNING: at least `need` settled, the later half's Brier below the earlier half's,
    and skill above 0; otherwise NOT YET (too few) or NO BETTER (the claim fails)."""
    sessions = armsGHM.whole_sessions(rows)
    got: dict = {}
    for b in sorted(bets, key=lambda b: b["t"]):
        s = forecast_settle(b, sessions)
        if s is None:
            continue
        before = [r for r in sessions if r.get("arm") == b["arm"] and b["sheet"] in str(r.get("sheet"))
                  and (not b["model"] or r.get("model") == b["model"]) and str(r.get("t")) <= b["t"]
                  and r.get("verdict") in ("RIGHT", "WRONG")]
        p0 = statistics.fmean(1.0 if r["verdict"] == "RIGHT" else 0.0 for r in before) if before else 0.5
        right = s["right"]
        base = right * (1 - p0) ** 2 + (1 - right) * p0 ** 2      # Brier of p0 over outcomes with this RIGHT share
        got.setdefault(b["who"], []).append((s["brier"], base))
    lines = []
    for who, pts in sorted(got.items()):
        half = len(pts) // 2
        mine, base = statistics.fmean(b for b, _ in pts), statistics.fmean(z for _, z in pts)
        skill = 1 - mine / base if base > 0 else 0.0
        first = statistics.fmean(b for b, _ in pts[:half]) if half else mine
        later = statistics.fmean(b for b, _ in pts[half:])
        verdict = ("NOT YET" if len(pts) < need else
                   "LEARNING" if later < first and skill > 0 else "NO BETTER")
        lines.append(f"{who}: {len(pts)} settled, brier {mine:.3f} vs no-change {base:.3f} (skill {skill:+.2f}), "
                     f"first half {first:.3f} later half {later:.3f}: {verdict}")
    return lines or ["no settled bets: nothing to draw a curve from"]


# ---- bots: the bench's own tools bet on the open tournaments -----------------------------------------------------

PLANS = Path(__file__).resolve().parent / "tournaments" / "open"
GM = Path(__file__).resolve().parents[2]


def bots_plans(folder: Path = PLANS, root: Path = GM) -> list[dict]:
    """One entry per `series:` line of each open plan: {plan, path, label, exam, questions, model, arms, runs}; the
    label is the one benchGHM writes for the sheet as it is on disk now (file name and 12 hex of its sha256)."""
    import hashlib
    import tomllib
    import seriesGHM
    out = []
    for plan in sorted(Path(folder).glob("*.txt")):
        for series in seriesGHM.tournament_series(plan.read_text(encoding="utf-8")):
            sheet = root / series.sheet
            if not sheet.is_file():
                continue
            text = sheet.read_text(encoding="utf-8")
            qs = [str(q.get("id")) for q in tomllib.loads(text).get("q", [])]
            out.append({"plan": plan.name, "path": sheet, "exam": sheet.name, "questions": qs, "model": series.model,
                        "label": f"{sheet.name} {hashlib.sha256(text.encode()).hexdigest()[:12]}",
                        "arms": list(dict.fromkeys(series.arm)), "runs": series.runs})
    return out


def bot_rows(plan: dict, rows: list[dict], every: bool = False) -> list[dict]:
    """The plan's model's whole sessions graded RIGHT or WRONG on its sheet: as it is now, or (every) any version of it."""
    want = (lambda s: s.split()[0] == plan["exam"]) if every else (lambda s: s == plan["label"])
    return [r for r in armsGHM.whole_sessions(rows) if r.get("verdict") in ("RIGHT", "WRONG") and r.get("model") == plan["model"]
            and want(str(r.get("sheet"))) and r.get("stop") != "api_error"]


def bot_next(plan: dict, rows: list[dict]) -> dict:
    """nextGHM: per arm (P, cost, note) or a reason it abstains. Only rows of the sheet as it is now, as nextGHM reads."""
    import nextGHM
    mine = bot_rows(plan, rows)
    arms = nextGHM.arms_of(mine)
    judged = nextGHM.judge(plan["label"], plan["model"], mine) if len(arms) > 1 else {"arms": {}}
    out = {}
    for arm in plan["arms"]:
        cells = arms.get(arm, {}).get("cells")
        if not cells:
            out[arm] = "no rows of this arm on the sheet as it is now"
            continue
        p = statistics.fmean((1 + r) / (2 + r + w) for r, w, _ in cells.values())
        cost = statistics.fmean(statistics.fmean(c) for _, _, c in cells.values())
        seen = judged["arms"].get(arm)
        note = {"plan": plan["plan"], "p_best": round(seen["best"], 3), "price": round(seen["price"], 4)} if seen else {"plan": plan["plan"]}
        out[arm] = (p, cost, note)
    return out


SOUP_SEEN: dict = {}


def bot_soup(plan: dict, rows: list[dict], presets: dict | None = None, needs: dict | None = None) -> dict:
    """soupGHM: bare's RIGHT share and cost on the sheet (every version), moved by the soup's guess for the arm's genes."""
    import soupGHM
    mine = bot_rows(plan, rows, every=True)
    bare = [r for r in mine if r["arm"] == "bare"]
    if not bare:
        return {arm: "no bare rows on this sheet: the soup guesses against bare" for arm in plan["arms"]}
    if presets is None:            # every preset is read once a run, and each (exam, model) priced once: plans share sheets
        presets = SOUP_SEEN.setdefault("presets", soupGHM.all_presets())
    key = (plan["exam"], plan["model"], len(rows), id(presets))
    if key not in SOUP_SEEN:
        flat = [r for r in rows if r.get("model") == plan["model"] and str(r.get("sheet")).split()[0] == plan["exam"]]
        SOUP_SEEN[key] = soupGHM.Soup(soupGHM.price(flat, presets, draws=20), soupGHM.needs() if needs is None else needs)
    world = SOUP_SEEN[key]
    right = statistics.fmean(r["verdict"] == "RIGHT" for r in bare)
    cost = statistics.fmean(armsGHM.cost(r) for r in bare)
    out = {}
    for arm in plan["arms"]:
        genome = soupGHM.genome_of(arm, presets)
        if genome is None:
            out[arm] = "its preset is gone: the soup has no genes for it"
            continue
        saving, points = world.draws(genome)[0]
        out[arm] = (min(1.0, max(0.0, right + points)), cost * math.exp(-saving),
                    {"plan": plan["plan"], "cost_x": round(math.exp(-saving), 3), "right_pts": round(100 * points, 1),
                     "distance": world.distance(genome)})
    return out


def bot_items(plan: dict, rows: list[dict]) -> dict:
    """itemsGHM: the Rasch P(RIGHT) of (model, arm), mean over the sheet's questions, fitted on the exam (versions pooled)."""
    import itemsGHM
    exam = plan["exam"].removesuffix(".toml")
    data = [(item, who, y) for e, item, who, y in itemsGHM.item_rows(rows) if e == exam]
    if not data:
        return {arm: "no graded rows of this exam" for arm in plan["arms"]}
    theta, diff = itemsGHM.rasch_fit(data)
    items = [q for q in plan["questions"] if q in diff] or sorted(diff)
    costs = itemsGHM.item_costs(rows)
    out = {}
    for arm in plan["arms"]:
        who = f"{plan['model']}/{arm}"
        if who not in theta:
            out[arm] = "no runs of this arm on this exam: no ability to fit"
            continue
        spent = [c for (e, _), by in costs.items() if e == exam for c in by.get(who, [])]
        out[arm] = (statistics.fmean(itemsGHM.sigmoid(theta[who] - diff[q]) for q in items), statistics.fmean(spent),
                    {"plan": plan["plan"], "ability": round(theta[who], 2), "items": len(items)})
    return out


BOTS = {"nextGHM": bot_next, "soupGHM": bot_soup, "itemsGHM": bot_items}


def forecast_bots(path: Path, plans: list[dict], rows: list[dict], bots: dict = BOTS, write: bool = True,
                  now: str = "") -> list[str]:
    """Each bot's bet on each arm of each plan, written to `path` unless an open bet of it is there already."""
    sessions = armsGHM.whole_sessions(rows)
    held = {(b["who"], b["sheet"], b["model"], b["arm"])
            for b in forecast_read(path) if forecast_settle(b, sessions) is None}
    lines = []
    for plan in plans:
        lines.append(f"{plan['plan']}: {plan['label']} ({plan['model']}, {len(plan['questions'])} questions, "
                     f"{plan['runs']} runs an arm)")
        for who, bot in bots.items():
            try:
                said = bot(plan, rows)
            except Exception as error:  # a bot that breaks abstains; the others still bet
                said = {arm: f"failed: {type(error).__name__}: {error}" for arm in plan["arms"]}
            for arm in plan["arms"]:
                got = said.get(arm, "said nothing")
                if isinstance(got, str):
                    lines.append(f"  {who:9} {arm:24} abstains: {got}")
                    continue
                p, cost, note = got
                p = round(min(1.0, max(0.0, p)), 3)
                key = (who, plan["label"], plan["model"], arm)
                if key in held:
                    lines.append(f"  {who:9} {arm:24} P {p:.2f} ${cost:.3f}  (an open bet is there already: not again)")
                    continue
                held.add(key)
                if write:
                    forecast_bet(path, who, arm, plan["label"], p, round(max(cost, 1e-6), 4), plan["model"],
                                 plan["runs"] * max(1, len(plan["questions"])), now, note)
                extra = " ".join(f"{k} {v}" for k, v in note.items() if k != "plan")
                lines.append(f"  {who:9} {arm:24} P {p:.2f} ${cost:.3f}  {extra}")
    return lines


def bots_selftest() -> list[tuple[str, bool]]:
    """A planted plan, sheet and rows: each tool bets where it has rows, abstains where not, a second run adds nothing,
    a bet waits for runs x questions sessions after it, and a bot that raises abstains while the others bet."""
    def row(arm, q, ok, cost, t, model="haiku", sheet=None):
        return {"arm": arm, "model": model, "sheet": sheet, "q": q, "verdict": "RIGHT" if ok else "WRONG",
                "cost_list_usd": cost, "t": t}
    checks = []
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        (root / "open").mkdir()
        (root / "s").mkdir()
        (root / "s" / "x-exam.toml").write_text('[[q]]\nid = "a"\n\n[[q]]\nid = "b"\n', encoding="utf-8")
        (root / "open" / "2026-01-01_t.txt").write_text("# plan\nseries: --sheet s/x-exam.toml --model haiku --runs 2 "
                                                        "--arm bare --arm good --arm gone\n", encoding="utf-8")
        plans = bots_plans(root / "open", root)
        label = plans[0]["label"] if plans else "?"
        rows = [row(arm, q, ok, cost, f"2026-01-0{day}T00:00:0{i}", sheet=label)
                for day, (arm, ok, cost) in enumerate([("bare", False, 0.2), ("good", True, 0.1), ("bare", True, 0.2),
                                                       ("good", True, 0.1)], 1) for i, q in enumerate("ab")]
        presets = {"good": {"pieces": ["kit.one"]}}
        bots = {"nextGHM": bot_next, "soupGHM": lambda plan, rs: bot_soup(plan, rs, presets, {}), "itemsGHM": bot_items,
                "broken": lambda plan, rs: 1 / 0}
        bets = root / "f.txt"
        text = "\n".join(forecast_bots(bets, plans, rows, bots, now="2026-02-01T00:00:00"))
        made = forecast_read(bets)
        checks.append(("the plan is read: sheet label, model, arms, runs", len(plans) == 1 and plans[0]["arms"] == ["bare", "good", "gone"]
                       and plans[0]["questions"] == ["a", "b"] and label.startswith("x-exam.toml ")))
        checks.append(("three tools bet on the two arms with rows", sorted((b["who"], b["arm"]) for b in made)
                       == sorted((w, a) for w in ("nextGHM", "soupGHM", "itemsGHM") for a in ("bare", "good"))))
        nxt = {b["arm"]: b for b in made if b["who"] == "nextGHM"}
        checks.append(("nextGHM's P is its Beta mean: bare 1R 1W a question -> 0.5, good 2R -> 0.75",
                       nxt.get("bare", {}).get("p") == 0.5 and nxt.get("good", {}).get("p") == 0.75))
        checks.append(("nextGHM's note keeps P(best) and price", "p_best" in nxt.get("good", {}).get("note", {})))
        checks.append(("a bet settles on runs x questions sessions", bool(made) and all(b["runs"] == 4 for b in made)))
        itm = {b["arm"]: b["p"] for b in made if b["who"] == "itemsGHM"}
        checks.append(("itemsGHM: the arm RIGHT every time gets the higher Rasch P", itm.get("good", 0) > itm.get("bare", 1)))
        checks.append(("an arm with no rows is an abstention, said", "gone" in text and "abstains: no rows" in text
                       and not any(b["arm"] == "gone" for b in made)))
        checks.append(("a bot that raises abstains with its error", "broken" in text and "failed: ZeroDivisionError" in text))
        again = "\n".join(forecast_bots(bets, plans, rows, bots, now="2026-02-02T00:00:00"))
        checks.append(("run again, no second bet while one is open", len(forecast_read(bets)) == len(made)
                       and "not again" in again))
        later = rows + [row("good", q, True, 0.1, f"2026-03-0{i}T00:00:00", sheet=label) for i in (1, 2) for q in "ab"]
        graded = "\n".join(forecast_score(forecast_read(bets), later))
        checks.append(("score grades the tools: good settled, bare open", "nextGHM: 1 settled" in graded
                       and "open     nextGHM" in graded))
        dry = root / "dry.txt"
        forecast_bots(dry, plans, rows, bots, write=False)
        checks.append(("--dry writes nothing", not dry.exists()))
        (root / "open" / "2026-01-02_u.txt").write_text("series: --sheet s/x-exam.toml --model haiku --arm good\n", encoding="utf-8")
        twin = root / "twin.txt"
        forecast_bots(twin, bots_plans(root / "open", root), rows, {"nextGHM": bot_next}, now="2026-02-01T00:00:00")
        checks.append(("two plans with one arm on one sheet: one bet", [b["arm"] for b in forecast_read(twin)] == ["bare", "good"]))
    return checks


def selftest() -> int:
    def row(i, ok=True, cost=0.10, arm="a", t=None):
        return {"arm": arm, "model": "m", "sheet": "x-exam.toml 1", "q": f"q{i}", "verdict": "RIGHT" if ok else "WRONG",
                "cost_list_usd": cost, "t": t or f"2026-02-01T00:{i:02d}:00"}
    rows = [row(0, t="2025-12-31T00:00:00"), row(1, True), row(2, False), row(3, True), row(4, True)]
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "f.txt"
        forecast_bet(p, "sure", "a", "x-exam", 1.0, 0.20, now="2026-01-01T00:00:00")
        forecast_bet(p, "shy", "a", "x-exam", 0.5, 0.05, now="2026-01-01T00:00:00")
        forecast_bet(p, "late", "a", "x-exam", 0.9, 0.10, now="2026-03-01T00:00:00")
        forecast_bet(p, "other", "b", "x-exam", 0.9, 0.10, now="2026-01-01T00:00:00")
        try:
            forecast_bet(p, "bad", "a", "x", 1.5, 0.1)
            bad = False
        except ValueError:
            bad = True
        bets = forecast_read(p)
        text = "\n".join(forecast_score(bets, rows))
        sure = forecast_settle(bets[0], armsGHM.whole_sessions(rows))
        scored = [{**r, "verdict": "planted 4/4 derived 2/3"} for r in armsGHM.whole_sessions(rows)]
    ok = [("a score-string verdict is not graded (not counted WRONG)", forecast_settle(bets[0], scored) is None),
          ("bet refused out of range", bad and len(bets) == 4),
          ("the row before the bet does not count", sure["right"] == 2 / 3),
          ("brier of a sure bet = share wrong", abs(sure["brier"] - 1 / 3) < 1e-9),
          ("cost ratio is guess over measured", abs(sure["cost_x"] - 2.0) < 1e-9),
          ("a later bet and another arm stay open", text.count("open ") == 2),
          ("per predictor line", "sure: 1 settled, brier 0.333" in text and "shy: 1 settled, brier 0.250" in text),
          ("calibration says the P it said", "P>=0.5 said 1.00 got 0.67" in text),
          ("log score holds a sure bet at 0.99: one WRONG in three costs ln 100 / 3",
           abs(sure["log"] - (2 * -math.log(0.99) - math.log(0.01)) / 3) < 1e-9 and "log 1.542" in text)]
    # curve: 12 bets of one learner who gets better, one that always says 0.5 (no better than no change at 0.5)
    crows, cbets = [], []
    for i in range(12):
        t = f"2026-04-{i + 1:02d}T00:00:00"
        hit = i % 2 == 0                                   # a world whose history says nothing: RIGHT, WRONG, ...
        lean = 0.5 + (0.04 * i if hit else -0.04 * i)       # the learner leans further toward the truth each bet
        cbets += [{"t": t, "who": "learner", "arm": "c", "sheet": "x-exam", "model": "m", "p": lean, "cost": 0.1, "runs": 1},
                  {"t": t, "who": "flat", "arm": "c", "sheet": "x-exam", "model": "m", "p": 0.5, "cost": 0.1, "runs": 1}]
        crows.append({**row(i, hit, arm="c"), "q": f"c{i}", "t": f"2026-04-{i + 1:02d}T12:00:00"})
    curve = "\n".join(forecast_curve(cbets, crows))
    few = forecast_curve(cbets[:6], crows)
    ok += [("curve: a predictor that sharpens is LEARNING", "learner: 12 settled" in curve and "LEARNING" in curve.split("\n")[1]),
           ("curve: a flat 0.5 is NO BETTER than no change", "flat: 12 settled" in curve and "NO BETTER" in curve.split("\n")[0]),
           ("curve: under 10 settled is NOT YET", all("NOT YET" in x for x in few))]
    ok += bots_selftest()
    for name, good in ok:
        print(("ok   " if good else "FAIL ") + name)
    return 0 if all(g for _, g in ok) else 1


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description="forecast market over bench rows")
    ap.add_argument("cmd", nargs="?", choices=["bet", "score", "bots"])
    ap.add_argument("rest", nargs="*")
    ap.add_argument("--model", default="")
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--curve", action="store_true")
    ap.add_argument("--dry", action="store_true", help="with bots: print the bets, write nothing")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    if a.cmd == "bet" and len(a.rest) == 5:
        who, arm, sheet, p, cost = a.rest
        print(json.dumps(forecast_bet(BETS, who, arm, sheet, float(p), float(cost), a.model, a.runs)))
        return 0
    if a.cmd == "bots":
        print("\n".join(forecast_bots(BETS, bots_plans(), armsGHM.load(), write=not a.dry)))
        return 0
    if a.cmd == "score" and "--curve" in argv:
        print("\n".join(forecast_curve(forecast_read(BETS), armsGHM.load())))
        return 0
    if a.cmd == "score":
        print("\n".join(forecast_score(forecast_read(BETS), armsGHM.load()) or ["no bets yet"]))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
