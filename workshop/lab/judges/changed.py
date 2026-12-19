"""Which files the probe changed: `changed none`, or a glob every changed file must match (`changed dist/*`)."""
from fnmatch import fnmatch


def judge(seen: dict, arg: str) -> tuple[bool, str]:
    files = seen.get("changed", [])
    said = f"changed {', '.join(files[:5]) or 'none'}" + (f" (+{len(files) - 5})" if len(files) > 5 else "")
    if arg in ("", "none"):
        return not files, said
    return bool(files) and all(fnmatch(f, arg) for f in files), said
