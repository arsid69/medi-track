import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from utils.theme import apply_theme, PALETTE, PLOTLY_LAYOUT, render_sidebar_brand, RADIUS, PRIMARY, SUCCESS, WARNING, DANGER
from utils.ml import segment_patients, train_model, predict_batch

st.set_page_config(page_title="Patient Journey | MediTrack", page_icon="🧑‍⚕️", layout="wide")
apply_theme()

@st.cache_data
def load():
    from utils.db import load_all
    return load_all()

df = load()
model, _, _ = train_model(df)

st.title("🧑‍⚕️ Patient Journey")
st.caption("Complete visit history, risk profile, and behavioural analysis for any patient.")
st.divider()

# ── Patient search ─────────────────────────────────────────────────────────────
all_patients = sorted(df["patient_id"].unique())

col_search, col_random = st.columns([3, 1])
with col_search:
    selected_pid = st.selectbox("🔍 Search Patient ID", all_patients)
with col_random:
    st.markdown("<br>", unsafe_allow_html=True)
    if st.button("🎲 Random Patient", use_container_width=True):
        import random
        selected_pid = random.choice(all_patients)
        st.session_state["selected_pid"] = selected_pid

if "selected_pid" in st.session_state:
    selected_pid = st.session_state["selected_pid"]

st.divider()

# ── Patient data ──────────────────────────────────────────────────────────────
pat_df = df[df["patient_id"] == selected_pid].sort_values("appointment_date").copy()

if pat_df.empty:
    st.error("No data found for this patient.")
    st.stop()

# Segment
segments   = segment_patients(df)
pat_seg    = segments[segments["patient_id"] == selected_pid]
seg_label  = pat_seg["segment_label"].values[0] if not pat_seg.empty else "Unknown"
noshow_rate_pat = pat_seg["noshow_rate"].values[0] * 100 if not pat_seg.empty else 0
total_rev_pat   = pat_seg["total_revenue"].values[0] if not pat_seg.empty else 0
ltv_rank   = segments["total_revenue"].rank(pct=True, ascending=True)
ltv_pct    = ltv_rank[segments["patient_id"] == selected_pid].values[0] * 100 if not pat_seg.empty else 0

# No-show prediction for their most common appointment profile
most_common_dept = pat_df["department"].mode()[0]
most_common_dow  = int(pat_df["day_of_week"].mode()[0])
most_common_hour = int(pat_df["appointment_hour"].mode()[0])
prev_ns          = int(pat_df["previous_noshows"].max())
pat_type         = pat_df["patient_type"].mode()[0]

from utils.ml import predict_single
risk_prob = predict_single(
    model, most_common_dept, most_common_dow,
    most_common_hour, pat_type, 7, prev_ns
) * 100

# ── Profile header ────────────────────────────────────────────────────────────
col_id, col_seg, col_risk = st.columns([2, 2, 2])

with col_id:
    st.markdown(f"## 👤 {selected_pid}")
    st.markdown(f"**Patient Type:** {pat_type}")
    st.markdown(f"**Most Visited:** {most_common_dept}")
    st.markdown(f"**Cities Visited:** {', '.join(pat_df['city'].unique())}")

with col_seg:
    st.markdown("### Segment")
    if "Reliable" in seg_label:
        st.success(f"### {seg_label}")
    elif "At-Risk" in seg_label:
        st.warning(f"### {seg_label}")
    else:
        st.error(f"### {seg_label}")

with col_risk:
    risk_color = "#E74C3C" if risk_prob >= 40 else "#E67E22" if risk_prob >= 20 else "#2ECC71"
    fig_gauge = go.Figure(go.Indicator(
        mode="gauge+number",
        value=round(risk_prob, 1),
        title={"text": "Next Visit Risk", "font": {"size": 14}},
        number={"suffix": "%", "font": {"size": 28}},
        gauge={
            "axis": {"range": [0, 100]},
            "bar": {"color": risk_color},
            "steps": [
                {"range": [0, 20],  "color": "#eafaf1"},
                {"range": [20, 40], "color": "#fef9e7"},
                {"range": [40, 100],"color": "#fdedec"},
            ],
        }
    ))
    fig_gauge.update_layout(**PLOTLY_LAYOUT(), height=200)
    st.plotly_chart(fig_gauge, use_container_width=True)

st.divider()

# ── KPI row ───────────────────────────────────────────────────────────────────
k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("📅 Total Visits",      f"{len(pat_df)}")
k2.metric("💰 Total Revenue",     f"Rs. {total_rev_pat:,.0f}")
k3.metric("⚠️ No-show Rate",      f"{noshow_rate_pat:.1f}%")
k4.metric("🔴 Total No-shows",    f"{(pat_df['status']=='No-show').sum()}")
k5.metric("📈 LTV Percentile",    f"Top {100-ltv_pct:.0f}%")

st.divider()

# ── Visit timeline ────────────────────────────────────────────────────────────
st.subheader("📅 Visit Timeline")

COLOR_MAP = {"Completed": "#2ECC71", "Cancelled": "#E67E22", "No-show": "#E74C3C"}

fig_timeline = go.Figure()

