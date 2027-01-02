"""The `deck` command made by pip install. `deck x` answers from deck.remember.blocks alone, without importing the rest of
Deck (about 1 s on Max's PC); everything else goes to deck.base.cli as before."""
import sys


def entry() -> None:
    from deck.see import cloudcalls  # a cloud session is seen by its Deck calls (no transcript, no hooks there)
    cloudcalls.note(sys.argv[1:])
    if sys.argv[1:2] == ["x"]:
        from deck.remember import blocks
        sys.exit(blocks.main(sys.argv[2:]))
    from deck.base import cli
    cli.entry()
