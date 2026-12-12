"""homeostasis - a feedback controller that holds a setpoint against disturbance (backs homeostasis).

Fascination: biological homeostasis. Your body holds 37C against a cold wind by sensing the error and acting to
cancel it - negative feedback. A PI controller is the engineering version: the Proportional term reacts to the
current error, the Integral term erases any steady offset a constant disturbance would otherwise leave. This
provides the controller and a tiny plant simulation so you can see it converge to a target and reject a push -
useful for auto-tuning a rate/throttle/worker-count toward a goal. Pure stdlib.

    from homeostasis import PI, simulate
    python homeostasis.py --selftest   # 6/6; converges to setpoint; the I term erases a disturbance offset
"""
from __future__ import annotations

import sys


class PI:
    """Proportional-Integral controller. step(measurement) -> control output driving measurement to setpoint."""

    def __init__(self, setpoint: float, kp: float, ki: float):
        self.sp, self.kp, self.ki = setpoint, kp, ki
        self.integral = 0.0

    def step(self, measurement: float) -> float:
        err = self.sp - measurement
        self.integral += err
        return self.kp * err + self.ki * self.integral


def simulate(setpoint: float, kp: float, ki: float, steps: int = 300,
             disturbance: float = 0.0, plant_gain: float = 0.2) -> dict:
    """Run the controller against a simple integrating plant: y <- y + plant_gain*u + disturbance each step.
    Returns the final value, final error, and the trajectory. With kp=ki=0 (no control) y never moves."""
    y = 0.0
    ctrl = PI(setpoint, kp, ki)
    traj = []
    for _ in range(steps):
        u = ctrl.step(y)
        y = y + plant_gain * u + disturbance
        traj.append(y)
    return {"final": y, "final_error": setpoint - y, "trajectory": traj}


def _selftest() -> bool:
    ok = {}
    # pure P control, no disturbance -> converges to the setpoint
    r = simulate(10, kp=0.5, ki=0.0)
    ok["converges to the setpoint"] = (abs(r["final_error"]) < 0.1)
    # a constant disturbance leaves pure-P with a steady offset it cannot erase
    rp = simulate(10, kp=0.5, ki=0.0, disturbance=-0.4)
    ok["pure-P leaves a steady-state offset under disturbance"] = (abs(rp["final_error"]) > 0.3)
    # the integral term erases that offset
    ri = simulate(10, kp=0.5, ki=0.05, disturbance=-0.4)
    ok["the I term rejects the disturbance (offset erased)"] = (abs(ri["final_error"]) < 0.2)
    # no control -> the value never leaves 0
    rn = simulate(10, kp=0.0, ki=0.0)
    ok["without control the value never reaches the setpoint"] = (rn["final"] == 0.0)
    ok["the controller actually moved the plant"] = (r["final"] > 9.0)
    ok["the trajectory ends near the setpoint"] = (abs(r["trajectory"][-1] - 10) < 0.1)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    print(f"  P final={r['final']:.3f}; P+disturbance err={rp['final_error']:.3f}; PI+disturbance err={ri['final_error']:.3f}")
    return all(ok.values())


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print("homeostasis is a library: from homeostasis import PI, simulate")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
