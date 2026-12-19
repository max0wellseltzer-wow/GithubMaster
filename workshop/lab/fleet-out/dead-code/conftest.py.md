I couldn't do the repo-wide search you asked for. I only have a file-reading tool here, with no Grep, so I ran no searches across the repo, hooks, settings or `.md` commands. Every repo-wide claim below is marked NOT CHECKED. What I could check is whether each name has a user inside `conftest.py` itself, and whether pytest calls it by name.

**Within `conftest.py`, every function and class has a user, so none is unused.**

| Name | Kind | User found | Repo-wide search |
|---|---|---|---|
| `pytest_collect_file` | pytest hook | pytest calls it by this name. It picks out `config/checks.txt` (`conftest.py:27`), which exists (`config/checks.txt:4-14`) | NOT CHECKED |
| `pytest_pycollect_makemodule` | pytest hook | pytest calls it by this name (`conftest.py:32`) | NOT CHECKED |
| `ScriptFile` | class | built at `conftest.py:40` | NOT CHECKED |
| `ScriptFile.collect` | method | replaces `pytest.File.collect`; pytest calls it | NOT CHECKED |
| `ChecksFile` | class | built at `conftest.py:28` | NOT CHECKED |
| `ChecksFile.collect` | method | replaces `pytest.File.collect`; pytest calls it | NOT CHECKED |
| `ScriptFailed` | exception class | raised at `conftest.py:69` and `conftest.py:72`; checked at `conftest.py:84` and `conftest.py:97` | NOT CHECKED |
| `_run` | function | called at `conftest.py:81` and `conftest.py:94` | NOT CHECKED |
| `CheckItem` | class | built at `conftest.py:53` | NOT CHECKED |
| `CheckItem.__init__`, `runtest`, `repr_failure`, `reportinfo` | methods | `__init__` takes the `cmd=` passed at `conftest.py:53`; the other three are `pytest.Item` methods that pytest calls | NOT CHECKED |
| `ScriptItem` | class | built at `conftest.py:45` | NOT CHECKED |
| `ScriptItem.runtest`, `repr_failure`, `reportinfo` | methods | `pytest.Item` methods that pytest calls | NOT CHECKED |

- **Tests:** I found no test of `conftest.py` and didn't search for one (NOT CHECKED). So the "used only by its own test" case doesn't come up from what I read.
- **Other module-level names:** `_PYTEST_STYLE`, `_TIMEOUT` and `ROOT` aren't functions or classes, but each is used: `conftest.py:38`, `conftest.py:65` and `conftest.py:69`, and `conftest.py:27`, `conftest.py:64` and `conftest.py:98`.
- **Config:** `pyproject.toml:48-52` refers to `conftest.py` only in a comment. It names no function or class from it.

To finish the task, someone with search access would need to grep for each of these names across `.githooks/`, `.claude/` settings and hooks, `*.md` commands and `*.py`: `pytest_collect_file`, `pytest_pycollect_makemodule`, `ScriptFile`, `ChecksFile`, `ScriptFailed`, `_run`, `CheckItem`, `ScriptItem`.
