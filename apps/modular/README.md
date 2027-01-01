# apps/modular: GHM as a modular synth

A toy that runs GithubMaster for real. Each module on the rack is a piece from `loadout/`, each cable is one of its hooks,
each dial is a number in its source. Signals (a leaked key, a push to main, 900 lines of noise) go through the pieces' own code.

Three toys, each with one job, built from the same files:

| Page | Its job | Only here |
|---|---|---|
| `index.html`, GHM modular | build a harness or a workflow, and test it: Rack, Flow and the Lab | `rewind.js`, `apart.js`, `real.js` |
| `soup.html`, GHM Soup | watch and breed: a pot of modules, its museum, evolution | `pot.js`, `brew.js`, `museum.js` |
| `games.html`, GHM games | play: the lying module and the puzzle of the day | `liar.js`, `games.js` |

`toys.py` makes the three pages from `page/index.html` and says which scripts each one leaves out. `page/toy.js` tells the shared code which toy it is in,
and carries things between them: a rack, a pot or old scores go as one piece of text, copied in one toy and pasted in another. Each toy keeps its own saves:
`page/keep.js` saves by itself in the browser, saves to and opens a file, and holds one copy to go back to.
`page/account.js` makes the same progress follow the person's Claude account to any computer, where the page is on claude.ai; when two computers
were played apart it asks once and keeps the other copy.

| File | What it does |
|---|---|
| `engine.py` | runs unchanged hook scripts in the browser (Pyodide): the event on stdin, the verdict from stdout and the exit code |
| `rack.py` | runs the same rack for real: installs the pieces with their own `install.py`, then `do`, `save`, `see`, `ask`, `done` each pass through every hook. `python3 rack.py --help` |
| `hybrid.py` | two pieces as one module: runs both parents' own hooks unchanged and settles what their answers become, in 30 ways; a parent can be a hybrid itself; launching, softening, hardening and cutting are GHM's own `flow_mod.py` |
| `minigit.py`, `minitest.py` | a small git and a small pytest, in plain Python, for the page's practice shop: a browser has neither |
| `stand/` | stand-ins for the programs a browser can't start, so GHM's own tools can be watched working |
| `page/` | the page: `app.js` (rack, scope, sound, jobs), `buddy.js` (the little Claude), `music.js` (each module plays its own part; the keyboard), `wall.js` and `wall.css` (the free wall: modules, sockets and labels anywhere, clicking together, and the tray of loose ones; new players start here), `moments.js` (the rack as five connected moments, and dragging modules), `knobs.js` (what every knob is called and does, the right-click menu, undo and both resets for one knob, and trying a knob at seven settings), `look.css` (how all three look), `toy.js` (which toy this is, and handing things from one to another), `bench.js` (the bench: one job run through the rack while you turn a knob, with what goes in and what comes out), `story.js` (five of GHM's own racks played from empty, one trouble at a time), `games.js` (the games' front page), `extras.js` (redo, sharing, favourites, the guide), `flow.js` (the flow workshop: flowblocks as modules, checked and walked by GHM's own `flow.py`; `build_flows.py` lists what stacks on a flow and where), `hybrids.js` (which of the 30 ways fits a pair, mixing, and cables between modules), `plate.js` (what a hybrid looks like: the kind decides how its parents lie on each other, and the wheel in the middle turns through the kinds), `mixes.js` (a hybrid beside its parents, every kind on the same events, what it takes from each, its family, taking one home, and the surprise mix), `map.js` (what every part does, from the tests), `cover.js` (tests what the rack protects), `free.js` (trial runs, wishes and the new default, none of it calls Claude), `open.js` (every saved project in one list, and the same saves on your other devices), `parade.js` (the parade, following the signal, and chords), `fold.js` (modules folded into one flowblock, zooming in and out of it, and the modules' hooks kept to that block's step by `hybrid.during`), `lab.js` (the Lab: experiments on the rack, from learning from past runs to a rack saved as a picture or a tune), `soup.js` (more of the Lab: sets GHM always uses together, the number where a dial lets a danger through, crossing two racks, breaking each guard in turn, a watcher bred from past sessions, and a seven-step idea workflow), `rewind.js` (a finished session on a tape: guess which module would have stepped in at each moment, and see what it would have done; it never claims to know how Claude would have carried on), `liar.js` (five real modules, one tampered with: find it by sending signals), `museum.js` (what died out in the Soup, and why), `apart.js` (the fewest one-rule pieces that answer like a module does, found by running both and by trying to fool the pieces), `skills.js` (every skill as a module: search by what you want to do, call one, or say something it fits; it also reads your own library from `skills.json` when that file is there, and the page works without it), `pot.js` and `brew.js` (the Soup: a living pot where modules meet dangers, breed and starve; `pot.js` holds the rules, `brew.js` the wiring to GHM's code, the picture, breeding by hand and the scoop), `lame.js` (lamejs 1.2.7, not ours: makes the tune an mp3; LGPL, see `lame.LICENSE.txt`), `kits.js` (make your own stackables and domains, and the list of all that stacks), `acts.js` (plays the situation a quiet module waits for), `progs.js` (GHM's programs, run in the page), `real.js` (runs a flow start to finish in a practice shop; GHM's own gates judge each step), `run.js` (the optional extras that do: a cloud session), `eggs.js`, `worker.js` |

