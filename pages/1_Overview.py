import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from utils.theme import apply_theme, sidebar_filters, kpi_row, COLOR_MAP, PALETTE, PLOTLY_LAYOUT, render_sidebar_brand, page_header, section_header, RADIUS, PRIMARY, SUCCESS, WARNING, DANGER

st.set_page_config(page_title="Overview | MediTrack", page_icon="🏠", layout="wide")
apply_theme()

@st.cache_data
def load():
    from utils.db import load_all
    return load_all()

df_raw = load()
df     = sidebar_filters(df_raw)

st.title("🏠 MediTrack — Overview")
st.caption(f"Showing **{len(df):,}** appointments across selected filters.")
st.divider()

# ── KPI row ──────────────────────────────────────────────────────────────────
total_rev    = df[df["status"] == "Completed"]["consultation_fee"].sum()
total_appts  = len(df)
noshow_rate  = (df["status"] == "No-show").mean() * 100
avg_fee      = df["consultation_fee"].mean()
kpi_row(total_rev, total_appts, noshow_rate, avg_fee)

st.divider()

# ── Row 1: Revenue donut + Weekly trend ──────────────────────────────────────
col1, col2 = st.columns([1, 2])

with col1:
    st.subheader("💰 Revenue by City")
    rev_city = (
        df[df["status"] == "Completed"]
        .groupby("city")["consultation_fee"].sum()
        .reset_index()
        .rename(columns={"consultation_fee": "revenue"})
        .sort_values("revenue", ascending=False)
    )
    fig = px.pie(rev_city, names="city", values="revenue",
                 hole=0.55, color_discrete_sequence=PALETTE)
    fig.update_layout(**PLOTLY_LAYOUT(), showlegend=True, height=320)
    fig.update_traces(textposition="inside", textinfo="percent+label")
    st.plotly_chart(fig, use_container_width=True)

with col2:
    st.subheader("📅 Weekly Appointment Trend")
    weekly = (
        df.groupby([pd.Grouper(key="appointment_date", freq="W"), "status"])
        .size().reset_index(name="count")
    )
    fig2 = px.bar(weekly, x="appointment_date", y="count", color="status",
                  color_discrete_map=COLOR_MAP, barmode="stack")
    fig2.update_layout(**PLOTLY_LAYOUT(), height=320,
                       xaxis_title="Week", yaxis_title="Appointments",
                       legend_title="Status")
    st.plotly_chart(fig2, use_container_width=True)

# ── Row 2: Top doctors + Status breakdown ────────────────────────────────────
col3, col4 = st.columns(2)

with col3:
    st.subheader("👨‍⚕️ Top 10 Doctors by Appointments")
    top_docs = (
        df.groupby("doctor_name").size()
        .reset_index(name="appointments")
        .sort_values("appointments", ascending=True)
        .tail(10)
    )
    fig3 = px.bar(top_docs, y="doctor_name", x="appointments",
                  orientation="h", color_discrete_sequence=[PALETTE[0]])
    fig3.update_layout(**PLOTLY_LAYOUT(), height=350,
                       xaxis_title="Appointments", yaxis_title="")
    st.plotly_chart(fig3, use_container_width=True)

with col4:
    st.subheader("📊 Appointment Status Breakdown")
    status_counts = df["status"].value_counts().reset_index()
    status_counts.columns = ["status", "count"]
    fig4 = px.bar(status_counts, x="status", y="count",
                  color="status", color_discrete_map=COLOR_MAP,
                  text="count")
    fig4.update_traces(texttemplate="%{text:,}", textposition="outside")
    fig4.update_layout(**PLOTLY_LAYOUT(), height=350,
                       xaxis_title="Status", yaxis_title="Count",
                       showlegend=False)
    st.plotly_chart(fig4, use_container_width=True)

# ── Row 3: Monthly revenue trend ─────────────────────────────────────────────
st.subheader("📈 Monthly Revenue Trend")
monthly_rev = (
    df[df["status"] == "Completed"]
    .groupby(["year", "month_name", "month"])["consultation_fee"]
    .sum().reset_index()
    .sort_values(["year", "month"])
)
monthly_rev["period"] = monthly_rev["month_name"] + " " + monthly_rev["year"].astype(str)
fig5 = px.line(monthly_rev, x="period", y="consultation_fee",
               markers=True, color_discrete_sequence=[PALETTE[0]])
fig5.update_layout(**PLOTLY_LAYOUT(), height=300,
                   xaxis_title="Month", yaxis_title="Revenue (Rs.)")
fig5.update_traces(line_width=2.5)
st.plotly_chart(fig5, use_container_width=True)
