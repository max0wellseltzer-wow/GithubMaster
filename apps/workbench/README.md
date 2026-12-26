# apps/workbench: deep work on a repo, by hand, with no Claude usage

A page on your own PC with three rooms. Works on GithubMaster and on any other git repo.

**Open it:** double-click `Workbench.cmd` in this folder, or run `ghm workbench` (add a folder for another repo).
Needs Python 3.11 and git, nothing else. Tests written for pytest need pytest.

| Room | What you do there |
|---|---|
| Hunt | See what is worth working on. **Quick look** reads every part and names likely bugs, hidden errors, unused code and Windows risks. **Dig** runs as long as you like: it plants one small bug at a time in a spare copy and lists the ones no test notices |
| Change | Open a part, read what it does and what uses it, edit it, press **Test it**. **Watch it run** shows what really went into each function and what came out. **Check again** asks whether your work closed the finding |
| Experiment | Run versions side by side: your edits against before, one number at several values, or whole GHM setups. Measure the part's test, a command of yours, or what GHM's hooks answer to 36 practice moments or your own past sessions. Guess first; it keeps score |

For a night: `python apps/workbench/workbench.py dig <folder> --minutes 480`. What it finds is on the page next time.
A folder inside a repo digs only in the parts there.

## It digs in itself too

The Hunt page has a panel, **The workbench on itself**: bugs planted in the workbench's own code that its own tests let through.
`python apps/workbench/workbench.py itself --minutes 480` digs on from where the last night stopped and writes the list to `missed.json`, in this folder.
A bug leaves the list when a test catches it (**Check again**), when you mark it not a problem, or when its line changes. The page's own code (`page/app.js`) is
not dug: the dig plants bugs in Python only.

## Your files are safe

Every edit, test and experiment happens in a copy in `~/.githubmaster/workbench/`. **Keep** saves your edits as a commit on a new branch.
**Bring in** merges that branch into your project, and only when you press it; **Take it back** undoes that. Nothing is ever pushed.
`workbench.py forget <folder>` takes the copies away again.

A test runs with a spare home folder and without any variable that looks like a key or password. It is still a real program on your
PC: a repo whose tests reach out to the network does so here too.

## What an experiment without Claude can show

What the code does: works or not, faster or slower, what a hook stops, how much text it adds or cuts. It cannot show whether Claude
works better with it. Claude is kept out on purpose: the `claude` command is replaced by one that says no, and its login is out of reach.

A winner is named only when each version ran 5 times or more and no run of one reached a run of the other.

## Files

| File | Holds |
|---|---|
| `workbench.py` | the command, the calls the page makes, the local server (this PC only, with a key) |
| `wb_core.py` | the safe copy, Keep and Bring in, running programs with Claude walled off |
| `wb_parts.py` | what a repo is made of: parts, their links, their tests, their history |
| `wb_hunt.py` | the quick look, the dig (bugs from `workshop/bench/mutantsGHM.py`), checking a finding again |
| `wb_itself.py`, `missed.json` | what the workbench's own tests missed in the workbench, for its front page |
| `wb_lab.py`, `wb_moments.py` | experiments and their verdicts; the moments played to GHM's hooks |
| `wb_watch.py` | runs a part and writes down what went in and out of its functions |
| `page/` | the page |

Check it: `python -B apps/workbench/workbench.py --selftest`
