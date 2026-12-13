"""crowd: 200 clients all want one answer from a server that can give 10 a tick; the rest are refused and must
ask again. In a hurry: ask again on the very next tick. Patient: wait longer after each refusal, a random time up
to double the last (exponential backoff with full jitter). What is counted: requests sent until all are served."""
from __future__ import annotations

import random

KIND = "experiment (queue)"
DIAL = "spacing"
BET = ("Clients that wait longer after each refusal send fewer than a third of the requests of clients that ask "
       "again at once, and take more than twice as long to all be served.")
MEANS = ("After a refusal, the wait alone saves nothing: clients that all wait the same time all come back "
         "together and are refused together. What saves is not coming back at the same moment as everyone else.")

CLIENTS, SEATS, LONGEST = 200, 10, 64


WAYS = ("ask again at once", "wait double each time, all the same", "wait double each time, a random share of it")


def storm(rng: random.Random, way: str) -> tuple[int, int]:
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
                longest = min(LONGEST, 2 ** refused[client])
                due[client] = tick + 1 + (0 if way == WAYS[0] else longest - 1 if way == WAYS[1] else rng.randrange(longest))
        tick += 1
    return sent, tick


def model(quick: bool = False) -> dict:
    rng, sent, ticks = random.Random(5), {way: [] for way in WAYS}, {way: [] for way in WAYS}
    for _ in range(6 if quick else 12):
        for way in WAYS:
            requests, took = storm(rng, way)
            sent[way].append(requests)
            ticks[way].append(took)
    mean = lambda numbers: sum(numbers) / len(numbers)      # noqa: E731
    return {"urgent": mean(sent[WAYS[0]]), "gentle": mean(sent[WAYS[2]]), "runs": (sent[WAYS[0]], sent[WAYS[2]]),
            "unit": "requests sent to serve 200 clients",
            "price": f"{mean(ticks[WAYS[2]]):.0f} ticks to serve everyone, against {mean(ticks[WAYS[0]]):.0f}",
            "edge": "the hurried crowd finishes in the fewest ticks there can be (200 / 10): patience buys requests with "
                    "time. And the wait without the random share buys nothing: as many requests, and far longer",
            "rows": [(way, f"{mean(sent[way]):,.0f} requests, {mean(ticks[way]):,.0f} ticks") for way in WAYS]}
