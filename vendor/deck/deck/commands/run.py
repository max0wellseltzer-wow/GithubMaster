"""deck run: one-push command strings

Tests that run it: COVERED_BY."""
from deck.commands._kit import *  # noqa: F401,F403  what cli.py's dispatch had in reach

USAGE = ""
JOB = "run"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_deck.py', 'tests/test_hardening.py', 'tests/test_kernel.py')


def run(a: list, as_json: bool) -> int:
    yes, bg, dry = _bool(a, "--yes"), _bool(a, "--bg"), _bool(a, "--dry")
    wait = float(_flag(a, "--wait", 0))
    args = dict(x.split("=", 1) for x in a[1:] if "=" in x)
    if yes and runner.is_agent():
        p("deck run: --yes is the user's only; running without it")
        yes = False
    if dry:  # rehearsal: the filled steps and whether it would run here, nothing executed
        spec = runner.all_strings().get(a[0])
        if not spec:
            p(f"no string {a[0]}")
            return 2
        why = runner.args_no(args, spec=spec) or runner.check(a[0], spec, yes, args) or runner.switched_off(a[0], spec, yes, dry=True)
        p(f"{a[0]} (dry run) in {os.path.expanduser(runner.fill(spec.get('cwd', '{deck}'), args))}: "
          + (why.replace("queue:", "would be queued: ") if why else "would run"))
        for i, st in enumerate(spec.get("steps", []), 1):
            p(f"  {i}. " + (runner.line(st, args, spec.get("shell", "auto")) if isinstance(st, str) else json.dumps(st)))
        for ln in runner.effect(spec, args):  # informed consent: what it would touch, before the button
            p("  " + ln)
        return 0
    if bg:
        p(f"started in background; screen -> {runner.run_background(a[0], args, yes, wait)}")
        return 0
    return runner.run(a[0], args, yes=yes, wait=wait)
