I didn't run any repo-wide search, because I only had a file reader here, not Grep. So the "callers anywhere in the repo" part is **NOT CHECKED**. What I did check: who calls each function inside `cave.py` itself, and what `hooks.json` runs. That file has no classes; it defines 10 functions, one of them nested inside `selftest`.

## Who uses each function (from reading the file)

| Name | Defined | Used at | Used outside its own test? |
|---|---|---|---|
| `rules` | cave.py:63 | `answer` cave.py:113; `selftest` cave.py:141 | Yes, through `answer` |
| `store` | cave.py:69 | `load` cave.py:75; `set_mode` cave.py:91 | Yes |
| `load` | cave.py:73 | `mode` cave.py:85; `set_mode` cave.py:89 | Yes |
| `mode` | cave.py:82 | `status` cave.py:102; `answer` cave.py:113, 119, 124; `selftest` cave.py:154, 157, 158, 169 | Yes |
| `set_mode` | cave.py:88 | `answer` cave.py:117, 120 | Yes |
| `status` | cave.py:100 | `answer` cave.py:123 | Yes |
| `answer` | cave.py:107 | `main` cave.py:210; `ctx` cave.py:145 | Yes |
| `selftest` | cave.py:134 | `main` cave.py:202–203 (only with `--selftest`) | See below |
| `ctx` (inside `selftest`) | cave.py:144 | Only inside `selftest` (cave.py:147–174) | No. It is the test's own helper. |
| `main` | cave.py:201 | `if __name__ == "__main__"` cave.py:219–220 | Yes, run by the hooks below |

`hooks.json` runs `cave.py` with `--start` (hooks.json:9), `--prompt` (hooks.json:20) and `--sub` (hooks.json:31). All three go through `main` into `answer`, which reaches `rules`, `mode`, `load`, `store`, `set_mode` and `status`.

## Functions with no user

- **`ctx`** (cave.py:144): used only by its own test, `selftest`, so it counts as unused. Search: I read cave.py:134–198 by hand; no repo-wide search was run.
- **`selftest`** (cave.py:134): only reached through `--selftest` (cave.py:202). None of the hooks in `hooks.json` pass `--selftest`. The file's docstring lists the command (cave.py:8), but that is documentation, not a caller. I couldn't check whether any script, CI job, settings file or `.md` command runs `cave.py --selftest`, so whether it's unused is **NOT CHECKED**.

Every other function has a use that goes back to a hook in `hooks.json`.

## Still to search
These searches are needed to finish the question and were not run:
- `cave.py`, `--selftest` and `cave` across the repo, including `.claude/settings*.json`, `*.md` commands, CI workflows and test files
- `import cave` / `from cave` and each function name: `rules`, `store`, `load`, `mode`, `set_mode`, `status`, `answer`, `selftest`, `main`, `ctx`
