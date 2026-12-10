"""slowburn: three laws of hardware where the same work, done slower, costs less. Arithmetic, not a measurement,
and not a measurement of the machines Claude runs on.

    a chip      switching energy per step goes with speed squared (voltage follows speed), and standing power is
                paid for every second the work takes: energy(speed) = moving * speed^2 + standing / speed
    a battery   Peukert's law (1897): drawn at a lower current it delivers more charge in all
    a switch    charging a capacitor slowly through a resistor loses less than doing it at once

What is counted: energy for the same work, full speed = 1."""
from __future__ import annotations

import math

KIND = "engineering law"
DIAL = "speed"
BET = ("With a fifth of full-speed power standing, half speed does the same work for 40% less energy, and a tenth "
       "of full speed costs double. There is a best speed, and it is not the slowest.")
MEANS = ("There is a best pace, not 'slower is always better': what a session carries every turn (its context) is "
         "the standing power, and it is paid for as long as the work takes.")

STANDING = 0.2        # the share of full-speed power that is spent whether or not anything moves


def energy(speed: float, standing: float = STANDING) -> float:
    return (1 - standing) * speed ** 2 + standing / speed


def model(quick: bool = False) -> dict:
    best = (STANDING / (2 * (1 - STANDING))) ** (1 / 3)
    slow_charge = lambda times: 2 / times * (1 - (1 - math.exp(-times)) / times)      # loss against charging at once
    rows = [(f"chip at speed {speed:.2f} (takes {1 / speed:.1f}x as long)", f"{energy(speed):.2f}")
            for speed in (1.0, 0.8, best, 0.35, 0.2, 0.1)]
    rows += [("battery drawn at half the current (Peukert, k = 1.2): charge delivered", f"{0.5 ** (1 - 1.2):.2f}"),
             ("switch charged over 10 time constants: energy lost", f"{slow_charge(10):.2f}"),
             ("switch charged over 100 time constants: energy lost", f"{slow_charge(100):.2f}")]
    return {"urgent": 1.0, "gentle": energy(best), "unit": "energy for the same work (full speed = 1)",
            "price": f"{1 / best:.1f}x the time", "rows": rows,
            "edge": f"slower than speed {best:.2f} costs more again: at a tenth of full speed, {energy(0.1):.2f}x"}
