"""ghm2: the same `ghm` surface as loadout/ghmGHM.py, rebuilt from a verb registry instead of a door into tools.

    python ghm2/ghm.py <command> ...     every command in CONTRACT.md, same output, same exit code

Read ghm2/README.md for the layout. Proof it holds the surface: python -B ghm2/bench/surface2.py
"""

import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

from engine.registry import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
