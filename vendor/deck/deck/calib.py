"""calib: characters per token for Deck's estimates, set from logged usage only when it beats characters / 4.

Deck's usage numbers (deck rent, deck memory eval, deck bank, deck effects) count characters; a token count is
characters / a ratio. The ratio stays 4 until `deck calib fit` shows, on this PC's own transcripts, that a ratio fitted
on the tokens the API logged predicts held-out turn gaps better (bench/calib/PREREG.md: the fit closer than /4 on more
than half the files AND a lower median miss). Only then is DECK_HOME/calib.json marked in use, with the evidence.
A fit that fails is kept too, marked not in use, so the attempt is counted.
"""
import json
import os
import statistics
import time

DEFAULT = 4.0


def home() -> str:
    return os.environ.get("DECK_HOME") or os.path.join(os.path.expanduser("~"), ".deck")


def path() -> str:
    return os.path.join(home(), "calib.json")


def ratio() -> tuple:
    """(characters per token, where it comes from)."""
    try:
        with open(path(), encoding="utf-8") as f:
            c = json.load(f)
        if c.get("use") and float(c.get("chars_per_token") or 0) > 0:
            return float(c["chars_per_token"]), (f"fitted on {c['files']} transcripts' logged tokens "
                                                 f"(beat / 4 on {c['wins']} of them)")
    except (OSError, ValueError, TypeError, AttributeError, KeyError):
        pass
    return DEFAULT, "characters / 4 (no fit has passed: deck calib fit)"


def tokens(chars: float) -> int:
    return int(chars / ratio()[0])


def judge(results: list) -> dict:
    """The preregistered bar on per-file rent.calibration() results."""
    ok = [r for r in results if r.get("chars_per_token")]
    out = {"transcripts": len(results), "files": len(ok)}
    if not ok:
        return dict(out, use=False, why="no transcript with 4 or more usable turn gaps")
    e4, ef = [r["err_div4"] for r in ok], [r["err_fitted"] for r in ok]
    wins = sum(1 for a, b in zip(e4, ef) if b < a)
    cpt = [r["chars_per_token"] for r in ok]
    use = wins * 2 > len(ok) and statistics.median(ef) < statistics.median(e4)
    return dict(out, wins=wins, chars_per_token=round(statistics.median(cpt), 3), low=min(cpt), high=max(cpt),
                miss_div4=round(statistics.median(e4), 4), miss_fitted=round(statistics.median(ef), 4),
                total_div4=round(statistics.median(r["total_div4"] for r in ok), 4),
                total_fitted=round(statistics.median(r["total_fitted"] for r in ok), 4), use=use,
                why="the fit beats characters / 4" if use else "the fit does not beat characters / 4")


def fit(paths=None, days: float = 30, write: bool = True) -> dict:
    from deck.see import rent
    from deck.lace import census
    files = census.find(paths, days)
    got = judge([rent.calibration(rent.sources(f).get("steps") or []) for f in files])
    got["at"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    got["days"] = days
    if write and got["files"]:
        os.makedirs(home(), exist_ok=True)
        with open(path(), "w", encoding="utf-8") as f:
            json.dump(got, f, indent=1)
    return got


def text(c: dict) -> str:
    if not c.get("files"):
        return f"calib: {c['transcripts']} transcripts, none with 4 or more usable turn gaps; ratio stays 4"
    return (f"calib: {c['files']} of {c['transcripts']} transcripts usable; characters per token median "
            f"{c['chars_per_token']} (range {c['low']} to {c['high']}); held-out miss per gap /4 {c['miss_div4'] * 100:.1f}% "
            f"vs fitted {c['miss_fitted'] * 100:.1f}%, fit closer on {c['wins']} of {c['files']}; summed growth read "
            f"x{c['total_div4']} by /4, x{c['total_fitted']} fitted (1 = exact). {c['why']}: "
            + ("Deck's estimates now use it." if c["use"] else "Deck keeps characters / 4."))
