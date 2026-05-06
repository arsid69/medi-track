import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from utils.theme import apply_theme, PALETTE, PLOTLY_LAYOUT, render_sidebar_brand, RADIUS, PRIMARY, SUCCESS, WARNING, DANGER
from utils.ml import train_model, predict_single, predict_batch

st.set_page_config(page_title="Predictor | MediTrack", page_icon="🤖", layout="wide")
apply_theme()

DEPARTMENTS   = ["Cardiology", "Orthopedics", "Neurology", "Pediatrics", "General", "Dermatology", "ENT"]
PATIENT_TYPES = ["New", "Returning"]
DAY_NAMES     = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]

@st.cache_data
def load():
    from utils.db import load_all
    return load_all()

df = load()
model, metrics, importances = train_model(df)

st.title("🤖 No-show Predictor")
st.caption("Random Forest model trained on historical appointment data.")
st.divider()

# ── Model Metrics ─────────────────────────────────────────────────────────────
st.subheader("📊 Model Performance")
m1, m2, m3, m4, m5 = st.columns(5)
m1.metric("Accuracy",   f"{metrics['accuracy']}%")
m2.metric("Precision",  f"{metrics['precision']}%")
m3.metric("Recall",     f"{metrics['recall']}%")
m4.metric("F1 Score",   f"{metrics['f1']}%")
m5.metric("ROC-AUC",    f"{metrics['roc_auc']}%")
st.divider()

# ── Tabs: Single prediction | Batch | Feature Importance ─────────────────────
tab1, tab2, tab3 = st.tabs(["🎯 Single Prediction", "📋 High-Risk Queue", "📊 Feature Importance"])

# ─ TAB 1: Single prediction ──────────────────────────────────────────────────
with tab1:
    st.subheader("Predict No-show Probability")
    col1, col2 = st.columns(2)

    with col1:
        dept      = st.selectbox("Department",    DEPARTMENTS)
        day_name  = st.selectbox("Day of Week",   DAY_NAMES)
        hour      = st.slider("Appointment Hour", 8, 19, 10)
    with col2:
        pat_type  = st.selectbox("Patient Type",  PATIENT_TYPES)
        lead_days = st.slider("Lead Days (booked in advance)", 0, 30, 7)
        prev_ns   = st.slider("Patient's Previous No-shows",  0, 10, 0)

    dow = DAY_NAMES.index(day_name)

    if st.button("🔮 Predict", use_container_width=True, type="primary"):
        prob = predict_single(model, dept, dow, hour, pat_type, lead_days, prev_ns)
        pct  = prob * 100

        col_g, col_info = st.columns([1, 1])
        with col_g:
            fig_gauge = go.Figure(go.Indicator(
                mode="gauge+number+delta",
                value=pct,
                title={"text": "No-show Probability"},
                delta={"reference": 17, "valueformat": ".1f"},
                number={"suffix": "%", "valueformat": ".1f"},
                gauge={
                    "axis": {"range": [0, 100]},
                    "bar": {"color": "#E74C3C" if pct > 40 else "#E67E22" if pct > 20 else "#2ECC71"},
                    "steps": [
                        {"range": [0,  20], "color": "#eafaf1"},
                        {"range": [20, 40], "color": "#fef9e7"},
                        {"range": [40, 100], "color": "#fdedec"},
                    ],
                    "threshold": {"line": {"color": "black", "width": 4}, "value": 40}
                }
            ))
            fig_gauge.update_layout(**PLOTLY_LAYOUT(), height=300)
            st.plotly_chart(fig_gauge, use_container_width=True)

        with col_info:
            st.markdown("### Risk Assessment")
            if pct >= 40:
                st.error(f"🔴 **HIGH RISK** — {pct:.1f}% probability of no-show")
                st.warning("**Recommended Actions:**\n- Send SMS reminder 24h and 2h before\n- Consider overbooking this slot\n- Confirm appointment via call")
            elif pct >= 20:
                st.warning(f"🟡 **MODERATE RISK** — {pct:.1f}% probability of no-show")
                st.info("**Recommended Actions:**\n- Send automated reminder\n- Monitor the slot")
            else:
                st.success(f"🟢 **LOW RISK** — {pct:.1f}% probability of no-show")
                st.info("No special action required.")

# ─ TAB 2: Batch High-Risk Queue ───────────────────────────────────────────────
with tab2:
    st.subheader("📋 High-Risk Appointment Queue")
    st.caption("All appointments ranked by predicted no-show probability.")

    threshold = st.slider("Show appointments with risk above (%)", 20, 70, 35, step=5)

    batch_df = predict_batch(model, df.copy())
    batch_df["risk_pct"] = (batch_df["noshow_prob"] * 100).round(1)

    high_risk = (
        batch_df[batch_df["risk_pct"] >= threshold]
        [[  "appointment_id", "patient_id", "city", "department",
            "doctor_name", "appointment_date", "appointment_hour",
            "patient_type", "lead_days", "previous_noshows",
            "status", "risk_pct"]]
        .sort_values("risk_pct", ascending=False)
        .reset_index(drop=True)
    )
    high_risk.columns = [
        "Appt ID", "Patient", "City", "Department", "Doctor",
        "Date", "Hour", "Type", "Lead Days", "Prev No-shows",
        "Actual Status", "Risk %"
    ]

    st.metric("⚠️ High-Risk Appointments", f"{len(high_risk):,}",
              delta=f"{len(high_risk)/len(df)*100:.1f}% of total")
    st.dataframe(high_risk, use_container_width=True, hide_index=True, height=420)

    csv = high_risk.to_csv(index=False).encode("utf-8")
    st.download_button("⬇️ Export High-Risk Queue", csv, "high_risk_queue.csv", "text/csv")

# ─ TAB 3: Feature Importance ──────────────────────────────────────────────────
with tab3:
    st.subheader("📊 Feature Importance")
    st.caption("Which factors most influence no-show prediction.")

    imp_df = pd.DataFrame({
        "Feature":    list(importances.keys()),
        "Importance": list(importances.values())
    }).sort_values("Importance", ascending=True)

    fig_imp = px.bar(imp_df, y="Feature", x="Importance",
                     orientation="h", color="Importance",
                     color_continuous_scale="Blues", text="Importance")
    fig_imp.update_traces(texttemplate="%{text:.3f}", textposition="outside")
    fig_imp.update_layout(**PLOTLY_LAYOUT(), height=360,
                          xaxis_title="Importance Score", yaxis_title="",
                          coloraxis_showscale=False)
    st.plotly_chart(fig_imp, use_container_width=True)

    st.info("""
    **Reading the chart:**
    - **Previous No-shows** being high → the strongest signal of repeat behavior
    - **Lead Days** → appointments booked far in advance are more likely to be forgotten
    - **Hour** → early morning and late evening slots have more no-shows
    - **Department** → some specialties (e.g. General, Pediatrics) have structurally higher rates
    """)
