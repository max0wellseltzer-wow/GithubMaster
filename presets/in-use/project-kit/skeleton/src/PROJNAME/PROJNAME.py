"""PROJNAME: PROJPURPOSE

    python -I -B src/PROJNAME/PROJNAME.py

A starting point, to be replaced. `status` shows the house habit: a value that cannot be proven is reported
as a status, never as a guess.
"""

from __future__ import annotations

import sys


def status(value: object) -> str:
    """OK when there is a value; NO VALUE when there is not."""
    if value is None:
        return "NO VALUE"
    return "OK"


def main(argv: list[str]) -> int:
    print(status(argv[0] if argv else None))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
