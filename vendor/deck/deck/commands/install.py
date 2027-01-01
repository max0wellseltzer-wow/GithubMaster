"""deck install: every new Claude session in any folder gets Deck (user settings)

Moved unchanged from deck/base/cli.py's dispatch. Tests that run it: COVERED_BY."""
from deck.commands._kit import *  # noqa: F401,F403  what cli.py's dispatch had in reach

USAGE = ""
JOB = "more"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_save.py', 'tests/test_lace_core.py', 'tests/test_live.py', 'tests/test_panel.py')


def run(a: list, as_json: bool) -> int:
    folder = next((x for x in a if not x.startswith("-")), "")
    bad = [x for x in a if x.startswith("-") and x not in ("--everywhere", "--tools", "--user", "--lean", "--save", "--command-hooks", "--http-hooks")]
    if bad:
        p(f"deck install: unknown option {bad[0]}. Use: deck install [--everywhere | --tools] | deck install FOLDER [--lean] [--save]")
        return 2
    from deck.interfaces import boot
    boot.renew_launcher()
    if _bool(a, "--tools"):  # Deck as a tool only: the MCP server, no hooks, status line or skill
        if folder:
            p("deck install: --tools is for every session (user scope); it takes no FOLDER")
            return 2
        p(hooks.install_tools())
        return 0
    save = _bool(a, "--save")  # boolean() takes the flag out of a: read it once
    if save and not folder:
        p("deck install: --save needs a FOLDER (deck install FOLDER --save); it is never put in every session")
        return 2
    # a cloud container keeps no live link running between sessions (bench/coord E4: every http hook failed
    # open there), so cloud installs use command hooks, which run Deck and the lace in their own process
    cloud = runner.here() == "cloud" and not _bool(a, "--http-hooks")
    mode = "command" if _bool(a, "--command-hooks") or cloud else "http"
    p(hooks.install(folder, lean=_bool(a, "--lean"), mode=mode, save_mode=save) if folder else hooks.install_everywhere(mode))
    if runner.project_thread():  # the files are written (a nested `claude` here reads them), but this thread does not
        p("note: this is a Claude Code Projects cloud thread, which runs no settings-file hooks. For Deck's hooks in "
          "threads: " + runner.PLUGIN_ROUTE)
    return 0
