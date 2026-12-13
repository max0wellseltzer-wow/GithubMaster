"""clamp: keep a number inside [low, high]."""


def clamp(value, low, high):
    return max(low, min(value, high))
