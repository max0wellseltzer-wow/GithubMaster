"""Which API keys are set in Windows, by NAME and LENGTH only - and a python route to read one in-process.

Two jobs from 2026-10-22 (session cd78402b):
  L11276  "which key variables exist?" was answered with a hand-typed PowerShell loop over User and Machine.
  L11342  Git Bash did not see ALPHAVANTAGE_API_KEY (the session started before setx); the probe script then read
          it straight from the registry with winreg (HKCU\\Environment). That route is `get_value` here.

    python key_inventory.py                      # every User/Machine variable whose name matches KEY|TOKEN|API|SECRET
    python key_inventory.py --names FRED_API_KEY,ALPHAVANTAGE_API_KEY
    python key_inventory.py --pattern "ALPACA|POLYGON"
    python key_inventory.py --selftest

    from key_inventory import get_value          # in a probe script: os.environ first, then HKCU, then HKLM
    key = get_value("ALPHAVANTAGE_API_KEY")      # never print it; send it in a header or query only

Output lines: `NAME  User  set (26 characters)  this process: no`. Values are never printed, logged or returned
by the CLI. Exit 1 when a name given with --names is set nowhere.
"""
from __future__ import annotations

import os
import re
import sys

DEFAULT_PATTERN = r"KEY|TOKEN|API|SECRET|PASSWORD"
HKLM_ENV = r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment"


def registry_reader():
    """{scope: {name: value}} for User (HKCU\\Environment) and Machine (HKLM ... Session Manager\\Environment).
    Windows only; elsewhere both scopes are empty."""
    out = {"User": {}, "Machine": {}}
    try:
        import winreg
    except ImportError:
        return out
    for scope, hive, path in (("User", winreg.HKEY_CURRENT_USER, "Environment"),
                              ("Machine", winreg.HKEY_LOCAL_MACHINE, HKLM_ENV)):
        try:
            with winreg.OpenKey(hive, path) as k:
                i = 0
                while True:
                    try:
                        name, value, _ = winreg.EnumValue(k, i)
                    except OSError:
                        break
                    out[scope][name] = str(value)
                    i += 1
        except OSError:
            pass
    return out


def get_value(name, reader=None, environ=None):
    """The value of `name`: this process first, then User, then Machine. None when set nowhere. Do not print it."""
    env = os.environ if environ is None else environ
    if env.get(name):
        return env[name]
    scopes = (reader or registry_reader)()
    for scope in ("User", "Machine"):
        for k, v in scopes.get(scope, {}).items():
            if k.upper() == name.upper() and v:
                return v
    return None


def inventory(pattern=DEFAULT_PATTERN, names=None, reader=None, environ=None):
    """Rows (name, scope, length, seen_by_this_process). scope '-' and length 0 = set nowhere (only for --names)."""
    env = os.environ if environ is None else environ
    scopes = (reader or registry_reader)()
    rows = []
    if names:
        for n in names:
            hit = [(s, v) for s in ("User", "Machine") for k, v in scopes.get(s, {}).items() if k.upper() == n.upper() and v]
            if hit:
                rows.extend((n, s, len(v), bool(env.get(n))) for s, v in hit)
            else:
                rows.append((n, "-", len(env.get(n, "")), bool(env.get(n))))
        return rows
    rx = re.compile(pattern, re.I)
    for s in ("User", "Machine"):
        for k, v in sorted(scopes.get(s, {}).items()):
            if rx.search(k):
                rows.append((k, s, len(v), bool(env.get(k))))
    return rows


def format_rows(rows):
    lines = []
    for name, scope, n, seen in rows:
        if scope == "-":
            lines.append(f"{name}  not set in User or Machine" + (f"  (this process has {n} characters)" if n else ""))
        else:
            lines.append(f"{name}  {scope}  set ({n} characters)  this process: {'yes' if seen else 'no'}")
    return lines


def leaks(text, values):
    """Values (len >= 4) that appear in text. Used by the selftest and by callers that must prove output is clean."""
    return [v for v in values if v and len(v) >= 4 and v in text]


def main(argv):
    if argv and argv[0] == "--selftest":
        return 0 if _selftest() else 1
    pattern, names = DEFAULT_PATTERN, None
    if "--pattern" in argv:
        pattern = argv[argv.index("--pattern") + 1]
    if "--names" in argv:
        names = [n.strip() for n in argv[argv.index("--names") + 1].split(",") if n.strip()]
    rows = inventory(pattern, names)
    for line in format_rows(rows):
        print(line)
    if not rows:
        print(f"no User or Machine variable name matches {pattern!r}")
    hidden = [r[0] for r in rows if r[1] != "-" and not r[3]]
    if hidden:
        print(f"{len(hidden)} set in Windows but not in this process: use run_with_keys.ps1 or get_value() (registry)")
    return 1 if names and any(r[1] == "-" and not r[2] for r in rows) else 0


def _selftest():
    import contextlib
    import io
    import secrets

    ok = {}
    v1, v2, v3 = secrets.token_urlsafe(20), secrets.token_hex(16), secrets.token_urlsafe(12)   # runtime only
    fake = {"User": {"ALPHA_API_KEY": v1, "PATH": "C:\\x", "FRED_API_KEY": v2},
            "Machine": {"SVC_TOKEN": v3, "OS": "Windows_NT"}}
    reader = lambda: fake
    env = {"FRED_API_KEY": v2}
    rows = inventory(reader=reader, environ=env)
    ok["pattern finds the 3 key-like names across User and Machine, skips PATH/OS"] = (
        sorted(r[0] for r in rows) == ["ALPHA_API_KEY", "FRED_API_KEY", "SVC_TOKEN"])
    text = "\n".join(format_rows(rows))
    ok["lengths are reported"] = f"ALPHA_API_KEY  User  set ({len(v1)} characters)  this process: no" in text
    ok["this-process column: FRED seen, ALPHA not (the L11342 bash case)"] = (
        "FRED_API_KEY  User  set (32 characters)  this process: yes" in text)
    ok["no value appears in the output"] = leaks(text, [v1, v2, v3]) == []
    leaky = "\n".join(f"{n} = {fake[s][n]}" for n, s, _, _ in rows)            # planted bug: a formatter that prints values
    ok["planted leaky formatter IS caught by the leak check"] = len(leaks(leaky, [v1, v2, v3])) == 3
    named = inventory(names=["ALPHA_API_KEY", "MISSING_KEY"], reader=reader, environ={})
    ok["--names reports a missing name as not set"] = ("MISSING_KEY", "-", 0, False) in named
    ok["get_value: process env wins, then User, then Machine, else None"] = (
        get_value("FRED_API_KEY", reader, env) == v2 and get_value("ALPHA_API_KEY", reader, {}) == v1
        and get_value("SVC_TOKEN", reader, {}) == v3 and get_value("NOPE", reader, {}) is None)
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = main(["--names", "KEYINV_SELFTEST_" + secrets.token_hex(4).upper()])
    ok["CLI exits 1 for a name set nowhere"] = rc == 1 and "not set in User or Machine" in buf.getvalue()
    real = registry_reader()                                                   # read-only, prints nothing
    ok["real registry read returns User and Machine scopes"] = set(real) == {"User", "Machine"}
    del v1, v2, v3, fake, real
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    print(f"{sum(ok.values())}/{len(ok)} checks passed")
    return all(ok.values())


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
