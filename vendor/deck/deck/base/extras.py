"""`deck more`: the help page below, and helpers the commands in it share (_task_or_active, _max_only).
Each command's code is deck/commands/NAME.py.

 standup [--hours H]            what happened, what is now, what blocks (agile standup, by code)
 pulse                          flow metrics: lead time, throughput, WIP, Little's law, aging, run health
 premortem [ID]                 imagine the task failed: the likely whys Deck already knows
 ready                          tasks that can start now, most unblocking first; the ones still waiting
 after ID BEFORE... [--remove]  ID waits for BEFORE (deck start refuses it until they are done)
 gate ID STRING | gate ID --off definition of done: deck done runs STRING first and refuses when it fails
 timebox ID MIN                 a budget in minutes from now; the brief shows used/budget (0 removes)
 andon TEXT | andon | andon clear [NOTE]      stop the line: every working session held until Max clears it
 scope FILE... [--task ID]      may this file be edited? which glob lets it in; protected or not
 protect [GLOB...] | protect --remove GLOB    Max: files no session may write, whatever the task (tripwire)
 circuit [N|off] [--close M]    Max: refuse a session's run of a string after N failures in a row (M passes close it)
 flaky                          strings whose runs flip between pass and fail, or are broken
 review | review KEY ok|stale [NEW TEXT]|gone  spaced re-checking: is a note still true?
 doctor [--no-link] [--no-ghm]  health check of this Deck: files, strings, flows, tasks, link, hooks, GithubMaster
 errors [N] | errors clear       the errors Deck caught and kept going (hooks fail open; this is where the why goes)
 trust [--quick]                can Deck be trusted right now: doctor, chaos, hook speed, errors, guards, each measured
 bisect --good REV [--bad REV] [--dir D] (--string NAME | CMD...)   the commit that broke it, in a temp worktree
 notam TEXT [--hours H] | notam | notam --off ID   a notice every brief shows until it expires (default 24 h)
 reopen ID WHY                  a done task back to todo; its episode says it was reopened
 aar [ID]                       after-action review: planned vs happened, the gap, what to keep
 intent ID TEXT                 why the task exists: the brief shows it so a session can adapt
 antigoal [PROJECT] TEXT [--remove]   what the project must not do; every brief shows it
 expire [--days N]              Max: drop queued strings waiting longer than N days (7)
 entropy                        disorder as one number: every loose end Deck can count
 nearmiss                       refusals by kind and by file: where sessions almost went wrong
 blindspots [ID] [--dir D]      files in the task's paths no session ever opened
 splits FLOW                    minutes per step across the flow's tasks: median and best
 tag NAME | tags | diff NAME    snapshot the state; what moved since a snapshot
 wip [N|off]                    Max: warn at task add past N open tasks in a project (kanban)
 links KEY                      a note's [[links]] and backlinks (a [[key]] in a handoff counts as a use)
 appeal TEXT                    a held session's one line to Max (shown on the board; wake clears it)
 amendments [N]                 every config change, who and when (DECK_HOME/amendments.jsonl)
 setlist                        the ready tasks in order with their timeboxes and a running total
 duck TEXT                      rubber duck: say the stuck point; Deck logs it and shows what it already knows
 forget-topic WORDS [--yes]     the notes about a dead idea; --yes (Max) archives them all
 understand TEXT                reverse brief: say what you think you are doing; Deck checks it
 playbook                       flows ranked by done, reopened, lead time, gate pass rate
 corrections [--days N]         notes revised lately: old text and new
 checklist [ID]                 surgical time-out before work: everything that must be true, in one breath
 discharge [ID]                 a drafted handoff (Done / Left / Watch) from what Deck saw
 halflife TAG DAYS|off          Max: memory decay per tag (decisions slow, gotchas fast)
 kaizen TEXT | kaizen           a process fix noticed while working; the list of them
 mm [--days N]                  the weekly look back: reopened, andon, holds, failed runs, revoked (M&M)
 lint [NAME]                    smells in strings: curl|sh, sudo, a lone cd, unfilled {vars}, unconfirmed publish
 weed [--shown N] [--yes]       notes shown N+ times (5) and never opened; --yes (Max) archives them
 86 NAME REASON | 86 NAME --off | 86     Max: take a string off the menu (refused unless --yes)
 cue ID N TEXT                  a cue the brief shows when the task reaches step N
 charged                        tasks ready to go with steps written and none done: cheapest starts
 undo [--list]                  Max, local state only: put back the state before the last change
 scout                          scouting report: shaky strings, hot files, where sessions drift, what fails
 warmup [ID]                    run the task's gate now and log the baseline before work begins
 shipped [--dir D]              last mile: committed, pushed, tracked
 tree                           the task dependency tree (deck after), roots first
 spike ID MIN                   a fixed budget, never extended: past it the brief says report and drop
 triage QID 1|2|3               severity of a queued string; deck queue lists urgent first
 pick ID FROM N                 copy step N of task FROM (or flow FROM) onto task ID
 synonym ALIAS TAG | synonym ALIAS --off    Max: one tag name per idea (note --tag ALIAS saves TAG)
 budget N|off                   Max: gate failures a project may spend in 7 days; past it, the brief says fix only
 scoreboard [--days N]          the week in numbers: tasks, steps, runs, decisions, notes, refusals
 prep                           open tasks and what they lack before they start (steps, paths, gate, intent, timebox)
 chaos [--quick]                break things in a throwaway DECK_HOME; check every hook still fails open
 seed TEXT | seeds | grow SID [--flow F] | seed --drop SID     the seed bank: ideas kept dormant, grown into tasks
 debt TEXT [--weight N] | debt | debt pay BID [NOTE]          technical debt with interest (age x weight)
 promise TEXT --by DATE | promises | promise keep PID          commitments; the brief shows them when due or late
 ferment TEXT [--hours H] | ferment | ferment decide|drop FID  a decision that rests before it is made (24 h)
 predict ID TEXT                pre-register what the task will show; the AAR sets it against what happened
 eta [ID]                       dead reckoning: open steps x pace = minutes left and a finish time
 reconcile [--dir D] [--days N] done tasks with no commit touching their paths: done on paper only?
 audit [ID]                     double entry: each ticked step and its evidence (runs, edits, log lines)
 subtract                       via negativa: strings never run, flows never used, cold notes, stale tasks, old seeds
 serendipity | oblique [WORDS]  the note shown least (break the ranking); a lateral prompt when stuck
 compost                        steps written by hand in 3+ tasks: a flow waiting to be made
 trace STRING                   contact tracing: who edited what between a string's last pass and its break
 lineage [ID]                   which task each task was found during, and what it led to
 ratchet | ratchet add NAME up|down CMD | ratchet check [NAME]   numbers that may only get better (Max adds)
 savepoints on|off | savepoints [ID] | rewind [ID] N   Max: step-done records the git commit; where step N stood
 erratum KEY TEXT | errata [KEY] a correction pinned to a note without rewriting it (deck get shows it)
 churn [--dir D] [--days N]     lines added and removed per day: deletion counts as progress
 lent STRING [DAYS] [--off] | lent   Max: give a string up; asks are refused and counted
 sabbath DAY|off                Max: a weekday no session runs strings
 quorum N|off                   Max: N sessions failing the same string since its last pass pull the andon
 fallow [--weeks N]             projects nobody touched in N weeks (4)
 mycelium [--min N]             unlinked notes that share rare words: candidates for [[links]]
 watershed FILE [--dir D]       the tests that change in the same commits as FILE
 tides [--days N]               log activity by UTC hour: high and low tide
 picklist [ID] [--top N]        the task's files, one per line, most edited first
 rail                           started tasks with time on the rail, oldest first
 tempo [--days N]               step ticks per day; flags a slowing beat
 cost [ID]                      the tasks waiting on this one, all the way down the chain
 gemba SID [N]                  go and see: the last N files a session read or edited
 sham [ID] [--tries N] [--dir D] [CMD]   break the task's code on purpose in a temp worktree; a gate that passes is decorative
 fence on|off                   Max: before a session removes lines, tell it the commit that added them and notes on the file
 hindsight ID [TEXT]            what a failed or parked attempt did achieve, saved as a note recall offers
 predict ID TEXT --p 0.8 | outcome ID yes|no | calibration   forecasts with a probability, judged, scored (Brier)
 (also strings: needs = [tools], insure = true, fallback = NAME, pause = SECONDS; runs record the string's sku;
  a handoff without Done:/Left: or over 400 characters gets a style hint; a Watch: in it is answered first)
 (also: step ID TEXT --expect FILE | --verify: poka-yoke and two-person steps; note KEY TEXT --embargo DATE)
 (also: run NAME --dry, note KEY TEXT --until DATE, decide TEXT --until DATE: sunset clauses, precedent shown)
"""
import os

