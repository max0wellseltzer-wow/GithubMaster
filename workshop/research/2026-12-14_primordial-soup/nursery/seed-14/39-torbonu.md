<!-- rank 39; operator apoptosis (L0); generation 1; parents: deck:remember/blocks.py; roots: deck:remember/blocks.py; fitness 0.2642 = novelty 0.777 x heredity 0.347 x (0.6 + density 0.381) x (1 + outcross 0.0) -->
# blocks
Why (docs/NATIVE.md, measured on Max's PC): a turn re-reads ~278k tokens of context, so a 3-turn look streak
(ls, grep, cat, sed -n) costs ~2 extra turns; output bytes matter ~10x less than turns.
tests/test_blocks.py holds the two equal. On Max's PC it did not beat this module through `deck x` (docs/NATIVE.md),
so this module answers unless DECK_X_NATIVE=1; the exe can be run directly (DECK_HOME/bin/deckx).
PY_HEADS = ("def ", "async def ", "class ")
def lower(b: bytes) -> bytes:
return b.lower()  # ASCII only, as the C++ side
relpaths with /. Outside one, None. Max's GithubMaster has 14k such files and 68k on disk."""
capture_output=True, timeout=60)
except (OSError, subprocess.SubprocessError):
files = {f.decode("utf-8", "surrogateescape") for f in r.stdout.split(b"\0") if f}
for i in range(1, len(parts)):
dirs.add("/".join(parts[:i]))
In a git work tree only the files git shows are walked."""
with os.scandir(d) as it:
es = sorted(it, key=lambda e: e.name.encode("utf-8", "surrogateescape"))
r = rel + "/" + n if rel else n
isdir = e.is_dir() and not e.is_symlink()
isfile = not isdir and e.is_file()
if n.startswith(".") or n in SKIP_DIRS or (only and r not in only[1]):
