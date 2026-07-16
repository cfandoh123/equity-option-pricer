"""Interactive equity-option pricing dashboard (Streamlit + Plotly).

Launch with:
    streamlit run dashboard.py

The dashboard drives the same engine as the CLI and test-suite: change any
market input in the sidebar and every method, Greek and chart re-prices live.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from engine import Option, OptionType, ExerciseStyle, price_all_methods
from engine.black_scholes import black_scholes_price, black_scholes_greeks
from engine.binomial import binomial_convergence
from engine.monte_carlo import mc_convergence

st.set_page_config(page_title="Option Pricing Engine", page_icon="📈",
                   layout="wide")

ACCENT = "#2dd4bf"
GRID = "rgba(148,163,184,0.15)"
CATEGORY_COLORS = {
    "analytic": "#2dd4bf",
    "lattice": "#60a5fa",
    "pde": "#c084fc",
    "monte-carlo": "#f59e0b",
}


def _layout(fig, height=340, title=None):
    fig.update_layout(
        template="plotly_dark",
        height=height,
        title=title,
        margin=dict(l=10, r=10, t=40 if title else 10, b=10),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, system-ui, sans-serif", size=13),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0),
    )
    fig.update_xaxes(gridcolor=GRID, zerolinecolor=GRID)
    fig.update_yaxes(gridcolor=GRID, zerolinecolor=GRID)
    return fig


# ----------------------------------------------------------------------------- sidebar
st.sidebar.title("📈 Option Pricer")
st.sidebar.caption("QuantLib-style multi-method engine")

otype = st.sidebar.selectbox("Option type", ["put", "call"])
style = st.sidebar.selectbox("Exercise style", ["european", "american", "bermudan"])
spot = st.sidebar.slider("Spot (S)", 10.0, 200.0, 36.0, 1.0)
strike = st.sidebar.slider("Strike (K)", 10.0, 200.0, 40.0, 1.0)
maturity = st.sidebar.slider("Maturity (years)", 0.05, 3.0, 1.0, 0.05)
vol = st.sidebar.slider("Volatility (σ)", 0.01, 1.0, 0.20, 0.01)
rate = st.sidebar.slider("Risk-free rate (r)", 0.0, 0.15, 0.06, 0.005)
dividend = st.sidebar.slider("Dividend yield (q)", 0.0, 0.10, 0.0, 0.005)
mc_paths = st.sidebar.select_slider("MC paths", [10_000, 50_000, 100_000, 200_000],
                                    value=50_000)

exercise_times = ()
if style == "bermudan":
    n = max(1, int(round(maturity * 4)))
    exercise_times = tuple((i + 1) * maturity / n for i in range(n))

opt = Option(OptionType(otype), strike, spot, maturity, vol, rate, dividend,
             ExerciseStyle(style), exercise_times)


# ----------------------------------------------------------------------------- header
st.title("Equity Option Pricing Engine")
st.caption(
    "Analytic Black-Scholes & Heston · binomial trees · Crank-Nicolson PDE · "
    "Monte-Carlo (pseudo / Sobol) · Longstaff-Schwartz — a Python re-imagining "
    "of QuantLib's `EquityOption` example."
)

results = price_all_methods(opt, mc_paths=mc_paths)
priced = [r for r in results if r.supports]
ref = next((r.price for r in results if r.method == "Black-Scholes"), None)
consensus = float(np.median([r.price for r in priced]))

# headline metrics
c1, c2, c3, c4 = st.columns(4)
c1.metric("Consensus price", f"{consensus:,.4f}")
if ref is not None:
    c2.metric("Black-Scholes", f"{ref:,.4f}")
spread = max(r.price for r in priced) - min(r.price for r in priced)
c3.metric("Method spread", f"{spread:,.4f}")
c4.metric("Methods run", f"{len(priced)}")

st.divider()

left, right = st.columns([3, 2])

# --------------------------------------------------------------- price comparison bars
with left:
    st.subheader("Price by method")
    df = pd.DataFrame([{
        "Method": r.method, "Price": r.price, "Category": r.category,
        "Std Error": r.std_error, "Runtime (ms)": r.runtime_ms,
    } for r in priced])

    fig = go.Figure()
    for cat, sub in df.groupby("Category"):
        fig.add_trace(go.Bar(
            x=sub["Price"], y=sub["Method"], orientation="h",
            marker_color=CATEGORY_COLORS.get(cat, ACCENT), name=cat,
            error_x=dict(type="data", array=sub["Std Error"].fillna(0),
                         color="rgba(255,255,255,0.4)"),
            hovertemplate="%{y}: %{x:.4f}<extra>%{fullData.name}</extra>",
        ))
    if ref is not None:
        fig.add_vline(x=ref, line_dash="dash", line_color="white",
                      annotation_text="BS", annotation_position="top")
    fig.update_layout(barmode="group")
    fig.update_xaxes(title="Price")
    st.plotly_chart(_layout(fig, 360), width='stretch')

# --------------------------------------------------------------- greeks
with right:
    st.subheader("Greeks (Black-Scholes)")
    euro_view = opt.with_(exercise=ExerciseStyle.EUROPEAN)
    g = black_scholes_greeks(euro_view)
    g1, g2, g3 = st.columns(3)
    g1.metric("Delta", f"{g['delta']:+.4f}")
    g2.metric("Gamma", f"{g['gamma']:+.4f}")
    g3.metric("Vega", f"{g['vega']:+.4f}")
    g4, g5, _ = st.columns(3)
    g4.metric("Theta / day", f"{g['theta']:+.4f}")
    g5.metric("Rho / 1%", f"{g['rho']:+.4f}")

    st.markdown("**Delta across spot**")
    spots = np.linspace(0.4 * strike, 1.6 * strike, 60)
    deltas = [black_scholes_greeks(euro_view.with_(spot=s))["delta"] for s in spots]
    dfig = go.Figure(go.Scatter(x=spots, y=deltas, mode="lines",
                                line=dict(color=ACCENT, width=3)))
    dfig.add_vline(x=spot, line_dash="dot", line_color="white")
    dfig.update_xaxes(title="Spot")
    dfig.update_yaxes(title="Delta")
    st.plotly_chart(_layout(dfig, 230), width='stretch')

st.divider()

# --------------------------------------------------------------- convergence charts
col1, col2 = st.columns(2)

with col1:
    st.subheader("Binomial convergence")
    steps, prices = binomial_convergence(
        opt.with_(exercise=ExerciseStyle.EUROPEAN if style == "bermudan" else opt.exercise),
        max_steps=400, method="crr", points=50)
    cfig = go.Figure()
    cfig.add_trace(go.Scatter(x=steps, y=prices, mode="lines+markers",
                              line=dict(color="#60a5fa", width=2),
                              marker=dict(size=4), name="CRR tree"))
    if ref is not None:
        cfig.add_hline(y=ref, line_dash="dash", line_color=ACCENT,
                       annotation_text="Black-Scholes")
    cfig.update_xaxes(title="Tree steps")
    cfig.update_yaxes(title="Price")
    st.plotly_chart(_layout(cfig), width='stretch')
    st.caption("Cox-Ross-Rubinstein price oscillating toward the analytic value "
               "as the lattice is refined.")

with col2:
    st.subheader("Monte-Carlo convergence")
    euro_view = opt.with_(exercise=ExerciseStyle.EUROPEAN)
    ns, means, errs = mc_convergence(euro_view, max_paths=mc_paths, points=40)
    mfig = go.Figure()
    mfig.add_trace(go.Scatter(
        x=np.concatenate([ns, ns[::-1]]),
        y=np.concatenate([means + 1.96 * errs, (means - 1.96 * errs)[::-1]]),
        fill="toself", fillcolor="rgba(245,158,11,0.15)",
        line=dict(color="rgba(0,0,0,0)"), name="95% band", hoverinfo="skip"))
    mfig.add_trace(go.Scatter(x=ns, y=means, mode="lines",
                              line=dict(color="#f59e0b", width=2), name="MC estimate"))
    if ref is not None:
        mfig.add_hline(y=ref, line_dash="dash", line_color=ACCENT,
                       annotation_text="Black-Scholes")
    mfig.update_xaxes(title="Paths", type="log")
    mfig.update_yaxes(title="Price")
    st.plotly_chart(_layout(mfig), width='stretch')
    st.caption("Monte-Carlo estimate and 95% confidence band tightening as the "
               "√N error shrinks.")

st.divider()

# --------------------------------------------------------------- payoff + table
p1, p2 = st.columns([2, 3])
with p1:
    st.subheader("Payoff at expiry")
    s_grid = np.linspace(0.3 * strike, 1.7 * strike, 200)
    payoff = np.maximum(opt.option_type.sign * (s_grid - strike), 0.0)
    pnl = payoff - (ref if ref is not None else consensus)
    pfig = go.Figure()
    pfig.add_trace(go.Scatter(x=s_grid, y=payoff, mode="lines",
                              line=dict(color=ACCENT, width=3), name="Payoff"))
    pfig.add_trace(go.Scatter(x=s_grid, y=pnl, mode="lines",
                              line=dict(color="#f472b6", width=2, dash="dot"),
                              name="P&L (net premium)"))
    pfig.add_vline(x=spot, line_dash="dot", line_color="white",
                   annotation_text="spot")
    pfig.update_xaxes(title="Underlying at expiry")
    pfig.update_yaxes(title="Value")
    st.plotly_chart(_layout(pfig), width='stretch')

with p2:
    st.subheader("Full results")
    show = df.copy()
    show["Price"] = show["Price"].map(lambda v: f"{v:.6f}")
    show["Std Error"] = show["Std Error"].map(
        lambda v: "" if pd.isna(v) else f"{v:.6f}")
    show["Runtime (ms)"] = show["Runtime (ms)"].map(lambda v: f"{v:.1f}")
    st.dataframe(show, width='stretch', hide_index=True)
    st.download_button("⬇ Download CSV", df.to_csv(index=False),
                       "option_prices.csv", "text/csv")

st.caption("Built on a NumPy/SciPy engine · validated against QuantLib "
           "reference values · © portfolio project")
