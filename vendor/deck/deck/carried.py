"""carried: Deck's direct effect on a session, in tokens re-read, from deck/effects.py's exact ledger.

Each change Deck made to the context (characters added or cut, with the tool call it rode on) is joined to the
session's turns from its transcript or `claude -p --output-format stream-json` log: a change that entered after
turn k is re-read by every later turn. Characters become tokens by the ratio the session's own logged usage gives
(deck/rent.py calibration: the known value corrects the crude / 4). Bench use: bench/tri/attach_direct.py; deck tri
then shows how much of a measured gap Deck's own text explains and how much is a change in behavior.
"""
import json


def records(path_: str) -> list:
    """Transcript or stream-json lines as dicts (bad lines skipped)."""
    out = []
    try:
        with open(path_, encoding="utf-8", errors="replace") as f:
            for ln in f:
                try:
                    r = json.loads(ln)
                except ValueError:
                    continue
                if isinstance(r, dict):
                    out.append(r)
    except OSError:
        return []
    return out


def direct(effects: list, recs: list, cpt: float = 0.0) -> dict:
    """Deck's direct cost in tokens re-read: each change times the turns that carried it.

    effects: rows() of one session. recs: that session's transcript or stream records. A change that rode on tool
    call X entered after the turn that called X; one with no tool (start, prompt, a stop reason) is placed after the
    change before it in the ledger, or before turn 1 when none is. cpt: characters per token; 0 = fitted from the
    session's own logged usage (rent.calibration), else 4."""
    from deck.lace import census
    turns = [t for t in census.turns_of(recs) if t["usage"]]
    n = len(turns)
    at = {c["id"]: i for i, t in enumerate(turns) for c in t["calls"] if c["id"]}
    how = "given"
    if not cpt:  # direct_file() fits the ratio from the file's own turn gaps; records alone fall back to / 4
        cpt, how = 4.0, "characters / 4"
    pos, add_t, cut_t, add_c, cut_c, unplaced = -1, 0.0, 0.0, 0, 0, 0
    for r in effects:
        if r.get("tool"):
            if r["tool"] in at:
                pos = at[r["tool"]]
            else:
                unplaced += 1
                continue
        carried = n - (pos + 1)  # turns after the one it entered behind
        add_c += int(r.get("add") or 0)
        cut_c += int(r.get("cut") or 0)
        add_t += int(r.get("add") or 0) / cpt * carried
        cut_t += int(r.get("cut") or 0) / cpt * carried
    return {"turns": n, "rows": len(effects), "unplaced": unplaced, "chars_added": add_c, "chars_cut": cut_c,
            "chars_per_token": round(cpt, 3), "ratio_from": how, "tokens_added": round(add_t),
            "tokens_cut": round(cut_t), "net": round(add_t - cut_t)}


def direct_file(effects: list, transcript: str, cpt: float = 0.0) -> dict:
    """direct() for a transcript or stream file; the ratio fitted on the file's own turn gaps when it has enough."""
    from deck.see import rent
    how = ""
    if not cpt:
        c = rent.calibration(rent.sources(transcript).get("steps") or [])
        if c.get("chars_per_token"):
            cpt, how = c["chars_per_token"], f"fitted on {c['used']} turn gaps of this session's logged usage"
    d = direct(effects, records(transcript), cpt)
    if how:
        d["ratio_from"] = how
    return d


def text(d: dict) -> str:
    return (f"Deck's direct effect over {d['turns']} turns ({d['rows']} changes"
            + (f", {d['unplaced']} not matched to a turn" if d["unplaced"] else "") + "): "
            f"added {d['chars_added']:,} characters, cut {d['chars_cut']:,}; re-read as tokens: +{d['tokens_added']:,} "
            f"-{d['tokens_cut']:,} = net {d['net']:+,} ({d['chars_per_token']} characters per token, {d['ratio_from']})")
