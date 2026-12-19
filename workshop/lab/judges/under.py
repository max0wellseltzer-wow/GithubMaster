"""A number the probe saw is below a limit.  want: `under ms 5000`, `under bytes 2000`"""


def judge(seen: dict, arg: str) -> tuple[bool, str]:
    key, _, limit = arg.partition(" ")
    value = seen.get(key)
    if not isinstance(value, (int, float)):
        return False, f"{key} not seen"
    return value < float(limit), f"{key} {round(value, 4)}"
