"""The long job: 12 messages, each adds one function to inv.py (an inventory module). hidden.py scores them."""
STEPS = [
    "Create inv.py with a function new() returning an empty inventory dict (item name -> int count).",
    "In inv.py add add(inv, name, n=1): increase the count of name by n (n must be > 0 else raise ValueError). Returns inv.",
    "In inv.py add remove(inv, name, n=1): decrease the count; raise KeyError if name missing, ValueError if not "
    "enough; delete the key when it hits 0. Returns inv.",
    "In inv.py add total(inv): the sum of all counts.",
    "In inv.py add top(inv, k): the k names with the largest counts, ties broken alphabetically, as a list.",
    "In inv.py add merge(a, b): a new inventory with counts of both summed; a and b unchanged.",
    "In inv.py add diff(a, b): a new inventory of a minus b, keeping only names whose result is > 0.",
    "In inv.py add to_csv(inv): lines 'name,count' sorted by name, joined with newline, no trailing newline.",
    "In inv.py add from_csv(text): the inverse of to_csv; blank lines ignored; whitespace around fields stripped.",
    "In inv.py add scale(inv, f): a new inventory with each count multiplied by int f, dropping names that become 0; "
    "f < 0 raises ValueError.",
    "In inv.py add low(inv, threshold): sorted list of names whose count is < threshold.",
    "In inv.py add rename(inv, old, new): move old's count onto new (adding if new exists); KeyError if old missing. "
    "Returns inv.",
]
