"""The output does not match this regex.  want: `lacks Traceback`"""
import re


def judge(seen: dict, arg: str) -> tuple[bool, str]:
    m = re.search(arg, str(seen.get("out", "")), re.M)
    return not m, f"found `{m.group(0)[:60]}`" if m else f"no `{arg}`"
