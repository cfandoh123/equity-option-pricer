"""Binomial-tree pricing supporting European, Bermudan and American exercise.

Three lattice parameterisations are provided:

* ``crr``  - Cox-Ross-Rubinstein (the textbook u = e^{sigma sqrt(dt)} tree)
* ``jr``   - Jarrow-Rudd (equal-probability tree)
* ``lr``   - Leisen-Reimer (Peizer-Pratt inversion; converges far faster and
             smoother for European options, which is why it is the default)
"""
from __future__ import annotations

import math

import numpy as np

from .instrument import Option, OptionType, ExerciseStyle


def _peizer_pratt(z: float, n: int) -> float:
    """Peizer-Pratt method-2 inversion of the normal CDF used by Leisen-Reimer."""
    c = 1.0 if z >= 0 else -1.0
    e = (z / (n + 1.0 / 3.0 + 0.1 / (n + 1.0))) ** 2 * (n + 1.0 / 6.0)
    return 0.5 + c * 0.5 * math.sqrt(1.0 - math.exp(-e))


def _tree_params(opt: Option, n: int, method: str):
    dt = opt.maturity / n
    disc = math.exp(-opt.rate * dt)
    growth = math.exp((opt.rate - opt.dividend) * dt)      # forward per step

    if method == "crr":
        u = math.exp(opt.volatility * math.sqrt(dt))
        d = 1.0 / u
        p = (growth - d) / (u - d)
    elif method == "jr":
        drift = (opt.rate - opt.dividend - 0.5 * opt.volatility ** 2) * dt
        u = math.exp(drift + opt.volatility * math.sqrt(dt))
        d = math.exp(drift - opt.volatility * math.sqrt(dt))
        p = 0.5
    elif method == "lr":
        if n % 2 == 0:            # Leisen-Reimer requires an odd number of steps
            n += 1
            dt = opt.maturity / n
            disc = math.exp(-opt.rate * dt)
            growth = math.exp((opt.rate - opt.dividend) * dt)
        vol_sqrt_t = opt.volatility * math.sqrt(opt.maturity)
        d1 = (math.log(opt.spot / opt.strike)
              + (opt.rate - opt.dividend + 0.5 * opt.volatility ** 2) * opt.maturity) / vol_sqrt_t
        d2 = d1 - vol_sqrt_t
        p = _peizer_pratt(d2, n)
        p_prime = _peizer_pratt(d1, n)
        u = growth * p_prime / p
        d = (growth - p * u) / (1.0 - p)
    else:
        raise ValueError(f"Unknown binomial method: {method!r}")

    return n, dt, disc, u, d, p


def binomial_price(opt: Option, steps: int = 801, method: str = "lr") -> float:
    """Price via a recombining binomial lattice, rolling back with early
    exercise handled per the option's exercise style."""
    n, dt, disc, u, d, p = _tree_params(opt, steps, method)

    # terminal underlying levels and option payoff
    j = np.arange(n + 1)
    spot = opt.spot * u ** j * d ** (n - j)
    values = np.maximum(opt.option_type.sign * (spot - opt.strike), 0.0)

    # Bermudan exercise times -> the nearest lattice step index
    bermudan_steps = set()
    if opt.exercise is ExerciseStyle.BERMUDAN:
        bermudan_steps = {int(round(t / dt)) for t in opt.exercise_times}

    for step in range(n - 1, -1, -1):
        spot = spot[: step + 1] / d          # shift levels back one layer
        values = disc * (p * values[1: step + 2] + (1.0 - p) * values[: step + 1])

        exercisable = (
            opt.exercise is ExerciseStyle.AMERICAN
            or (opt.exercise is ExerciseStyle.BERMUDAN and step in bermudan_steps)
        )
        if exercisable:
            intrinsic = np.maximum(opt.option_type.sign * (spot - opt.strike), 0.0)
            values = np.maximum(values, intrinsic)

    return float(values[0])


def binomial_convergence(opt: Option, max_steps: int, method: str = "crr",
                         points: int = 60):
    """Return (steps, price) arrays showing convergence vs the step count -
    the data behind the dashboard's convergence chart."""
    steps = np.unique(np.linspace(10, max_steps, points).astype(int))
    prices = np.array([binomial_price(opt, int(s), method) for s in steps])
    return steps, prices
