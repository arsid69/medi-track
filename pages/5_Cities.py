import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from utils.theme import apply_theme, sidebar_filters, PALETTE, PLOTLY_LAYOUT, render_sidebar_brand, page_header, RADIUS, PRIMARY, SUCCESS, WARNING, DANGER

st.set_page_config(page_title="Cities | MediTrack", page_icon="🌆", layout="wide")
apply_theme()

@st.cache_data
def load():
    from utils.db import load_all
    return load_all()

df_raw = load()
df     = sidebar_filters(df_raw)

st.title("🌆 City Comparison")
st.divider()

cities = sorted(df["city"].unique())

city_stats = df.groupby("city").apply(
    lambda x: pd.Series({
        "appointments": len(x),
        "revenue":      x[x["status"] == "Completed"]["consultation_fee"].sum(),
        "no_show_rate": round((x["status"] == "No-show").mean() * 100, 1),
        "cancel_rate":  round((x["status"] == "Cancelled").mean() * 100, 1),
        "avg_fee":      round(x["consultation_fee"].mean(), 0),
        "lost_revenue": x[x["status"] == "No-show"]["consultation_fee"].sum(),
        "doctors":      x["doctor_name"].nunique(),
    })
).reset_index().sort_values("revenue", ascending=False)

# ── City KPI cards ────────────────────────────────────────────────────────────
st.subheader("📊 City Scorecards")
cols = st.columns(len(cities))
for col, (_, row) in zip(cols, city_stats.iterrows()):
    with col:
        st.markdown(f"### {row['city']}")
        st.metric("Revenue",    f"Rs. {row['revenue']:,.0f}")
        st.metric("Appts",      f"{row['appointments']:,}")
        st.metric("No-show %",  f"{row['no_show_rate']}%")
        st.metric("Avg Fee",    f"Rs. {row['avg_fee']:,.0f}")

st.divider()

# ── Grouped bar comparison ────────────────────────────────────────────────────
col1, col2 = st.columns(2)

with col1:
    st.subheader("💰 Revenue by City")
    fig1 = px.bar(city_stats, x="city", y="revenue",
                  color="city", color_discrete_sequence=PALETTE,
                  text="revenue")
    fig1.update_traces(texttemplate="Rs.%{text:,.0f}", textposition="outside", showlegend=False)
    fig1.update_layout(**PLOTLY_LAYOUT(), height=340,
                       xaxis_title="City", yaxis_title="Revenue (Rs.)")
    st.plotly_chart(fig1, use_container_width=True)

with col2:
    st.subheader("⚠️ No-show Rate by City")
    fig2 = px.bar(city_stats.sort_values("no_show_rate"),
                  x="city", y="no_show_rate",
                  color="no_show_rate", color_continuous_scale="Reds",
                  text="no_show_rate")
    fig2.update_traces(texttemplate="%{text:.1f}%", textposition="outside")
    fig2.update_layout(**PLOTLY_LAYOUT(), height=340,
                       xaxis_title="City", yaxis_title="No-show Rate (%)",
                       coloraxis_showscale=False)
    st.plotly_chart(fig2, use_container_width=True)

# ── Multi-metric radar chart ──────────────────────────────────────────────────
st.subheader("🕸️ City Multi-Metric Radar")
metrics = ["appointments", "revenue", "no_show_rate", "avg_fee", "lost_revenue"]
labels  = ["Appointments", "Revenue", "No-show Rate", "Avg Fee", "Lost Revenue"]

normed = city_stats.copy()
for m in metrics:
    mx = normed[m].max()
    normed[m] = (normed[m] / mx * 100).round(1) if mx > 0 else 0

fig_radar = go.Figure()
for i, (_, row) in enumerate(normed.iterrows()):
    vals = [row[m] for m in metrics]
    vals += [vals[0]]
    fig_radar.add_trace(go.Scatterpolar(
        r=vals, theta=labels + [labels[0]],
        fill="toself", name=row["city"],
        line_color=PALETTE[i % len(PALETTE)], opacity=0.7
    ))
fig_radar.update_layout(**PLOTLY_LAYOUT(), height=400,
                         polar=dict(radialaxis=dict(visible=True, range=[0, 110])),
                         legend_title="City")
st.plotly_chart(fig_radar, use_container_width=True)

# ── City × Dept heatmap ───────────────────────────────────────────────────────
st.subheader("🗺️ No-show Rate: City × Department")
heat = df.groupby(["city", "department"]).apply(
    lambda x: round((x["status"] == "No-show").mean() * 100, 1)
).reset_index(name="no_show_rate")
pivot = heat.pivot(index="city", columns="department", values="no_show_rate").fillna(0)

fig_h = go.Figure(go.Heatmap(
    z=pivot.values, x=pivot.columns.tolist(), y=pivot.index.tolist(),
    colorscale="RdYlGn_r", colorbar=dict(title="No-show %"),
    text=[[f"{v:.1f}%" for v in row] for row in pivot.values],
    texttemplate="%{text}",
    hovertemplate="City: %{y}<br>Dept: %{x}<br>No-show: %{z:.1f}%<extra></extra>"
))
fig_h.update_layout(**PLOTLY_LAYOUT(), height=320)
st.plotly_chart(fig_h, use_container_width=True)

# ── Monthly city trend ────────────────────────────────────────────────────────
st.subheader("📈 Monthly Revenue Trend by City")
city_trend = (
    df[df["status"] == "Completed"]
    .groupby(["month_name", "month", "year", "city"])["consultation_fee"]
    .sum().reset_index()
    .sort_values(["year", "month"])
)
city_trend["period"] = city_trend["month_name"] + " " + city_trend["year"].astype(str)
fig3 = px.line(city_trend, x="period", y="consultation_fee", color="city",
               color_discrete_sequence=PALETTE, markers=True)
fig3.update_layout(**PLOTLY_LAYOUT(), height=320,
                   xaxis_title="Month", yaxis_title="Revenue (Rs.)",
                   legend_title="City")
fig3.update_xaxes(tickangle=-30)
st.plotly_chart(fig3, use_container_width=True)