## The workshop

The switch at the top of the page turns the toy into a workshop. There you stack bricks for what goes into Claude's context and
round it: instructions, rules, voices, memory, skills, commands, helpers, hooks, tools ("implements"), connections, workflows,
flows and work blocks, permissions, settings, stacks, presets, plugins and prompts. It shows moment by moment what Claude holds,
runs hooks and tools for real, says what won't work, and hands over the files.

| File | What it does |
|---|---|
| `page/shopkinds.js` | the 34 kinds of part: their fields, the files each becomes, when Claude holds them, what can be wrong. No page needed; it loads in Node |
| `page/shop.js`, `page/shop.css` | the bench: stacking, trying, asking Claude to build, getting it out, the map |
| `shoprun.py`, `page/shopworker.js` | runs a hook, a status line or a tool in the browser; programs it would start are only pretended |
| `shop.py` | `put` a saved build into a project, `unput` it again, `map` it into this repo. It goes along in every zip as `put.py` |
| `builds/` | what was built and put on GHM's maps; `builds/README.md` is the generated list |

`python3 apps/modular/shop.py --selftest` checks putting and taking out. `node apps/modular/checks/shoptests.js` checks the workshop on a served page.
This repository is public, so what you put in `builds/` is too. `shop.py map` refuses a build with a real-looking key in it.

## Build and check the page

Build the page and open it. This takes about 15 seconds and needs nothing but this repo, Python and `npm` (to fetch Pyodide once):

```
python3 apps/modular/build_page.py /tmp/toy
python3 -m http.server 8124 -d /tmp/toy
```

`build_page.py` installs every live piece into an empty folder with its own `install.py` and reads what it put there, so the
modules are always today's code. `page/modules.json` holds each module's plain name and one-line description: a new piece shows up in the toy once
it has a line there. It also takes in GHM's own skills, and the programs listed in `page/programs.json`.
`page/ghm_files.txt` lists the repo files those programs read. `page/claude.json` holds Claude Code's own parts (commands, notes, an output style) as modules. `page/scenes.json` is what a quiet module waits for, `page/map.json` what the tests saw. Some pieces need `graphify` on the
machine to install; the builder names the ones it left out. A personal skill library and the pieces of private repos are not in this repo, so they are not on this page.

Check it, in a real browser (needs Playwright; a name after it runs only that group or check):

```
node apps/modular/checks/all.js
```

Ten checks need more than this repo builds (retired pieces, private repos' pieces, a personal skill library), so they are skipped by name in
`checks/all.js`. `FULL=1` runs them too.
`python -B workshop/bench/verifyGHM.py --full` runs the rest (its `toy` job: the page built, served on a free port, every check tried). GitHub Actions runs nothing on this account since 2026-12-31, so no run on GitHub does.

Try the runner:

```
echo '{"mods":[{"n":"secrets.write"},{"n":"mainpush.refuse"}]}' > rack.json
python3 apps/modular/rack.py build rack.json ../somewhere
cd ../somewhere && python3 ../GithubMaster/apps/modular/rack.py do "git push origin main"
```

Make a rack GHM's default (the page's File section gives you these lines with the rack packed in):

```
python3 apps/modular/rack.py default rack.json my-synth
```

It writes the preset `my-synth`, points `DEFAULT` in `everywhereGHM.py` at it and prints what is left to do by hand. Run again
with the same name, it writes a new version of that preset. Folders move only once the change is on the default branch.

Put a flow from the flow workshop in a project (its File section gives you this line with the flow packed in):

```
python3 apps/modular/rack.py flow flow.json ../somewhere
```

GHM's `flow.py` checks it first. A flow with faults, or one that would overwrite a different file, is refused and nothing changes.

Put the rack's hybrids in a project, in place of their parents' own hooks:

```
python3 apps/modular/rack.py mix rack.json ../somewhere
```

A piece GHM has retired still goes into a rack: `rack.py` takes its code from this repo's history.

Put a rack in one project, and take it back out (work of your own stays as it is):

```
python3 apps/modular/rack.py put rack.json ../somewhere
python3 apps/modular/rack.py unput ../somewhere
```

Read a project's own setup out as a rack, change it in the toy, and put it back:

```
python3 apps/modular/rack.py get ../somewhere mine
python3 apps/modular/rack.py put mine.json ../somewhere
```

`get` writes two files and changes nothing in the project: `mine.ghm.txt` opens in the toy (File, Open), `mine.json` is the same rack for
`put`. It reads the settings, the switchboard's slots and the start list, knows whose hook is whose from `loadout/mirrorGHM.py`, and says
which dials were turned, what was unplugged, and what a rack can't show. `put` leaves every module that is already there and the same
untouched, replaces the ones that changed, names the ones that are in the project and not on the rack, and takes those out only when you
name them: `--out trim.ansi,edit.near`. Then it reads the project again and says how many modules are as on the rack.

Known limits: a browser has no git. Hooks that only ask git a question get a quick answer from a small tidy repo; the rest use `minigit.py`. A piece that needs a
program the machine lacks is reported by `build` as not installed, never skipped in silence.
