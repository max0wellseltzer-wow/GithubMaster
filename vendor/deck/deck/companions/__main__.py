import importlib
import sys

from deck import companions


def main(argv: list) -> int:
    if not argv or argv[0] not in companions.NAMES:
        print(companions.__doc__)
        return 0 if not argv or argv[0] in ("-h", "--help", "help") else 2
    mod = importlib.import_module(f"deck.companions.{argv[0]}")
    if "-h" in argv[1:] or "--help" in argv[1:]:
        print(mod.__doc__)
        return 0
    return mod.main(argv[1:])


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
