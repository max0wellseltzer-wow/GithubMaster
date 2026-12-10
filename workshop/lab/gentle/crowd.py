"""crowd: 200 clients all want one answer from a server that can give 10 a tick; the rest are refused and must
ask again. In a hurry: ask again on the very next tick. Patient: wait longer after each refusal, a random time up
to double the last (exponential backoff with full jitter). What is counted: requests sent until all are served."""
from __future__ import annotations

import random

KIND = "experiment (queue)"
DIAL = "spacing"
BET = ("Clients that wait longer after each refusal send fewer than a third of the requests of clients that ask "
       "again at once, and take more than twice as long to all be served.")
MEANS = "After a failure, do not retry at once: the same call into the same state fails the same way."

CLIENTS, SEATS, LONGEST = 200, 10, 64


def storm(rng: random.Random, patient: bool) -> tuple[int, int]:
    """(requests sent, ticks until every client was served)."""
    due, refused, sent, tick = dict.fromkeys(range(CLIENTS), 0), dict.fromkeys(range(CLIENTS), 0), 0, 0
    while due:
        here = [client for client, when in due.items() if when <= tick]
        sent += len(here)
        served = set(rng.sample(here, min(SEATS, len(here))))
        for client in here:
            if client in served:
                del due[client]
            else:
                refused[client] += 1
                due[client] = tick + 1 + (rng.randrange(min(LONGEST, 2 ** refused[client])) if patient else 0)
        tick += 1
    return sent, tick


def model(quick: bool = False) -> dict:
    rng, sent, ticks = random.Random(5), ([], []), ([], [])
    for _ in range(6 if quick else 12):
        for side, patient in enumerate((False, True)):
            requests, took = storm(rng, patient)
            sent[side].append(requests)
            ticks[side].append(took)
    hurry, slow = (sum(side) / len(side) for side in ticks)
    return {"urgent": sum(sent[0]) / len(sent[0]), "gentle": sum(sent[1]) / len(sent[1]), "runs": sent,
            "unit": "requests sent to serve 200 clients", "price": f"{slow:.0f} ticks to serve everyone, against {hurry:.0f}",
            "edge": "the hurried crowd finishes in the fewest ticks there can be (200 / 10): patience buys requests with time"}
