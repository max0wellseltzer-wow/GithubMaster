"""handoff_dirs.py: the one list of folders a handoff note is read from, in the order the first that has one wins.

Installed beside the hooks that read it (state_packet.py, shutdown_stub.py, loom_deck.py). Each keeps the same tuple
as its fallback for a copy placed without this file (`ghm upstream` places only hookkit, ears, warmrun), and its
selftest runs it alone to prove the fallback still equals this list. brain/handoffs is the brain repo's folder: it
stays here until brain lists its own layout, then goes (that move is Max's to make).

    python -S -B handoff_dirs.py --selftest
"""
import sys

HANDOFF_DIRS = ("docs/80-sessions/handoffs", "brain/handoffs", "handoffs")

if __name__ == "__main__" and sys.argv[1:] == ["--selftest"]:
    ok = HANDOFF_DIRS[-1] == "handoffs" and len(set(HANDOFF_DIRS)) == len(HANDOFF_DIRS)
    print("HANDOFF DIRS OK" if ok else "HANDOFF DIRS FAILED: the plain handoffs/ folder is not last, or a folder is twice")
    sys.exit(0 if ok else 1)
