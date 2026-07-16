"""Heston stochastic-volatility semi-analytic pricer.

European options are priced by numerically integrating the Heston characteristic
function (the "little Heston trap" formulation, which is stable for long
maturities).  With the variance pinned to a constant and vol-of-vol driven to
zero the price collapses back to Black-Scholes, which the test-suite checks.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from scipy.integrate import quad

from .instrument import Option, OptionType


@dataclass(frozen=True)
class HestonParams:
    v0: float        # initial variance
    kappa: float     # mean-reversion speed
    theta: float     # long-run variance
    sigma: float     # vol of variance
    rho: float       # spot/vol correlation


def _characteristic(phi, opt: Option, hp: HestonParams):
    T, r, q = opt.maturity, opt.rate, opt.dividend
    x = math.log(opt.spot)
    a = hp.kappa * hp.theta
    b = hp.kappa
    rho, sigma = hp.rho, hp.sigma

    d = np.sqrt((rho * sigma * 1j * phi - b) ** 2 + sigma ** 2 * (1j * phi + phi ** 2))
    g = (b - rho * sigma * 1j * phi - d) / (b - rho * sigma * 1j * phi + d)
    exp_dt = np.exp(-d * T)

    C = (r - q) * 1j * phi * T + (a / sigma ** 2) * (
        (b - rho * sigma * 1j * phi - d) * T
        - 2.0 * np.log((1.0 - g * exp_dt) / (1.0 - g))
    )
    D = ((b - rho * sigma * 1j * phi - d) / sigma ** 2) * (
        (1.0 - exp_dt) / (1.0 - g * exp_dt)
    )
    return np.exp(C + D * hp.v0 + 1j * phi * x)


def _prob(opt: Option, hp: HestonParams, kind: int) -> float:
    K = opt.strike

    def integrand(phi):
        if kind == 1:                       # P1 uses a shifted characteristic fn
            cf = _characteristic(phi - 1j, opt, hp) / _characteristic(-1j, opt, hp)
        else:
            cf = _characteristic(phi, opt, hp)
        return (np.exp(-1j * phi * math.log(K)) * cf / (1j * phi)).real

    integral, _ = quad(integrand, 1e-8, 200.0, limit=200)
    return 0.5 + integral / math.pi


def heston_price(opt: Option, params: HestonParams | None = None) -> float:
    """Semi-analytic European Heston price (defaults reproduce Black-Scholes)."""
    if params is None:
        v = opt.volatility ** 2             # flat-vol -> BS-consistent defaults
        params = HestonParams(v0=v, kappa=1.0, theta=v, sigma=1e-3, rho=0.0)

    T, r, q = opt.maturity, opt.rate, opt.dividend
    p1 = _prob(opt, params, kind=1)
    p2 = _prob(opt, params, kind=2)

    call = opt.spot * math.exp(-q * T) * p1 - opt.strike * math.exp(-r * T) * p2
    if opt.option_type is OptionType.CALL:
        return float(call)
    # put via put-call parity
    forward = opt.spot * math.exp(-q * T) - opt.strike * math.exp(-r * T)
    return float(call - forward)
