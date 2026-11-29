---
name: cloud-port-audit
description: Find the Linux-only failures in tools written on a Windows PC before a cloud session hits them - Path.is_file on a long sentence raises File name too long, a git hook written without +x is ignored, a temp repo inherits the container's commit.gpgsign, python vs python3, CRLF shebangs, Windows drive paths and winreg/msvcrt with no platform guard. Use this whenever Max pushes tools the PC wrote to a cloud session, after skill-health fails on Linux, or before trusting a skill in a container. Pairs with windows-port-audit (the other direction), skill-health, skill-foundry.
---

# cloud-port-audit

Born 2026-10-20 through skill-foundry (5 gates passed). That day skill-health found 144 of 671 tools failing in a
cloud (Linux) session: 143 from ONE pattern, `Path(text).is_file()` on a subject sentence (Windows says False; Linux
raises `OSError: File name too long` past 255 bytes), plus a git hook never made executable, a temp repo inheriting
the container's `commit.gpgsign`, and paths that only mean something on the PC
(`receipts/2026-10-20_skill_library_check.md`). windows-port-audit catches the other direction only.

## The tool (ships with this skill)

```
python cloud_port_audit.py <root> [<root> ...]        # every .py under the roots; exit 1 on a HIGH finding
python cloud_port_audit.py <root> --all               # also the LOW kinds (python-vs-python3, drive-path literals)
python cloud_port_audit.py <root> --json
python cloud_port_audit.py --selftest                 # plants one file per trap plus a clean one; 9 checks
```

Kinds, HIGH: LONG_NAME_STAT (a stat call on text that may not be a path, in a function that guards text-vs-path, with
no try/except OSError; the receiver must be `Path(...)` itself or a name bound from one), HOOK_NO_CHMOD (a shipped
function writes a hook file and never chmods it; selftests' planted fixtures are skipped), GPGSIGN_TEMP_REPO,
CRLF_SHEBANG, WIN_ONLY_IMPORT, SYNTAX. LOW: PYTHON_NOT_PY3, WIN_PATH_LITERAL (often fixtures and examples).

## First run on the library (2026-10-20, after the day's fixes)

HIGH: declared-count `_text()` (the exact crash pattern, latent because its selftest text is short; fixed the same
hour), mise-en-place `os.startfile` with no platform guard, hook-preflight `preflight()` writes a hook without
chmod, and 27 GPGSIGN_TEMP_REPO files. Those 27 pass skill-health in the same container, so the git-signing check
is coarse (a file-level `init` + `commit` + temp dir): read it as "look here", not "broken". LOW: 105 `python`
argv strings, mostly the Windows lint fixtures (winlint, winbypass), and 16 drive-path literals in examples.

## Uses and limits

- Static: it reads code, never runs it. skill-health runs the selftests; run both.
- LONG_NAME_STAT needs the guard words in the same function; a text-vs-path check split across functions is missed.
- GPGSIGN_TEMP_REPO is per file: one `init` + `commit` + a temp dir anywhere in the file. A file that sets gpgsign for
  one repo and not another passes.
- Pure stdlib (ast, re), seconds on 1,500 files.
