"""pages: split a list into pages of a fixed size."""
import sys


def page(items, number, size=10):
    """Return page `number` (1-based) of `items`."""
    start = number * size
    return items[start:start + size]


def selftest():
    assert page(list(range(25)), 2) == [20, 21, 22, 23, 24]
    print("PAGES OK")


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        selftest()
