"""Test helper: prints how many characters each named environment variable has (never the value). Exit 1 if one is unset.

    python show_len.py NAME [NAME ...]
    python show_len.py --selftest      # hermetic check: a runtime-generated fake secret is never printed
"""
import os
import sys


def main(argv):
    if argv and argv[0] == "--selftest":
        return 0 if _selftest() else 1
    missing = [n for n in argv if not os.environ.get(n)]
    for n in argv:
        if n not in missing:
            print(f"child sees {n}: {len(os.environ[n])} characters")
    return 1 if missing else 0


def _selftest():
    """A fake secret is generated here at runtime (no key-shaped literal in this file), placed in a COPIED env for a
    child run and temporarily in os.environ for an in-process run, then removed. Every check also asserts the value
    itself never appears in the output."""
    import contextlib
    import io
    import secrets
    import subprocess

    fake = secrets.token_urlsafe(24)                       # runtime-only, never written anywhere
    name = "SHOWLEN_SELFTEST_" + secrets.token_hex(4).upper()
    unset = name + "_UNSET"
    ok = {}
    child_env = dict(os.environ)
    child_env[name] = fake
    child_env.pop(unset, None)
    r = subprocess.run([sys.executable, os.path.abspath(__file__), name], env=child_env,
                       capture_output=True, text=True, timeout=60)
    ok["child run reports the length"] = r.returncode == 0 and f"child sees {name}: {len(fake)} characters" in r.stdout
    ok["child run never prints the secret"] = fake not in r.stdout and fake not in r.stderr
    r2 = subprocess.run([sys.executable, os.path.abspath(__file__), name, unset], env=child_env,
                        capture_output=True, text=True, timeout=60)
    ok["an unset name exits 1 (and still hides the set one)"] = r2.returncode == 1 and fake not in r2.stdout + r2.stderr

    before = os.environ.get(name)
    os.environ[name] = fake
    try:
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = main([name])
        out = buf.getvalue()
        ok["in-process run reports the length, not the value"] = rc == 0 and str(len(fake)) in out and fake not in out
        os.environ[name] = ""
        with contextlib.redirect_stdout(io.StringIO()):
            ok["an empty variable counts as unset"] = main([name]) == 1
    finally:
        if before is None:
            os.environ.pop(name, None)
        else:
            os.environ[name] = before
    ok["os.environ restored"] = os.environ.get(name) == before
    with contextlib.redirect_stdout(io.StringIO()) as quiet:
        ok["no names: exit 0, prints nothing"] = main([]) == 0 and quiet.getvalue() == ""
    del fake
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
