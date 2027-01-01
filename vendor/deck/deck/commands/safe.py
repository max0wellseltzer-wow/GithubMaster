"""deck safe: is it safe to close everything and shut down? what to wait for; saves a checkpoint

Read-only: names running strings, held run locks, Claude sessions mid-turn, git at work, files being written.
--wait checks every few seconds until safe; --no-link skips asking the live link about sessions."""

USAGE = "[--wait] [--no-link]"
JOB = "fix"
TOOL = None
EXAMPLES: list = []
COVERED_BY = ('tests/test_safe.py',)


def run(a, as_json):
    from deck.fix import safe
    return safe.main(a, as_json)
