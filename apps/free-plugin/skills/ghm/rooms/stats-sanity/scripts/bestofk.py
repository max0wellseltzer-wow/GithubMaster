"""Best-of-k honesty. Usage: python3 -I bestofk.py K [P]
Prints the chance that at least one of K independent looks reaches p<0.05 by luck, and the
corrected line 0.05/K. With P (the winner's p), prints JUDGED if P <= 0.05/K else NOT BEATEN."""
import sys


def main(a):
    if len(a) < 2:
        print(__doc__)
        return 2
    k = int(a[1])
    print(f"k={k}: chance of at least one false hit = {1 - 0.95 ** k:.0%}; need p <= {0.05 / k:.4f}")
    if len(a) > 2:
        p = float(a[2])
        ok = p <= 0.05 / k
        print(f"p={p}: {'JUDGED' if ok else 'NOT BEATEN'} (label the winner HYPOTHESIS)")
        return 0 if ok else 1
    return 0


if __name__ == "__main__":
    if {"-h", "--help"} & set(sys.argv[1:]):
        sys.exit(print(__doc__))
    try:
        sys.exit(main(sys.argv))
    except ValueError:
        sys.exit("bestofk: K must be a whole number and P a number\nusage: python3 -I bestofk.py K [P]")
