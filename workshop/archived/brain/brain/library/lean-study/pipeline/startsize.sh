#!/bin/bash
# startsize.sh: how many tokens does one trivial headless reply cost under each way of starting? One run at a time.
cd /c/Autotrade || exit 1
run() {
  name="$1"; shift
  /usr/bin/env claude -p "Reply with the single word OK." "$@" --output-format json --no-session-persistence 2>/dev/null | python -I -c "
import json,sys
try:
    r=json.load(sys.stdin); u=r.get('usage') or {}
    print(f\"{sys.argv[1]:46} ctx {u.get('input_tokens',0)+u.get('cache_creation_input_tokens',0)+u.get('cache_read_input_tokens',0):7} write {u.get('cache_creation_input_tokens',0):7} read {u.get('cache_read_input_tokens',0):7} out {u.get('output_tokens',0):5} turns {r.get('num_turns')} result {str(r.get('result'))[:30]!r}\")
except Exception as e:
    print(sys.argv[1],'NO-RESULT',e)
" "$name"
}
run "default"
run "agent lean-reader" --agent lean-reader
run "tools Read,Write" --tools Read,Write
run "agent lean-reader + exclude-dynamic" --agent lean-reader --exclude-dynamic-system-prompt-sections
run "bare" --bare
run "bare + tools Read,Write" --bare --tools Read,Write
run "bare + tools + short system prompt" --bare --tools Read,Write --system-prompt "You read files and write digests."
