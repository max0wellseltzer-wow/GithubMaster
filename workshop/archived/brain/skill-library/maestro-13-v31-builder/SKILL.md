---
name: maestro-13-v31-builder
description: Maestro 13 of 13 - the patch tool that makes the Maestro v3.1 build (patch_v31.py) from a v3 maestro.py. Not a Maestro itself. Use only when the user asks for maestro 13, the v31 builder, or to rebuild or study Maestro v3.1.
---

# Maestro 13: v31 builder (patch_v31)

patch_v31.py (byte copy of skill-maestro-workspace/patch_v31.py) edits a v3 maestro.py in place into v3.1:
state moved out of the skill folder to ~/.claude/skill-maestro-state, full-text index and network cached by library
snapshot hash, `--quick`, `--budget N` lines shared by water-filling, and the `selfcheck` pipeline command.
maestro_v3_pre_b.py is the v3 input it applies to (byte copy from the workspace).

    cp maestro_v3_pre_b.py ../maestro-v31-build/maestro.py      # any folder inside skill-library
    python patch_v31.py ../maestro-v31-build/maestro.py         # prints "v3.1 patched"
    python ../maestro-v31-build/maestro.py --selftest           # SELFTEST PASS 13/13

The result matches the workspace's maestro_v31.py except 20 diff lines made by hand afterwards (the tuned WEIGHTS
from tune_v3.py, the phase check reading OPEN/NEEDS_MAX, one plan card per card in the contextualizer).
