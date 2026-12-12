"""The exit code is this number (default 0), or `not 0`.  want: `exit 0`, `exit 2`, `exit not 0`"""


def judge(seen: dict, arg: str) -> tuple[bool, str]:
    code = seen.get("exit")
    if arg.startswith("not"):
        return code != int(arg[3:].strip() or 0), f"exit {code}"
    return code == int(arg or 0), f"exit {code}"
