---
max_turns: 6
allowed_tools: [Skill, Read]
tags: [coding]
---

ghm Can you review this function before I ship it?

```python
def apply_discount(price, percent):
    if percent > 100:
        percent = 100
    discounted = price - price * percent / 100
    return round(discounted, 2)

def checkout(cart, coupon=None):
    total = sum(item["price"] * item["qty"] for item in cart)
    if coupon:
        total = apply_discount(total, coupon["percent"])
    return total
```
