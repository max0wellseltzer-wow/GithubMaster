"""The line settings.json runs: moments.py, imported, so that its compiled code (and hookkit's) is kept between events."""
import sys

if __name__ == "__main__":
    sys.dont_write_bytecode = False
    import moments
    sys.exit(moments.main(sys.argv[1:]))
