import streamlit as st
import pandas as pd
import numpy as np
import io
from utils.theme import apply_theme, PALETTE, PLOTLY_LAYOUT, render_sidebar_brand, RADIUS, PRIMARY, SUCCESS, WARNING, DANGER
import plotly.express as px

st.set_page_config(page_title="Data Upload | MediTrack", page_icon="📤", layout="wide")
apply_theme()

st.title("📤 Data Upload")
st.caption("Upload your own appointment CSV to power the entire dashboard with real data.")
st.divider()

# ── Required schema ───────────────────────────────────────────────────────────
REQUIRED_COLS = [
    "appointment_id", "patient_id", "city", "department",
    "doctor_name", "appointment_date", "appointment_hour",
    "status", "consultation_fee", "patient_type",
    "lead_days", "previous_noshows"
]

VALID_STATUSES = ["Completed", "Cancelled", "No-show"]

with st.expander("📖 Required CSV Schema — click to expand", expanded=False):
    schema_df = pd.DataFrame({
        "Column":      REQUIRED_COLS,
        "Type":        ["string","string","string","string","string",
                        "YYYY-MM-DD","integer (8-19)","string","float","string","integer","integer"],
        "Example":     ["A000001","P00001","Karachi","Cardiology","Dr. Ahmed Raza",
                        "2024-06-15","10","Completed","4500","Returning","7","1"],
        "Notes":       ["Unique ID","Unique patient ID","Any city name","Any dept name","Doctor full name",
                        "Date format","Hour of day 8–19","Completed / Cancelled / No-show",
                        "Fee in PKR","New or Returning","Days booked ahead","Count of past no-shows"]
    })
    st.dataframe(schema_df, use_container_width=True, hide_index=True)

    sample = pd.DataFrame([{
        "appointment_id": "A000001", "patient_id": "P00001",
        "city": "Karachi", "department": "Cardiology",
        "doctor_name": "Dr. Ahmed Raza", "appointment_date": "2024-06-15",
        "appointment_hour": 10, "status": "Completed",
        "consultation_fee": 4500, "patient_type": "Returning",
        "lead_days": 7, "previous_noshows": 1
    }])
    csv_template = sample.to_csv(index=False).encode("utf-8")
    st.download_button("⬇️ Download CSV Template", csv_template,
                       "meditrack_template.csv", "text/csv")

st.divider()

# ── Upload widget ─────────────────────────────────────────────────────────────
uploaded = st.file_uploader(
    "📂 Upload your appointments CSV",
    type=["csv"],
    help="Must match the schema above."
)

if uploaded is None:
    st.info("👆 Upload a CSV file to begin. The dashboard will automatically reload with your data.")

    # Show what's currently loaded
    st.divider()
    st.subheader("📊 Currently Loaded Dataset")
    from utils.db import load_all
    current = load_all()
    c1, c2, c3 = st.columns(3)
    c1.metric("Records",    f"{len(current):,}")
    c2.metric("Date Range", f"{current['appointment_date'].min().date()} → {current['appointment_date'].max().date()}")
    c3.metric("Source",     "Synthetic (auto-generated)")
    st.stop()

# ── Validation ────────────────────────────────────────────────────────────────
try:
    raw = pd.read_csv(uploaded)
except Exception as e:
    st.error(f"❌ Could not read CSV: {e}")
    st.stop()

st.subheader("🔍 Validation Report")

errors   = []
warnings = []

# Check required columns
missing_cols = [c for c in REQUIRED_COLS if c not in raw.columns]
if missing_cols:
    errors.append(f"Missing required columns: {', '.join(missing_cols)}")

