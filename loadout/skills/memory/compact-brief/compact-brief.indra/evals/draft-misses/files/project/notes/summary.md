# Session summary

We spent the afternoon on the invoice export. The export now writes CSV and the old
writer is gone. Here is everything we did, copied from the session:

def write_csv(rows):
    with open("out.csv", "w") as fh:
        for row in rows:
            fh.write(",".join(row) + "\n")

Decisions:
- Use the standard csv module.
- Keep the old JSON export for the finance team.
- Drop the Excel writer.

Details: see src/export.py and src/old_excel.py.
