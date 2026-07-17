# Equity Option Pricing Engine

A multi-method equity-option pricing library with an interactive dashboard,
built in Python.

![dashboard preview](assets/preview.png)

## Why it's interesting

A single option is priced by **independent methods that must all agree**. The engine shows analytic formulas,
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

## How to run

```bash
pip install -r requirements.txt

# 1) 
python cli.py

# price your own contract
python cli.py --type call --style american --spot 100 --strike 95 \
              --vol 0.25 --maturity 0.5 --csv out.csv

# 2) Dashboard
streamlit run dashboard.py

# 3) Tests
pytest -q
```


