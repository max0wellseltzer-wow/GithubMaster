if [ -d deck ] && [ -f deck/install-deck.sh ]; then
  sh deck/install-deck.sh
  python3 -m deck remote set max0wellseltzer-wow/deck || python3 -c "from deck import store; c=store.config(); \
c['remote']={'repo':'max0wellseltzer-wow/deck','branch':'deck-state','path':'deck/state.json'}; store.save_config(c)"
fi
# sure-quality in the session folder and every repo (Max, 2026-12-07); rtk.base left out until Max answers
if [ -f GithubMaster/loadout/presets/everywhereGHM.py ]; then
  for f in . */; do python3 -B GithubMaster/loadout/presets/everywhereGHM.py --start sure-quality --without rtk.base "$f" || true; done
fi
true
