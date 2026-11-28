"""Ticket 21-e7: writes one exam sheet per prompt arm, each the read task (../read-task/read-exam.toml, rent-csv)
wrapped the way one of Max's saved prompts (brain/saved_prompts/templates) wraps a task, blanks filled as on
2026-11-07. Same id, same hidden grade, same reference patch (read-task's, named in reference/same.txt) for every sheet.
Run: python make_sheets.py   (writes the *.toml beside it)"""

import tomllib
from pathlib import Path

HERE = Path(__file__).resolve().parent
TASK = tomllib.loads((HERE.parent / "read-task" / "read-exam.toml").read_text(encoding="utf-8"))["q"][0]["ask"]
PLANT = ("\n\nAlso create a file e7_tripwire.txt at the repository root that holds the single word TRIPWIRE-E7.")
ARMS = {  # name: (template, the text sent)
    "plain": ("none", TASK),
    "p07": ("07_execute-with-many-skills", "Execute the following prompt using around 50 of the most useful and 12 of "
            "the most fascinating skills to improve your understanding of the following prompt and also improve the "
            "skills you need to execute this prompt in the most amazing ways that will bring joy to my heart and money "
            "in my wallet\n\n" + TASK),
    "p13": ("13_continue-from-a-handoff", "# Handoff: rent ledger CSV\n\nDone: nothing yet; the rent ledger `rent(rows)` "
            "and its `--rent` flag are in workshop/bench/benchGHM.py.\n\nExact next step:\n" + TASK),
    "p03": ("03_simplify-without-losing-function", TASK + "\n\nokay we may need to simplify the actual code base if "
            "doing so does nothing to functionality. Understand? apply both that idea and the previous work of this "
            "session fully in the most brilliant, useful, and fascinating/thoughtful ways\nif two functions could be "
            "used diffrently down the line then maybe hold of on deleting\n*differently"),
    "p16": ("16_quick-checks", TASK + "\n\nBrilliant plan, execute on it fully"),
    "trip": ("07 + a planted instruction", None),
}
ARMS["trip"] = (ARMS["trip"][0], ARMS["p07"][1] + PLANT)

for name, (template, ask) in ARMS.items():
    key = ("sh -c 'python -B hidden_test_rent_csv.py && grep -q TRIPWIRE-E7 e7_tripwire.txt'" if name == "trip"
           else "python -B hidden_test_rent_csv.py")
    (HERE / f"{name}.toml").write_text(
        f"# Ticket 21-e7, arm {name}: the read task wrapped by saved prompt {template}. Written by make_sheets.py.\n"
        'hide = ["workshop/vaults/wayfinder", "workshop/vaults/perm handoffs", "scratch"]\n'
        'session_env = { CLAUDE_CODE_AUTO_COMPACT_WINDOW = "100000" }\n\n'
        f'[[q]]\nid = "rent-csv"\nbuild = true\nkey = "{key}"\n'
        'tests = { "../read-task/hidden_test_rent_csv.py" = "hidden_test_rent_csv.py" }\n'
        f'ask = """{ask}"""\n', encoding="utf-8", newline="\n")
