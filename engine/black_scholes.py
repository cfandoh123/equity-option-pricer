"""Closed-form Black-Scholes-Merton pricing and analytic Greeks."""
from __future__ import annotations

import math
from typing import Dict

import numpy as np
from scipy.stats import norm

from .instrument import Option, OptionType, ExerciseStyle


def _d1_d2(opt: Option):
    T = opt.maturity
    if T <= 0.0 or opt.volatility <= 0.0:
        return None, None
    vol_sqrt_t = opt.volatility * math.sqrt(T)
    d1 = (
        math.log(opt.spot / opt.strike)
        + (opt.rate - opt.dividend + 0.5 * opt.volatility ** 2) * T
    ) / vol_sqrt_t
    d2 = d1 - vol_sqrt_t
    return d1, d2


def black_scholes_price(opt: Option) -> float:
    """European price under Black-Scholes-Merton with continuous dividends."""
    if opt.exercise is not ExerciseStyle.EUROPEAN:
        raise ValueError("Closed-form Black-Scholes only prices European exercise")

    T = opt.maturity
    disc = math.exp(-opt.rate * T)
    div = math.exp(-opt.dividend * T)

    if T <= 0.0:                                   # option at/after expiry
        return float(max(opt.option_type.sign * (opt.spot - opt.strike), 0.0))

    d1, d2 = _d1_d2(opt)
    if opt.option_type is OptionType.CALL:
        return opt.spot * div * norm.cdf(d1) - opt.strike * disc * norm.cdf(d2)
    return opt.strike * disc * norm.cdf(-d2) - opt.spot * div * norm.cdf(-d1)


def black_scholes_greeks(opt: Option) -> Dict[str, float]:
    """Analytic first- and second-order Greeks for a European option.

    Delta and rho are per unit change; vega and theta are quoted per 1%% vol
    move and per calendar day respectively, matching desk conventions.
    """
    T = opt.maturity
    d1, d2 = _d1_d2(opt)
    if d1 is None:                                 # degenerate: no time/vol left
        return {k: 0.0 for k in ("delta", "gamma", "vega", "theta", "rho")}

    disc = math.exp(-opt.rate * T)
    div = math.exp(-opt.dividend * T)
    pdf = norm.pdf(d1)
    sign = opt.option_type.sign

    delta = sign * div * norm.cdf(sign * d1)
    gamma = div * pdf / (opt.spot * opt.volatility * math.sqrt(T))
    vega = opt.spot * div * pdf * math.sqrt(T)
    theta = (
        -opt.spot * div * pdf * opt.volatility / (2 * math.sqrt(T))
        - sign * opt.rate * opt.strike * disc * norm.cdf(sign * d2)
        + sign * opt.dividend * opt.spot * div * norm.cdf(sign * d1)
    )
    rho = sign * opt.strike * T * disc * norm.cdf(sign * d2)

    return {
        "delta": float(delta),
        "gamma": float(gamma),
        "vega": float(vega / 100.0),      # per 1% vol
        "theta": float(theta / 365.0),    # per calendar day
        "rho": float(rho / 100.0),        # per 1% rate
    }


def implied_volatility(opt: Option, target_price: float,
                       tol: float = 1e-8, max_iter: int = 100) -> float:
    """Recover Black-Scholes implied vol from a European price via Newton /
    bisection fallback."""
    # no-arbitrage lower bound uses the *discounted* forward intrinsic, since a
    # European put can trade below its immediate-exercise value K - S
    fwd_intrinsic = opt.option_type.sign * (
        opt.spot * math.exp(-opt.dividend * opt.maturity)
        - opt.strike * math.exp(-opt.rate * opt.maturity)
    )
    if target_price < max(fwd_intrinsic, 0.0) - tol:
        raise ValueError("Target price below no-arbitrage lower bound")

    lo, hi = 1e-6, 5.0
    sigma = 0.2
    for _ in range(max_iter):
        trial = opt.with_(volatility=sigma)
        price = black_scholes_price(trial)
        vega = black_scholes_greeks(trial)["vega"] * 100.0
        diff = price - target_price
        if abs(diff) < tol:
            return sigma
        if vega > 1e-8:
            step = diff / vega
            sigma_newton = sigma - step
            if lo < sigma_newton < hi:
                sigma = sigma_newton
                continue
        # bisection fallback keeps us bracketed when Newton misbehaves
        if diff > 0:
            hi = sigma
        else:
            lo = sigma
        sigma = 0.5 * (lo + hi)
    return sigma
