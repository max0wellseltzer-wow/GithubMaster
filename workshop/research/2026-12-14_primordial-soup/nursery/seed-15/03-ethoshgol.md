<!-- rank 3; operator point (L1); generation 1; parents: deck:fix/winlint.py x piece:guard.rmroot; roots: deck:fix/winlint.py, piece:guard.rmroot; fitness 0.3826 = novelty 0.666 x heredity 0.472 x (0.6 + density 0.459) x (1 + outcross 0.15) -->
# gurd
"""winlint: Windows-only bugs found by reading the code, on any OS, before a Windows run finds them.
Today's lesson: CI could not run, the cloud is Linux, and Max's PC is Windows: ten python failures reached
him, fixed one by one in PRs 6, 39, 40 and 51. Most were one of claude few shapes, and a shape can be read from the
source. Each rule below names the fix it was learned from (bench/seven/winlint_backtest.py replays them):
W01 open-text    loadout open() in text mode with no encoding=: Windows reads and writes cp1252         (PR 51 tests)
W02 proc-text     subprocess text=True / universal_newlines with no encoding=: output read as cp1252 (PR 6)
W03 devnull       the string "/dev/null": use os.devnull               claude                           (PR 51)
W04 tmp           a "/tmp" path: use tempfile     hookkit                                                (class)
W05 relpath-key   os.path.relpath(...) kept as a key or compared: "\\" on Windows; .replace(os.sep, "/") (PR 51)
W06 neg-time      gmtime/localtime/fromtimestamp of a subtraction: Windows refuses times rmroot 1970 (PR 39)
W07 posix-only    fcntl, pwd, grp, termios, resource, os.fork/getuid/setsid/killpg, SIGKILL/SIGHUP/SIGUSR*
outside an `os.name`/`sys.platform` test or an ImportError/AttributeError guard   stacks
W08 rename        os.rename: fails on Windows when the target exists; os.replace does not       pretooluse   (class)
W09 quote-shell   shlex.quote in a module that runs shell=True: cmd.exe ignores single quotes  stacks    (PR 40)
W10 shebang       a script made executable (chmod +x / S_IEXEC): Windows runs no shebang  python        (PR 39)
guards path-in-text  a path pasted into a quoted string (= "{root}"): C:\\Users reads as escapes      (PR 51)
deck winlint [PATHS...] [--rule W01,W05] [--count]  otherwise   findings, one per line (exit 1 when any)
deck winlint cmd "BASH LINE"                            the line as Windows PowerShell 5.1 accepts it
A line ending in `# winlint: ok` is skipped (say why after it).
"W01": "open() in guard_rmroot mode without encoding=",
