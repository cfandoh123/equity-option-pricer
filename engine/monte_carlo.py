"""Monte-Carlo pricing.

* ``monte_carlo_european``      - terminal-value MC with optional antithetic
                                  variates and a Sobol (quasi-random) mode.
* ``longstaff_schwartz_american`` - the Longstaff-Schwartz least-squares
                                  regression method for American exercise.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from scipy.stats import norm, qmc

from .instrument import Option, OptionType, ExerciseStyle


@dataclass
class MCResult:
    price: float
    std_error: float
    samples: int


def _draw_normals(n_paths: int, n_steps: int, sobol: bool, seed: int):
    """Standard-normal draws, either pseudo-random or Sobol low-discrepancy."""
    rng = np.random.default_rng(seed)
    if sobol:
        engine = qmc.Sobol(d=n_steps, seed=seed)
        u = engine.random(n_paths)
        u = np.clip(u, 1e-10, 1 - 1e-10)
        return norm.ppf(u)
    return rng.standard_normal((n_paths, n_steps))


def monte_carlo_european(opt: Option, n_paths: int = 200_000, sobol: bool = False,
                         antithetic: bool = True, seed: int = 42) -> MCResult:
    """Price a European option by simulating terminal underlying values."""
    T = opt.maturity
    drift = (opt.rate - opt.dividend - 0.5 * opt.volatility ** 2) * T
    diffusion = opt.volatility * math.sqrt(T)

    z = _draw_normals(n_paths, 1, sobol, seed)[:, 0]
    if antithetic and not sobol:
        z = np.concatenate([z, -z])                # variance reduction
    s_T = opt.spot * np.exp(drift + diffusion * z)
    payoff = np.maximum(opt.option_type.sign * (s_T - opt.strike), 0.0)
    disc = math.exp(-opt.rate * T)
    discounted = disc * payoff

    price = float(discounted.mean())
    std_err = float(discounted.std(ddof=1) / math.sqrt(len(discounted)))
    return MCResult(price, std_err, len(discounted))


def longstaff_schwartz_american(opt: Option, n_paths: int = 100_000,
                                n_steps: int = 100, seed: int = 42,
                                basis: int = 4) -> MCResult:
    """American price via Longstaff-Schwartz least-squares Monte Carlo.

    Continuation values are regressed on a polynomial basis of the (in-the-money)
    underlying at each exercise date; the optimal stopping rule then discounts
    realised cash flows back to today.
    """
    T = opt.maturity
    dt = T / n_steps
    disc_step = math.exp(-opt.rate * dt)
    drift = (opt.rate - opt.dividend - 0.5 * opt.volatility ** 2) * dt
    vol_step = opt.volatility * math.sqrt(dt)

    rng = np.random.default_rng(seed)
    z = rng.standard_normal((n_paths, n_steps))
    z = np.concatenate([z, -z])                    # antithetic
    log_increments = drift + vol_step * z
    log_paths = np.log(opt.spot) + np.cumsum(log_increments, axis=1)
    paths = np.exp(log_paths)                       # shape (paths, steps)

    payoff = lambda s: np.maximum(opt.option_type.sign * (s - opt.strike), 0.0)

    cash_flow = payoff(paths[:, -1])                # value if held to maturity
    for t in range(n_steps - 2, -1, -1):
        s_t = paths[:, t]
        exercise = payoff(s_t)
        itm = exercise > 0.0                        # regress only in-the-money paths
        cash_flow *= disc_step
        if itm.sum() >= basis + 1:
            x = s_t[itm]
            y = cash_flow[itm]
            coeffs = np.polyfit(x, y, basis)
            continuation = np.polyval(coeffs, x)
            do_exercise = exercise[itm] > continuation
            idx = np.where(itm)[0][do_exercise]
            cash_flow[idx] = exercise[idx]
    cash_flow *= disc_step                          # discount the first step

    price = float(cash_flow.mean())
    std_err = float(cash_flow.std(ddof=1) / math.sqrt(len(cash_flow)))
    return MCResult(price, std_err, len(cash_flow))


def mc_convergence(opt: Option, max_paths: int = 200_000, points: int = 40,
                   sobol: bool = False, seed: int = 42):
    """Running MC estimate + 95% band as sample count grows (dashboard chart)."""
    T = opt.maturity
    drift = (opt.rate - opt.dividend - 0.5 * opt.volatility ** 2) * T
    diffusion = opt.volatility * math.sqrt(T)
    z = _draw_normals(max_paths, 1, sobol, seed)[:, 0]
    s_T = opt.spot * np.exp(drift + diffusion * z)
    disc = math.exp(-opt.rate * T)
    payoff = disc * np.maximum(opt.option_type.sign * (s_T - opt.strike), 0.0)

    ns = np.unique(np.linspace(500, max_paths, points).astype(int))
    means = np.array([payoff[:n].mean() for n in ns])
    errs = np.array([payoff[:n].std(ddof=1) / math.sqrt(n) for n in ns])
    return ns, means, errs
