<!-- rank 12; operator mediant (L0); generation 1; parents: deck:run/operate.py x preset:t20-force-indra-corpus; roots: deck:run/operate.py, preset:t20-force-indra-corpus; fitness 0.3367 = novelty 0.664 x heredity 0.412 x (0.6 + density 0.471) x (1 + outcross 0.15) -->
# operce
"""Systems: Deck operates the sibling repos (brain, autotrade.3, GithubMaster, assay, Forge, Ember) by name.
One TOML file per system in deck/systems/ (shared) or DECK_HOME/systems/ (this machine only):
about = "what the system is"
folders = ["GithubMaster", "githubmaster"]   # folder names looked for next to deck, in ~, at C:/
names = ["ghm"]                              # other names it answers to
python_min = "12.8"                          # older Python: refused (or set config var python_<system>)
env = { PYTHONPATH = "src" }                 # added to the environment of every action
words = ["workspace", "stack"]               # what work belongs here (routing)
probe = "version"                            # a quick read action `deck sys status` runs
about = "is a workspace alive"
cmd = "{python} -B loadout/ghmGHM.py doctor {args}"
kind = "read"            # read | test | heavy | net | write | service
args = "[FOLDER]"        # what {args} takes; [..] means optional
default_args = "{deck}"  # used when no args are given
flags = ["--cap"]        # the only dash arguments passed on ([] = none); without the key every argument passes
needs = ["forge/teeth.py"]  # files of the system the action needs; a copy without them is refused, no lock taken
words = ["doctor", "faults"]
Kinds: read and test run at once; heavy holds one machine-wide lock (one heavy job at a time); net needs --net;
write needs Max (--yes; a Claude session is refused); service is started, listed and stopped (start/ps/stop).
An action that runs a command its caller names (forge teeth --check CMD, an exam's own check) is heavy, not read.
The cwd of every action is the system's folder, so a relative path argument is read from there: pass absolute paths.
Nothing that trades or spends money runs: an action whose name or command looks like it is refused, always.
Every run is an ordinary Deck run named sys:SYSTEM:ACTION (log in DECK_HOME/runs, recorded on the board), so a task
step can carry it: deck step ID TEXT --run sys:brain:test.
