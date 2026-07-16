"""Crank-Nicolson finite-difference solver for the Black-Scholes PDE.

The log-spot grid is solved backward in time.  American exercise is handled with
a projected (PSOR) sweep at each step so the solution respects the early-exercise
constraint V >= intrinsic.  The routine also returns the full price grid, which
the dashboard renders as a value surface heatmap.
"""
from __future__ import annotations

import math

import numpy as np
from scipy.linalg import solve_banded

from .instrument import Option, OptionType, ExerciseStyle


def crank_nicolson_price(opt: Option, s_steps: int = 400, t_steps: int = 400,
                         s_max_mult: float = 4.0, return_grid: bool = False):
    """Return the option value at spot (optionally the whole (S, t) grid)."""
    T = opt.maturity
    sigma, r, q, K = opt.volatility, opt.rate, opt.dividend, opt.strike

    s_max = max(opt.spot, K) * s_max_mult
    ds = s_max / s_steps
    dt = T / t_steps
    s = np.linspace(0.0, s_max, s_steps + 1)

    values = np.maximum(opt.option_type.sign * (s - K), 0.0)   # terminal payoff
    intrinsic = values.copy()

    i = np.arange(1, s_steps)                       # interior nodes
    a = 0.25 * dt * (sigma ** 2 * i ** 2 - (r - q) * i)
    b = -0.5 * dt * (sigma ** 2 * i ** 2 + r)
    c = 0.25 * dt * (sigma ** 2 * i ** 2 + (r - q) * i)

    # Crank-Nicolson: M1 V^{n} = M2 V^{n+1}  (tridiagonal on both sides)
    ab = np.zeros((3, s_steps - 1))                 # banded form of M1 for solver
    ab[0, 1:] = -c[:-1]
    ab[1, :] = 1.0 - b
    ab[2, :-1] = -a[1:]

    is_american = opt.exercise is ExerciseStyle.AMERICAN
    grid = np.empty((t_steps + 1, s_steps + 1)) if return_grid else None
    if return_grid:
        grid[t_steps] = values

    for n in range(t_steps - 1, -1, -1):
        t_to_mat = T - n * dt
        # boundary conditions at S = 0 and S = s_max
        if opt.option_type is OptionType.CALL:
            low = 0.0
            high = s_max * math.exp(-q * t_to_mat) - K * math.exp(-r * t_to_mat)
        else:
            low = K * math.exp(-r * t_to_mat)
            high = 0.0

        inner = values[1:-1]
        rhs = a * values[:-2] + (1.0 + b) * inner + c * values[2:]
        rhs[0] += a[0] * low                          # fold in Dirichlet edges
        rhs[-1] += c[-1] * high

        new_inner = solve_banded((1, 1), ab, rhs)

        if is_american:                               # projected SOR for early exercise
            # explicit tridiagonal of the implicit operator M1: V_{i-1}, V_i, V_{i+1}
            new_inner = _psor(-a, 1.0 - b, -c, rhs, new_inner, intrinsic[1:-1])

        values = np.empty_like(values)
        values[0], values[-1] = low, high
        values[1:-1] = new_inner
        if is_american:
            values = np.maximum(values, intrinsic)
        if return_grid:
            grid[n] = values

    price = float(np.interp(opt.spot, s, values))
    if return_grid:
        return price, s, np.linspace(0.0, T, t_steps + 1), grid
    return price


def _psor(sub, diag, sup, rhs, guess, obstacle, omega: float = 1.5,
          tol: float = 1e-7, max_iter: int = 60):
    """Projected successive over-relaxation for the linear complementarity
    problem  M1 x = rhs,  x >= obstacle.  ``sub``/``diag``/``sup`` are the three
    tridiagonal bands of M1 (sub[k] multiplies x[k-1], sup[k] multiplies x[k+1]).
    """
    x = np.maximum(guess, obstacle)
    n = len(x)
    for _ in range(max_iter):
        err = 0.0
        for k in range(n):
            left = sub[k] * x[k - 1] if k > 0 else 0.0
            right = sup[k] * x[k + 1] if k < n - 1 else 0.0
            gs = (rhs[k] - left - right) / diag[k]
            candidate = max(x[k] + omega * (gs - x[k]), obstacle[k])
            err = max(err, abs(candidate - x[k]))
            x[k] = candidate
        if err < tol:
            break
    return x
