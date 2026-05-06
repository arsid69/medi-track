import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from utils.theme import apply_theme, sidebar_filters, PALETTE, PLOTLY_LAYOUT, render_sidebar_brand, page_header, RADIUS, PRIMARY, SUCCESS, WARNING, DANGER
from utils.ml import revenue_forecast

st.set_page_config(page_title="Forecast | MediTrack", page_icon="📈", layout="wide")
apply_theme()

@st.cache_data
def load():
    from utils.db import load_all
    return load_all()

df_raw = load()
df     = sidebar_filters(df_raw)

st.title("📈 Revenue Forecast")
st.caption("Linear regression model trained on historical daily revenue.")
st.divider()

col1, col2 = st.columns([1, 3])
with col1:
    days_ahead = st.selectbox("Forecast Horizon", [30, 60, 90], index=1)
    dept_f     = st.selectbox("Department", ["All"] + sorted(df["department"].unique().tolist()))

df_f = df if dept_f == "All" else df[df["department"] == dept_f]

fdf = revenue_forecast(df_f, days_ahead=days_ahead)
hist = fdf[fdf["type"] == "Historical"]
fore = fdf[fdf["type"] == "Forecast"]

# ── KPIs ──────────────────────────────────────────────────────────────────────
avg_hist_daily = hist["revenue"].mean()
avg_fore_daily = fore["revenue"].mean()
total_forecast = fore["revenue"].sum()

m1, m2, m3 = st.columns(3)
m1.metric("📅 Avg Daily Revenue (Historical)", f"Rs. {avg_hist_daily:,.0f}")
m2.metric(f"🔮 Avg Daily Revenue (Next {days_ahead}d)", f"Rs. {avg_fore_daily:,.0f}",
          delta=f"Rs. {avg_fore_daily - avg_hist_daily:,.0f}")
m3.metric(f"💰 Total Projected Revenue ({days_ahead}d)", f"Rs. {total_forecast:,.0f}")

st.divider()

# ── Forecast chart ────────────────────────────────────────────────────────────
st.subheader(f"📊 Revenue Forecast — Next {days_ahead} Days")

fig = go.Figure()

fig.add_trace(go.Scatter(
    x=hist["date"], y=hist["revenue"],
    mode="lines", name="Historical",
    line=dict(color=PALETTE[0], width=1.5),
))

fig.add_trace(go.Scatter(
    x=pd.concat([fore["date"], fore["date"][::-1]]),
    y=pd.concat([fore["upper"], fore["lower"][::-1]]),
    fill="toself",
    fillcolor="rgba(231,76,60,0.15)",
    line=dict(color="rgba(0,0,0,0)"),
    name="95% Confidence Band",
    showlegend=True,
))

fig.add_trace(go.Scatter(
    x=fore["date"], y=fore["revenue"],
    mode="lines", name="Forecast",
    line=dict(color=PALETTE[2], width=2.5, dash="dash"),
))

fig.add_vline(
    x=str(hist["date"].max()), line_dash="dot",
    line_color="gray", annotation_text="Today",
    annotation_position="top right"
)

fig.update_layout(
    **PLOTLY_LAYOUT(), height=420,
    xaxis_title="Date", yaxis_title="Revenue (Rs.)",
    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
)
st.plotly_chart(fig, use_container_width=True)

# ── Monthly forecast summary ──────────────────────────────────────────────────
st.subheader("📅 Monthly Forecast Breakdown")
fore["month"] = pd.to_datetime(fore["date"]).dt.to_period("M").astype(str)
monthly_fore = fore.groupby("month").agg(
    projected_revenue = ("revenue", "sum"),
    lower_bound       = ("lower", "sum"),
    upper_bound       = ("upper", "sum"),
).reset_index()
monthly_fore.columns = ["Month", "Projected Revenue (Rs.)", "Lower Bound (Rs.)", "Upper Bound (Rs.)"]
monthly_fore["Projected Revenue (Rs.)"] = monthly_fore["Projected Revenue (Rs.)"].round(0)
monthly_fore["Lower Bound (Rs.)"]       = monthly_fore["Lower Bound (Rs.)"].round(0)
monthly_fore["Upper Bound (Rs.)"]       = monthly_fore["Upper Bound (Rs.)"].round(0)

st.dataframe(monthly_fore, use_container_width=True, hide_index=True)

# ── Historical weekly trend ───────────────────────────────────────────────────
st.subheader("📆 Historical Weekly Revenue")
hist_copy = hist.copy()
hist_copy["week"] = pd.to_datetime(hist_copy["date"]).dt.to_period("W").astype(str)
weekly = hist_copy.groupby("week")["revenue"].sum().reset_index()
fig2 = px.bar(weekly, x="week", y="revenue",
              color_discrete_sequence=[PALETTE[1]])
fig2.update_layout(**PLOTLY_LAYOUT(), height=280,
                   xaxis_title="Week", yaxis_title="Revenue (Rs.)")
fig2.update_xaxes(tickangle=-35)
st.plotly_chart(fig2, use_container_width=True)

st.info("""
**Note:** Forecast uses Linear Regression on daily revenue with a 95% confidence band.
Suitable for trend direction — for production, consider time-series models like ARIMA or Prophet.
""")