if not errors:
    df = raw.copy()

    # Date parsing
    try:
        df["appointment_date"] = pd.to_datetime(df["appointment_date"])
    except Exception:
        errors.append("Column `appointment_date` could not be parsed as a date. Use YYYY-MM-DD format.")

    # Status check
    bad_status = df[~df["status"].isin(VALID_STATUSES)]["status"].unique()
    if len(bad_status) > 0:
        errors.append(f"Invalid status values found: {list(bad_status)}. Must be: Completed, Cancelled, No-show")

    # Numeric checks
    for col in ["consultation_fee", "appointment_hour", "lead_days", "previous_noshows"]:
        if col in df.columns:
            if not pd.to_numeric(df[col], errors="coerce").notna().all():
                errors.append(f"Column `{col}` contains non-numeric values.")

    # Hour range
    if "appointment_hour" in df.columns:
        out_of_range = df[(df["appointment_hour"] < 0) | (df["appointment_hour"] > 23)]
        if len(out_of_range) > 0:
            warnings.append(f"{len(out_of_range)} rows have appointment_hour outside 0–23.")

    # Negative fees
    if "consultation_fee" in df.columns:
        neg_fees = (pd.to_numeric(df["consultation_fee"], errors="coerce") < 0).sum()
        if neg_fees > 0:
            warnings.append(f"{neg_fees} rows have negative consultation_fee — these will be treated as 0.")

    # Missing values
    null_counts = df[REQUIRED_COLS].isnull().sum()
    cols_with_nulls = null_counts[null_counts > 0]
    if not cols_with_nulls.empty:
        warnings.append(f"Null values found: { {c: int(v) for c, v in cols_with_nulls.items()} }")

# ── Show results ──────────────────────────────────────────────────────────────
if errors:
    for e in errors:
        st.error(f"❌ {e}")
    st.stop()

for w in warnings:
    st.warning(f"⚠️ {w}")

st.success(f"✅ File validated — {len(raw):,} rows, {len(raw.columns)} columns.")

# ── Enrich with derived columns if missing ────────────────────────────────────
df["appointment_date"] = pd.to_datetime(df["appointment_date"])
df["day_of_week"] = df["appointment_date"].dt.dayofweek
df["day_name"]    = df["appointment_date"].dt.strftime("%A")
df["month"]       = df["appointment_date"].dt.month
df["month_name"]  = df["appointment_date"].dt.strftime("%B")
df["year"]        = df["appointment_date"].dt.year
df["revenue"]     = df.apply(
    lambda r: float(r["consultation_fee"]) if r["status"] == "Completed" else 0.0, axis=1
)

# ── Preview ───────────────────────────────────────────────────────────────────
st.subheader("👀 Data Preview")
st.dataframe(df.head(20), use_container_width=True, hide_index=True)

st.divider()

# ── Quick stats on uploaded data ──────────────────────────────────────────────
st.subheader("📊 Upload Summary")

c1, c2, c3, c4 = st.columns(4)
c1.metric("Total Records",    f"{len(df):,}")
c2.metric("Unique Patients",  f"{df['patient_id'].nunique():,}")
c3.metric("Date Range",
          f"{df['appointment_date'].min().date()} → {df['appointment_date'].max().date()}")
c4.metric("No-show Rate",     f"{(df['status']=='No-show').mean()*100:.1f}%")

col_p, col_q = st.columns(2)

with col_p:
    status_vc = df["status"].value_counts().reset_index()
    status_vc.columns = ["Status", "Count"]
    fig1 = px.pie(status_vc, names="Status", values="Count",
                  color="Status",
                  color_discrete_map={"Completed":"#2ECC71","Cancelled":"#E67E22","No-show":"#E74C3C"},
                  hole=0.5, title="Status Distribution")
    fig1.update_layout(**PLOTLY_LAYOUT(), height=280)
    st.plotly_chart(fig1, use_container_width=True)

with col_q:
    if "department" in df.columns:
        dept_vc = df["department"].value_counts().reset_index()
        dept_vc.columns = ["Department", "Count"]
        fig2 = px.bar(dept_vc, x="Department", y="Count",
                      color_discrete_sequence=[PALETTE[0]], title="Appointments by Department")
        fig2.update_layout(**PLOTLY_LAYOUT(), height=280)
        fig2.update_xaxes(tickangle=-30)
        st.plotly_chart(fig2, use_container_width=True)

# ── Save to DB ────────────────────────────────────────────────────────────────
st.divider()
st.subheader("💾 Load into Dashboard")
st.warning("⚠️ This will **replace** the current dataset (synthetic data) with your uploaded file. All pages will use your data.")

col_btn, col_info = st.columns([1, 3])
with col_btn:
    confirm = st.button("✅ Confirm & Load Data", type="primary", use_container_width=True)
with col_info:
    st.caption("The app will reload automatically after loading. You can re-generate synthetic data anytime by deleting `meditrack.db` and restarting.")

if confirm:
    from utils.db import init_db
    with st.spinner("💾 Loading your data into the database…"):
        try:
            init_db(df)
            st.cache_data.clear()
            st.success("✅ Data loaded successfully! Navigate to any page — all charts now use your data.")
            st.balloons()
        except Exception as e:
            st.error(f"❌ Failed to load data: {e}")
