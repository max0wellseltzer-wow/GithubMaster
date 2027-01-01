"""deck notify: toasts when a session is on hold, Claude waits for approval, a session is reborn, a task finishes."""
from deck.run import runner
from deck.base import store

USAGE = "on|off|test"
JOB = "fix"
EXAMPLES = [(["off"], "notify off"), (["on"], "notify ON")]


def run(a: list, as_json: bool) -> int:
    from deck.fix import notify
    cfg = store.config()
    if a and a[0] in ("on", "off"):
        if runner.is_agent():
            print("deck notify: the user's switch")
            return 2
        cfg["notify"] = a[0] == "on"
        store.save_config(cfg)
    if a and a[0] == "test":
        print("toast sent" if notify.send("Deck", "test: notifications work")
              else "no way to show a toast here (Windows, or notify-send on Linux)")
    else:
        print("notify ON: a toast when a session is on hold, waits for approval, is reborn, or a task finishes"
              if notify.enabled() else "notify off")
    return 0
