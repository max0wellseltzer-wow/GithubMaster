"""route.echo: prints one line when a subagent's report runs over the `at most N lines` its brief set.

    python -B kits/find/route/route.echo/install.py <repo>          copies route_echo.py and hookkit.py to .claude/hooks/, wires the hook
    python -B kits/find/route/route.echo/route_echo.py --selftest   the proof: must print OK and exit 0

Card 167. Bred from route.reader x subagent-preamble (crossover). Why: a subagent's reply is read whole by the session that sent it; a reply longer than its brief asked costs that session's context. Copies the script and kits/hookkit.py to .claude/hooks/ and wires
SubagentStop: . State lives in the git folder through hookkit load/save, never tracked. Cost every session: one hook run per subagent stop; 0 at start.
Measured: not measured.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "route_echo.py", {'SubagentStop': ''}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("route.echo installed")
