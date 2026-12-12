#!/bin/bash
# read_one.sh: one headless lean-reader over one bundle file, digest to a file. usage: bash read_one.sh <scratchpad> <prompt-file> <name>
# Prints the run's size and cost: first-reply context comes from its transcript-free JSON result.
SP="$1"; PROMPT="$2"; NAME="$3"; mkdir -p "$SP/digests" "$SP/runs"
cd /c/Autotrade || exit 1
claude -p "$(cat "$PROMPT")" --agent lean-reader ${EXTRA:-} --allowedTools "Read,Write" --add-dir "$(cygpath -w "$SP")" \
  --output-format json --no-session-persistence > "$SP/runs/$NAME.json" 2> "$SP/runs/$NAME.err"
python -I - "$SP/runs/$NAME.json" "$NAME" <<'PY'
import json, sys
try:
    r = json.load(open(sys.argv[1], encoding="utf-8"))
except Exception as e:
    print(sys.argv[2], "NO-RESULT", e); raise SystemExit
u = r.get("usage") or {}
print(sys.argv[2], "turns", r.get("num_turns"), "input", u.get("input_tokens"), "write", u.get("cache_creation_input_tokens"),
      "read", u.get("cache_read_input_tokens"), "output", u.get("output_tokens"), "usd", round(r.get("total_cost_usd") or 0, 3),
      "err", r.get("is_error"), "|", (r.get("result") or "")[:160].replace("\n", " "))
PY
