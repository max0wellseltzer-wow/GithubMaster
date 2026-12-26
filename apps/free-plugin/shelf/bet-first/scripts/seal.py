"""Seal a plan: python3 -I seal.py FILE        -> writes FILE.sha256, prints the hash
Check it later: python3 -I seal.py FILE --check -> exit 0 if unchanged, 1 if changed or unsealed."""
import hashlib
import sys


def digest(path):
    return hashlib.sha256(open(path, "rb").read().replace(b"\r\n", b"\n")).hexdigest()


def main(a):
    if len(a) < 2:
        print(__doc__)
        return 2
    f, h = a[1], digest(a[1])
    if "--check" in a:
        try:
            old = open(f + ".sha256").read().split()[0]
        except OSError:
            print("UNSEALED: no " + f + ".sha256")
            return 1
        print("UNCHANGED " + h if old == h else "CHANGED: sealed " + old + " now " + h)
        return 0 if old == h else 1
    open(f + ".sha256", "w").write(h + "\n")
    print(h)
    return 0


if __name__ == "__main__":
    if sys.argv[1:2] in (["-h"], ["--help"]):
        print(__doc__)
        sys.exit(0)
    sys.exit(main(sys.argv))