for status, color in COLOR_MAP.items():
    sub = pat_df[pat_df["status"] == status]
    if sub.empty:
        continue
    fig_timeline.add_trace(go.Scatter(
        x=sub["appointment_date"],
        y=[status] * len(sub),
        mode="markers",
        name=status,
        marker=dict(color=color, size=14, symbol="circle",
                    line=dict(width=1.5, color="white")),
        customdata=sub[["department", "doctor_name", "consultation_fee", "appointment_hour"]].values,
        hovertemplate=(
            "<b>%{x|%d %b %Y}</b><br>"
            "Department: %{customdata[0]}<br>"
            "Doctor: %{customdata[1]}<br>"
            "Fee: Rs. %{customdata[2]:,.0f}<br>"
            "Hour: %{customdata[3]}:00<extra></extra>"
        )
    ))

fig_timeline.update_layout(
    **PLOTLY_LAYOUT(),
    height=200,
    xaxis_title="Date",
    yaxis_title="",
    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
)

fig_timeline.update_yaxes(
    categoryorder="array",
    categoryarray=["No-show", "Cancelled", "Completed"]
)

st.plotly_chart(fig_timeline, use_container_width=True)

# ── Department journey ────────────────────────────────────────────────────────
col_a, col_b = st.columns(2)

with col_a:
    st.subheader("🏥 Department Visit History")
    dept_counts = pat_df.groupby(["department", "status"]).size().reset_index(name="count")
    fig_dept = px.bar(dept_counts, x="department", y="count", color="status",
                      color_discrete_map=COLOR_MAP, barmode="stack")
    fig_dept.update_layout(**PLOTLY_LAYOUT(), height=300,
                            xaxis_title="Department", yaxis_title="Visits",
                            legend_title="Status")
    fig_dept.update_xaxes(tickangle=-30)
    st.plotly_chart(fig_dept, use_container_width=True)

with col_b:
    st.subheader("💰 Revenue Contribution Over Time")
    rev_time = (
        pat_df[pat_df["status"] == "Completed"]
        .groupby("appointment_date")["consultation_fee"]
        .sum().reset_index()
    )
    rev_time["cumulative"] = rev_time["consultation_fee"].cumsum()
    fig_rev = go.Figure()
    fig_rev.add_trace(go.Bar(
        x=rev_time["appointment_date"], y=rev_time["consultation_fee"],
        name="Visit Revenue", marker_color=PALETTE[1]
    ))
    fig_rev.add_trace(go.Scatter(
        x=rev_time["appointment_date"], y=rev_time["cumulative"],
        name="Cumulative", mode="lines+markers",
        line=dict(color=PALETTE[0], width=2), yaxis="y2"
    ))
    fig_rev.update_layout(
        **PLOTLY_LAYOUT(), height=300,
        xaxis_title="Date",
        yaxis=dict(title="Visit Revenue (Rs.)"),
        yaxis2=dict(title="Cumulative (Rs.)", overlaying="y", side="right"),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
    )
    st.plotly_chart(fig_rev, use_container_width=True)

# ── Visiting pattern ──────────────────────────────────────────────────────────
col_c, col_d = st.columns(2)

with col_c:
    st.subheader("🕐 Preferred Visit Hours")
    hour_counts = pat_df["appointment_hour"].value_counts().sort_index().reset_index()
    hour_counts.columns = ["Hour", "Visits"]
    fig_hour = px.bar(hour_counts, x="Hour", y="Visits",
                      color_discrete_sequence=[PALETTE[3]])
    fig_hour.update_layout(**PLOTLY_LAYOUT(), height=270,
                            xaxis_title="Hour of Day", yaxis_title="Visits")
    st.plotly_chart(fig_hour, use_container_width=True)

with col_d:
    st.subheader("📆 Visits by Day of Week")
    DAY_ORDER = ["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"]
    dow_counts = pat_df["day_name"].value_counts().reindex(DAY_ORDER, fill_value=0).reset_index()
    dow_counts.columns = ["Day", "Visits"]
    fig_dow = px.bar(dow_counts, x="Day", y="Visits",
                     color_discrete_sequence=[PALETTE[4]])
    fig_dow.update_layout(**PLOTLY_LAYOUT(), height=270,
                           xaxis_title="Day", yaxis_title="Visits")
    fig_dow.update_xaxes(tickangle=-30)
    st.plotly_chart(fig_dow, use_container_width=True)

# ── Full visit log ────────────────────────────────────────────────────────────
st.subheader("📋 Full Visit Log")
log = pat_df[[
    "appointment_id", "appointment_date", "city", "department",
    "doctor_name", "appointment_hour", "status",
    "consultation_fee", "lead_days", "previous_noshows"
]].copy()
log["appointment_date"] = log["appointment_date"].dt.strftime("%Y-%m-%d")
log.columns = [
    "Appt ID", "Date", "City", "Department",
    "Doctor", "Hour", "Status",
    "Fee (Rs.)", "Lead Days", "Prev No-shows"
]

def highlight_status(row):
    if row["Status"] == "No-show":   return ["background-color: #fdedec"] * len(row)
    if row["Status"] == "Cancelled": return ["background-color: #fef9e7"] * len(row)
    return [""] * len(row)

st.dataframe(
    log.style.apply(highlight_status, axis=1),
    use_container_width=True, hide_index=True
)

csv_pat = log.to_csv(index=False).encode("utf-8")
st.download_button("⬇️ Export Patient History", csv_pat,
                   f"patient_{selected_pid}.csv", "text/csv")
