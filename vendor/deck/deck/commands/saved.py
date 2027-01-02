"""deck saved: tokens Deck kept out of contexts (cut outputs, rebirths), counted by code since the live link began."""
from deck.base import args, store
from deck.sessions import live

USAGE = "[--json]"
JOB = "see"
TOOL = None  # deck_saved is in deck/interfaces/mcp.py
EXAMPLES = [([], "live link")]  # no live link in the examples' throwaway home: the command says so


def run(a: list, as_json: bool) -> int:
    sv = live.call("saved", wait_ms=2000).get("saved", {})
    if as_json:
        args.out_json(sv)
        return 0
    trimmed = sv.get("trim_bytes", 0) // 4
    print(f"trim: {sv.get('trims', 0)} long outputs cut, ~{trimmed:,} tokens kept out of context "
          f"(bytes / 4; whole outputs in {store.path('out')})")
    if sv.get("trims"):  # quality test: every saving line carries one where code can measure it
        print(f"  quality: {sv.get('trim_reopened', 0)} of {sv['trims']} cuts reopened (Claude read the whole output "
              "afterwards: the cut left out something it needed)")
    print(f"rebirths: {sv.get('cycles', 0)}; {sv.get('turns', 0)} later turns skipped ~{sv.get('tokens', 0):,} "
          "context tokens")
    if sv.get("cycles"):
        n = sv.get("rebirth_reread", 0)
        print(f"  quality: {n} file{'' if n == 1 else 's'} the dropped context held {'was' if n == 1 else 'were'} "
              "read again after a fresh start or compaction (each file once)")
    if sv.get("pings"):
        print(f"keep-alive: {sv['pings']} pings cost ~{sv.get('ping_cost', 0):,} input-token units; one cold return of "
              f"those contexts would have cost ~{sv.get('ping_cold', 0) // sv['pings']:,} each")
        print(f"  quality: {sv.get('ping_resumed', 0)} of {sv.get('ping_contexts', 0)} pinged contexts were resumed "
              "(the rest were kept warm and never used)")
    if sv.get("card_prompts"):
        print(f"change-only card: {sv['card_prompts']} prompts sent {sv.get('card_sent', 0):,} bytes instead of "
              f"{sv.get('card_full', 0):,} (the whole card each time)")
        print(f"  quality: {sv.get('card_asked', 0)} times Claude asked for the whole card (deck brief or deck card) "
              "after a change-only one")
    return 0
