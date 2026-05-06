import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler
from utils.theme import apply_theme, sidebar_filters, PALETTE, PLOTLY_LAYOUT, render_sidebar_brand, page_header, RADIUS, PRIMARY, SUCCESS, WARNING, DANGER

st.set_page_config(page_title="Anomaly Detection | MediTrack", page_icon="🚨", layout="wide")
apply_theme()

@st.cache_data
def load():
    from utils.db import load_all
    return load_all()

df_raw = load()
df     = sidebar_filters(df_raw)

st.title("🚨 Anomaly Detection")
st.caption("IsolationForest automatically flags unusual patterns in revenue, appointments, and no-shows — no labels needed.")
st.divider()

# ── Build daily features ─────────────────────────────────────────────
@st.cache_data
def build_daily_features(df: pd.DataFrame) -> pd.DataFrame:
    daily = df.groupby("appointment_date").apply(
        lambda x: pd.Series({
            "total_appointments": len(x),
            "revenue": x[x["status"] == "Completed"]["consultation_fee"].sum(),
            "no_show_count": (x["status"] == "No-show").sum(),
            "cancel_count": (x["status"] == "Cancelled").sum(),
            "no_show_rate": (x["status"] == "No-show").mean() * 100,
            "avg_fee": x["consultation_fee"].mean(),
            "unique_doctors": x["doctor_name"].nunique(),
            "unique_depts": x["department"].nunique(),
        })
    ).reset_index()

    daily["appointment_date"] = pd.to_datetime(daily["appointment_date"])
    daily["day_of_week"] = daily["appointment_date"].dt.dayofweek
    daily["month"] = daily["appointment_date"].dt.month

    return daily.sort_values("appointment_date").reset_index(drop=True)

daily_df = build_daily_features(df)

# ── Sidebar ──────────────────────────────────────────────────────────
st.sidebar.markdown("---")
st.sidebar.subheader("🔧 Model Settings")

contamination = st.sidebar.slider(
    "Anomaly Sensitivity",
    0.01, 0.20, 0.05, 0.01
)

detect_on = st.sidebar.multiselect(
    "Detect Anomalies On",
    ["revenue", "total_appointments", "no_show_rate", "cancel_count", "avg_fee"],
    default=["revenue", "total_appointments", "no_show_rate"]
)

if len(detect_on) < 1:
    st.warning("Select at least one detection feature.")
    st.stop()

# ── Model ────────────────────────────────────────────────────────────
@st.cache_data
def detect_anomalies(daily_df, features, contamination):
    X = daily_df[features].fillna(0).values

    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)

    iso = IsolationForest(n_estimators=200, contamination=contamination, random_state=42)

    preds = iso.fit_predict(X_scaled)
    scores = iso.score_samples(X_scaled)

    daily_df = daily_df.copy()
    daily_df["anomaly"] = (preds == -1).astype(int)
    daily_df["anomaly_score"] = -scores
    daily_df["label"] = daily_df["anomaly"].map({0: "Normal", 1: "⚠️ Anomaly"})

    return daily_df

result_df = detect_anomalies(daily_df, detect_on, contamination)

anomalies = result_df[result_df["anomaly"] == 1]
normals = result_df[result_df["anomaly"] == 0]

# ── KPI ──────────────────────────────────────────────────────────────
c1, c2, c3, c4 = st.columns(4)

c1.metric("📅 Total Days", f"{len(result_df):,}")
c2.metric("🚨 Anomalies", f"{len(anomalies):,}",
          delta=f"{len(anomalies)/len(result_df)*100:.1f}%")

c3.metric("💰 Avg Revenue (Normal)", f"Rs. {normals['revenue'].mean():,.0f}")
c4.metric("💰 Avg Revenue (Anomaly)", f"Rs. {anomalies['revenue'].mean():,.0f}")

st.divider()

# ── Timeline ─────────────────────────────────────────────────────────
st.subheader("📈 Revenue Timeline")

fig_timeline = go.Figure()

fig_timeline.add_trace(go.Scatter(
    x=normals["appointment_date"],
    y=normals["revenue"],
    mode="lines+markers",
    name="Normal",
    line=dict(color=PALETTE[0])
))

fig_timeline.add_trace(go.Scatter(
    x=anomalies["appointment_date"],
    y=anomalies["revenue"],
    mode="markers",
    name="⚠️ Anomaly",
    marker=dict(color="#E74C3C", size=10, symbol="x")
))

layout_cfg = PLOTLY_LAYOUT()
layout_cfg["legend"] = dict(orientation="h", y=1.02, x=1)

fig_timeline.update_layout(
    **layout_cfg,
    height=380,
    xaxis_title="Date",
    yaxis_title="Revenue"
)

st.plotly_chart(fig_timeline, use_container_width=True)

# ── No-show chart ────────────────────────────────────────────────────
fig_ns = go.Figure()

fig_ns.add_trace(go.Scatter(
    x=normals["appointment_date"],
    y=normals["no_show_rate"],
    mode="lines",
    name="Normal"
))

fig_ns.add_trace(go.Scatter(
    x=anomalies["appointment_date"],
    y=anomalies["no_show_rate"],
    mode="markers",
    name="⚠️ Anomaly"
))

fig_ns.update_layout(**PLOTLY_LAYOUT(), height=300)

st.plotly_chart(fig_ns, use_container_width=True)

# ── Histogram ────────────────────────────────────────────────────────
fig_hist = px.histogram(
    result_df,
    x="anomaly_score",
    color="label",
    nbins=40
)

fig_hist.update_layout(**PLOTLY_LAYOUT(), height=320)

st.plotly_chart(fig_hist, use_container_width=True)

# ── Scatter ──────────────────────────────────────────────────────────
fig_scatter = px.scatter(
    result_df,
    x="revenue",
    y="no_show_rate",
    color="label",
    size="anomaly_score"
)

fig_scatter.update_layout(**PLOTLY_LAYOUT(), height=380)

st.plotly_chart(fig_scatter, use_container_width=True)

# ── Table ────────────────────────────────────────────────────────────
st.subheader("📋 Anomaly Log")

anomaly_display = anomalies.sort_values("anomaly_score", ascending=False)

st.dataframe(anomaly_display, use_container_width=True)