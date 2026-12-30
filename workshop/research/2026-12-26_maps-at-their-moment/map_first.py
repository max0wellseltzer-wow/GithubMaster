"""Makes the map of the folder it is run in: a session of the exam starts at once, and in real use the map is there before it."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "loadout/kits/find/maps/maps.base"))
import maps  # noqa: E402

sys.exit(0 if maps.make(Path.cwd().resolve()) else 1)
