"""deck config: every setting in one place: what it does, its default, its value now; Max changes them."""
from deck.commands._kit import *  # noqa: F401,F403

USAGE = "[KEY [VALUE|--reset]] [--json]"
JOB = "fix"
TOOL = None  # deck_config is written by hand in deck/interfaces/mcp.py
EXAMPLES = [([], "STARTS BY ITSELF"), (["drift_limit"], "drift_limit =")]


def run(a: list, as_json: bool) -> int:
    from deck.fix import settings
    if not a:
        _json(settings.table()) if as_json else p(settings.text())
        return 0
    key = a[0]
    if key not in settings.KNOBS:
        p(f"deck config: no setting {key}. deck config lists them")
        return 2
    if len(a) == 1:
        g, d, _, about = settings.KNOBS[key]
        p(f"{key} = {settings.show(settings.value(key))}  (default {settings.show(d)})\n  {about}")
        return 0
    if runner.is_agent():
        p(f"deck config: settings are the user's; a session reads them. Ask the user: deck config {key} {' '.join(a[1:])}")
        return 3
    p(settings.set_(key, None if a[1] == "--reset" else " ".join(a[1:])))
    return 0
