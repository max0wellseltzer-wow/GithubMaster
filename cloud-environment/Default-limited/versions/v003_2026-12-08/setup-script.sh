if [ -d deck ] && [ -f deck/install-deck.sh ]; then
  sh deck/install-deck.sh
  python3 -m deck remote set max0wellseltzer-wow/deck || python3 -c "from deck import store; c=store.config(); \
c['remote']={'repo':'max0wellseltzer-wow/deck','branch':'deck-state','path':'deck/state.json'}; store.save_config(c)"
fi
# sure-quality in the session folder and every repo (Max, 2026-12-07); missing programs (rtk) installed first
export PATH="/root/.local/bin:/root/.cargo/bin:$PATH"
if [ -f GithubMaster/loadout/presets/everywhereGHM.py ]; then
  for f in . */; do python3 -B GithubMaster/loadout/presets/everywhereGHM.py --start sure-quality "$f" || true; done
fi
true
