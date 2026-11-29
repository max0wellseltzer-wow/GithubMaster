#!/bin/sh
# Assay as a git pre-commit hook: advisory by default. A template; nothing installs it.
# To use: copy to .git/hooks/pre-commit and make it executable. Set ASSAY_STRICT=1 to refuse a commit that breaks a law.
ASSAY="${ASSAY:-brain/assay/assay.py}"
[ -f "$ASSAY" ] || exit 0
python -I -B "$ASSAY" check --min 3
code=$?
if [ "$code" -eq 1 ] && [ "${ASSAY_STRICT:-0}" = "1" ]; then
  echo "assay: commit refused (ASSAY_STRICT=1). If the break is intended, say so in the message and commit with ASSAY_STRICT=0."
  exit 1
fi
exit 0
