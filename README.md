# Equity Option Pricing Engine

A multi-method equity-option pricing library with an interactive dashboard,
built in Python/NumPy/SciPy and **validated against QuantLib**. It prices
European, Bermudan and American options across eight numerical methods and lays
the results side by side — a modern re-imagining of QuantLib's `EquityOption`
example, wrapped in a live Streamlit + Plotly UI.

**▶ Live browser demo:** https://claude.ai/code/artifact/76de0fb6-ff73-418e-825b-720811e2df60
&nbsp;— a zero-install version that prices everything client-side.
Self-host it anywhere from [`web/index.html`](web/index.html) (see [`web/DEPLOY.md`](web/DEPLOY.md) for GitHub Pages / Netlify / Vercel steps).

![dashboard preview](assets/preview.png)

## Why it's interesting

A single option is priced by **independent methods that must all agree** — the
best sanity check in quantitative finance. The engine shows analytic formulas,
lattices, a PDE solver and Monte-Carlo estimators all converging on the same
number (3.844308 for the benchmark put, matching QuantLib to six decimals).

| Family | Methods |
|---|---|
| **Analytic** | Black-Scholes-Merton (closed form) · Heston stochastic-vol (characteristic-function integration) |
| **Lattice** | Cox-Ross-Rubinstein · Jarrow-Rudd · Leisen-Reimer (Peizer-Pratt) |
| **PDE** | Crank-Nicolson finite differences with projected-SOR early exercise |
| **Monte-Carlo** | Pseudo-random & Sobol quasi-random · Longstaff-Schwartz least-squares (American) |

Plus analytic **Greeks** (delta, gamma, vega, theta, rho) and a Newton/bisection
**implied-volatility** solver.

## Quick start

```bash
pip install -r requirements.txt

# 1) CLI — reproduce the QuantLib benchmark table
python cli.py

# price your own contract
python cli.py --type call --style american --spot 100 --strike 95 \
              --vol 0.25 --maturity 0.5 --csv out.csv

# 2) Interactive dashboard
streamlit run dashboard.py

# 3) Tests (validated against QuantLib reference values)
pytest -q
```

## Sample CLI output

```
                 Method    Category    Price  Std Error  Runtime (ms)
          Black-Scholes    analytic 3.844308        NaN          0.32
   Heston semi-analytic    analytic 3.844306        NaN          2.18
           Binomial CRR     lattice 3.843468        NaN          4.04
   Binomial Jarrow-Rudd     lattice 3.844132        NaN          4.48
 Binomial Leisen-Reimer     lattice 3.844308        NaN          4.11
      Crank-Nicolson FD         pde 3.844700        NaN         11.73
   Monte Carlo (pseudo) monte-carlo 3.847428   0.013675          2.43
Monte Carlo (Sobol QMC) monte-carlo 3.844310   0.023851         12.81
```

## Architecture

```
engine/
  instrument.py        Option contract + market data types
  black_scholes.py     closed-form price, Greeks, implied vol
  binomial.py          CRR / Jarrow-Rudd / Leisen-Reimer lattices
  finite_difference.py Crank-Nicolson PDE + projected SOR (American)
  heston.py            Heston characteristic-function pricer
  monte_carlo.py       European MC/QMC + Longstaff-Schwartz American
  pricer.py            unified multi-method comparison
cli.py                 command-line pricer (QuantLib-style table)
dashboard.py           Streamlit + Plotly interactive UI
web/index.html         standalone browser build — host on any static platform
web/dashboard.html     same page in Claude-artifact form (no HTML wrapper)
web/DEPLOY.md          how to host index.html (GitHub Pages / Netlify / Vercel)
web/_selftest.mjs      Node self-test: JS core vs QuantLib benchmarks
tests/test_pricer.py   14 validation tests
```

The browser build re-implements Black-Scholes, the three lattices, the
Crank-Nicolson PDE and Monte-Carlo in pure JavaScript with hand-rolled SVG
charts (no libraries, no server). `node web/_selftest.mjs` checks that JS core
against the same QuantLib reference values used by the Python suite.

## Validation

`pytest` checks every engine against ground truth: the Black-Scholes benchmark
value, put-call parity, analytic-vs-finite-difference Greeks, lattice/PDE/MC
convergence to the closed form, Sobol variance reduction, the American premium,
and Heston collapsing to Black-Scholes at zero vol-of-vol.

## Résumé summary

> **Equity Option Pricing Engine** — Built a Python/NumPy/SciPy derivatives
> pricer covering European/Bermudan/American exercise via eight methods
> (Black-Scholes, Heston, binomial lattices, Crank-Nicolson PDE with early
> exercise, and Monte-Carlo including Sobol QMC and Longstaff-Schwartz),
> validated to 6-decimal agreement with QuantLib and shipped with a live
> Streamlit/Plotly dashboard and a 14-test suite.
