"""
Option Pricing Engine
======================

A self-contained equity-option pricing library implementing the same family of
numerical methods found in QuantLib's ``EquityOption`` example, in pure
Python/NumPy/SciPy.

Exercise styles:  European, Bermudan, American.
Methods:          analytic Black-Scholes, Heston semi-analytic, binomial trees
                  (CRR / Jarrow-Rudd / Leisen-Reimer), Crank-Nicolson finite
                  differences, Monte Carlo (pseudo & Sobol), and
                  Longstaff-Schwartz for American exercise.
"""
from .instrument import Option, OptionType, ExerciseStyle
from .black_scholes import black_scholes_price, black_scholes_greeks
from .binomial import binomial_price
from .finite_difference import crank_nicolson_price
from .monte_carlo import monte_carlo_european, longstaff_schwartz_american
from .heston import heston_price
from .pricer import price_all_methods, MethodResult

__all__ = [
    "Option",
    "OptionType",
    "ExerciseStyle",
    "black_scholes_price",
    "black_scholes_greeks",
    "binomial_price",
    "crank_nicolson_price",
    "monte_carlo_european",
    "longstaff_schwartz_american",
    "heston_price",
    "price_all_methods",
    "MethodResult",
]
