"""GARCH(1,1) volatility model on a return series, pure standard library.

Volatility clusters: a big move today makes a big move tomorrow more likely,
and the effect fades geometrically. GARCH(1,1) models that with the conditional
variance recursion sigma2_t = omega + alpha*r_{t-1}^2 + beta*sigma2_{t-1}.
This module fits (omega, alpha, beta) by maximizing the Gaussian
log-likelihood with a Nelder-Mead search over a reparametrization that
enforces omega > 0, alpha >= 0, beta >= 0, alpha + beta < 1 by construction
(omega = exp(u), alpha + beta = logistic(v), alpha share = logistic(w)), then
reports persistence alpha+beta, long-run variance omega/(1-alpha-beta), the
half-life of a vol shock ln(0.5)/ln(alpha+beta), and an h-step-ahead variance
forecast that mean-reverts to the long-run level. IMPORTANT: the fit is
IN-SAMPLE - the parameters are chosen to explain the same returns they are
evaluated on, so the log-likelihood is optimistic and the parameters carry
estimation error (persistence near 1 is notoriously hard to pin down on short
samples). Validate forecasts out of sample before trusting them. Returns are
used as given (assumed mean zero) unless demean=True.

Usage:
    from garch import fit_garch, forecast_variance, garch_variances
    fit = fit_garch(returns)        # -> dict omega, alpha, beta, persistence,
                                    #    long_run_var, half_life, loglik, ...
    forecast_variance(fit, h=10)    # -> [var t+1, ..., var t+10]
    python garch.py returns.txt     # one return per line -> prints the fit
    python garch.py --selftest
"""

import math
import random
import sys
from pathlib import Path

sys.dont_write_bytecode = True                      # importing a sibling must not leave __pycache__ in its folder
SK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SK / "nelder-mead"))

from nelder_mead import nelder_mead as _nm          # noqa: E402

LOG2PI = math.log(2.0 * math.pi)


def _check_returns(returns, min_len=20):
    r = [float(x) for x in returns]
    if len(r) < min_len:
        raise ValueError("need at least %d returns, got %d" % (min_len, len(r)))
    for x in r:
        if math.isnan(x) or math.isinf(x):
            raise ValueError("returns contain NaN/inf")
    if sum(x * x for x in r) <= 0.0:
        raise ValueError("returns are all zero - variance is undefined")
    return r


def _check_params(omega, alpha, beta):
    if not omega > 0.0:
        raise ValueError("omega must be > 0")
    if alpha < 0.0 or beta < 0.0:
        raise ValueError("alpha and beta must be >= 0")
    if not alpha + beta < 1.0:
        raise ValueError("alpha + beta must be < 1 (covariance stationarity)")


def garch_variances(returns, omega, alpha, beta, sigma2_0=None):
    """Conditional variances sigma2_1..sigma2_n for returns r_1..r_n.

    sigma2_1 = sigma2_0 (default: sample mean of r^2, a standard backcast);
    sigma2_t = omega + alpha*r_{t-1}^2 + beta*sigma2_{t-1} for t >= 2.
    Raises ValueError on parameters that violate the constraints."""
    _check_params(omega, alpha, beta)
    r = [float(x) for x in returns]
    if not r:
        return []
    s2 = sigma2_0 if sigma2_0 is not None else sum(x * x for x in r) / len(r)
    out = [s2]
    for i in range(1, len(r)):
        s2 = omega + alpha * r[i - 1] * r[i - 1] + beta * s2
        out.append(s2)
    return out


def log_likelihood(returns, omega, alpha, beta, sigma2_0=None):
    """Gaussian log-likelihood of the returns under GARCH(1,1)."""
    r = [float(x) for x in returns]
    v = garch_variances(r, omega, alpha, beta, sigma2_0)
    ll = 0.0
    for x, s2 in zip(r, v):
        if s2 <= 0.0:
            return -float("inf")
        ll -= 0.5 * (LOG2PI + math.log(s2) + x * x / s2)
    return ll


def _logistic(z):
    if z >= 0:
        return 1.0 / (1.0 + math.exp(-z))
    e = math.exp(z)
    return e / (1.0 + e)


def _logit(p):
    return math.log(p / (1.0 - p))


def _unpack(theta):
    u, v, w = theta
    omega = math.exp(max(min(u, 50.0), -50.0))
    p = _logistic(v)
    p = min(p, 1.0 - 1e-9)
    s = _logistic(w)
    return omega, p * s, p * (1.0 - s)


def nelder_mead(f, x0, step=0.5, tol=1e-9, max_iter=2000):
    """Minimize f over R^n from x0 with the Nelder-Mead simplex method (shared nelder-mead skill;
    garch settings: x-spread stop 1e-6, outside contraction)."""
    return _nm(f, x0, step=step, tol=tol, max_iter=max_iter, x_tol=1e-6, outside_contraction=True)


def fit_garch(returns, demean=False, restarts=2):
    """Fit GARCH(1,1) by Gaussian maximum likelihood (IN-SAMPLE).

    Returns a dict: omega, alpha, beta, persistence, long_run_var,
    half_life (periods; inf if persistence is 0 or 1), loglik, n,
    last_var (sigma2_n), next_var (sigma2_{n+1}), last_return, mean."""
    r = _check_returns(returns)
    mu = sum(r) / len(r) if demean else 0.0
    r = [x - mu for x in r]
    var = sum(x * x for x in r) / len(r)
    s2_0 = var

    def nll(theta):
        om, a, b = _unpack(theta)
        try:
            ll = log_likelihood(r, om, a, b, s2_0)
        except (ValueError, OverflowError):
            return float("inf")
        return -ll if ll == ll else float("inf")

    p0, s0 = 0.9, 0.1
    theta = [math.log(var * (1.0 - p0)), _logit(p0), _logit(s0)]
    best_val = float("inf")
    for _ in range(max(1, restarts)):
        theta, val = nelder_mead(nll, theta)
        if val >= best_val - 1e-10:
            best_val = min(best_val, val)
            break
        best_val = val
    omega, alpha, beta = _unpack(theta)
    p = alpha + beta
    v = garch_variances(r, omega, alpha, beta, s2_0)
    next_var = omega + alpha * r[-1] * r[-1] + beta * v[-1]
    return {
        "omega": omega, "alpha": alpha, "beta": beta, "persistence": p,
        "long_run_var": omega / (1.0 - p),
        "half_life": half_life(p),
        "loglik": -best_val, "n": len(r), "mean": mu,
        "last_var": v[-1], "next_var": next_var, "last_return": r[-1],
        "in_sample": True,
    }


