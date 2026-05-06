import streamlit as st
from utils.theme import (apply_theme, render_sidebar_brand, render_theme_toggle, card,
                         stat_card, badge, PRIMARY, SUCCESS, WARNING, DANGER,
                         RADIUS, SHADOW, BG_CARD, BORDER, TEXT_PRIMARY, TEXT_SECONDARY, TEXT_MUTED)
from utils.data_gen import generate_data
from utils.db import init_db, db_exists, load_all

st.set_page_config(
    page_title="MediTrack Analytics",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="expanded",
)
apply_theme()

if not db_exists():
    with st.spinner("Setting up MediTrack for the first time…"):
        df_gen = generate_data(n=5000, seed=42)
        init_db(df_gen)
    st.rerun()

render_sidebar_brand()
st.sidebar.markdown(f"""
<div style="background:rgba(255,255,255,0.05);border-radius:8px;padding:0.75rem;margin-top:0.5rem;">
    <div style="font-size:0.7rem;color:{TEXT_MUTED()};text-transform:uppercase;
                letter-spacing:0.08em;font-weight:600;margin-bottom:0.5rem;">Quick Links</div>
""", unsafe_allow_html=True)
st.sidebar.page_link("pages/1_Overview.py",           label="🏠 Overview")
st.sidebar.page_link("pages/6_Predictor.py",          label="🤖 No-show Predictor")
st.sidebar.page_link("pages/8_Operations.py",         label="⚙️ Operations Center")
st.sidebar.page_link("pages/9_Anomaly_Detection.py",  label="🚨 Anomaly Detection")
st.sidebar.markdown("</div>", unsafe_allow_html=True)
render_theme_toggle()

st.markdown(f"""
<div style="
    background: linear-gradient(135deg, {PRIMARY} 0%, #1D4ED8 50%, #4F46E5 100%);
    border-radius: 16px; padding: 2.5rem 2.5rem 2rem;
    margin-bottom: 1.5rem; color: white; position: relative; overflow: hidden;
">
    <div style="position:relative;z-index:1;">
        <div style="font-size:0.78rem;font-weight:600;text-transform:uppercase;
                    letter-spacing:0.1em;opacity:0.75;margin-bottom:0.5rem;">
            Private Healthcare Network · Pakistan
        </div>
        <h1 style="color:white!important;font-size:2rem!important;font-weight:800!important;
                   margin:0 0 0.5rem 0!important;letter-spacing:-0.03em!important;">
            MediTrack Analytics
        </h1>
        <p style="color:rgba(255,255,255,0.8)!important;font-size:1rem!important;
                  margin:0!important;max-width:520px;line-height:1.5!important;">
            Transforming raw healthcare data into decisions that improve patient outcomes
            and operational efficiency.
        </p>
    </div>
    <div style="position:absolute;right:-20px;top:-20px;width:200px;height:200px;
                background:rgba(255,255,255,0.05);border-radius:50%;"></div>
    <div style="position:absolute;right:60px;bottom:-60px;width:150px;height:150px;
                background:rgba(255,255,255,0.04);border-radius:50%;"></div>
</div>
""", unsafe_allow_html=True)

@st.cache_data
def quick_stats():
    df = load_all()
    return {
        "total":    len(df),
        "revenue":  df[df["status"] == "Completed"]["consultation_fee"].sum(),
        "ns_rate":  (df["status"] == "No-show").mean() * 100,
        "doctors":  df["doctor_name"].nunique(),
        "cities":   df["city"].nunique(),
        "depts":    df["department"].nunique(),
        "patients": df["patient_id"].nunique(),
        "date_min": df["appointment_date"].min().strftime("%b %Y"),
        "date_max": df["appointment_date"].max().strftime("%b %Y"),
    }

s = quick_stats()

c1, c2, c3, c4 = st.columns(4)
with c1:
    st.markdown(stat_card("📅", "Total Appointments", f"{s['total']:,}", accent=PRIMARY), unsafe_allow_html=True)
with c2:
    st.markdown(stat_card("💰", "Total Revenue", f"Rs. {s['revenue']:,.0f}", accent=SUCCESS), unsafe_allow_html=True)
with c3:
    st.markdown(stat_card("⚠️", "No-show Rate", f"{s['ns_rate']:.1f}%", accent=DANGER), unsafe_allow_html=True)
with c4:
    st.markdown(stat_card("👨‍⚕️", "Active Doctors", f"{s['doctors']}", accent=WARNING), unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)
st.markdown(f'<div style="font-size:0.78rem;font-weight:700;text-transform:uppercase;letter-spacing:0.08em;color:{TEXT_SECONDARY()};margin-bottom:0.75rem;">Navigate</div>', unsafe_allow_html=True)

