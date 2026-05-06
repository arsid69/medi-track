import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import date
from utils.theme import apply_theme, sidebar_filters, PALETTE, PLOTLY_LAYOUT, render_sidebar_brand, page_header, RADIUS, PRIMARY, SUCCESS, WARNING, DANGER
from utils.ml import train_model, predict_batch, segment_patients

st.set_page_config(page_title="Operations | MediTrack", page_icon="⚙️", layout="wide")
apply_theme()

@st.cache_data
def load():
    from utils.db import load_all
    return load_all()

df_raw = load()
df     = sidebar_filters(df_raw)
model, _, _ = train_model(df_raw)

st.title("⚙️ Operations Center")
st.caption("Actionable intelligence for front-desk and management.")
st.divider()

tab1, tab2, tab3, tab4 = st.tabs([
    "🌅 Daily Snapshot",
    "📋 Overbooking Engine",
    "👥 Patient Segmentation",
    "🚦 Slot Risk Overlay",
])

# ─ TAB 1: Daily Snapshot ──────────────────────────────────────────────────────
with tab1:
    st.subheader("🌅 Today's Operations Snapshot")
    st.caption("Summary designed for morning briefings — print or screenshot.")

    snap_date = st.date_input("Snapshot Date", value=df["appointment_date"].max().date())

    snap = df[df["appointment_date"].dt.date == snap_date]

    if snap.empty:
        st.warning("No appointments found for this date. Showing latest available date.")
        snap_date = df["appointment_date"].max().date()
        snap = df[df["appointment_date"].dt.date == snap_date]

    batch_snap = predict_batch(model, snap.copy())
    high_risk_snap = batch_snap[batch_snap["noshow_prob"] >= 0.35]

    expected_rev  = snap[snap["status"] == "Completed"]["consultation_fee"].sum()
    at_risk_rev   = snap[snap["status"].isin(["No-show", "Cancelled"])]["consultation_fee"].sum()
    total_snap    = len(snap)
    high_risk_cnt = len(high_risk_snap)

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("📅 Appointments Today",    f"{total_snap}")
    c2.metric("💰 Expected Revenue",      f"Rs. {expected_rev:,.0f}")
    c3.metric("⚠️ At-Risk Revenue",       f"Rs. {at_risk_rev:,.0f}")
    c4.metric("🔴 High-Risk Appts (ML)", f"{high_risk_cnt}")

    st.markdown("#### Department Breakdown")
    dept_snap = snap.groupby("department").apply(
        lambda x: pd.Series({
            "Appointments": len(x),
            "Expected Revenue": f"Rs. {x[x['status']=='Completed']['consultation_fee'].sum():,.0f}",
            "No-shows": (x["status"] == "No-show").sum(),
        })
    ).reset_index().rename(columns={"department": "Department"})
    st.dataframe(dept_snap, use_container_width=True, hide_index=True)

    st.markdown("#### 🔴 High-Risk Appointments for This Day")
    if high_risk_snap.empty:
        st.success("No high-risk appointments detected for this date!")
    else:
        show_cols = ["appointment_id", "patient_id", "department", "doctor_name",
                     "appointment_hour", "patient_type", "previous_noshows", "noshow_prob"]
        hr_display = high_risk_snap[show_cols].copy()
        hr_display["noshow_prob"] = (hr_display["noshow_prob"] * 100).round(1).astype(str) + "%"
        hr_display.columns = ["Appt ID", "Patient", "Department", "Doctor",
                               "Hour", "Type", "Prev No-shows", "Risk %"]
        st.dataframe(hr_display, use_container_width=True, hide_index=True)

    csv_snap = dept_snap.to_csv(index=False).encode("utf-8")
    st.download_button("⬇️ Export Snapshot CSV", csv_snap, f"snapshot_{snap_date}.csv", "text/csv")


# ─ TAB 2: Overbooking Engine ──────────────────────────────────────────────────
with tab2:
    st.subheader("📋 Overbooking Suggestion Engine")
    st.caption("Slots with historically high no-show rates where overbooking is safe.")

    threshold_ob = st.slider("Flag slots with no-show rate above (%)", 20, 60, 35, step=5)
    extra_book   = st.slider("Extra patients to book per flagged slot", 1, 3, 1)

    slot_stats = df.groupby(["department", "day_name", "appointment_hour"]).apply(
        lambda x: pd.Series({
            "total":       len(x),
            "noshows":     (x["status"] == "No-show").sum(),
            "noshow_rate": round((x["status"] == "No-show").mean() * 100, 1),
            "avg_fee":     round(x["consultation_fee"].mean(), 0),
        })
    ).reset_index()

    flagged = slot_stats[slot_stats["noshow_rate"] >= threshold_ob].copy()
    flagged["extra_patients"] = extra_book
    flagged["recovery_per_slot"] = (flagged["avg_fee"] * extra_book).round(0)
    flagged = flagged.sort_values("noshow_rate", ascending=False)

    st.metric("🔖 Flagged Slots", f"{len(flagged):,}",
              delta=f"Est. Rs. {flagged['recovery_per_slot'].sum():,.0f} monthly recovery")

    display_ob = flagged[[
        "department", "day_name", "appointment_hour",
        "total", "noshow_rate", "avg_fee", "extra_patients", "recovery_per_slot"
    ]].rename(columns={
        "department": "Department", "day_name": "Day",
        "appointment_hour": "Hour", "total": "Historical Appts",
        "noshow_rate": "No-show %", "avg_fee": "Avg Fee (Rs.)",
        "extra_patients": "Extra Bookings", "recovery_per_slot": "Est. Recovery (Rs.)"
    })
    st.dataframe(display_ob, use_container_width=True, hide_index=True, height=400)

    csv_ob = display_ob.to_csv(index=False).encode("utf-8")
    st.download_button("⬇️ Export Overbooking Plan", csv_ob, "overbooking_plan.csv", "text/csv")


