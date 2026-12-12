"""A word the probe said is this one.  want: `is refused`, `is asked` (the claude probe's `said`)"""


def judge(seen: dict, arg: str) -> tuple[bool, str]:
    said = str(seen.get("said", ""))
    return said == arg, said or "nothing said"
