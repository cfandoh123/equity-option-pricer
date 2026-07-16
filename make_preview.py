"""Render static preview charts for the README (no browser required).

    python make_preview.py     ->  assets/preview.png
"""
from __future__ import annotations

import pathlib

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from engine import Option, OptionType, ExerciseStyle, price_all_methods
from engine.black_scholes import black_scholes_price
from engine.binomial import binomial_convergence

plt.style.use("dark_background")
CAT = {"analytic": "#2dd4bf", "lattice": "#60a5fa",
       "pde": "#c084fc", "monte-carlo": "#f59e0b"}


def main():
    opt = Option(OptionType.PUT, 40, 36, 1.0, 0.20, 0.06, 0.0,
                 ExerciseStyle.EUROPEAN)
    bs = black_scholes_price(opt)
    results = [r for r in price_all_methods(opt, mc_paths=50_000) if r.supports]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5),
                                   facecolor="#0f172a")
    for ax in (ax1, ax2):
        ax.set_facecolor("#0f172a")

    # --- panel 1: price by method -------------------------------------------
    names = [r.method for r in results]
    prices = [r.price for r in results]
    colors = [CAT.get(r.category, "#94a3b8") for r in results]
    y = np.arange(len(names))
    ax1.barh(y, prices, color=colors)
    ax1.set_yticks(y)
    ax1.set_yticklabels(names, fontsize=9)
    ax1.invert_yaxis()
    ax1.axvline(bs, color="white", ls="--", lw=1, label=f"Black-Scholes {bs:.4f}")
    ax1.set_xlim(3.80, 3.87)
    ax1.set_xlabel("Price")
    ax1.set_title("European put priced 8 ways", fontweight="bold")
    ax1.legend(loc="lower right", fontsize=8)

    # --- panel 2: lattice convergence (CRR oscillates, LR converges fast) ----
    steps_crr, crr = binomial_convergence(opt, 300, "crr", 90)
    steps_lr, lr = binomial_convergence(opt, 300, "lr", 90)
    ax2.axhline(bs, color="#2dd4bf", ls="--", lw=1.8, label="Black-Scholes")
    ax2.plot(steps_crr, crr, color="#60a5fa", lw=1.4, alpha=0.9,
             label="Cox-Ross-Rubinstein")
    ax2.plot(steps_lr, lr, color="#f59e0b", lw=1.8, label="Leisen-Reimer")
    ax2.set_xlabel("Tree steps")
    ax2.set_ylabel("Price")
    ax2.set_ylim(3.835, 3.855)
    ax2.set_title("Lattice convergence to the analytic value",
                  fontweight="bold")
    ax2.legend(loc="upper right", fontsize=8)

    fig.suptitle("Equity Option Pricing Engine", fontsize=15, fontweight="bold")
    fig.tight_layout(rect=(0, 0, 1, 0.96))

    out = pathlib.Path(__file__).parent / "assets"
    out.mkdir(exist_ok=True)
    path = out / "preview.png"
    fig.savefig(path, dpi=130, facecolor="#0f172a")
    print("wrote", path)


if __name__ == "__main__":
    main()
