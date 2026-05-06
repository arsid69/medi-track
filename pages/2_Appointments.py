import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from utils.theme import apply_theme, sidebar_filters, kpi_row, COLOR_MAP, PALETTE, PLOTLY_LAYOUT, render_sidebar_brand, page_header, section_header, RADIUS, PRIMARY, SUCCESS, WARNING, DANGER

st.set_page_config(page_title="Appointments | MediTrack", page_icon="📅", layout="wide")
apply_theme()

@st.cache_data
def load():
    from utils.db import load_all
    return load_all()

df_raw = load()
df     = sidebar_filters(df_raw)

st.title("📅 Appointment Analytics")
st.caption(f"{len(df):,} appointments in selected range.")
st.divider()

# ── KPIs ─────────────────────────────────────────────────────────────────────
total_rev   = df[df["status"] == "Completed"]["consultation_fee"].sum()
noshow_rate = (df["status"] == "No-show").mean() * 100
avg_fee     = df["consultation_fee"].mean()
kpi_row(total_rev, len(df), noshow_rate, avg_fee)
st.divider()

# ── No-show Heatmap ───────────────────────────────────────────────────────────
st.subheader("🔥 No-show Heatmap — Day × Hour")
heatmap_mode = st.radio("View", ["No-show Count", "No-show Rate (%)"],
                        horizontal=True, label_visibility="collapsed")

pivot_df = df.copy()
pivot_df["is_noshow"] = (pivot_df["status"] == "No-show").astype(int)

DAY_ORDER = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]

if heatmap_mode == "No-show Count":
    heat = pivot_df.groupby(["day_name", "appointment_hour"])["is_noshow"].sum().reset_index()
    heat.columns = ["day", "hour", "value"]
    ztitle = "No-shows"
else:
    heat = pivot_df.groupby(["day_name", "appointment_hour"])["is_noshow"].mean().reset_index()
    heat["is_noshow"] = (heat["is_noshow"] * 100).round(1)
    heat.columns = ["day", "hour", "value"]
    ztitle = "No-show Rate %"

heat["day"] = pd.Categorical(heat["day"], categories=DAY_ORDER, ordered=True)
heat = heat.sort_values(["day", "hour"])
pivot = heat.pivot(index="day", columns="hour", values="value").fillna(0)

fig_heat = go.Figure(go.Heatmap(
    z=pivot.values, x=pivot.columns, y=pivot.index,
    colorscale="Reds", colorbar=dict(title=ztitle),
    hovertemplate="Day: %{y}<br>Hour: %{x}:00<br>Value: %{z}<extra></extra>"
))
fig_heat.update_layout(**PLOTLY_LAYOUT(), height=320,
                        xaxis_title="Hour of Day", yaxis_title="")
st.plotly_chart(fig_heat, use_container_width=True)

# ── Row: Monthly stacked + Department breakdown ───────────────────────────────
col1, col2 = st.columns(2)

with col1:
    st.subheader("📊 Monthly Status Breakdown")
    monthly = (
        df.groupby(["month_name", "month", "year", "status"])
        .size().reset_index(name="count")
        .sort_values(["year", "month"])
    )
    monthly["period"] = monthly["month_name"] + " " + monthly["year"].astype(str)
    fig2 = px.bar(monthly, x="period", y="count", color="status",
                  color_discrete_map=COLOR_MAP, barmode="stack")
    fig2.update_layout(**PLOTLY_LAYOUT(), height=350,
                       xaxis_title="", yaxis_title="Appointments",
                       legend_title="Status")
    fig2.update_xaxes(tickangle=-35)
    st.plotly_chart(fig2, use_container_width=True)

with col2:
    st.subheader("🏥 No-show Rate by Department")
    dept_ns = (
        df.groupby("department").apply(
            lambda x: pd.Series({
                "no_show_rate": (x["status"] == "No-show").mean() * 100,
                "total": len(x)
            })
        ).reset_index().sort_values("no_show_rate", ascending=True)
    )
    fig3 = px.bar(dept_ns, y="department", x="no_show_rate",
                  orientation="h", text="no_show_rate",
                  color="no_show_rate", color_continuous_scale="Reds")
    fig3.update_traces(texttemplate="%{text:.1f}%", textposition="outside")
    fig3.update_layout(**PLOTLY_LAYOUT(), height=350,
                       xaxis_title="No-show Rate (%)", yaxis_title="",
                       coloraxis_showscale=False)
    st.plotly_chart(fig3, use_container_width=True)

# ── Lead Days vs No-show ──────────────────────────────────────────────────────
st.subheader("📆 Booking Lead Days vs No-show Rate")
lead_bins = pd.cut(df["lead_days"], bins=[0, 3, 7, 14, 21, 30],
                   labels=["0-3d", "4-7d", "8-14d", "15-21d", "22-30d"])
df["lead_bin"] = lead_bins
lead_ns = (
    df.groupby("lead_bin", observed=True).apply(
        lambda x: (x["status"] == "No-show").mean() * 100
    ).reset_index(name="no_show_rate")
)
fig4 = px.bar(lead_ns, x="lead_bin", y="no_show_rate",
              text="no_show_rate", color_discrete_sequence=[PALETTE[2]])
fig4.update_traces(texttemplate="%{text:.1f}%", textposition="outside")
fig4.update_layout(**PLOTLY_LAYOUT(), height=280,
                   xaxis_title="Days Booked in Advance", yaxis_title="No-show Rate (%)")
st.plotly_chart(fig4, use_container_width=True)

# ── Raw data table ────────────────────────────────────────────────────────────
with st.expander("📋 View Raw Appointment Data"):
    st.dataframe(
        df[["appointment_id", "patient_id", "city", "department",
            "doctor_name", "appointment_date", "appointment_hour",
            "status", "consultation_fee", "patient_type", "lead_days"]],
        use_container_width=True, hide_index=True
    )
    csv = df.to_csv(index=False).encode("utf-8")
    st.download_button("⬇️ Export CSV", csv, "appointments.csv", "text/csv")
