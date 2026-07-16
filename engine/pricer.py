"""Unified pricing interface.

``price_all_methods`` runs every applicable engine against a single option and
returns a tidy list of results - the same idea as QuantLib's ``EquityOption``
example, which lays European / Bermudan / American prices side by side across a
dozen methods.
"""
from __future__ import annotations

import time
from dataclasses import dataclass
from typing import List, Optional

from .instrument import Option, OptionType, ExerciseStyle
from .black_scholes import black_scholes_price
from .binomial import binomial_price
from .finite_difference import crank_nicolson_price
from .monte_carlo import monte_carlo_european, longstaff_schwartz_american
from .heston import heston_price


@dataclass
class MethodResult:
    method: str
    category: str          # "analytic" | "lattice" | "pde" | "monte-carlo"
    price: Optional[float]
    std_error: Optional[float]
    runtime_ms: float
    note: str = ""

    @property
    def supports(self) -> bool:
        return self.price is not None


def _timed(fn):
    start = time.perf_counter()
    value = fn()
    return value, (time.perf_counter() - start) * 1000.0


def price_all_methods(opt: Option, mc_paths: int = 100_000,
                      fd_steps: int = 300, tree_steps: int = 801) -> List[MethodResult]:
    """Price ``opt`` with every method that supports its exercise style."""
    results: List[MethodResult] = []
    style = opt.exercise

    def add(name, category, fn, note=""):
        try:
            out, ms = _timed(fn)
            if isinstance(out, tuple):
                price, se = out
            elif hasattr(out, "price"):
                price, se = out.price, getattr(out, "std_error", None)
            else:
                price, se = out, None
            results.append(MethodResult(name, category, float(price), se, ms, note))
        except Exception as exc:                         # keep the table resilient
            results.append(MethodResult(name, category, None, None, 0.0, str(exc)))

    # --- analytic (European only) ---
    if style is ExerciseStyle.EUROPEAN:
        add("Black-Scholes", "analytic", lambda: black_scholes_price(opt))
        add("Heston semi-analytic", "analytic", lambda: heston_price(opt),
            "reduces to BS at zero vol-of-vol")

    # --- lattice (all styles) ---
    add("Binomial CRR", "lattice", lambda: binomial_price(opt, tree_steps, "crr"))
    add("Binomial Jarrow-Rudd", "lattice", lambda: binomial_price(opt, tree_steps, "jr"))
    add("Binomial Leisen-Reimer", "lattice", lambda: binomial_price(opt, tree_steps, "lr"))

    # --- PDE (European & American) ---
    if style in (ExerciseStyle.EUROPEAN, ExerciseStyle.AMERICAN):
        add("Crank-Nicolson FD", "pde",
            lambda: crank_nicolson_price(opt, fd_steps, fd_steps))

    # --- Monte Carlo ---
    if style is ExerciseStyle.EUROPEAN:
        add("Monte Carlo (pseudo)", "monte-carlo",
            lambda: monte_carlo_european(opt, mc_paths, sobol=False))
        add("Monte Carlo (Sobol QMC)", "monte-carlo",
            lambda: monte_carlo_european(opt, 1 << 15, sobol=True))
    if style in (ExerciseStyle.AMERICAN, ExerciseStyle.BERMUDAN):
        add("Longstaff-Schwartz MC", "monte-carlo",
            lambda: longstaff_schwartz_american(opt, mc_paths, 100),
            "least-squares MC")

    return results


def results_to_frame(results: List[MethodResult]):
    """Convert results into a pandas DataFrame for display / CSV export."""
    import pandas as pd
    return pd.DataFrame(
        [
            {
                "Method": r.method,
                "Category": r.category,
                "Price": None if r.price is None else round(r.price, 6),
                "Std Error": None if r.std_error is None else round(r.std_error, 6),
                "Runtime (ms)": round(r.runtime_ms, 2),
                "Note": r.note,
            }
            for r in results
        ]
    )
