"""The output matches this regex.  want: `has \\d+ passed`"""
import re


def judge(seen: dict, arg: str) -> tuple[bool, str]:
    m = re.search(arg, str(seen.get("out", "")), re.M)
    return bool(m), f"found `{m.group(0)[:60]}`" if m else f"no `{arg}`"
