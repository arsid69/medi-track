import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from utils.theme import apply_theme, sidebar_filters, PALETTE, PLOTLY_LAYOUT, render_sidebar_brand, page_header, RADIUS, PRIMARY, SUCCESS, WARNING, DANGER

st.set_page_config(page_title="Departments | MediTrack", page_icon="🏥", layout="wide")
apply_theme()

@st.cache_data
def load():
    from utils.db import load_all
    return load_all()

df_raw = load()
df     = sidebar_filters(df_raw)

st.title("🏥 Department Analytics")
st.divider()

# ── Dept stats ────────────────────────────────────────────────────────────────
dept_stats = df.groupby("department").apply(
    lambda x: pd.Series({
        "total":           len(x),
        "completed":       (x["status"] == "Completed").sum(),
        "noshows":         (x["status"] == "No-show").sum(),
        "cancelled":       (x["status"] == "Cancelled").sum(),
        "revenue":         x[x["status"] == "Completed"]["consultation_fee"].sum(),
        "lost_revenue":    x[x["status"] == "No-show"]["consultation_fee"].sum(),
        "no_show_rate":    round((x["status"] == "No-show").mean() * 100, 1),
        "cancel_rate":     round((x["status"] == "Cancelled").mean() * 100, 1),
        "avg_fee":         round(x["consultation_fee"].mean(), 0),
        "utilization":     round((x["status"] == "Completed").mean() * 100, 1),
    })
).reset_index()

# ── Bottleneck detector ───────────────────────────────────────────────────────
st.subheader("🚨 Department Bottleneck Detector")
st.caption("Flags departments with high appointment volume but disproportionately high no-show rates.")

avg_ns  = dept_stats["no_show_rate"].mean()
avg_vol = dept_stats["total"].mean()

def bottleneck_flag(row):
    if row["total"] >= avg_vol and row["no_show_rate"] >= avg_ns + 3:
        return "🔴 Bottleneck"
    if row["no_show_rate"] >= avg_ns + 1.5:
        return "🟡 Watch"
    return "🟢 Healthy"

dept_stats["status_flag"] = dept_stats.apply(bottleneck_flag, axis=1)

bt_display = dept_stats[[
    "department", "total", "revenue", "lost_revenue",
    "no_show_rate", "utilization", "status_flag"
]].rename(columns={
    "department": "Department", "total": "Appointments",
    "revenue": "Revenue (Rs.)", "lost_revenue": "Lost Revenue (Rs.)",
    "no_show_rate": "No-show %", "utilization": "Utilization %",
    "status_flag": "Status"
})
st.dataframe(bt_display, use_container_width=True, hide_index=True)

st.divider()

# ── Charts row 1 ──────────────────────────────────────────────────────────────
col1, col2 = st.columns(2)

with col1:
    st.subheader("💰 Revenue by Department")
    fig1 = px.bar(dept_stats.sort_values("revenue"),
                  y="department", x="revenue", orientation="h",
                  color_discrete_sequence=[PALETTE[1]], text="revenue")
    fig1.update_traces(texttemplate="Rs. %{text:,.0f}", textposition="outside")
    fig1.update_layout(**PLOTLY_LAYOUT(), height=340,
                       xaxis_title="Revenue (Rs.)", yaxis_title="")
    st.plotly_chart(fig1, use_container_width=True)

with col2:
    st.subheader("💸 Lost Revenue from No-shows")
    fig2 = px.bar(dept_stats.sort_values("lost_revenue"),
                  y="department", x="lost_revenue", orientation="h",
                  color_discrete_sequence=[PALETTE[2]], text="lost_revenue")
    fig2.update_traces(texttemplate="Rs. %{text:,.0f}", textposition="outside")
    fig2.update_layout(**PLOTLY_LAYOUT(), height=340,
                       xaxis_title="Lost Revenue (Rs.)", yaxis_title="")
    st.plotly_chart(fig2, use_container_width=True)

# ── Charts row 2 ──────────────────────────────────────────────────────────────
col3, col4 = st.columns(2)

with col3:
    st.subheader("📊 Capacity Utilization (%)")
    fig3 = px.bar(dept_stats.sort_values("utilization"),
                  y="department", x="utilization", orientation="h",
                  color="utilization", color_continuous_scale="Greens",
                  text="utilization")
    fig3.update_traces(texttemplate="%{text:.1f}%", textposition="outside")
    fig3.update_layout(**PLOTLY_LAYOUT(), height=340,
                       xaxis_title="Utilization (%)", yaxis_title="",
                       coloraxis_showscale=False)
    st.plotly_chart(fig3, use_container_width=True)

with col4:
    st.subheader("⚠️ No-show vs Cancel Rate")
    fig4 = go.Figure()
    fig4.add_trace(go.Bar(
        y=dept_stats["department"], x=dept_stats["no_show_rate"],
        name="No-show %", orientation="h",
        marker_color="#E74C3C"
    ))
    fig4.add_trace(go.Bar(
        y=dept_stats["department"], x=dept_stats["cancel_rate"],
        name="Cancel %", orientation="h",
        marker_color="#E67E22"
    ))
    fig4.update_layout(**PLOTLY_LAYOUT(), height=340, barmode="group",
                       xaxis_title="Rate (%)", yaxis_title="",
                       legend_title="Metric")
    st.plotly_chart(fig4, use_container_width=True)

# ── Revenue recovery estimator ────────────────────────────────────────────────
st.divider()
st.subheader("💡 Revenue Recovery Estimator")
st.caption("What if we reduced no-shows through overbooking or reminders?")

colA, colB = st.columns([1, 2])
with colA:
    reduction_pct = st.slider("Reduce No-shows by (%)", 5, 80, 30, step=5)
    dept_choice   = st.selectbox("Department", ["All"] + dept_stats["department"].tolist())

if dept_choice == "All":
    total_lost = dept_stats["lost_revenue"].sum()
else:
    total_lost = dept_stats[dept_stats["department"] == dept_choice]["lost_revenue"].values[0]

recovered = total_lost * (reduction_pct / 100)

with colB:
    st.metric("💸 Current Lost Revenue", f"Rs. {total_lost:,.0f}")
    st.metric(f"✅ Recoverable at {reduction_pct}% Reduction", f"Rs. {recovered:,.0f}",
              delta=f"Rs. {recovered:,.0f} / month")

# ── Dept trend ────────────────────────────────────────────────────────────────
st.divider()
st.subheader("📈 Monthly Appointment Trend by Department")
trend = (
    df.groupby(["month_name", "month", "year", "department"])
    .size().reset_index(name="count")
    .sort_values(["year", "month"])
)
trend["period"] = trend["month_name"] + " " + trend["year"].astype(str)
fig5 = px.line(trend, x="period", y="count", color="department",
               color_discrete_sequence=PALETTE, markers=False)
fig5.update_layout(**PLOTLY_LAYOUT(), height=320,
                   xaxis_title="Month", yaxis_title="Appointments",
                   legend_title="Department")
fig5.update_xaxes(tickangle=-30)
st.plotly_chart(fig5, use_container_width=True)