# ─ TAB 3: Patient Segmentation ───────────────────────────────────────────────
with tab3:
    st.subheader("👥 Patient Risk Segmentation")
    st.caption("KMeans clustering — patients grouped by visit behavior and no-show history.")

    segments = segment_patients(df_raw)

    seg_summary = segments.groupby("segment_label").agg(
        Patients         = ("patient_id", "count"),
        Avg_Appointments = ("total_appointments", "mean"),
        Avg_Revenue      = ("avg_revenue", "mean"),
        Avg_Noshow_Rate  = ("noshow_rate", "mean"),
    ).reset_index().rename(columns={"segment_label": "Segment"})
    seg_summary["Avg_Noshow_Rate"] = (seg_summary["Avg_Noshow_Rate"] * 100).round(1)
    seg_summary["Avg_Revenue"]     = seg_summary["Avg_Revenue"].round(0)
    seg_summary["Avg_Appointments"] = seg_summary["Avg_Appointments"].round(1)

    col_s1, col_s2 = st.columns([1, 2])
    with col_s1:
        st.dataframe(seg_summary, use_container_width=True, hide_index=True)

    with col_s2:
        fig_seg = px.scatter(
            segments, x="total_appointments", y="noshow_rate",
            color="segment_label", size="avg_revenue",
            color_discrete_map={
                "🟢 Reliable":  "#2ECC71",
                "🟡 At-Risk":   "#F39C12",
                "🔴 High-Risk": "#E74C3C"
            },
            hover_data=["patient_id", "total_revenue"],
            labels={"total_appointments": "Total Appointments",
                    "noshow_rate": "No-show Rate",
                    "segment_label": "Segment"}
        )
        fig_seg.update_layout(**PLOTLY_LAYOUT(), height=360, legend_title="Segment")
        st.plotly_chart(fig_seg, use_container_width=True)

    col_pie1, col_pie2 = st.columns(2)
    with col_pie1:
        fig_p1 = px.pie(seg_summary, names="Segment", values="Patients",
                        color="Segment",
                        color_discrete_map={
                            "🟢 Reliable": "#2ECC71",
                            "🟡 At-Risk":  "#F39C12",
                            "🔴 High-Risk":"#E74C3C"
                        }, hole=0.5, title="Patient Distribution")
        fig_p1.update_layout(**PLOTLY_LAYOUT(), height=300)
        st.plotly_chart(fig_p1, use_container_width=True)

    with col_pie2:
        seg_rev = segments.groupby("segment_label")["total_revenue"].sum().reset_index()
        fig_p2  = px.pie(seg_rev, names="segment_label", values="total_revenue",
                         color="segment_label",
                         color_discrete_map={
                             "🟢 Reliable": "#2ECC71",
                             "🟡 At-Risk":  "#F39C12",
                             "🔴 High-Risk":"#E74C3C"
                         }, hole=0.5, title="Revenue by Segment")
        fig_p2.update_layout(**PLOTLY_LAYOUT(), height=300)
        st.plotly_chart(fig_p2, use_container_width=True)


# ─ TAB 4: Slot Risk Overlay ──────────────────────────────────────────────────
with tab4:
    st.subheader("🚦 Slot Heatmap — Volume vs Risk")
    toggle = st.radio("View Mode", ["📊 Appointment Volume", "⚠️ No-show Risk"],
                      horizontal=True)

    DAY_ORDER = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]

    if toggle == "📊 Appointment Volume":
        pivot_data = df.groupby(["day_name", "appointment_hour"]).size().reset_index(name="value")
        colorscale = "Blues"
        ztitle     = "Appointments"
    else:
        pivot_data = df.groupby(["day_name", "appointment_hour"]).apply(
            lambda x: round((x["status"] == "No-show").mean() * 100, 1)
        ).reset_index(name="value")
        colorscale = "Reds"
        ztitle     = "No-show Rate %"

    pivot_data["day_name"] = pd.Categorical(pivot_data["day_name"],
                                             categories=DAY_ORDER, ordered=True)
    pivot_data = pivot_data.sort_values("day_name")
    pivot = pivot_data.pivot(index="day_name", columns="appointment_hour", values="value").fillna(0)

    fig_slot = go.Figure(go.Heatmap(
        z=pivot.values, x=pivot.columns, y=list(pivot.index),
        colorscale=colorscale, colorbar=dict(title=ztitle),
        hovertemplate="Day: %{y}<br>Hour: %{x}:00<br>Value: %{z}<extra></extra>"
    ))
    fig_slot.update_layout(**PLOTLY_LAYOUT(), height=380,
                            xaxis_title="Hour of Day", yaxis_title="")
    st.plotly_chart(fig_slot, use_container_width=True)

    st.info("💡 Toggle between views to identify which slots are busy vs which are high-risk — they don't always overlap.")
