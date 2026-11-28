# Proposed ~/.config/git/git-prompt.sh (Max to apply; the permission system refused Claude's write to a shell start-up file).
# Git for Windows reads that file instead of the body of /etc/profile.d/git-prompt.sh. Same prompt in Max's own windows; shells
# with no prompt (Claude Code's) skip it, so they stop printing the "git-completion.bash: No such file" line. Undo: delete it.
case $- in *i*) ;; *) return 0 2>/dev/null ;; esac
PS1='\[\033]0;$TITLEPREFIX:$PWD\007\]\n\[\033[32m\]\u@\h \[\033[35m\]$MSYSTEM \[\033[33m\]\w'
if test -n "$BASH_VERSION" && test -z "$WINELOADERNOEXEC"
then
	GIT_EXEC_PATH="$(git --exec-path 2>/dev/null)"
	COMPLETION_PATH="${GIT_EXEC_PATH%/libexec/git-core}"
	COMPLETION_PATH="${COMPLETION_PATH%/lib/git-core}"
	COMPLETION_PATH="$COMPLETION_PATH/share/git/completion"
	if test -f "$COMPLETION_PATH/git-prompt.sh"
	then
		test -f "$COMPLETION_PATH/git-completion.bash" && . "$COMPLETION_PATH/git-completion.bash"
		. "$COMPLETION_PATH/git-prompt.sh"
		PS1="$PS1"'\[\033[36m\]`__git_ps1`'
	fi
fi
PS1="$PS1"'\[\033[0m\]\n$ '
