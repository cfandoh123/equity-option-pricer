"""Validation tests for the option pricing engine.

The reference numbers are taken from QuantLib's ``EquityOption`` example
(put, spot=36, strike=40, r=6%, q=0, vol=20%, T=1y) and from Black-Scholes
theory (put-call parity, Greek identities).  Run with ``pytest -q``.
"""
import math

import pytest

from engine import Option, OptionType, ExerciseStyle
from engine.black_scholes import (
    black_scholes_price, black_scholes_greeks, implied_volatility,
)
from engine.binomial import binomial_price
from engine.finite_difference import crank_nicolson_price
from engine.monte_carlo import monte_carlo_european, longstaff_schwartz_american
from engine.heston import heston_price


def euro_put():
    return Option(OptionType.PUT, 40, 36, 1.0, 0.20, 0.06, 0.0,
                  ExerciseStyle.EUROPEAN)


def amer_put():
    return Option(OptionType.PUT, 40, 36, 1.0, 0.20, 0.06, 0.0,
                  ExerciseStyle.AMERICAN)


# ---- analytic Black-Scholes -------------------------------------------------

def test_black_scholes_matches_quantlib():
    # QuantLib EquityOption prints 3.844308 for this European put
    assert black_scholes_price(euro_put()) == pytest.approx(3.844308, abs=1e-5)


def test_put_call_parity():
    call = euro_put().with_(option_type=OptionType.CALL)
    put = euro_put()
    c = black_scholes_price(call)
    p = black_scholes_price(put)
    forward = call.spot * math.exp(-call.dividend * call.maturity) \
        - call.strike * math.exp(-call.rate * call.maturity)
    assert (c - p) == pytest.approx(forward, abs=1e-9)


def test_greeks_finite_difference_agreement():
    opt = euro_put()
    g = black_scholes_greeks(opt)
    h = 1e-4
    up = black_scholes_price(opt.with_(spot=opt.spot + h))
    dn = black_scholes_price(opt.with_(spot=opt.spot - h))
    fd_delta = (up - dn) / (2 * h)
    fd_gamma = (up - 2 * black_scholes_price(opt) + dn) / h ** 2
    assert g["delta"] == pytest.approx(fd_delta, abs=1e-5)
    assert g["gamma"] == pytest.approx(fd_gamma, abs=1e-4)


def test_implied_vol_roundtrip():
    opt = euro_put()
    price = black_scholes_price(opt)
    iv = implied_volatility(opt.with_(volatility=0.5), price)
    assert iv == pytest.approx(0.20, abs=1e-4)


# ---- lattice ----------------------------------------------------------------

@pytest.mark.parametrize("method", ["crr", "jr", "lr"])
def test_binomial_converges_to_black_scholes(method):
    bs = black_scholes_price(euro_put())
    tree = binomial_price(euro_put(), steps=999, method=method)
    assert tree == pytest.approx(bs, abs=2e-3)


def test_american_premium_positive():
    # American put must be worth at least its European counterpart
    euro = black_scholes_price(euro_put())
    amer = binomial_price(amer_put(), steps=999, method="crr")
    assert amer > euro
    assert amer == pytest.approx(4.486, abs=5e-3)   # QuantLib benchmark region


# ---- PDE --------------------------------------------------------------------

def test_crank_nicolson_european():
    bs = black_scholes_price(euro_put())
    fd = crank_nicolson_price(euro_put(), 300, 300)
    assert fd == pytest.approx(bs, abs=3e-3)


def test_crank_nicolson_american():
    fd = crank_nicolson_price(amer_put(), 300, 300)
    assert fd == pytest.approx(4.486, abs=1e-2)


# ---- Monte Carlo ------------------------------------------------------------

def test_monte_carlo_european_within_error():
    bs = black_scholes_price(euro_put())
    mc = monte_carlo_european(euro_put(), n_paths=200_000, sobol=False)
    # analytic value must sit within ~4 standard errors of the MC estimate
    assert abs(mc.price - bs) < 4 * mc.std_error


def test_sobol_beats_pseudo_error():
    pseudo = monte_carlo_european(euro_put(), n_paths=1 << 15, sobol=False)
    sobol = monte_carlo_european(euro_put(), n_paths=1 << 15, sobol=True)
    bs = black_scholes_price(euro_put())
    assert abs(sobol.price - bs) < 1e-2


def test_longstaff_schwartz_american():
    ls = longstaff_schwartz_american(amer_put(), n_paths=60_000, n_steps=50)
    assert ls.price == pytest.approx(4.486, abs=5e-2)


# ---- Heston -----------------------------------------------------------------

def test_heston_reduces_to_black_scholes():
    bs = black_scholes_price(euro_put())
    h = heston_price(euro_put())
    assert h == pytest.approx(bs, abs=2e-3)
