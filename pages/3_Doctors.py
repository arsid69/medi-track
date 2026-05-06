import streamlit as st
import pandas as pd
import plotly.express as px
from utils.theme import apply_theme, sidebar_filters, PALETTE, PLOTLY_LAYOUT

st.set_page_config(page_title="Doctors | MediTrack", page_icon="👨‍⚕️", layout="wide")
apply_theme()

@st.cache_data
def load():
    from utils.db import load_all
    return load_all()

df_raw = load()
df = sidebar_filters(df_raw)

st.title("👨‍⚕️ Doctor Performance")
st.divider()

# ── Doctor stats ─────────────────────────────────────────
doc_stats = df.groupby(["doctor_name", "department"]).apply(
    lambda x: pd.Series({
        "total_appointments": len(x),
        "completed": (x["status"] == "Completed").sum(),
        "cancelled": (x["status"] == "Cancelled").sum(),
        "noshows": (x["status"] == "No-show").sum(),
        "revenue": x[x["status"] == "Completed"]["consultation_fee"].sum(),
        "no_show_rate": round((x["status"] == "No-show").mean() * 100, 1),
        "cancel_rate": round((x["status"] == "Cancelled").mean() * 100, 1),
        "avg_fee": round(x["consultation_fee"].mean(), 0),
    })
).reset_index()

# ── Table ────────────────────────────────────────────────
st.subheader("📋 Doctor Scorecards")

col1, col2 = st.columns(2)

sort_by = col1.selectbox(
    "Sort by",
    ["total_appointments", "revenue", "no_show_rate", "cancel_rate"]
)

dept_pick = col2.selectbox(
    "Department",
    ["All"] + sorted(df["department"].unique().tolist())
)

tbl = doc_stats.copy()

if dept_pick != "All":
    tbl = tbl[tbl["department"] == dept_pick]

tbl = tbl.sort_values(sort_by, ascending=(sort_by == "no_show_rate"))

display = tbl.rename(columns={
    "doctor_name": "Doctor",
    "department": "Department",
    "total_appointments": "Appointments",
    "completed": "Completed",
    "cancelled": "Cancelled",
    "noshows": "No-shows",
    "revenue": "Revenue (Rs.)",
    "no_show_rate": "No-show %",
    "cancel_rate": "Cancel %",
    "avg_fee": "Avg Fee (Rs.)"
})

# ── 🔥 Add visual status instead of styling ───────────────
def get_status(val):
    if val >= 25:
        return "🔴 High"
    elif val >= 15:
        return "🟡 Medium"
    else:
        return "🟢 Low"

display["No-show Status"] = display["No-show %"].apply(get_status)
display["Cancel Status"] = display["Cancel %"].apply(get_status)

st.dataframe(display, use_container_width=True, hide_index=True)

st.divider()

# ── Charts ───────────────────────────────────────────────
col1, col2 = st.columns(2)

with col1:
    st.subheader("💰 Top 10 Doctors by Revenue")
    top_rev = doc_stats.sort_values("revenue").tail(10)

    fig1 = px.bar(
        top_rev,
        y="doctor_name",
        x="revenue",
        orientation="h",
        color_discrete_sequence=[PALETTE[1]],
        text="revenue"
    )

    fig1.update_traces(texttemplate="Rs. %{text:,.0f}", textposition="outside")
    fig1.update_layout(**PLOTLY_LAYOUT(), height=380)

    st.plotly_chart(fig1, use_container_width=True)

with col2:
    st.subheader("⚠️ No-show Rate by Doctor")
    top_ns = doc_stats.sort_values("no_show_rate").tail(10)

    fig2 = px.bar(
        top_ns,
        y="doctor_name",
        x="no_show_rate",
        orientation="h",
        color="no_show_rate",
        color_continuous_scale="RdYlGn_r",
        text="no_show_rate"
    )

    fig2.update_traces(texttemplate="%{text:.1f}%", textposition="outside")
    fig2.update_layout(**PLOTLY_LAYOUT(), height=380, coloraxis_showscale=False)

    st.plotly_chart(fig2, use_container_width=True)

# ── Workload ─────────────────────────────────────────────
st.subheader("⚖️ Workload Distribution")

workload = df.groupby(["department", "doctor_name"]).size().reset_index(name="appointments")

fig3 = px.bar(
    workload,
    x="department",
    y="appointments",
    color="doctor_name",
    barmode="group"
)

fig3.update_layout(**PLOTLY_LAYOUT(), height=360)

st.plotly_chart(fig3, use_container_width=True)

# ── Drilldown ────────────────────────────────────────────
st.divider()
st.subheader("🔍 Doctor Drilldown")

selected_doc = st.selectbox("Select Doctor", sorted(df["doctor_name"].unique()))

doc_df = df[df["doctor_name"] == selected_doc]

c1, c2, c3, c4 = st.columns(4)

c1.metric("Appointments", len(doc_df))
c2.metric("Revenue", f"Rs. {doc_df[doc_df['status']=='Completed']['consultation_fee'].sum():,.0f}")
c3.metric("No-show %", f"{(doc_df['status']=='No-show').mean()*100:.1f}%")
c4.metric("Avg Fee", f"Rs. {doc_df['consultation_fee'].mean():,.0f}")