from deck.base import args as deck_args
from deck.base import core, people, store
from deck.run import runner

HELP = __doc__.split("\n\n", 1)[1]


_flag, _bool, _who, _sid, _json = deck_args.flag, deck_args.boolean, deck_args.who, deck_args.sid, deck_args.out_json


def _task_or_active(s, a) -> dict:
    if a:
        return core._task(s, a[0])
    t = core.session_task(s, _sid())
    if not t:
        raise ValueError("no active task; give an ID")
    return t


def _max_only(what: str) -> bool:
    if runner.is_agent():
        print(f"deck {what}: the user's switch; a session asks the user instead")
        return True
    if not people.is_owner(core.state()):
        print(f"deck {what}: an owner's switch ({people.me()} is a {people.role(core.state())}; deck people)")
        return True
    return False


def _tagdir() -> str:
    d = store.path("tags")
    os.makedirs(d, exist_ok=True)
    return d


def help_(a, as_json):
    from deck.work import crossbred
    from deck.sessions import paid
    print(HELP.rstrip("\n") + "\n" + crossbred.HELP + paid.HELP)
    return 0


COMMANDS = {"more": help_}  # the rest: deck/commands/, one file each


def _more_rounds():
    from deck.work import crossbred
    from deck.sessions import paid
    for more in (crossbred.COMMANDS, paid.COMMANDS):
        COMMANDS.update({k: v for k, v in more.items() if k not in COMMANDS})


_more_rounds()


from deck.interfaces.controlcli import COMMANDS as _CONTROL  # noqa: E402  one action grammar (deck/interfaces/control.py)
COMMANDS.update({k: v for k, v in _CONTROL.items() if k not in COMMANDS})
