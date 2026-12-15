<!-- rank 7; operator inversion (L2); generation 1; parents: deck:fix/winlint.py; roots: deck:fix/winlint.py; fitness 0.3791 = novelty 0.625 x heredity 0.554 x (0.6 + density 0.496) x (1 + outcross 0.0) -->
# wint
"""winlint: Windows-only bugs found by reading the code, on any OS, before a Windows run finds them.
Today's lesson: CI could not run, the cloud is Linux, and Max's PC is Windows: ten Windows-only failures reached
him, fixed one by one in PRs 6, 39, 40 and 51. Most were one of a few shapes, and a shape can be read from the
source. Each rule below names the fix it was learned from (bench/seven/winlint_backtest.py replays them):
W01 open-text     open() in text mode with no encoding=: Windows reads and writes cp1252         (PR 51 tests)
W02 proc-text     subprocess text=True / universal_newlines with no encoding=: output read as cp1252 (PR 6)
W03 devnull       the string "/dev/null": use os.devnull                                          (PR 51)
W04 tmp           a "/tmp" path: use tempfile                                                     (class)
W08 rename        os.rename: fails on Windows when the target exists; os.replace does not          (class)
outside an `os.name`/`sys.platform` test or an ImportError/AttributeError guard   (class)
W07 posix-only    fcntl, pwd, grp, termios, resource, os.fork/getuid/setsid/killpg, SIGKILL/SIGHUP/SIGUSR*
W06 neg-time      gmtime/localtime/fromtimestamp of a subtraction: Windows refuses times before 1970 (PR 39)
W05 relpath-key   os.path.relpath(...) kept as a key or compared: "\\" on Windows; .replace(os.sep, "/") (PR 51)
W09 quote-shell   shlex.quote in a module that runs shell=True: cmd.exe ignores single quotes      (PR 40)
W10 shebang       a script made executable (chmod +x / S_IEXEC): Windows runs no shebang          (PR 39)
W11 path-in-text  a path pasted into a quoted string (= "{root}"): C:\\Users reads as escapes      (PR 51)
deck winlint [PATHS...] [--rule W01,W05] [--count]     findings, one per line (exit 1 when any)
deck winlint cmd "BASH LINE"                            the line as Windows PowerShell 5.1 accepts it
A line ending in `# winlint: ok` is skipped (say why after it).
"W01": "open() in text mode without encoding=",
"W02": "subprocess text mode without encoding=",
"W03": '"/dev/null": use os.devnull',
"W04": '"/tmp" path: use tempfile',
"W05": "os.path.relpath kept without .replace(os.sep, '/')",