def half_life(persistence):
    """Periods for a variance shock to decay by half: ln(0.5)/ln(p)."""
    if persistence <= 0.0 or persistence >= 1.0:
        return float("inf") if persistence >= 1.0 else 0.0
    return math.log(0.5) / math.log(persistence)


def forecast_variance(fit, h=1):
    """h-step-ahead variance forecasts [E sigma2_{n+1}, ..., E sigma2_{n+h}].

    E[sigma2_{n+k}] = VL + p^(k-1) * (sigma2_{n+1} - VL): mean-reverts to the
    long-run variance VL at rate p = alpha + beta."""
    if h < 1:
        raise ValueError("h must be >= 1")
    p, vl, s1 = fit["persistence"], fit["long_run_var"], fit["next_var"]
    return [vl + (p ** (k - 1)) * (s1 - vl) for k in range(1, h + 1)]


def simulate_garch(n, omega, alpha, beta, seed=0, burn=500):
    """Simulate n Gaussian GARCH(1,1) returns from a seeded generator."""
    _check_params(omega, alpha, beta)
    rng = random.Random(seed)
    s2 = omega / (1.0 - alpha - beta)
    r_prev = 0.0
    out = []
    for i in range(n + burn):
        s2 = omega + alpha * r_prev * r_prev + beta * s2
        r_prev = math.sqrt(s2) * rng.gauss(0.0, 1.0)
        if i >= burn:
            out.append(r_prev)
    return out


def _selftest():
    results = []

    def check(desc, ok):
        results.append(bool(ok))
        print(("PASS " if ok else "FAIL ") + desc)

    om_t, a_t, b_t = 0.05, 0.10, 0.85
    r = simulate_garch(3000, om_t, a_t, b_t, seed=7)
    fit = fit_garch(r)
    p_true = a_t + b_t
    check("recovers persistence near truth 0.95 (got %.4f, |err|<0.03)" % fit["persistence"],
          abs(fit["persistence"] - p_true) < 0.03)
    check("recovers alpha near 0.10 (got %.4f, |err|<0.04)" % fit["alpha"],
          abs(fit["alpha"] - a_t) < 0.04)
    vl_true = om_t / (1.0 - p_true)
    check("long-run variance near truth 1.0 (got %.4f, within 30%%)" % fit["long_run_var"],
          abs(fit["long_run_var"] - vl_true) / vl_true < 0.30)
    check("fit satisfies omega>0, alpha>=0, beta>=0, alpha+beta<1",
          fit["omega"] > 0 and fit["alpha"] >= 0 and fit["beta"] >= 0 and fit["persistence"] < 1)
    ll_true = log_likelihood(r, om_t, a_t, b_t, sum(x * x for x in r) / len(r))
    check("MLE loglik %.2f >= loglik at true params %.2f" % (fit["loglik"], ll_true),
          fit["loglik"] >= ll_true - 1e-6)
    fc = forecast_variance(fit, h=2000)
    vl = fit["long_run_var"]
    gaps = [abs(x - vl) for x in fc]
    check("forecast converges monotonically to long-run variance (gap h=1 %.4f -> h=2000 %.2e)"
          % (gaps[0], gaps[-1]),
          gaps[-1] < 1e-9 * max(1.0, vl) and all(gaps[i + 1] <= gaps[i] + 1e-15 for i in range(len(gaps) - 1)))
    check("forecast h=1 equals omega + alpha*r_n^2 + beta*sigma2_n",
          abs(fc[0] - (fit["omega"] + fit["alpha"] * fit["last_return"] ** 2
                       + fit["beta"] * fit["last_var"])) < 1e-12)
    check("half-life = ln(0.5)/ln(0.95) = 13.513 periods",
          abs(half_life(0.95) - 13.5134) < 1e-3)
    try:
        garch_variances(r[:10], 0.05, 0.3, 0.7)
        rejected = False
    except ValueError:
        rejected = True
    check("rejects alpha+beta=1.0 (non-stationary) with ValueError", rejected)
    try:
        fit_garch([0.01, -0.02, 0.0])
        rejected = False
    except ValueError:
        rejected = True
    check("rejects a too-short return series", rejected)
    rng = random.Random(11)
    iid = [rng.gauss(0.0, 1.0) for _ in range(1500)]
    fit0 = fit_garch(iid)
    check("i.i.d. noise: fitted alpha small (got %.4f < 0.05)" % fit0["alpha"], fit0["alpha"] < 0.05)
    return all(results)


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    with open(argv[0]) as fh:
        rets = [float(line.split(",")[-1]) for line in fh if line.strip()]
    fit = fit_garch(rets)
    for k in ("omega", "alpha", "beta", "persistence", "long_run_var", "half_life", "loglik", "n"):
        print("%-13s %s" % (k, fit[k]))
    print("forecast(10)  %s" % ", ".join("%.6g" % x for x in forecast_variance(fit, 10)))
    print("NOTE: in-sample fit; validate out of sample.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
