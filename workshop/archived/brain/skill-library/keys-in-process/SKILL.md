---
name: keys-in-process
description: Run a command that needs Max's API keys (Alpaca, Polygon/Massive, FRED, Alpha Vantage, any setx'd variable) when this Claude session started before the keys were set - loads them from the Windows user environment into one process, never printing or typing them; -Inventory and key_inventory.py list which key variables exist by NAME and length only (User + Machine), and get_value() reads one from the registry inside a python script. Use whenever a key reads as missing but Max says it is set, Git Bash says a key is not in the environment, someone asks which API keys are set, or before any real API run.
---

# keys-in-process

Max sets keys with `setx` or the Environment Variables dialog. Those reach only programs started afterwards, so a running
Claude Code session reports "key missing" until it restarts. Typing the key into a command is never acceptable: it lands
in the transcript even when the guard blocks the call (2026-10-11 22:39: a blocked command still left the Alpaca secret
on disk, and Max was told to rotate it).

## Use
```
powershell -File C:\Users\Max\.claude\skills\keys-in-process\scripts\run_with_keys.ps1 ^
    -Names ALPACA_KEY_ID,ALPACA_SECRET,POLYGON_API_KEY,FRED_API_KEY -Dir C:\Autotrade -Run "python -I tools\doctor.py --quick"
```
- Prints only `NAME loaded (N characters)`, then the command it runs.
- A name not set in Windows stops everything before the command runs (exit 3): no half-configured runs.
- `-Names` takes `A,B` (it splits commas itself: `powershell -File` passes a list as one string).
- The command runs with `NoDefaultCurrentDirectoryInExePath` cleared, so `.bat` files in `-Dir` resolve.
- A name missing from User is looked up in Machine, then in this process (Machine added 2026-10-24).

Verified 2026-10-13: all four Autotrade keys loaded (26/44/32/32 characters) and `doctor --quick` turned its four
"restart Claude Code" warnings into OK.

## Which keys exist? Names and lengths only
```
powershell -File C:\Users\Max\.claude\skills\keys-in-process\scripts\run_with_keys.ps1 -Inventory [-Pattern "ALPACA|FRED"]
python C:\Users\Max\.claude\skills\keys-in-process\scripts\key_inventory.py [--names A,B] [--pattern RE]
```
Both list every User and Machine variable whose NAME matches `KEY|TOKEN|API|SECRET|PASSWORD`, with its length.
Nothing is loaded or run. key_inventory.py adds `this process: yes/no`, which shows the stale-session case at once.
Real run 2026-10-24: `ALPHAVANTAGE_API_KEY  User  set (16 characters)  this process: yes`.

## Python route: read the key inside the script
When Git Bash cannot see a key (2026-10-22 L11342: `not in bash env`, the session started before setx), the
script reads it itself:
```python
sys.path.insert(0, r"C:\Users\Max\.claude\skills\keys-in-process\scripts")
from key_inventory import get_value
key = get_value("ALPHAVANTAGE_API_KEY")     # os.environ, then HKCU\Environment, then HKLM; None if set nowhere
```
Never print it. Send it in a header or the query string, and redact it from anything you print
(`body.replace(key.encode(), b"<key>")`, as av_probe.py did).

`python scripts/key_inventory.py --selftest` (9 checks: fake values generated at runtime, a planted leaky formatter
is caught, the real registry read returns both scopes and prints nothing).

## Rules that go with it
- Never put a key in `-Run`, a file, a commit, a message or a log. Code reads keys from the environment and sends them
  only in request headers (Alpaca `APCA-API-KEY-ID`, Massive `Authorization: Bearer`).
- Show a key only as its length and shape (`doctor.py` does this).
- If Max pastes a key in chat: do not repeat it, do not use it from the chat; ask him to set it with setx and to rotate
  it, since the chat now holds it.
- Saving a response as a test fixture: run `tools/secretscan.py` on the file first (responses rarely echo keys, but check).
  A shape scan misses a plain 16-character key, so also check the real VALUE is not inside: api-probe's
  `key_values_in()` or `source_add.py scan` (harvest-source-add) compare values and print only names.

`python scripts/show_len.py --selftest` proves the helper prints lengths only (fake secret generated at runtime, env restored).

## Scars
- 2026-10-22 L11276: "which keys are set?" answered by a hand-typed PowerShell loop over User and Machine. Now
  `-Inventory`.
- 2026-10-22 L11342: bash `[ -n "$ALPHAVANTAGE_API_KEY" ]` said not set while the key was in HKCU. The probe read it
  with winreg. Now `get_value()`.
