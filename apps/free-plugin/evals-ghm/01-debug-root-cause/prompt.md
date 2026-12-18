---
max_turns: 6
allowed_tools: [Skill, Read]
tags: [coding]
---

ghm My Python script crashes and I don't get why. Here's the code and the error:

```python
def average(scores):
    total = 0
    for s in scores:
        total += s
    return total / len(scores)

data = {"alice": [90, 85], "bob": []}
for name, s in data.items():
    print(name, average(s))
```

```
alice 87.5
Traceback (most recent call last):
  File "grades.py", line 9, in <module>
    print(name, average(s))
  File "grades.py", line 5, in average
    return total / len(scores)
ZeroDivisionError: division by zero
```
What's wrong and how do I fix it?
