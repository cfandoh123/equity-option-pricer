"""Command-line option pricer.

Reproduces (and extends) QuantLib's ``EquityOption`` example: it prices the same
option across every applicable numerical method and prints a comparison table.
Run with no arguments to reproduce the canonical QuantLib benchmark, or pass
your own contract on the command line.

Examples
--------
    python cli.py                                  # QuantLib benchmark put
    python cli.py --type call --spot 100 --strike 95 --vol 0.25 --maturity 0.5
    python cli.py --style american --csv out.csv   # export the table to CSV
"""
from __future__ import annotations

import argparse
import sys

from engine import Option, OptionType, ExerciseStyle, price_all_methods
from engine.black_scholes import black_scholes_greeks
from engine.pricer import results_to_frame


def build_option(args) -> Option:
    exercise = ExerciseStyle(args.style)
    exercise_times = ()
    if exercise is ExerciseStyle.BERMUDAN:
        # quarterly exercise opportunities up to maturity
        n = max(1, int(round(args.maturity * 4)))
        exercise_times = tuple((i + 1) * args.maturity / n for i in range(n))
    return Option(
        option_type=OptionType(args.type),
        strike=args.strike,
        spot=args.spot,
        maturity=args.maturity,
        volatility=args.vol,
        rate=args.rate,
        dividend=args.dividend,
        exercise=exercise,
        exercise_times=exercise_times,
    )


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Multi-method equity option pricer")
    p.add_argument("--type", choices=["call", "put"], default="put")
    p.add_argument("--style", choices=["european", "bermudan", "american"],
                   default="european")
    p.add_argument("--spot", type=float, default=36.0)
    p.add_argument("--strike", type=float, default=40.0)
    p.add_argument("--maturity", type=float, default=1.0, help="years to expiry")
    p.add_argument("--vol", type=float, default=0.20)
    p.add_argument("--rate", type=float, default=0.06)
    p.add_argument("--dividend", type=float, default=0.0)
    p.add_argument("--mc-paths", type=int, default=100_000)
    p.add_argument("--csv", type=str, default=None, help="write table to CSV path")
    args = p.parse_args(argv)

    opt = build_option(args)

    print()
    print("=" * 68)
    print("  EQUITY OPTION PRICER  -  multi-method comparison")
    print("=" * 68)
    print(f"  Type            : {opt.option_type.value}")
    print(f"  Exercise        : {opt.exercise.value}")
    print(f"  Spot / Strike   : {opt.spot:g} / {opt.strike:g}")
    print(f"  Maturity (yrs)  : {opt.maturity:g}")
    print(f"  Volatility      : {opt.volatility:.2%}")
    print(f"  Risk-free rate  : {opt.rate:.2%}")
    print(f"  Dividend yield  : {opt.dividend:.2%}")
    print("=" * 68)

    results = price_all_methods(opt, mc_paths=args.mc_paths)
    frame = results_to_frame(results)
    print()
    print(frame.to_string(index=False))
    print()

    if opt.exercise is ExerciseStyle.EUROPEAN:
        greeks = black_scholes_greeks(opt)
        print("  Black-Scholes Greeks")
        print("  " + "-" * 40)
        print(f"    Delta : {greeks['delta']:+.4f}")
        print(f"    Gamma : {greeks['gamma']:+.4f}")
        print(f"    Vega  : {greeks['vega']:+.4f}   (per 1% vol)")
        print(f"    Theta : {greeks['theta']:+.4f}   (per day)")
        print(f"    Rho   : {greeks['rho']:+.4f}   (per 1% rate)")
        print()

    if args.csv:
        frame.to_csv(args.csv, index=False)
        print(f"  Table written to {args.csv}")
        print()

    return 0


if __name__ == "__main__":
    sys.exit(main())