pages = [
    ("🏠", "Overview",          "KPIs, revenue trends, weekly summary",         "pages/1_Overview.py",         PRIMARY),
    ("📅", "Appointments",      "Heatmaps, slot analysis, lead days",            "pages/2_Appointments.py",     "#0EA5E9"),
    ("👨‍⚕️","Doctors",            "Scorecards, workload, drilldown",              "pages/3_Doctors.py",          "#6366F1"),
    ("🏥", "Departments",       "Bottleneck detector, lost revenue estimator",   "pages/4_Departments.py",      "#8B5CF6"),
    ("🌆", "Cities",            "City comparison, radar chart",                  "pages/5_Cities.py",           "#F59E0B"),
    ("🤖", "No-show Predictor", "Random Forest · feature importance",            "pages/6_Predictor.py",        "#10B981"),
    ("📈", "Revenue Forecast",  "Linear regression · confidence bands",          "pages/7_Forecast.py",         "#06B6D4"),
    ("⚙️", "Operations",        "Daily snapshot · overbooking engine",           "pages/8_Operations.py",       "#F97316"),
    ("🚨", "Anomaly Detection", "IsolationForest · flagged days timeline",       "pages/9_Anomaly_Detection.py","#EF4444"),
    ("🧑‍⚕️","Patient Journey",   "Full patient profile · visit timeline",         "pages/10_Patient_Journey.py", "#EC4899"),
    ("📤", "Data Upload",       "Upload your own CSV · auto-validates schema",   "pages/11_Data_Upload.py",     "#64748B"),
]

for row_pages in [pages[i:i+3] for i in range(0, len(pages), 3)]:
    cols = st.columns(3)
    for col, (icon, title, desc, path, color) in zip(cols, row_pages):
        with col:
            st.markdown(f"""
            <div style="background:{BG_CARD()};border:1px solid {BORDER()};border-radius:{RADIUS};
                        padding:1.1rem 1.25rem;box-shadow:{SHADOW()};border-top:3px solid {color};
                        margin-bottom:0.5rem;">
                <div style="font-size:1.3rem;margin-bottom:0.35rem;">{icon}</div>
                <div style="font-weight:700;font-size:0.9rem;color:{TEXT_PRIMARY()};margin-bottom:0.2rem;">{title}</div>
                <div style="font-size:0.78rem;color:{TEXT_MUTED()};line-height:1.4;">{desc}</div>
            </div>""", unsafe_allow_html=True)
            st.page_link(path, label=f"Open {title} →")

st.divider()
st.markdown(f"""
<div style="background:{BG_CARD()};border:1px solid {BORDER()};border-radius:{RADIUS};
            padding:1rem 1.5rem;box-shadow:{SHADOW()};">
    <div style="display:flex;flex-wrap:wrap;gap:2rem;align-items:center;">
        <div><div style="font-size:0.68rem;font-weight:600;text-transform:uppercase;
                         letter-spacing:0.07em;color:{TEXT_MUTED()};">Period</div>
             <div style="font-weight:600;color:{TEXT_PRIMARY()};font-size:0.9rem;">{s['date_min']} → {s['date_max']}</div></div>
        <div><div style="font-size:0.68rem;font-weight:600;text-transform:uppercase;
                         letter-spacing:0.07em;color:{TEXT_MUTED()};">Cities</div>
             <div style="font-weight:600;color:{TEXT_PRIMARY()};font-size:0.9rem;">{s['cities']}</div></div>
        <div><div style="font-size:0.68rem;font-weight:600;text-transform:uppercase;
                         letter-spacing:0.07em;color:{TEXT_MUTED()};">Departments</div>
             <div style="font-weight:600;color:{TEXT_PRIMARY()};font-size:0.9rem;">{s['depts']}</div></div>
        <div><div style="font-size:0.68rem;font-weight:600;text-transform:uppercase;
                         letter-spacing:0.07em;color:{TEXT_MUTED()};">Unique Patients</div>
             <div style="font-weight:600;color:{TEXT_PRIMARY()};font-size:0.9rem;">{s['patients']:,}</div></div>
        <div><div style="font-size:0.68rem;font-weight:600;text-transform:uppercase;
                         letter-spacing:0.07em;color:{TEXT_MUTED()};">ML Models</div>
             <div style="font-weight:600;color:{TEXT_PRIMARY()};font-size:0.9rem;">4 Active</div></div>
        <div style="margin-left:auto;">
            <span style="font-size:0.72rem;color:{TEXT_MUTED()};">
                Streamlit · Plotly · Scikit-learn · SQLite
            </span>
        </div>
    </div>
</div>
""", unsafe_allow_html=True)
