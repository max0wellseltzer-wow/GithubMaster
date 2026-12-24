<!-- rank 16; operator transposon (L2); generation 1; parents: hook:memory_cloud x piece:claims.numbers; roots: hook:memory_cloud, piece:claims.numbers; fitness 0.3121 = novelty 0.654 x heredity 0.441 x (0.6 + density 0.484) x (1 + outcross 0.0) -->
# cloud
"""At Stop, say which memory notes a cloud session would lose: written here, not committed, or committed, not pushed.
Stop hook:  python -S -B .claude/hooks/memory_cloud.py
python memory_cloud.py --selftest
python memory_cloud.py --say <repo> [folder ...]       what it would say now, to see it by hand
A cloud session keeps only what is pushed (finding 10 of ticket 18): a note written under memory/ and left
uncommitted is gone with the container. memory.base already writes the notes inside the repo; this adds the one
thing that is missing, a line at the end of a turn that names what is not safe yet. It is a systemMessage: the
owner sees it, the model's context gets no token from it. It never commits, never pushes, never blocks, and exits 0
on every path (not a git repo, no folder, a broken event, git missing). Said once per session for the same set of
files; a changed set is said again.
python install.py --selftest
The folders are the folders of config/memory-types.txt (`type = folder`, memory.base's file), else memory/ when it
exists. Uncommitted: git status of those folders (untracked files included). Not pushed: commits in @{u}..HEAD that
touch them; with no upstream branch that count is not known and only the uncommitted part is said.
State: one small file per session in the system temp folder. Standard library only.
HOME = Path(tempfile.gettempdir()) / "ghm-memory-cloud"
SHOWN = 3                                                     # file names in the line; the rest is a count
def run(repo: Path, *args: str) -> str | None:
Install the number-claim check (claims_numbers.py): a figure in the last reply that no output ever showed is sent back once.
done = subprocess.run(["git", "-c", "core.quotepath=false", "-C", str(repo), *args], capture_output=True,
text=True, encoding="utf-8", errors="replace", timeout=20)
python <GithubMaster>/loadout/checks/claims/claims.numbers/install.py <repo>
except (OSError, subprocess.SubprocessError):
return done.stdout if done.returncode == 0 else None
def memory_folders(repo: Path) -> list[str]:
