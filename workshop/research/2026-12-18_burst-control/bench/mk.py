"""Writes the four job arms into /tmp/bb."""
M = ["Read spec.md. Reply with your implementation plan as a short numbered list. Do not write code yet.",
     "Implement the plan in dur.py.",
     "Write test_dur.py covering every rule in spec.md, run it with python, fix dur.py until it passes. Reply DONE."]
ARMS = {"A": ["", "", ""],
        "B": ["@ effort=low"] * 3,
        "C": ["@ effort=high think=on tools=read", "@ effort=low think=off tools=edit", "@ effort=low think=off tools=edit"],
        "D": ["@ effort=high think=on tools=edit", "@ effort=low think=off tools=edit", "@ effort=low think=off tools=edit"]}
for arm, heads in ARMS.items():
    blocks = [(h + "\n" if h else "") + m for h, m in zip(heads, M)]
    open(f"/tmp/bb/job_{arm}.txt", "w").write("\n---\n".join(blocks) + "\n")
