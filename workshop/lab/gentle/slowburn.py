"""slowburn: three laws of hardware where the same work, done slower, costs less. Arithmetic, not a measurement,
and not a measurement of the machines Claude runs on.

    a chip      switching energy per step goes with speed squared (voltage follows speed), and standing power is
                paid for every second the work takes: energy(speed) = moving * speed^2 + standing / speed
    a battery   Peukert's law (1897): drawn at a lower current it delivers more charge in all
    a switch    charging a capacitor slowly through a resistor loses less than doing it at once

What is counted: energy for the same work, full speed = 1. The gentle side is the lowest point of the chip's
curve (never above full speed), so it cannot come out MORE: LESS here says where the minimum sits, and is not a
contest the gentle side could have lost. The standing power is taken as fixed; where it falls with voltage too,
there is no best speed and slower is always cheaper. The battery and switch rows are side notes, not counted."""
from __future__ import annotations

import math

KIND = "engineering law"
DIAL = "speed"
BET = ("With a fifth of full-speed power standing, half speed does the same work for 40% less energy, and a tenth "
       "of full speed costs double. There is a best speed, and it is not the slowest.")
MEANS = ("What a session carries every turn (its context) is standing power: it punishes slowness. Slowing pays "
         "only where a step costs less when taken slower; where nothing in a session does that, this arithmetic "
         "says do not slow down.")

STANDING = 0.2        # the share of full-speed power that is spent whether or not anything moves


def energy(speed: float) -> float:
    return (1 - STANDING) * speed ** 2 + STANDING / speed


def model(quick: bool = False) -> dict:
    best = min(1.0, (STANDING / (2 * (1 - STANDING))) ** (1 / 3))     # over two thirds standing, full speed is the best speed
    low, high = 1e-6, best                      # below `best` the curve only rises: find where it passes full speed's 1
    for _ in range(60):
        low, high = ((low + high) / 2, high) if energy((low + high) / 2) > 1 else (low, (low + high) / 2)
    dearer = high
    slow_charge = lambda times: 2 / times * (1 - (1 - math.exp(-times)) / times)      # loss against charging at once
    rows = [(f"chip at speed {speed:.2f} (takes {1 / speed:.1f}x as long)", f"{energy(speed):.2f}")
            for speed in (1.0, 0.8, best, 0.35, 0.2, 0.1)]
    rows += [("side note, not counted: battery drawn at half the current (Peukert, k = 1.2): charge delivered "
              f"(higher is better; takes {0.5 ** -1.2:.1f}x as long)", f"{0.5 ** (1 - 1.2):.2f}"),
             ("side note, not counted: switch, supply ramped up over 10 time constants: energy lost", f"{slow_charge(10):.2f}"),
             ("side note, not counted: switch, supply ramped up over 100 time constants: energy lost", f"{slow_charge(100):.2f}")]
    return {"urgent": 1.0, "gentle": energy(best), "unit": "energy for the same work (full speed = 1; gentle is the best speed, by definition)",
            "price": f"{1 / best:.1f}x the time", "rows": rows,
            "edge": f"cheapest at speed {best:.2f}; below speed {dearer:.2f} ({1 / dearer:.1f}x the time) it costs more than "
                    f"full speed; at a tenth, {energy(0.1):.2f}x. The size of the saving is a readout of the standing "
                    f"share ({STANDING}): none at two thirds and over"}
