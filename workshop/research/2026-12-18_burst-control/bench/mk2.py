"""Fresh-burst arms: state passes only through plan.md and the files on disk."""
M = ["Read spec.md. Write your implementation plan as a short numbered list into plan.md. Do not write code yet.",
     "Implement plan.md (rules in spec.md) in dur.py.",
     "Write test_dur.py covering every rule in spec.md, run it with python, fix dur.py until it passes. Reply DONE."]
ARMS = {"A2": ["", "", ""],
        "E": ["@ effort=high think=on tools=read", "@ fresh=yes effort=low think=off tools=edit",
              "@ fresh=yes effort=low think=off tools=edit"],
        "F": ["@ tools=edit", "@ fresh=yes tools=edit", "@ fresh=yes tools=edit"]}
for arm, heads in ARMS.items():
    blocks = [(h + "\n" if h else "") + m for h, m in zip(heads, M)]
    open(f"/tmp/bb/job_{arm}.txt", "w").write("\n---\n".join(blocks) + "\n")
